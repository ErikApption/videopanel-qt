"""
Entity Manager for dynamically creating and managing Home Assistant entities in QML.
"""

import logging
from typing import List, Dict, Any, Optional
import threading
import json
from urllib import request, error
import asyncio
import ssl
try:
    import websockets  # type: ignore
    _HAS_WEBSOCKETS = True
    # Disable debug logging for websockets.client to reduce noise
    logging.getLogger('websockets.client').setLevel(logging.WARNING)
except Exception:
    websockets = None  # type: ignore
    _HAS_WEBSOCKETS = False
from pathlib import Path
from PySide6.QtCore import QObject, Signal, Property, QTimer, Slot, QMetaObject, Qt
from PySide6.QtQml import qmlRegisterType
import yaml

# Import for type hints
if True:  # TYPE_CHECKING equivalent
    from .config_models_pydantic import LayoutConfig

Group_ID_Counter = 1

class EntityData(QObject):
    """Represents a single Home Assistant entity's data"""
    
    # Signals for property changes
    entityIdChanged = Signal()
    entityTitleChanged = Signal()
    entityValueChanged = Signal()
    entityIconChanged = Signal()
    valueColorChanged = Signal()
    backgroundColorChanged = Signal()
    entityPictureChanged = Signal()
    
    def __init__(self, entity_id="", entity_title="", entity_value="", entity_icon="", 
                 value_color="", background_color="", entity_picture="", parent=None):
        super().__init__(parent)
        self._entity_id = entity_id
        self._entity_title = entity_title
        self._entity_value = entity_value
        self._entity_icon = entity_icon
        self._value_color = value_color
        self._background_color = background_color
        self._entity_picture = entity_picture
        # Store raw value and attributes for combined formatting
        self._raw_value = entity_value
        self._attributes = {}
    
    def _set_property(self, attr_name, value, signal):
        """Helper method to set property with change notification"""
        # Ensure the value is always a string for consistency
        # Handle None specially, but preserve other falsy values like False, 0, etc.
        str_value = str(value) if value is not None else ""
        current_value = getattr(self, attr_name)
        if current_value != str_value:
            setattr(self, attr_name, str_value)
            try:
                signal.emit()
            except RuntimeError:
                # Signal source has been deleted (e.g., entity rotated out)
                # This is safe to ignore as the entity is no longer active
                pass

    # Properties with simplified setters using helper method
    @Property(str, notify=entityIdChanged)
    def entityId(self):
        return str(self._entity_id) if self._entity_id is not None else ""
    
    @entityId.setter
    def entityId(self, value):
        self._set_property('_entity_id', value, self.entityIdChanged)
    
    @Property(str, notify=entityTitleChanged)
    def entityTitle(self):
        return str(self._entity_title) if self._entity_title is not None else ""
    
    @entityTitle.setter
    def entityTitle(self, value):
        self._set_property('_entity_title', value, self.entityTitleChanged)
    
    @Property(str, notify=entityValueChanged)
    def entityValue(self):
        return str(self._entity_value) if self._entity_value is not None else ""
    
    @entityValue.setter
    def entityValue(self, value):
        # Debug logging to track when values are being cleared
        if self._entity_value and not value:
            import traceback
            logging.getLogger(__name__).warning(
                f"EntityValue being cleared for {self._entity_id}: '{self._entity_value}' -> '{value}'\n" +
                ''.join(traceback.format_stack()[-5:-1])
            )
        self._set_property('_entity_value', value, self.entityValueChanged)
    
    @Property(str, notify=entityIconChanged)
    def entityIcon(self):
        return str(self._entity_icon) if self._entity_icon is not None else ""
    
    @entityIcon.setter
    def entityIcon(self, value):
        self._set_property('_entity_icon', value, self.entityIconChanged)
    
    @Property(str, notify=valueColorChanged)
    def valueColor(self):
        return str(self._value_color) if self._value_color is not None else ""
    
    @valueColor.setter
    def valueColor(self, value):
        self._set_property('_value_color', value, self.valueColorChanged)
    
    @Property(str, notify=backgroundColorChanged)
    def backgroundColor(self):
        return self._background_color
    
    @backgroundColor.setter
    def backgroundColor(self, value):
        self._set_property('_background_color', value, self.backgroundColorChanged)
    
    @Property(str, notify=entityPictureChanged)
    def entityPicture(self):
        return str(self._entity_picture) if self._entity_picture is not None else ""
    
    @entityPicture.setter
    def entityPicture(self, value):
        self._set_property('_entity_picture', value, self.entityPictureChanged)


