"""Tests for automatic entity_picture detection and slot type selection"""

import pytest
from PySide6.QtCore import QCoreApplication
from videopanel_qt.entity_manager import EntityManager, EntityData, EntityGroupData


@pytest.fixture
def qapp():
    """Create QApplication for testing Qt objects"""
    app = QCoreApplication.instance()
    if app is None:
        app = QCoreApplication([])
    return app


def test_slot_from_entity_with_picture_uses_image_type(qapp):
    """Test that entities with entity_picture automatically use homeassistantimage type"""
    em = EntityManager()
    
    # Create an entity group with a person entity that has a picture
    group = EntityGroupData()
    entity = group.add_entity("person.john", "John", "home")
    entity.entityPicture = "/local/person_john.jpg"
    
    # Get the slot descriptor
    slot = em._slot_from_entity(group)
    
    # Verify it uses the image type
    assert slot['type'] == 'homeassistantimage'
    assert slot['props']['entityId'] == 'person.john'
    assert slot['props']['entityTitle'] == 'John'
    assert slot['props']['entityValue'] == 'home'


def test_slot_from_entity_without_picture_uses_standard_type(qapp):
    """Test that entities without entity_picture use standard homeassistant type"""
    em = EntityManager()
    
    # Create an entity group with a sensor (no picture)
    group = EntityGroupData()
    entity = group.add_entity("sensor.temperature", "Temperature", "22.5°C")
    # Don't set entityPicture - it should be empty by default
    
    # Get the slot descriptor
    slot = em._slot_from_entity(group)
    
    # Verify it uses the standard type
    assert slot['type'] == 'homeassistant'
    assert slot['props']['entityId'] == 'sensor.temperature'
    assert slot['props']['entityTitle'] == 'Temperature'
    assert slot['props']['entityValue'] == '22.5°C'


def test_slot_from_entity_empty_picture_uses_standard_type(qapp):
    """Test that entities with empty entity_picture string use standard type"""
    em = EntityManager()
    
    # Create an entity with explicitly empty picture
    group = EntityGroupData()
    entity = group.add_entity("light.kitchen", "Kitchen Light", "on")
    entity.entityPicture = ""
    
    # Get the slot descriptor
    slot = em._slot_from_entity(group)
    
    # Verify it uses the standard type
    assert slot['type'] == 'homeassistant'
    assert slot['props']['entityId'] == 'light.kitchen'


def test_slot_type_changes_when_picture_added(qapp):
    """Test that slot type updates when entity_picture is added to an entity"""
    em = EntityManager()
    
    # Create entity group without picture initially
    group = EntityGroupData()
    entity = group.add_entity("media_player.living_room", "Living Room", "playing")
    em._entity_groups.append(group)
    
    # Initial slot should be standard type
    slot = em._slot_from_entity(group)
    assert slot['type'] == 'homeassistant'
    
    # Simulate Home Assistant update that includes album art
    ha_state = {
        "media_player.living_room": {
            "state": "playing",
            "attributes": {
                "friendly_name": "Living Room",
                "entity_picture": "/api/media_player_proxy/media_player.living_room",
                "media_title": "Great Song"
            }
        }
    }
    
    # Apply state update
    em._apply_state_updates(ha_state)
    
    # Now the entity should have a picture (with full URL)
    assert entity.entityPicture.endswith("/api/media_player_proxy/media_player.living_room")
    assert "http" in entity.entityPicture
    
    # Slot should now be image type
    slot = em._slot_from_entity(group)
    assert slot['type'] == 'homeassistantimage'


def test_slot_type_changes_when_picture_removed(qapp):
    """Test that slot type reverts when entity_picture is removed"""
    em = EntityManager()
    
    # Create entity with picture
    group = EntityGroupData()
    entity = group.add_entity("media_player.bedroom", "Bedroom", "idle")
    entity.entityPicture = "/api/media_player_proxy/media_player.bedroom"
    em._entity_groups.append(group)
    
    # Initial slot should be image type
    slot = em._slot_from_entity(group)
    assert slot['type'] == 'homeassistantimage'
    
    # Simulate state update without picture (player stopped)
    ha_state = {
        "media_player.bedroom": {
            "state": "idle",
            "attributes": {
                "friendly_name": "Bedroom",
                # No entity_picture attribute
            }
        }
    }
    
    # Apply state update - picture should remain from previous state
    # (Home Assistant keeps the picture even when idle)
    # But let's test explicit removal
    entity.entityPicture = ""
    
    # Slot should revert to standard type
    slot = em._slot_from_entity(group)
    assert slot['type'] == 'homeassistant'


def test_multiple_entities_mixed_types(qapp):
    """Test that multiple entities can have different types based on pictures"""
    em = EntityManager()
    
    # Create multiple entity groups
    person_group = EntityGroupData()
    person_entity = person_group.add_entity("person.alice", "Alice", "home")
    person_entity.entityPicture = "/local/alice.jpg"
    
    sensor_group = EntityGroupData()
    sensor_entity = sensor_group.add_entity("sensor.humidity", "Humidity", "65%")
    # No picture
    
    media_group = EntityGroupData()
    media_entity = media_group.add_entity("media_player.spotify", "Spotify", "playing")
    media_entity.entityPicture = "https://i.scdn.co/image/ab67616d00001e02..."
    
    # Get slots for each
    person_slot = em._slot_from_entity(person_group)
    sensor_slot = em._slot_from_entity(sensor_group)
    media_slot = em._slot_from_entity(media_group)
    
    # Verify correct types
    assert person_slot['type'] == 'homeassistantimage'
    assert sensor_slot['type'] == 'homeassistant'
    assert media_slot['type'] == 'homeassistantimage'
