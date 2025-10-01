"""
Entity Manager for dynamically creating and managing Home Assistant entities in QML.
"""

import logging
from typing import List, Dict, Any, Optional
from pathlib import Path
from PySide6.QtCore import QObject, Signal, Property, QTimer
from PySide6.QtQml import qmlRegisterType
import yaml

# Import for type hints
if True:  # TYPE_CHECKING equivalent
    from .config_models_pydantic import LayoutConfig


class EntityData(QObject):
    """Represents a single Home Assistant entity's data"""
    
    # Signals for property changes
    entityIdChanged = Signal()
    entityTitleChanged = Signal()
    entityValueChanged = Signal()
    valueColorChanged = Signal()
    backgroundColorChanged = Signal()
    
    def __init__(self, entity_id="", entity_title="", entity_value="", 
                 value_color="#4A9EFF", background_color="#80000000", parent=None):
        super().__init__(parent)
        self._entity_id = entity_id
        self._entity_title = entity_title
        self._entity_value = entity_value
        self._value_color = value_color
        self._background_color = background_color
    
    def _set_property(self, attr_name, value, signal):
        """Helper method to set property with change notification"""
        current_value = getattr(self, attr_name)
        if current_value != value:
            setattr(self, attr_name, value)
            signal.emit()
    
    # Properties with simplified setters using helper method
    @Property(str, notify=entityIdChanged)
    def entityId(self):
        return self._entity_id
    
    @entityId.setter
    def entityId(self, value):
        self._set_property('_entity_id', value, self.entityIdChanged)
    
    @Property(str, notify=entityTitleChanged)
    def entityTitle(self):
        return self._entity_title
    
    @entityTitle.setter
    def entityTitle(self, value):
        self._set_property('_entity_title', value, self.entityTitleChanged)
    
    @Property(str, notify=entityValueChanged)
    def entityValue(self):
        return self._entity_value
    
    @entityValue.setter
    def entityValue(self, value):
        self._set_property('_entity_value', value, self.entityValueChanged)
    
    @Property(str, notify=valueColorChanged)
    def valueColor(self):
        return self._value_color
    
    @valueColor.setter
    def valueColor(self, value):
        self._set_property('_value_color', value, self.valueColorChanged)
    
    @Property(str, notify=backgroundColorChanged)
    def backgroundColor(self):
        return self._background_color
    
    @backgroundColor.setter
    def backgroundColor(self, value):
        self._set_property('_background_color', value, self.backgroundColorChanged)


