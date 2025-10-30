"""
WebSocket client for Home Assistant integration
"""

import logging
import threading
import asyncio
import ssl
import json
from typing import Dict, Any, Callable, Optional
from urllib import request, error

try:
    import websockets  # type: ignore
    _HAS_WEBSOCKETS = True
    # Disable debug logging for websockets.client to reduce noise
    logging.getLogger('websockets.client').setLevel(logging.WARNING)
except Exception:
    websockets = None  # type: ignore
    _HAS_WEBSOCKETS = False


class WebSocketClient:
    """Manages WebSocket connection to Home Assistant"""
    
    def __init__(self, host: str, api_key: str):
        self.logger = logging.getLogger(__name__)
        self._ha_host = host
        self._ha_key = api_key
        
        # Background websocket state
        self._ws_thread: Optional[threading.Thread] = None
        self._ws_loop: Optional[asyncio.AbstractEventLoop] = None
        self._ws_stop = threading.Event()
        
        # Callback for state changes
        self._state_change_callback: Optional[Callable[[Dict[str, Any]], None]] = None
        self._initial_states_callback: Optional[Callable[[Dict[str, Any]], None]] = None
        self._entity_tracker: Optional[Callable[[str], bool]] = None
    
    def has_websockets(self) -> bool:
        """Check if websockets library is available"""
        return _HAS_WEBSOCKETS
    
    def set_state_change_callback(self, callback: Callable[[Dict[str, Any]], None]):
        """Set callback for receiving state change events"""
        self._state_change_callback = callback
    
    def set_initial_states_callback(self, callback: Callable[[Dict[str, Any]], None]):
        """Set callback for receiving initial states"""
        self._initial_states_callback = callback
    
    def set_entity_tracker(self, tracker: Callable[[str], bool]):
        """Set callback to check if an entity is being tracked"""
        self._entity_tracker = tracker
    
    def start(self):
        """Start websocket client in background thread"""
        if not _HAS_WEBSOCKETS:
            self.logger.warning("websockets package not available; cannot start WebSocket client")
            return
        
        if self._ws_thread and self._ws_thread.is_alive():
            self.logger.warning("WebSocket client already running")
            return
        
        self._ws_thread = threading.Thread(target=self._ws_thread_main, name="HAWebSocket", daemon=True)
        self._ws_thread.start()
        self.logger.info("Started WebSocket client thread")
    
    def stop(self):
        """Stop background websocket loop"""
        self._ws_stop.set()
        if self._ws_loop and self._ws_loop.is_running():
            self._ws_loop.call_soon_threadsafe(lambda: None)
        if self._ws_thread and self._ws_thread.is_alive():
            self._ws_thread.join(timeout=2)
        self.logger.info("Stopped WebSocket client")
    
    def _ws_thread_main(self):
        """Main entry point for websocket thread"""
        self._ws_loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self._ws_loop)
        try:
            self._ws_loop.run_until_complete(self._ws_run_forever())
        finally:
            try:
                pending = asyncio.all_tasks(self._ws_loop)
                for t in pending:
                    t.cancel()
                self._ws_loop.run_until_complete(asyncio.gather(*pending, return_exceptions=True))
            except Exception:
                pass
            self._ws_loop.close()
    
    async def _ws_run_forever(self):
        """Connect to HA websocket, authenticate, get initial states, subscribe to events, and loop with reconnects"""
        # Convert http(s) to ws(s)
        base = self._ha_host.rstrip('/')
        ws_url = base.replace('http://', 'ws://').replace('https://', 'wss://') + "/api/websocket"
        ssl_ctx = None
        if ws_url.startswith("wss://"):
            ssl_ctx = ssl.create_default_context()

        backoff = 1
        while not self._ws_stop.is_set():
            try:
                async with websockets.connect(ws_url, ssl=ssl_ctx, ping_interval=20, ping_timeout=20) as ws:
                    self.logger.info("Connected to Home Assistant websocket")
                    # Auth flow
                    hello = await ws.recv()
                    # Send auth
                    await ws.send(json.dumps({"type": "auth", "access_token": self._ha_key}))
                    auth_raw = await ws.recv()
                    try:
                        auth_msg = json.loads(auth_raw)
                    except Exception:
                        auth_msg = {"type": "unknown", "raw": auth_raw}
                    if auth_msg.get("type") != "auth_ok":
                        self.logger.error(f"Home Assistant auth failed: {auth_msg}")
                        await asyncio.sleep(5)
                        continue

                    # Request initial states via REST once (keeps code simple)
                    await self._ws_fetch_initial_states()

                    # Subscribe to state_changed events
                    msg_id = 1
                    await ws.send(json.dumps({
                        "id": msg_id,
                        "type": "subscribe_events",
                        "event_type": "state_changed"
                    }))
                    msg_id += 1

                    backoff = 1  # reset backoff after successful connect
                    # Read loop
                    while not self._ws_stop.is_set():
                        try:
                            message = await asyncio.wait_for(ws.recv(), timeout=30)
                        except asyncio.TimeoutError:
                            # Keep the loop alive; pings handled by websockets
                            continue
                        if not message:
                            continue
                        try:
                            evt = json.loads(message)
                        except Exception:
                            continue
                        # Process event
                        event = evt.get("event") or {}
                        if event.get("event_type") == "state_changed":
                            data = event.get("data") or {}
                            new_state = data.get("new_state") or {}
                            eid = new_state.get("entity_id")
                            if not eid:
                                continue

                            # Only process updates for tracked entities
                            is_tracked = self._entity_tracker(eid) if self._entity_tracker else True
                            if is_tracked:
                                try:
                                    # Call state change callback
                                    self.logger.debug(f"Processing state update for tracked entity: {eid}")
                                    if self._state_change_callback:
                                        self._state_change_callback(new_state)
                                except Exception as e:
                                    self.logger.error(f"Error in state change callback for entity {eid}: {e}")
            except Exception as e:
                if self._ws_stop.is_set():
                    break
                self.logger.warning(f"WS connection error, retrying: {e}")
                await asyncio.sleep(min(backoff, 30))
                backoff = min(backoff * 2, 30)
    
    async def _ws_fetch_initial_states(self):
        """Fetch initial states via REST and call the initial states callback"""
        loop = asyncio.get_event_loop()
        states = await loop.run_in_executor(None, self.fetch_states_rest)
        if self._initial_states_callback:
            self._initial_states_callback(states)
    
    def fetch_states_rest(self) -> Dict[str, Any]:
        """Fetch all states from Home Assistant REST API and return a dict keyed by entity_id"""
        base = self._ha_host.rstrip('/')
        url = f"{base}/api/states"
        headers = {
            "Authorization": f"Bearer {self._ha_key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        req = request.Request(url, headers=headers, method="GET")
        try:
            with request.urlopen(req, timeout=5) as resp:
                if getattr(resp, 'status', 200) != 200:
                    self.logger.warning(f"Home Assistant /api/states returned HTTP {getattr(resp, 'status', 'unknown')}")
                    return {}
                payload = resp.read()
                data = json.loads(payload.decode("utf-8"))
                states: Dict[str, Any] = {}
                for item in data or []:
                    ent_id = item.get("entity_id")
                    if ent_id:
                        states[ent_id] = {
                            "state": item.get("state"),
                            "attributes": item.get("attributes", {})
                        }
                return states
        except error.URLError as e:
            self.logger.error(f"Failed to reach Home Assistant: {e}")
        except Exception as e:
            self.logger.exception(f"Unexpected error fetching Home Assistant states: {e}")
        return {}
