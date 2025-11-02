"""
EntityData - Represents a single Home Assistant entity's data
"""

import logging
from PySide6.QtCore import QObject, Signal, Property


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
        # Debug logging to track when values are being cleared (only for unexpected cases)
        if self._entity_value and not value:
            # Skip warning for expected transient/clearing scenarios
            entity_id = str(self._entity_id).lower()
            current_value = str(self._entity_value).lower()
            
            # Expected scenarios to ignore:
            # 1. Media player attributes often clear when playback stops
            # 2. "Loading..." or similar placeholders being replaced
            # 3. Attributes on media_player, sensor, or other dynamic entities
            is_expected_clear = (
                'media_player.' in entity_id or
                'loading' in current_value or
                'unavailable' in current_value or
                'unknown' in current_value or
                '.attribute.' in entity_id  # Any attribute path can legitimately clear
            )
            
            if not is_expected_clear:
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
