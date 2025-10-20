"""
Test for device_class handling, specifically the "opening" device class
"""
import pytest
from unittest.mock import Mock
from src.videopanel_qt.entity_manager import EntityManager, EntityData, EntityGroupData


def test_opening_device_class_on_state():
    """Test that opening device class with 'on' state displays 'Open'"""
    em = EntityManager.__new__(EntityManager)
    em._entity_groups = []
    em._last_states = {}
    em.logger = Mock()
    
    # Create a test entity group with one entity
    group = EntityGroupData.__new__(EntityGroupData)
    group._entity_list = []
    group._entity_index = 0
    
    # Properly initialize entity with constructor
    entity = EntityData(
        entity_id="binary_sensor.front_door",
        entity_title="Front Door",
        entity_value="Unknown"
    )
    
    group._entity_list.append(entity)
    em._entity_groups.append(group)
    
    # Mock the _rebuild_slots_emit method
    em._rebuild_slots_emit = Mock()
    
    # Test state data with opening device class
    states = {
        "binary_sensor.front_door": {
            "state": "on",
            "attributes": {
                "device_class": "opening",
                "friendly_name": "Front Door Sensor"
            }
        }
    }
    
    # Apply the state update
    em._apply_state_updates(states)
    
    # Check that the entity value was updated correctly
    assert entity.entityValue == "Open"
    assert entity.valueColor == "#FF9800"  # Orange for open
    assert entity.entityTitle == "Front Door Sensor"


def test_opening_device_class_off_state():
    """Test that opening device class with 'off' state displays 'Closed'"""
    em = EntityManager.__new__(EntityManager)
    em._entity_groups = []
    em._last_states = {}
    em.logger = Mock()
    
    # Create a test entity group with one entity
    group = EntityGroupData.__new__(EntityGroupData)
    group._entity_list = []
    group._entity_index = 0
    
    # Properly initialize entity with constructor
    entity = EntityData(
        entity_id="binary_sensor.back_door",
        entity_title="Back Door",
        entity_value="Unknown"
    )
    
    group._entity_list.append(entity)
    em._entity_groups.append(group)
    
    # Mock the _rebuild_slots_emit method
    em._rebuild_slots_emit = Mock()
    
    # Test state data with opening device class
    states = {
        "binary_sensor.back_door": {
            "state": "off",
            "attributes": {
                "device_class": "opening",
                "friendly_name": "Back Door Sensor"
            }
        }
    }
    
    # Apply the state update
    em._apply_state_updates(states)
    
    # Check that the entity value was updated correctly
    assert entity.entityValue == "Closed"
    assert entity.valueColor == "#4CAF50"  # Green for closed
    assert entity.entityTitle == "Back Door Sensor"


def test_non_opening_device_class_still_works():
    """Test that non-opening device classes still work as before"""
    em = EntityManager.__new__(EntityManager)
    em._entity_groups = []
    em._last_states = {}
    em.logger = Mock()
    
    # Create a test entity group with one entity
    group = EntityGroupData.__new__(EntityGroupData)
    group._entity_list = []
    group._entity_index = 0
    
    # Properly initialize entity with constructor
    entity = EntityData(
        entity_id="switch.living_room_light",
        entity_title="Living Room Light",
        entity_value="Unknown"
    )
    
    group._entity_list.append(entity)
    em._entity_groups.append(group)
    
    # Mock the _rebuild_slots_emit method
    em._rebuild_slots_emit = Mock()
    
    # Test state data without opening device class
    states = {
        "switch.living_room_light": {
            "state": "on",
            "attributes": {
                "friendly_name": "Living Room Light"
            }
        }
    }
    
    # Apply the state update
    em._apply_state_updates(states)
    
    # Check that the entity value was updated correctly (should still show "on")
    assert entity.entityValue == "on"
    assert entity.valueColor == "#FFC107"  # Yellow for on
    assert entity.entityTitle == "Living Room Light"