class EntityManager(QObject):
    """Manages Home Assistant entities for dynamic creation in QML"""
    
    # Signals
    entitiesChanged = Signal()
    topEntitiesChanged = Signal()
    bottomEntitiesChanged = Signal()
    topSlotsChanged = Signal()
    bottomSlotsChanged = Signal()
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._entities: List[EntityData] = []
        self._top_entities: List[EntityData] = []
        self._bottom_entities: List[EntityData] = []
        # Each slot item is a dict like { 'type': 'homeassistant'|'datetime'|'mediaplayer', 'props': {..} }
        self._top_slots = []
        self._bottom_slots = []
        self.logger = logging.getLogger(__name__)
        
        # Timer for periodic updates
        self._update_timer = QTimer()
        self._update_timer.timeout.connect(self._update_entities)
        self._update_timer.start(5000)  # Update every 5 seconds

        # Attempt to load Home Assistant configuration file
        # Raises a specific exception if the file is missing
        from .exceptions import HomeAssistantConfigNotFoundException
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
            from .exceptions import InvalidConfigurationException
            raise InvalidConfigurationException(
                f"Failed parsing Home Assistant configuration at {config_path.resolve()}: {e}"
            ) from e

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
    def allEntities(self):
        """Get all entities"""
        return self._entities
    
    def add_entity(self, entity_id: str, title: str, value: str = "Unknown", 
                   position: str = "top",
                   value_color: str = "#4A9EFF", background_color: str = "#80000000") -> EntityData:
        """Add a new entity to the manager"""
        
        entity_data = EntityData(
            entity_id=entity_id,
            entity_title=title,
            entity_value=value,
            value_color=value_color,
            background_color=background_color
        )
        
        self._entities.append(entity_data)
        
        # Add to position-specific lists
        if position == "top":
            self._top_entities.append(entity_data)
            self.topEntitiesChanged.emit()
        else:
            self._bottom_entities.append(entity_data)
            self.bottomEntitiesChanged.emit()
        
        self.entitiesChanged.emit()
        self.logger.info(f"Added entity: {entity_id} ({title}) to {position} position")
        
        return entity_data
      
    def update_entity(self, entity_id: str, title: str = None, value: str = None, 
                      value_color: str = None):
        """Update an existing entity's data"""
        for entity in self._entities:
            if entity.entityId == entity_id:
                if title is not None:
                    entity.entityTitle = title
                if value is not None:
                    entity.entityValue = value
                if value_color is not None:
                    entity.valueColor = value_color
                
                self.logger.debug(f"Updated entity: {entity_id}")
                return True
        
        self.logger.warning(f"Entity not found for update: {entity_id}")
        return False
    
    def get_entity(self, entity_id: str) -> Optional[EntityData]:
        """Get an entity by ID"""
        for entity in self._entities:
            if entity.entityId == entity_id:
                return entity
        return None
    
    def clear_entities(self):
        """Clear all entities"""
        self._entities.clear()
        self._top_entities.clear()
        self._bottom_entities.clear()
        
        self.entitiesChanged.emit()
        self.topEntitiesChanged.emit()
        self.bottomEntitiesChanged.emit()
        
        self.logger.info("Cleared all entities")
    
    def load_from_layout_config(self, layout_config: 'LayoutConfig'):
        """Load entities from layout configuration"""
        self.clear_entities()
        
        layouts = layout_config.layouts
        
        for layout in layouts:
            position_str = layout.position
            items = layout.items
            
            # Map position string to our position system
            if "Top" in position_str:
                position = "top"
            else:
                position = "bottom"
            
            # Process items in this layout
            for item in items:
                entities = item.entities or []
                format_str = item.format or "{0}"
                
                for entity_id in entities:
                    # Create a display title from entity ID
                    title = entity_id.replace("sensor.", "").replace("binary_sensor.", "").replace("_", " ").title()
                    
                    # Add the entity
                    self.add_entity(
                        entity_id=entity_id,
                        title=title,
                        value="Loading...",
                        position=position
                    )
        
        self.logger.info(f"Loaded {len(self._entities)} entities from layout config")
        # Initialize default slots from first three in each group
        def _to_slot(e: EntityData) -> Dict[str, Any]:
            return {
                'type': 'homeassistant',
                'props': {
                    'entityId': e.entityId,
                    'entityTitle': e.entityTitle,
                    'entityValue': e.entityValue,
                    'valueColor': e.valueColor,
                    'backgroundColor': e.backgroundColor,
                }
            }

        self.set_top_slots([_to_slot(e) for e in self._top_entities[:3]])
        self.set_bottom_slots([_to_slot(e) for e in self._bottom_entities[:3]])
    
    def _update_entities(self):
        """Periodic update of entity values (placeholder for real Home Assistant integration)"""
        # This is where you would integrate with Home Assistant to get real values
        # For now, we'll just simulate some updates
        
        import random
        
        for entity in self._entities:
            entity_id = entity.entityId
            
            # Simulate different types of sensors
            if "temperature" in entity_id:
                # Random temperature between 18-25°C
                temp = 18 + random.random() * 7
                entity.entityValue = f"{temp:.1f}°C"
                entity.valueColor = "#4A9EFF"
            
            elif "humidity" in entity_id:
                # Random humidity between 30-70%
                humidity = 30 + random.random() * 40
                entity.entityValue = f"{humidity:.0f}%"
                entity.valueColor = "#4CAF50"
            
            elif "binary_sensor" in entity_id:
                # Random on/off state
                state = "ON" if random.random() > 0.5 else "OFF"
                entity.entityValue = state
                entity.valueColor = "#FFC107" if state == "ON" else "#757575"
            
            elif "pressure" in entity_id:
                # Random pressure
                pressure = 1010 + random.random() * 30
                entity.entityValue = f"{pressure:.1f} hPa"
                entity.valueColor = "#9C27B0"
            
            elif "uv" in entity_id:
                # Random UV index
                uv = random.randint(0, 10)
                entity.entityValue = str(uv)
                if uv <= 2:
                    entity.valueColor = "#4CAF50"  # Green for low
                elif uv <= 5:
                    entity.valueColor = "#FFC107"  # Yellow for moderate
                else:
                    entity.valueColor = "#F44336"  # Red for high


# Register the types for QML
def register_entity_types():
    """Register the entity types with QML"""
    qmlRegisterType(EntityData, "EntityManager", 1, 0, "EntityData")
    qmlRegisterType(EntityManager, "EntityManager", 1, 0, "EntityManager")