class EntityGroupData(QObject):
    """Represents a single Home Assistant entity's data"""
    
    # Signals for property changes
    entityIndexChanged = Signal()
    valueColorChanged = Signal()
    backgroundColorChanged = Signal()
    
    def __init__(self, format_str: str = "{0}", parent=None):
        super().__init__(parent)
        self.logger = logging.getLogger(__name__)        
        self._entity_list = []  # type: List[EntityData]
        self._entity_index = 0
        self._format_str = format_str
        self._title_override = None  # type: Optional[str]
        global Group_ID_Counter
        self._group_id = Group_ID_Counter
        Group_ID_Counter += 1
        self._is_combined = False  # True if multiple entities should be combined, not rotated
    
    def _set_property(self, attr_name, value, signal):
        """Helper method to set property with change notification"""
        current_value = getattr(self, attr_name)
        if current_value != value:
            setattr(self, attr_name, value)
            signal.emit()

    # Properties with simplified setters using helper method
    @Property(int, notify=entityIndexChanged)
    def entityIndex(self):
        return self._entity_index

    def entityTitle(self) -> str:
        # If title override is set (including empty string), use it
        if self._title_override is not None:
            return self._title_override
        
        # For combined groups, always show the first entity's title
        if self._is_combined and self._entity_list:
            # Access the private attribute directly to avoid Property descriptor issues
            return str(self._entity_list[0]._entity_title)
        
        # For rotating groups, show current entity's title
        entity = self._current_entity()
        if entity:
            # Access the private attribute directly to avoid Property descriptor issues
            return str(entity._entity_title)
        return ""

    def entityValue(self) -> str:
        # For combined groups with multiple entities, format all entities together
        if self._is_combined and len(self._entity_list) > 1:
            return self._format_combined_value()
        
        # For single entities or rotating groups, show current entity's value
        entity = self._current_entity()
        if entity:
            # Access the private attribute directly to avoid Property descriptor issues
            return str(entity._entity_value)
        return ""

    @entityIndex.setter
    def entityIndex(self, value):
        self._set_property('_entity_index', value, self.entityIndexChanged)

    def advance_index(self):
        if not self._entity_list:
            return
        self._entity_index = (self._entity_index + 1) % len(self._entity_list)
        self.entityIndexChanged.emit()

    def add_entity(self, entity_id: str, title: str, value: str = "Unknown", icon: str = "") -> EntityData:
        """Add a new entity to the manager"""

        entity_data = EntityData(
            entity_id=entity_id,
            entity_title=title,
            entity_value=value,
            entity_icon=icon
        )
        
        self._entity_list.append(entity_data)

        self.logger.info(f"Added entity: {entity_id} ({title}) to group {self._group_id} position")

        return entity_data

    def _current_entity(self) -> Optional[EntityData]:
        return self._entity_list[self._entity_index] if 0 <= self._entity_index < len(self._entity_list) else None

    def all_entities(self) -> List[EntityData]:
        return list(self._entity_list)

    def find_entity(self, entity_id: str) -> Optional[EntityData]:
        for e in self._entity_list:
            if e.entityId == entity_id:
                return e
        return None
    
    def format_entity_value(self, entity_index: int, raw_value: Any, attributes: Dict[str, Any]) -> str:
        """
        Apply the group's format string to format an entity value.
        
        Args:
            entity_index: The index of the entity within the group (0-based)
            raw_value: The raw state value
            attributes: The entity's attributes dict
            
        Returns:
            Formatted string, or empty string if formatting should be skipped
        """
        if not self._format_str or self._format_str == "{0}":
            # No custom formatting, return empty to use default display logic
            return ""
        
        # Check if format string references multiple entities (e.g., {1}, {2}, etc.)
        # If so, skip single-entity formatting - this should only be used in _format_combined_value
        import re
        entity_refs = re.findall(r'\{(\d+)(?:[:.][^}]*)?\}', self._format_str)
        max_index = max([int(idx) for idx in entity_refs], default=0) if entity_refs else 0
        if max_index > 0:
            # Multi-entity format string, skip single-entity formatting
            return ""
        
        try:
            # Create a custom format object that supports {0:unit} syntax
            class EntityFormatter:
                def __init__(self, value, attrs):
                    self.value = value
                    self.attrs = attrs
                
                def __format__(self, format_spec):
                    # Handle special attribute accessors like "unit"
                    if format_spec == "unit":
                        return str(self.attrs.get("unit_of_measurement", ""))
                    elif format_spec and not any(c in format_spec for c in "0123456789.:<"):
                        # Attribute name (no digits, dots, or format chars)
                        return str(self.attrs.get(format_spec, ""))
                    elif format_spec:
                        # Standard Python format spec (numbers, dates, etc.)
                        # Check if it's a numeric format (contains digits or '.')
                        if any(c in format_spec for c in "0123456789.eEfFgG%"):
                            # Try to parse as number for numeric formatting
                            try:
                                num_value = float(self.value)
                                return format(num_value, format_spec)
                            except (ValueError, TypeError):
                                return str(self.value) if self.value is not None else ""
                        elif ":" in format_spec or any(c in format_spec for c in "hHmMsStTyYdD"):
                            # Looks like datetime formatting
                            try:
                                from datetime import datetime, timezone
                                if isinstance(self.value, str):
                                    dt = None
                                    # Try ISO format first
                                    try:
                                        dt = datetime.fromisoformat(self.value.replace('Z', '+00:00'))
                                    except ValueError:
                                        # Try other common formats
                                        try:
                                            dt = datetime.strptime(self.value, "%Y-%m-%d %H:%M:%S")
                                        except ValueError:
                                            # Try without time
                                            try:
                                                dt = datetime.strptime(self.value, "%Y-%m-%d")
                                            except ValueError:
                                                pass # dt remains None
                                    
                                    if dt:
                                        # If naive, assume UTC
                                        if dt.tzinfo is None:
                                            dt = dt.replace(tzinfo=timezone.utc)
                                        
                                        # Convert to local timezone
                                        dt = dt.astimezone()

                                        # Convert Python datetime format spec to strftime
                                        # Simple mapping for common cases
                                        format_map = {
                                            "hh:mm tt": "%I:%M %p",
                                            "HH:mm": "%H:%M",
                                            "yyyy-MM-dd": "%Y-%m-%d",
                                        }
                                        strftime_format = format_map.get(format_spec, format_spec)
                                        return dt.strftime(strftime_format)

                            except Exception as e:
                                self.attrs.get('_logger', logging.getLogger(__name__)).debug(f"Datetime parsing failed: {e}")
                                pass
                    return str(self.value) if self.value is not None else ""
                
                def __str__(self):
                    return str(self.value) if self.value is not None else ""
            
            # For now, only support formatting the current entity (index-based would need all entities)
            if entity_index == 0:
                formatter = EntityFormatter(raw_value, attributes)
                return self._format_str.format(formatter)
            
            # Fallback for multi-entity groups (would need more context)
            return str(raw_value) if raw_value is not None else ""
            
        except Exception as e:
            self.logger.warning(f"Error applying format string '{self._format_str}': {e}")
            return str(raw_value) if raw_value is not None else ""
    
    def _format_combined_value(self) -> str:
        """
        Format multiple entities together using the format string.
        This supports format strings like "{0:.1f} {0:unit} - {1}" where
        {0}, {1}, {2} etc. refer to different entities in the group.
        """
        if not self._format_str or not self._entity_list:
            return ""
        
        try:
            # Create a custom format object for each entity
            class EntityFormatter:
                def __init__(self, value, attrs):
                    self.value = value
                    self.attrs = attrs
                
                def __format__(self, format_spec):
                    # Handle special attribute accessors like "unit"
                    if format_spec == "unit":
                        return str(self.attrs.get("unit_of_measurement", ""))
                    elif format_spec and not any(c in format_spec for c in "0123456789.:<"):
                        # Attribute name (no digits, dots, or format chars)
                        return str(self.attrs.get(format_spec, ""))
                    elif format_spec:
                        # Standard Python format spec (numbers, dates, etc.)
                        # Check if it's a numeric format (contains digits or '.')
                        if any(c in format_spec for c in "0123456789.eEfFgG%"):
                            # Try to parse as number for numeric formatting
                            try:
                                num_value = float(self.value)
                                return format(num_value, format_spec)
                            except (ValueError, TypeError):
                                return str(self.value) if self.value is not None else ""
                        elif ":" in format_spec or any(c in format_spec for c in "hHmMsStTyYdD"):
                            # Looks like datetime formatting
                            try:
                                from datetime import datetime, timezone
                                if isinstance(self.value, str):
                                    dt = None
                                    # Try ISO format first
                                    try:
                                        dt = datetime.fromisoformat(self.value.replace('Z', '+00:00'))
                                    except ValueError:
                                        # Try other common formats
                                        try:
                                            dt = datetime.strptime(self.value, "%Y-%m-%d %H:%M:%S")
                                        except ValueError:
                                            # Try without time
                                            try:
                                                dt = datetime.strptime(self.value, "%Y-%m-%d")
                                            except ValueError:
                                                pass # dt remains None
                                    
                                    if dt:
                                        # If naive, assume UTC
                                        if dt.tzinfo is None:
                                            dt = dt.replace(tzinfo=timezone.utc)
                                        
                                        # Convert to local timezone
                                        dt = dt.astimezone()

                                        # Convert Python datetime format spec to strftime
                                        # Simple mapping for common cases
                                        format_map = {
                                            "hh:mm tt": "%I:%M %p",
                                            "HH:mm": "%H:%M",
                                            "yyyy-MM-dd": "%Y-%m-%d",
                                        }
                                        strftime_format = format_map.get(format_spec, format_spec)
                                        return dt.strftime(strftime_format)
                            except Exception as e:
                                self.attrs.get('_logger', logging.getLogger(__name__)).debug(f"Datetime parsing failed: {e}")
                                pass
                    return str(self.value) if self.value is not None else ""
                
                def __str__(self):
                    return str(self.value) if self.value is not None else ""
            
            # Create formatters for all entities using their stored raw values and attributes
            formatters = []
            for entity in self._entity_list:
                # Use the stored raw value and attributes
                raw_value = getattr(entity, '_raw_value', entity._entity_value)
                attrs = getattr(entity, '_attributes', {})
                formatters.append(EntityFormatter(raw_value, attrs))
            
            # Format the string with all entity formatters
            return self._format_str.format(*formatters)
            
        except Exception as e:
            self.logger.warning(f"Error formatting combined entities: {e}")
            # Fallback: show all entity values separated by spaces
            return " ".join(str(e._entity_value) for e in self._entity_list if e._entity_value)
    
    @property
    def entityIcon(self) -> str:
        # For combined groups, always show the first entity's icon
        if self._entity_list:
            # Access the private attribute directly to avoid Property descriptor issues
            return str(self._entity_list[0]._entity_icon)
        return ""


