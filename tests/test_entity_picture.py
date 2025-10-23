"""Tests for entity_picture attribute handling in EntityManager"""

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


def test_entity_data_with_picture(qapp):
    """Test that EntityData can store and retrieve entity_picture"""
    entity = EntityData(
        entity_id="person.john",
        entity_title="John",
        entity_value="home",
        entity_picture="/local/person_john.jpg"
    )
    
    assert entity.entityId == "person.john"
    assert entity.entityTitle == "John"
    assert entity.entityValue == "home"
    assert entity.entityPicture.endswith("/local/person_john.jpg")


def test_entity_picture_change_signal(qapp):
    """Test that changing entity_picture emits the signal"""
    entity = EntityData(
        entity_id="person.john",
        entity_title="John",
        entity_value="home"
    )
    
    # Initially empty
    assert entity.entityPicture == ""
    
    # Track signal emission
    signal_emitted = []
    entity.entityPictureChanged.connect(lambda: signal_emitted.append(True))
    
    # Update picture
    entity.entityPicture = "/local/person_john.jpg"
    
    # Verify signal was emitted
    assert len(signal_emitted) == 1
    assert entity.entityPicture.endswith("/local/person_john.jpg")


def test_entity_picture_from_home_assistant_state(qapp):
    """Test that entity_picture is extracted from Home Assistant state updates"""
    em = EntityManager()
    
    # Create entity group
    group = EntityGroupData()
    entity = group.add_entity("person.john", "John", "home")
    em._entity_groups.append(group)
    
    # Simulate Home Assistant state with entity_picture
    ha_state = {
        "person.john": {
            "state": "home",
            "attributes": {
                "friendly_name": "John",
                "entity_picture": "/local/person_john.jpg",
                "icon": "mdi:account"
            }
        }
    }
    
    # Apply state update
    em._apply_state_updates(ha_state)
    
    # Verify entity_picture was extracted (now includes base URL)
    assert entity.entityPicture.endswith("/local/person_john.jpg")
    assert "http" in entity.entityPicture  # Full URL
    assert "//" not in entity.entityPicture.split("://", 1)[1]  # No double slashes after protocol
    assert entity.entityIcon == "mdi:account"
    assert entity.entityValue == "home"


def test_entity_picture_empty_when_not_provided(qapp):
    """Test that entity_picture remains empty when not in attributes"""
    em = EntityManager()
    
    # Create entity group
    group = EntityGroupData()
    entity = group.add_entity("sensor.temperature", "Temperature", "Unknown")
    em._entity_groups.append(group)
    
    # Simulate Home Assistant state without entity_picture
    ha_state = {
        "sensor.temperature": {
            "state": "22.5",
            "attributes": {
                "friendly_name": "Temperature",
                "unit_of_measurement": "°C",
                "icon": "mdi:thermometer"
            }
        }
    }
    
    # Apply state update
    em._apply_state_updates(ha_state)
    
    # Verify entity_picture is empty
    assert entity.entityPicture == ""
    assert entity.entityValue == "22.5 °C"


def test_entity_picture_update_via_partial_update(qapp):
    """Test that entity_picture is updated in partial state updates"""
    em = EntityManager()
    
    # Create entity group
    group = EntityGroupData()
    entity = group.add_entity("person.jane", "Jane", "away")
    em._entity_groups.append(group)
    
    # Initial state
    em._last_states = {
        "person.jane": {
            "state": "away",
            "attributes": {
                "friendly_name": "Jane",
                "entity_picture": "/local/person_jane_old.jpg"
            }
        }
    }
    
    # Apply partial update with new picture
    new_state_entry = {
        "state": "home",
        "attributes": {
            "friendly_name": "Jane",
            "entity_picture": "/local/person_jane_new.jpg"
        }
    }
    
    em._apply_state_updates_partial("person.jane", new_state_entry)
    
    # Verify entity_picture was updated
    # Note: EntityManager prepends base URL to local paths
    assert entity.entityPicture.endswith("/local/person_jane_new.jpg")
    assert entity.entityValue == "home"
