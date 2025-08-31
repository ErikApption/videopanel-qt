"""
Entity Manager for dynamically creating and managing Home Assistant entities in QML.
"""

import logging
from typing import List, Dict, Any, Optional
from PySide6.QtCore import QObject, Signal, Property, QTimer
from PySide6.QtQml import qmlRegisterType

# Import for type hints
if True:  # TYPE_CHECKING equivalent
    from .config_models_pydantic import LayoutConfig


class EntityData(QObject):
    """Represents a single Home Assistant entity's data"""
    
    # Signals for property changes
    entityIdChanged = Signal()
    entityTitleChanged = Signal()
    entityValueChanged = Signal()
    positionChanged = Signal()
    alignmentChanged = Signal()
    widthChanged = Signal()
    heightChanged = Signal()
    valueColorChanged = Signal()
    backgroundColorChanged = Signal()
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._entity_id = ""
        self._entity_title = ""
        self._entity_value = ""
        self._position = "top"  # "top" or "bottom"
        self._alignment = "left"  # "left", "center", "right"
        self._width = 150
        self._height = 80
        self._value_color = "#4A9EFF"
        self._background_color = "#80000000"
    
    # Entity ID property
    @Property(str, notify=entityIdChanged)
    def entityId(self):
        return self._entity_id
    
    @entityId.setter
    def entityId(self, value):
        if self._entity_id != value:
            self._entity_id = value
            self.entityIdChanged.emit()
    
    # Entity Title property
    @Property(str, notify=entityTitleChanged)
    def entityTitle(self):
        return self._entity_title
    
    @entityTitle.setter
    def entityTitle(self, value):
        if self._entity_title != value:
            self._entity_title = value
            self.entityTitleChanged.emit()
    
    # Entity Value property
    @Property(str, notify=entityValueChanged)
    def entityValue(self):
        return self._entity_value
    
    @entityValue.setter
    def entityValue(self, value):
        if self._entity_value != value:
            self._entity_value = value
            self.entityValueChanged.emit()
    
    # Position property
    @Property(str, notify=positionChanged)
    def position(self):
        return self._position
    
    @position.setter
    def position(self, value):
        if self._position != value:
            self._position = value
            self.positionChanged.emit()
    
    # Alignment property
    @Property(str, notify=alignmentChanged)
    def alignment(self):
        return self._alignment
    
    @alignment.setter
    def alignment(self, value):
        if self._alignment != value:
            self._alignment = value
            self.alignmentChanged.emit()
    
    # Width property
    @Property(int, notify=widthChanged)
    def width(self):
        return self._width
    
    @width.setter
    def width(self, value):
        if self._width != value:
            self._width = value
            self.widthChanged.emit()
    
    # Height property
    @Property(int, notify=heightChanged)
    def height(self):
        return self._height
    
    @height.setter
    def height(self, value):
        if self._height != value:
            self._height = value
            self.heightChanged.emit()
    
    # Value Color property
    @Property(str, notify=valueColorChanged)
    def valueColor(self):
        return self._value_color
    
    @valueColor.setter
    def valueColor(self, value):
        if self._value_color != value:
            self._value_color = value
            self.valueColorChanged.emit()
    
    # Background Color property
    @Property(str, notify=backgroundColorChanged)
    def backgroundColor(self):
        return self._background_color
    
    @backgroundColor.setter
    def backgroundColor(self, value):
        if self._background_color != value:
            self._background_color = value
            self.backgroundColorChanged.emit()


class EntityManager(QObject):
    """Manages Home Assistant entities for dynamic creation in QML"""
    
    # Signals
    entitiesChanged = Signal()
    topEntitiesChanged = Signal()
    bottomEntitiesChanged = Signal()
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._entities: List[EntityData] = []
        self._top_entities: List[EntityData] = []
        self._bottom_entities: List[EntityData] = []
        self.logger = logging.getLogger(__name__)
        
        # Timer for periodic updates
        self._update_timer = QTimer()
        self._update_timer.timeout.connect(self._update_entities)
        self._update_timer.start(5000)  # Update every 5 seconds
    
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
                   position: str = "top", alignment: str = "left",
                   width: int = 150, height: int = 80,
                   value_color: str = "#4A9EFF", background_color: str = "#80000000") -> EntityData:
        """Add a new entity to the manager"""
        
        entity_data = EntityData()
        entity_data.entityId = entity_id
        entity_data.entityTitle = title
        entity_data.entityValue = value
        entity_data.position = position
        entity_data.alignment = alignment
        entity_data.width = width
        entity_data.height = height
        entity_data.valueColor = value_color
        entity_data.backgroundColor = background_color
        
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
    
    def remove_entity(self, entity_id: str):
        """Remove an entity by ID"""
        entities_to_remove = [e for e in self._entities if e.entityId == entity_id]
        
        for entity in entities_to_remove:
            self._entities.remove(entity)
            
            if entity in self._top_entities:
                self._top_entities.remove(entity)
                self.topEntitiesChanged.emit()
            
            if entity in self._bottom_entities:
                self._bottom_entities.remove(entity)
                self.bottomEntitiesChanged.emit()
        
        if entities_to_remove:
            self.entitiesChanged.emit()
            self.logger.info(f"Removed entity: {entity_id}")
    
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
            
            # Map position to alignment
            if "Left" in position_str:
                alignment = "left"
            elif "Right" in position_str:
                alignment = "right"
            else:
                alignment = "center"
            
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
                        position=position,
                        alignment=alignment
                    )
        
        self.logger.info(f"Loaded {len(self._entities)} entities from layout config")
    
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