class EntityManager(QObject):
    """Manages Home Assistant entities for dynamic creation in QML"""
    
    # Signals
    entitiesChanged = Signal()
    topEntitiesChanged = Signal()
    bottomEntitiesChanged = Signal()
    topSlotsChanged = Signal()
    bottomSlotsChanged = Signal()
    # Internal signal for thread-safe state updates
    _stateUpdateRequested = Signal(dict)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._entity_groups: List[EntityGroupData] = []
        self._top_entities: List[EntityGroupData] = []
        self._bottom_entities: List[EntityGroupData] = []
        # Each slot item is a dict like { 'type': 'homeassistant'|'datetime'|'mediaplayer', 'props': {..} }
        self._top_slots = []
        self._bottom_slots = []
        # Column-based layout: each column has a list of items (groups or providers)
        # Each item is a dict: {'type': 'group', 'group': EntityGroupData} or {'type':'provider','provider': 'datetime'|'mediaplayer'}
        self._top_columns: List[List[Dict[str, Any]]] = [[], [], []]
        self._bottom_columns: List[List[Dict[str, Any]]] = [[], [], []]
        self._top_col_idx: List[int] = [0, 0, 0]
        self._bottom_col_idx: List[int] = [0, 0, 0]
        self._columns_configured = False
        # Global rotation control
        self._rotation_interval_ms = 10000
        self._rotation_timer = QTimer(self)
        self._rotation_timer.setInterval(self._rotation_interval_ms)
        self._rotation_timer.timeout.connect(self._advance_all_groups)
        self._rotation_timer.start()

        self.logger = logging.getLogger(__name__)
        # Background websocket state
        self._ws_thread = None
        self._ws_loop = None
        self._ws_stop = threading.Event()
        self._last_states = {}

        # Attempt to load Home Assistant configuration file
        # Raises a specific exception if the file is missing
        from .exceptions import HomeAssistantConfigNotFoundException, InvalidConfigurationException
        config_path = Path("homeassistant.yaml")
        if not config_path.exists():
            raise HomeAssistantConfigNotFoundException(
                f"Home Assistant configuration file not found: {config_path.resolve()}"
            )
        try:
            with config_path.open("r", encoding="utf-8") as f:
                # Store parsed YAML (can be used later for real integration)
                ha_connection = yaml.safe_load(f)
                self._ha_host = ha_connection["HomeAssistant"]["Instance"]
                self._ha_key = ha_connection["HomeAssistant"]["ApiKey"]

                if not self._ha_host or not self._ha_key:
                    raise HomeAssistantConfigNotFoundException(
                        f"Home Assistant configuration file is missing required fields: {config_path.resolve()}"
                    )
                print(f"Connecting to Home Assistant at {self._ha_host}")
        except yaml.YAMLError as e:
            # Re-raise as InvalidConfigurationException to keep consistent style
            raise InvalidConfigurationException(
                f"Failed parsing Home Assistant configuration at {config_path.resolve()}: {e}"
            ) from e

        # Connect internal signal for thread-safe state updates
        self._stateUpdateRequested.connect(self._apply_state_update_single)

        # Start websocket client in background if available, else fall back to periodic REST fetch
        if _HAS_WEBSOCKETS:
            QTimer.singleShot(0, self._start_ws_background)
        else:
            self.logger.warning("websockets package not available; falling back to periodic REST updates.")
            self._poll_timer = QTimer()
            self._poll_timer.timeout.connect(self._do_fetch_and_schedule_apply)
            self._poll_timer.start(10000)
            QTimer.singleShot(0, self._do_fetch_and_schedule_apply)

    # ---------- WebSocket connection management ----------
    def cleanup(self) -> None:
        """Stop background websocket loop."""
        self._ws_stop.set()
        if self._ws_loop and self._ws_loop.is_running():
            self._ws_loop.call_soon_threadsafe(lambda: None)
        if self._ws_thread and self._ws_thread.is_alive():
            self._ws_thread.join(timeout=2)

    def _start_ws_background(self) -> None:
        if self._ws_thread and self._ws_thread.is_alive():
            return
        self._ws_thread = threading.Thread(target=self._ws_thread_main, name="HAWebSocket", daemon=True)
        self._ws_thread.start()

    def _ws_thread_main(self) -> None:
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

    async def _ws_run_forever(self) -> None:
        """Connect to HA websocket, authenticate, get initial states, subscribe to events, and loop with reconnects."""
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
                            is_tracked = self._is_entity_tracked(eid)
                            if is_tracked:
                                try:
                                  # Update single entity on Qt thread via signal
                                  self.logger.debug(f"Emitting state update signal for tracked entity: {eid}")
                                  self._stateUpdateRequested.emit(new_state)
                                except Exception as e:
                                  self.logger.error(f"Error emitting update signal for entity {eid}: {e}")
            except Exception as e:
                if self._ws_stop.is_set():
                    break
                self.logger.warning(f"WS connection error, retrying: {e}")
                await asyncio.sleep(min(backoff, 30))
                backoff = min(backoff * 2, 30)

    async def _ws_fetch_initial_states(self) -> None:
        # Use existing REST routine to fetch states once, then apply
        loop = asyncio.get_event_loop()
        states = await loop.run_in_executor(None, self._fetch_states_from_home_assistant)
        QTimer.singleShot(0, lambda s=states: self._apply_state_updates(s))

    # -------- Home Assistant integration helpers --------
    def _build_auth_headers(self) -> Dict[str, str]:
        return {
            "Authorization": f"Bearer {self._ha_key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

    def _fetch_states_from_home_assistant(self) -> Dict[str, Any]:
        """Fetch all states from Home Assistant and return a dict keyed by entity_id."""
        base = self._ha_host.rstrip('/')
        url = f"{base}/api/states"
        req = request.Request(url, headers=self._build_auth_headers(), method="GET")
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

    def _apply_state_updates(self, states: Dict[str, Any]) -> None:
        """Apply fetched states to the tracked entities on the Qt thread."""
        self._last_states = states or {}
        for group in self._entity_groups:
            for entity in group._entity_list:
                eid = entity._entity_id
                base_id, attr_path = self._split_entity_and_attribute(eid)
                entry = states.get(base_id)
                if not entry:
                    # Optionally mark as unavailable; for now, leave last value
                    continue
                state = entry.get("state")
                attrs = entry.get("attributes", {}) or {}
                unit = attrs.get("unit_of_measurement")
                device_class = attrs.get("device_class")
                friendly_name = attrs.get("friendly_name")

                # Update title from friendly name if sensible, UNLESS there's a title override
                # Check if this group has a title override set
                if group._title_override is None and friendly_name:
                    # No override, use friendly name from HA
                    entity.entityTitle = str(friendly_name)
                elif group._title_override is not None:
                    # Override exists, use it (even if empty string to hide title)
                    entity.entityTitle = group._title_override

                # Update icon from attributes. If HA provides an icon, use it.
                # Otherwise, fall back to device_class if available.
                icon = attrs.get("icon", "")
                if icon:
                    entity.entityIcon = str(icon)
                elif device_class:
                    entity.entityIcon = f"mdi:{device_class}"
                
                # Update entity picture from attributes (always update to reflect current state)
                entity_picture = attrs.get("entity_picture", "")
                if entity_picture:
                    # Prepend base URL for relative paths, keep absolute URLs as-is
                    if entity_picture.startswith(('http://', 'https://')):
                        entity.entityPicture = str(entity_picture)
                    else:
                        base = self._ha_host.rstrip('/')
                        # Remove leading slash from entity_picture to avoid double slashes
                        pic_path = entity_picture.lstrip('/')
                        entity.entityPicture = f"{base}/{pic_path}"
                else:
                    entity.entityPicture = ""

                # Compose display value (supports attribute path like sun.sun.attribute.next_setting)
                display_value: str
                raw_value: Any
                if attr_path:
                    value = attrs
                    for key in attr_path:
                        if isinstance(value, dict):
                            value = value.get(key)
                        else:
                            value = None
                            break
                    raw_value = value
                    display_value = "" if value is None else str(value)
                else:
                    # Handle device class specific display values
                    if device_class == "opening" and str(state).lower() in ("on", "off"):
                        # For opening sensors (doors/windows), map on/off to open/closed
                        raw_value = state
                        display_value = "Open" if str(state).lower() == "on" else "Closed"
                    else:
                        raw_value = state
                        display_value = str(state)
                        if unit and state not in ("on", "off", "unknown", "unavailable"):
                            display_value = f"{state} {unit}"
                
                # Apply format string if configured
                entity_index = group._entity_list.index(entity)
                formatted_value = group.format_entity_value(entity_index, raw_value, attrs)
                
                # Store raw value and attributes for combined formatting
                entity._raw_value = raw_value
                entity._attributes = attrs
                
                entity.entityValue = formatted_value if formatted_value else display_value

                # Apply centralized color logic
                entity.valueColor = self._determine_value_color(
                    device_class, state, base_id, attr_path is not None
                )

        # Also refresh slot descriptors so QML getSlot().props sees new values
        self._rebuild_slots_emit()

    @staticmethod
    def _determine_value_color(device_class: Optional[str], state: Any, entity_id: str, has_attr_path: bool) -> str:
        """
        Centralized logic for determining entity value color based on device class and state.
        
        Args:
            device_class: The device_class attribute from Home Assistant
            state: The entity state value
            entity_id: The full entity ID (e.g., 'binary_sensor.door')
            has_attr_path: Whether this entity reference includes an attribute path
            
        Returns:
            Hex color string for the value display
        """
        state_str = str(state).lower()
        
        # Device class specific colors
        if device_class == "opening":
            # For opening sensors: open=orange, closed=green
            return "#FF9800" if state_str == "on" else "#4CAF50"
        elif device_class == "temperature":
            return "#4A9EFF"  # Blue for temperature
        elif device_class == "humidity":
            return "#4CAF50"  # Green for humidity
        
        # Binary sensor / switch generic on/off coloring (only if no attribute path)
        if not has_attr_path:
            if entity_id.startswith("binary_sensor.") or entity_id.startswith("switch."):
                return "#FFC107" if state_str == "on" else "#757575"
            # Generic on/off state coloring
            if state_str in ("on", "off"):
                return "#FFC107" if state_str == "on" else "#757575"
        
        # Default: no color override (will use Theme default)
        return "#cde4ff"

    def _split_entity_and_attribute(self, eid: str) -> tuple[str, Optional[list[str]]]:
        """Split an entity reference into base entity id and optional attribute path.

        Supports the following syntaxes:
        - 'entity.domain.attribute.attr' -> ('entity.domain', ['attr'])  [legacy]
        - 'entity.domain' -> ('entity.domain', None)
        """
        if not eid:
            return eid, None
        token = ".attribute."
        if token in eid:
            base, path = eid.split(token, 1)
            return base, (path.split(".") if path else [])
        return eid, None

    def _is_entity_tracked(self, base_id: str) -> bool:
        """Check if an entity with the given base_id is being tracked."""
        for group in self._entity_groups:
            for entity in group.all_entities():
                eid = entity._entity_id
                entity_base_id, _ = self._split_entity_and_attribute(eid)
                if entity_base_id == base_id:
                    return True
        return False

    @Slot(dict)
    def _apply_state_update_single(self, new_state: Dict[str, Any]) -> None:
        base_id = new_state.get("entity_id")
        self.logger.debug(f"_apply_state_update_single called for entity: {base_id}")
        if not base_id:
            self.logger.warning("_apply_state_update_single called with no entity_id")
            return
                    
        entry = {
            "state": new_state.get("state"),
            "attributes": new_state.get("attributes", {})
        }
        # Update cache
        if isinstance(self._last_states, dict):
            self._last_states[base_id] = entry
        else:
            self._last_states = {base_id: entry}
        # Recompute for all EntityData that reference this base entity (with or without attributes)
        # Use the full cached states to avoid losing other entities' data
        QTimer.singleShot(0, lambda: self._apply_state_updates_partial(base_id, entry))

    def _apply_state_updates_partial(self, base_id: str, entry: Dict[str, Any]) -> None:
        """Apply a single entity state update without clearing the full state cache."""
        for group in self._entity_groups:
            for entity in group._entity_list:
                eid = entity._entity_id
                entity_base_id, attr_path = self._split_entity_and_attribute(eid)
                # Only update entities that match this base ID
                if entity_base_id != base_id:
                    continue
                    
                state = entry.get("state")
                attrs = entry.get("attributes", {}) or {}
                unit = attrs.get("unit_of_measurement")
                device_class = attrs.get("device_class")
                friendly_name = attrs.get("friendly_name")

                # Update title from friendly name if sensible, UNLESS there's a title override
                # Check if this group has a title override set
                if group._title_override is None and friendly_name:
                    # No override, use friendly name from HA
                    entity.entityTitle = str(friendly_name)
                elif group._title_override is not None:
                    # Override exists, use it (even if empty string to hide title)
                    entity.entityTitle = group._title_override

                # Update icon from attributes. If HA provides an icon, use it.
                # Otherwise, fall back to device_class if available.
                icon = attrs.get("icon", "")
                if icon:
                    entity.entityIcon = str(icon)
                elif device_class:
                    entity.entityIcon = f"mdi:{device_class}"
                
                # Update entity picture from attributes (always update to reflect current state)
                entity_picture = attrs.get("entity_picture", "")
                if entity_picture:
                    # Prepend base URL for relative paths, keep absolute URLs as-is
                    if entity_picture.startswith(('http://', 'https://')):
                        entity.entityPicture = str(entity_picture)
                    else:
                        base = self._ha_host.rstrip('/')
                        # Remove leading slash from entity_picture to avoid double slashes
                        pic_path = entity_picture.lstrip('/')
                        entity.entityPicture = f"{base}/{pic_path}"
                else:
                    entity.entityPicture = ""

                # Compose display value (supports attribute path like sun.sun.attribute.next_setting)
                display_value: str
                raw_value: Any
                if attr_path:
                    value = attrs
                    for key in attr_path:
                        if isinstance(value, dict):
                            value = value.get(key)
                        else:
                            value = None
                            break
                    raw_value = value
                    display_value = "" if value is None else str(value)
                else:
                    # Handle device class specific display values
                    if device_class == "opening" and str(state).lower() in ("on", "off"):
                        # For opening sensors (doors/windows), map on/off to open/closed
                        raw_value = state
                        display_value = "Open" if str(state).lower() == "on" else "Closed"
                    else:
                        raw_value = state
                        display_value = str(state)
                        if unit and state not in ("on", "off", "unknown", "unavailable"):
                            display_value = f"{state} {unit}"
                
                # Apply format string if configured
                entity_index = group._entity_list.index(entity)
                formatted_value = group.format_entity_value(entity_index, raw_value, attrs)
                
                # Store raw value and attributes for combined formatting
                entity._raw_value = raw_value
                entity._attributes = attrs
                
                entity.entityValue = formatted_value if formatted_value else display_value

                # Apply centralized color logic
                entity.valueColor = self._determine_value_color(
                    device_class, state, entity_base_id, attr_path is not None
                )

        # Also refresh slot descriptors so QML getSlot().props sees new values
        self._rebuild_slots_emit()

    def _do_fetch_and_schedule_apply(self) -> None:
        """Fetch current states once via REST and apply on the Qt thread."""
        try:
            states = self._fetch_states_from_home_assistant()
        except Exception as e:
            self.logger.warning(f"Failed to fetch initial states: {e}")
            states = {}
        QTimer.singleShot(0, lambda s=states: self._apply_state_updates(s))

    # -------- Slot-based control (3 items for top and bottom) --------
    @Property('QVariantList', notify=topSlotsChanged)
    def topSlots(self):
        """List of 0-3 slot descriptors for the top bar."""
        return self._top_slots

    @Property('QVariantList', notify=bottomSlotsChanged)
    def bottomSlots(self):
        """List of 0-3 slot descriptors for the bottom bar."""
        return self._bottom_slots

    def set_top_slots(self, slots: List[Dict[str, Any]]):
        """Set the top bar slots. Each slot is a dict with keys: 'type' and optional 'props'."""
        # Keep only first 3 and make shallow copies to avoid accidental external mutation
        self._top_slots = [dict(s) for s in (slots or [])][:3]
        self.topSlotsChanged.emit()
        self.logger.info(f"Configured top slots: {self._top_slots}")

    def set_bottom_slots(self, slots: List[Dict[str, Any]]):
        """Set the bottom bar slots. Each slot is a dict with keys: 'type' and optional 'props'."""
        self._bottom_slots = [dict(s) for s in (slots or [])][:3]
        self.bottomSlotsChanged.emit()
        self.logger.info(f"Configured bottom slots: {self._bottom_slots}")

    
    @Property('QVariantList', notify=topEntitiesChanged)
    def topEntities(self):
        """Get entities for the top row"""
        return self._top_entities
    
    @Property('QVariantList', notify=bottomEntitiesChanged)
    def bottomEntities(self):
        """Get entities for the bottom row"""
        return self._bottom_entities
    
    @Property('QVariantList', notify=entitiesChanged)
    def allEntitiesGroups(self):
        """Get all entities"""
        return self._entity_groups
    
    def add_group(self, format_str: str = "{0}", position: str = "top") -> EntityGroupData:
        """Add a new entity to the manager"""
        
        entity_group = EntityGroupData(format_str=format_str, parent=self)

        self._entity_groups.append(entity_group)

        # Add to position-specific lists
        if position == "top":
            self._top_entities.append(entity_group)
            self.topEntitiesChanged.emit()
        else:
            self._bottom_entities.append(entity_group)
            self.bottomEntitiesChanged.emit()
        
        self.entitiesChanged.emit()
        self.logger.info(f"Added entity group to {position} position")

        return entity_group

    def update_entity(self, entity_id: str, title: Optional[str] = None, value: Optional[str] = None) -> bool:
        """Update an existing entity's data by ID across all groups."""
        entity = self.get_entity(entity_id)
        if entity is None:
            self.logger.warning(f"Entity not found for update: {entity_id}")
            return False
        if title is not None:
            entity.entityTitle = title
        if value is not None:
            entity.entityValue = value
        self.logger.debug(f"Updated entity: {entity_id}")
        return True
    
    def get_entity(self, entity_id: str) -> Optional[EntityData]:
        """Get an EntityData by ID across all groups."""
        for group in self._entity_groups:
            found = group.find_entity(entity_id)
            if found:
                return found
        return None

    @Slot(str, result=QObject)
    def getEntityObject(self, entity_id: str):
        """QML-accessible: return the EntityData QObject for a given ID or null."""
        return self.get_entity(entity_id)
    
    def clear_entities(self):
        """Clear all entities"""
        self._entity_groups.clear()
        self._top_entities.clear()
        self._bottom_entities.clear()
        
        self.entitiesChanged.emit()
        self.topEntitiesChanged.emit()
        self.bottomEntitiesChanged.emit()
        
        self.logger.info("Cleared all entities")
    
    def load_from_layout_config(self, layout_config: 'LayoutConfig'):
        """Load entities from layout configuration"""
        self.clear_entities()
        # Reset columns
        self._top_columns = [[], [], []]
        self._bottom_columns = [[], [], []]
        self._top_col_idx = [0, 0, 0]
        self._bottom_col_idx = [0, 0, 0]
        
        layouts = layout_config.layouts
        
        for layout in layouts:
            position_str = layout.position
            items = layout.items
            
            # Map position string to our position system and column index
            if position_str.startswith("Top"):
                position = "top"
                col_map = {"TopLeft": 0, "TopCenter": 1, "TopRight": 2}
                col_index = col_map.get(position_str, 0)
            else:
                position = "bottom"
                col_map = {"BottomLeft": 0, "BottomCenter": 1, "BottomRight": 2}
                col_index = col_map.get(position_str, 0)
            
            # Process items in this layout
            for item in items:
                if item.entities:
                    entities = item.entities or []
                    # Get format from item level only
                    format_str = item.format or "{0}"
                    title_override = item.title  # Get title override from config (can be None or empty string)
                    group = self.add_group(position=position, format_str=format_str)
                    
                    # Store the title override in the group for later use
                    group._title_override = title_override
                    
                    # If there are multiple entities, mark this group as combined BEFORE adding entities
                    # This ensures the group displays correctly from the start
                    if len(entities) > 1:
                        group._is_combined = True
                        self.logger.info(f"Group with {len(entities)} entities marked as combined")
                    
                    for entity_id in entities:
                        # Use title override if provided, otherwise create default from entity ID
                        if title_override is not None:
                            # Use the override (can be empty string to hide title)
                            title = title_override
                        else:
                            # Create a temporary display title from base entity ID (ignore attribute part if provided)
                            base_eid, _ = self._split_entity_and_attribute(entity_id)
                            title = base_eid.replace("sensor.", "").replace("binary_sensor.", "").replace("_", " ").title()
                        
                        # Add the entity
                        group.add_entity(
                            entity_id=entity_id,
                            title=title,
                            value="Loading..."
                        )
                    
                    # Append group to the column
                    if position == "top":
                        self._top_columns[col_index].append({"type": "group", "group": group})
                    else:
                        self._bottom_columns[col_index].append({"type": "group", "group": group})
                elif item.item_provider:
                    provider = item.item_provider.lower()
                    slot_type = None
                    if provider == "time":
                        slot_type = "datetime"
                    elif provider in ("video", "playlist"):
                        slot_type = "mediaplayer"
                    elif provider == "debug":
                        # No dedicated QML view; skip or map to a known type if desired
                        slot_type = None
                    if slot_type:
                        entry = {"type": "provider", "provider": slot_type}
                        if position == "top":
                            self._top_columns[col_index].append(entry)
                        else:
                            self._bottom_columns[col_index].append(entry)
        
        self.logger.info(f"Loaded {len(self._entity_groups)} entities from layout config")
        # Apply rotation interval from config (RotationTimerSeconds or fallback)
        try:
            seconds = layout_config.effective_rotation_seconds  # type: ignore[attr-defined]
            if seconds and seconds > 0:
                self.rotationInterval = int(seconds * 1000)
                self.logger.info(f"Rotation interval set to {seconds}s from layout config")
        except Exception:
            # If model doesn't expose property, keep default
            pass
        # Mark columns as configured and build initial slots
        self._columns_configured = True
        self._rebuild_slots_emit()
        # Refresh values now that entities are known
        self._update_entities()

    def _get_entity_string_property(self, entity: EntityData, prop_name: str) -> str:
        """
        Safely get a string property value from an EntityData object.
        This avoids accidentally getting the Property descriptor instead of the value.
        """
        try:
            # Access the private attribute directly to avoid any Property descriptor issues
            attr_map = {
                'entityId': '_entity_id',
                'entityTitle': '_entity_title',
                'entityValue': '_entity_value',
                'entityIcon': '_entity_icon',
                'valueColor': '_value_color',
                'entityPicture': '_entity_picture'
            }
            
            private_attr = attr_map.get(prop_name)
            if private_attr:
                value = getattr(entity, private_attr, "")
                return str(value) if value is not None else ""
            else:
                self.logger.warning(f"Unknown property name: {prop_name}")
                return ""
        except Exception as e:
            self.logger.warning(f"Error getting {prop_name}: {e}")
            return ""
    
    def _slot_from_entity(self, group: EntityGroupData) -> Dict[str, Any]:
        cur = group._current_entity()
        if cur is None:
            return { 'type': 'homeassistant', 'props': { 'entityId': '', 'entityTitle': '', 'entityValue': '' } }
        
        # For combined groups, get title and value from the group itself
        if group._is_combined:
            entity_title = group.entityTitle()
            entity_value = group.entityValue()
            # Use the first entity's ID for binding purposes
            entity_id = self._get_entity_string_property(cur, 'entityId')
            # Check if first entity has a picture
            entity_picture = self._get_entity_string_property(cur, 'entityPicture')
            entity_icon = group.entityIcon
        else:
            # For rotating groups, use current entity's values
            entity_id = self._get_entity_string_property(cur, 'entityId')
            entity_title = self._get_entity_string_property(cur, 'entityTitle')
            entity_value = self._get_entity_string_property(cur, 'entityValue')
            entity_picture = self._get_entity_string_property(cur, 'entityPicture')
            entity_icon = self._get_entity_string_property(cur, 'entityIcon')
        
        self.logger.debug(f"_slot_from_entity: id={entity_id} title='{entity_title}' value='{entity_value}'")
        
        # Determine slot type based on entity attributes
        # Priority: 1. Media content type (music), 2. Has picture, 3. Default
        slot_type = 'homeassistant'
        
        # Check if entity has media_content_type attribute set to 'music'
        entity_attributes = getattr(cur, '_attributes', {})
        media_content_type = entity_attributes.get('media_content_type', '')
        
        if media_content_type == 'music':
            slot_type = 'homeassistantmedia'
        elif entity_picture:
            slot_type = 'homeassistantimage'
        
        return {
            'type': slot_type,
            'props': {
                'entityId': entity_id,
                'entityTitle': entity_title,
                'entityValue': entity_value,
                'entityIcon': entity_icon
            }
        }

    def _rebuild_slots_emit(self) -> None:
        if self._columns_configured:
            # Build 3-element arrays (None for empty columns)
            top_slots: List[Optional[Dict[str, Any]]] = [None, None, None]
            bottom_slots: List[Optional[Dict[str, Any]]] = [None, None, None]
            for i in range(3):
                if self._top_columns[i]:
                    item = self._top_columns[i][self._top_col_idx[i] % len(self._top_columns[i])]
                    top_slots[i] = self._slot_from_column_item(item)
                if self._bottom_columns[i]:
                    col_idx = self._bottom_col_idx[i]
                    col_len = len(self._bottom_columns[i])
                    item_idx = col_idx % col_len
                    item = self._bottom_columns[i][item_idx]
                    self.logger.debug(f"Bottom column {i}: showing item {item_idx}/{col_len-1} (col_idx={col_idx})")
                    slot = self._slot_from_column_item(item)
                    self.logger.debug(f"  Slot type: {slot.get('type')}, props: {slot.get('props')}")
                    bottom_slots[i] = slot
            self._top_slots = top_slots
            self._bottom_slots = bottom_slots
        else:
            self._top_slots = [self._slot_from_entity(e) for e in self._top_entities[:3]]
            self._bottom_slots = [self._slot_from_entity(e) for e in self._bottom_entities[:3]]
        self.topSlotsChanged.emit()
        self.bottomSlotsChanged.emit()

    def _slot_from_column_item(self, item: Dict[str, Any]) -> Dict[str, Any]:
        if not item:
            return {}
        if item.get("type") == "group":
            return self._slot_from_entity(item["group"])
        if item.get("type") == "provider":
            p = item.get("provider")
            if p in ("datetime", "mediaplayer"):
                return {"type": p}
        return {}

    @Property(int)
    def rotationInterval(self) -> int:
        return int(self._rotation_interval_ms)

    @rotationInterval.setter
    def rotationInterval(self, ms: int) -> None:
        if ms and ms > 0 and ms != self._rotation_interval_ms:
            self._rotation_interval_ms = int(ms)
            self._rotation_timer.setInterval(self._rotation_interval_ms)
    
    def _update_entities(self):
        """No-op; websocket now drives updates. Left for compatibility if called elsewhere."""
        self._do_fetch_and_schedule_apply()

    def _advance_all_groups(self) -> None:
        """Advance rotation across columns and within groups, then refresh slots."""
        changed = False
        # Advance column indices
        for i in range(3):
            if len(self._top_columns[i]) > 1:
                self._top_col_idx[i] = (self._top_col_idx[i] + 1) % len(self._top_columns[i])
                changed = True
            if len(self._bottom_columns[i]) > 1:
                self._bottom_col_idx[i] = (self._bottom_col_idx[i] + 1) % len(self._bottom_columns[i])
                changed = True
        # Also advance active group within each column item (if group)
        for cols in (self._top_columns, self._bottom_columns):
            for col_items in cols:
                if not col_items:
                    continue
                # Advance current item within group to provide variety even if single group
                # Determine current index for this column list
                # We don't have per-list index here; just advance all groups
                for it in col_items:
                    if it.get("type") == "group":
                        grp = it.get("group")
                        # Skip advancing combined groups (they show all entities at once)
                        if grp and len(grp.all_entities()) > 1 and not grp._is_combined:
                            grp.advance_index()
                            changed = True
        if changed:
            self._rebuild_slots_emit()


# Register the types for QML
def register_entity_types():
    """Register the entity types with QML"""
    qmlRegisterType(EntityGroupData, "EntityManager", 1, 0, "EntityData")
    qmlRegisterType(EntityManager, "EntityManager", 1, 0, "EntityManager")
