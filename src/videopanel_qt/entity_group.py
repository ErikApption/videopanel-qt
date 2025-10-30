"""
EntityGroupData - Represents a group of Home Assistant entities with rotation and combining support
"""

import logging
import re
from typing import List, Dict, Any, Optional
from PySide6.QtCore import QObject, Signal, Property

from .entity_data import EntityData


Group_ID_Counter = 1


class EntityGroupData(QObject):
    """Represents a group of Home Assistant entities that can be rotated or combined"""
    
    # Signals for property changes
    entityIndexChanged = Signal()
    valueColorChanged = Signal()
    backgroundColorChanged = Signal()
    
    def __init__(self, format_str: str = "{0}", parent=None):
        super().__init__(parent)
        self.logger = logging.getLogger(__name__)        
        self._entity_list: List[EntityData] = []
        self._entity_index = 0
        self._format_str = format_str
        self._title_override: Optional[str] = None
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
        entity_refs = re.findall(r'\{(\d+)(?:[:.][^}]*)?\}', self._format_str)
        max_index = max([int(idx) for idx in entity_refs], default=0) if entity_refs else 0
        if max_index > 0:
            # Multi-entity format string, skip single-entity formatting
            return ""
        
        try:
            # Create a custom format object that supports {0:unit} syntax
            formatter = self._create_entity_formatter(raw_value, attributes)
            
            # For now, only support formatting the current entity (index-based would need all entities)
            if entity_index == 0:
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
            # Create formatters for all entities using their stored raw values and attributes
            formatters = []
            for entity in self._entity_list:
                # Use the stored raw value and attributes
                raw_value = getattr(entity, '_raw_value', entity._entity_value)
                attrs = getattr(entity, '_attributes', {})
                formatters.append(self._create_entity_formatter(raw_value, attrs))
            
            # Format the string with all entity formatters
            return self._format_str.format(*formatters)
            
        except Exception as e:
            self.logger.warning(f"Error formatting combined entities: {e}")
            # Fallback: show all entity values separated by spaces
            return " ".join(str(e._entity_value) for e in self._entity_list if e._entity_value)
    
    def _create_entity_formatter(self, value: Any, attrs: Dict[str, Any]):
        """
        Create a custom formatter object that supports attribute access and format specs.
        This supports format strings like {0:unit}, {0:.1f}, {0:yyyy-MM-dd}, etc.
        """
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
        
        return EntityFormatter(value, attrs)
    
    @property
    def entityIcon(self) -> str:
        # For combined groups, always show the first entity's icon
        if self._entity_list:
            # Access the private attribute directly to avoid Property descriptor issues
            return str(self._entity_list[0]._entity_icon)
        return ""
