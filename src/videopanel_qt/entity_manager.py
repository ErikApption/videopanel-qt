"""
Entity Manager for dynamically creating and managing Home Assistant entities in QML.
"""

import logging
from typing import List, Dict, Any, Optional
from pathlib import Path
from PySide6.QtCore import QObject, Signal, Property, QTimer, Slot
from PySide6.QtQml import qmlRegisterType
import yaml

from .entity_data import EntityData
from .entity_group import EntityGroupData
from .websocket_client import WebSocketClient
from .image_color_sampler import ImageColorSampler

# Import for type hints
if True:  # TYPE_CHECKING equivalent
    from .config_models_pydantic import LayoutConfig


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

        # Initialize WebSocket client
        self._ws_client = WebSocketClient(self._ha_host, self._ha_key)
        self._ws_client.set_state_change_callback(self._on_state_change)
        self._ws_client.set_initial_states_callback(self._on_initial_states)
        self._ws_client.set_entity_tracker(self._is_entity_tracked)

        # Connect internal signal for thread-safe state updates
        self._stateUpdateRequested.connect(self._apply_state_update_single)

        # Start websocket client in background if available, else fall back to periodic REST fetch
        if self._ws_client.has_websockets():
            QTimer.singleShot(0, self._ws_client.start)
        else:
            self.logger.warning("websockets package not available; falling back to periodic REST updates.")
            self._poll_timer = QTimer()
            self._poll_timer.timeout.connect(self._do_fetch_and_schedule_apply)
            self._poll_timer.start(10000)
            QTimer.singleShot(0, self._do_fetch_and_schedule_apply)


    # ---------- WebSocket connection management ----------
    def cleanup(self) -> None:
        """Stop background websocket loop."""
        self._ws_client.stop()
    
    def _on_state_change(self, new_state: Dict[str, Any]) -> None:
        """Callback for receiving state changes from WebSocket client"""
        # Emit signal for thread-safe processing on Qt thread
        self._stateUpdateRequested.emit(new_state)
    
    def _on_initial_states(self, states: Dict[str, Any]) -> None:
        """Callback for receiving initial states from WebSocket client"""
        # Schedule application of states on Qt thread
        QTimer.singleShot(0, lambda s=states: self._apply_state_updates(s))

    # -------- Home Assistant integration helpers --------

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
                    self.logger.debug(f"Set entityPicture for {eid}: {entity.entityPicture}")
                else:
                    entity.entityPicture = ""
                    if eid.startswith("media_player."):
                        self.logger.debug(f"No entity_picture for {eid}")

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
        if device_class == "opening" or device_class in ("door", "window"):
            # For opening sensors: open=orange, closed=green
            return "#FF9800" if state_str == "on" else "#4CAF50"
        elif device_class == "temperature":
            return "#4A9EFF"  # Blue for temperature
        elif device_class == "humidity":
            return "#4CAF50"  # Green for humidity
        elif device_class == "power":
            return "#FF5722"  # Deep orange for power
        elif device_class == "energy":
            return "#9C27B0"  # Purple for energy
        elif device_class == "voltage":
            return "#3F51B5"  # Indigo for voltage
        elif device_class == "current":
            return "#00BCD4"  # Cyan for current
        elif device_class in ("pressure", "atmospheric_pressure"):
            return "#2196F3"  # Blue for pressure
        elif device_class in ("illuminance", "light"):
            return "#FFC107"  # Amber for light/illuminance
        elif device_class == "signal_strength":
            return "#03A9F4"  # Light blue for signal strength
        elif device_class in ("smoke", "carbon_monoxide", "gas", "problem"):
            # Binary sensors indicating problems: red when active, muted when inactive
            if state_str in ("on", "detected", "active"):
                return "#F44336"
            else:
                return "#757575"
        elif device_class in ("moisture", "water"):
            # Leak/moisture: blue when active
            if state_str in ("on", "detected", "wet"):
                return "#03A9F4"
            else:
                return "#757575"
        elif device_class in ("occupancy", "motion", "presence"):
            # Presence/motion: green when active
            if state_str in ("on", "detected", "home", "occupied"):
                return "#8BC34A"
            else:
                return "#757575"
        elif device_class == "connectivity":
            # Connectivity: green when connected
            return "#4CAF50" if state_str in ("on", "connected") else "#757575"
        
        # Binary sensor / switch generic on/off coloring (only if no attribute path)
        if not has_attr_path:
            if entity_id.startswith("binary_sensor.") or entity_id.startswith("switch."):
                return "#FFC107" if state_str == "on" else "#757575"
            # Generic on/off state coloring
            if state_str in ("on", "off"):
                return "#FFC107" if state_str == "on" else "#757575"
        
        # Default: no color override (UI will use Theme.valueDefault / extracted palette)
        return ""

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
                    self.logger.debug(f"Set entityPicture for {eid} (partial): {entity.entityPicture}")
                else:
                    entity.entityPicture = ""
                    if eid.startswith("media_player."):
                        self.logger.debug(f"No entity_picture for {eid} (partial)")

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
            states = self._ws_client.fetch_states_rest()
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
        # Priority: 1. Media content type (music), 2. Base ID is media_player, 3. Has picture, 4. Default
        slot_type = 'homeassistant'
        
        # Check if entity has media_content_type attribute set to 'music'
        entity_attributes = getattr(cur, '_attributes', {})
        media_content_type = entity_attributes.get('media_content_type', '')
        
        # Extract base entity ID to check domain
        base_entity_id = entity_id.split('.attribute.')[0] if '.attribute.' in entity_id else entity_id
        
        if media_content_type == 'music':
            slot_type = 'homeassistantmedia'
        elif base_entity_id.startswith('media_player.'):
            # Default media_player entities to media display type
            slot_type = 'homeassistantmedia'
        elif entity_picture:
            slot_type = 'homeassistantimage'
        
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
                'entityIcon': entity_icon,
                'entityPicture': entity_picture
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
    qmlRegisterType(ImageColorSampler, "ImageColorSampler", 1, 0, "ImageColorSampler")
