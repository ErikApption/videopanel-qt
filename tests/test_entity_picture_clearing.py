"""Tests for entity_picture property updates and clearing"""

import pytest
from PySide6.QtCore import QCoreApplication
from videopanel_qt.entity_manager import EntityManager, EntityGroupData


@pytest.fixture
def qapp():
    """Create QApplication for testing Qt objects"""
    app = QCoreApplication.instance()
    if app is None:
        app = QCoreApplication([])
    return app


def test_entity_picture_is_cleared_when_removed_from_state(qapp):
    """Test that entity_picture is cleared when Home Assistant removes it"""
    em = EntityManager()
    
    # Create entity group
    group = EntityGroupData()
    entity = group.add_entity("media_player.spotify", "Spotify", "idle")
    em._entity_groups.append(group)
    
    # Initial state with picture (playing music with album art)
    ha_state_with_picture = {
        "media_player.spotify": {
            "state": "playing",
            "attributes": {
                "friendly_name": "Spotify",
                "entity_picture": "https://i.scdn.co/image/ab67616d00001e02...",
                "media_title": "Great Song"
            }
        }
    }
    
    # Apply state with picture
    em._apply_state_updates(ha_state_with_picture)
    
    # Verify picture is set
    assert entity.entityPicture == "https://i.scdn.co/image/ab67616d00001e02..."
    assert entity.entityValue == "playing"
    
    # State update without picture (stopped playing)
    ha_state_without_picture = {
        "media_player.spotify": {
            "state": "idle",
            "attributes": {
                "friendly_name": "Spotify"
                # No entity_picture attribute
            }
        }
    }
    
    # Apply state without picture
    em._apply_state_updates(ha_state_without_picture)
    
    # Verify picture is CLEARED
    assert entity.entityPicture == ""
    assert entity.entityValue == "idle"


def test_entity_picture_cleared_in_partial_update(qapp):
    """Test that entity_picture is cleared in partial state updates"""
    em = EntityManager()
    
    # Create entity with initial picture
    group = EntityGroupData()
    entity = group.add_entity("media_player.living_room", "Living Room", "playing")
    em._entity_groups.append(group)
    
    # Set initial state with picture
    em._last_states = {
        "media_player.living_room": {
            "state": "playing",
            "attributes": {
                "friendly_name": "Living Room",
                "entity_picture": "/api/media_player_proxy/media_player.living_room"
            }
        }
    }
    
    # Apply initial state
    em._apply_state_updates(em._last_states)
    assert entity.entityPicture.endswith("/api/media_player_proxy/media_player.living_room")
    
    # Partial update without picture
    new_state = {
        "state": "idle",
        "attributes": {
            "friendly_name": "Living Room"
            # No entity_picture
        }
    }
    
    # Apply partial update
    em._apply_state_updates_partial("media_player.living_room", new_state)
    
    # Verify picture is cleared
    assert entity.entityPicture == ""
    assert entity.entityValue == "idle"


def test_entity_picture_updates_dynamically(qapp):
    """Test that entity_picture updates when it changes"""
    em = EntityManager()
    
    # Create person entity
    group = EntityGroupData()
    entity = group.add_entity("person.alice", "Alice", "home")
    em._entity_groups.append(group)
    
    # Initial state with picture 1
    ha_state_1 = {
        "person.alice": {
            "state": "home",
            "attributes": {
                "friendly_name": "Alice",
                "entity_picture": "/local/alice_old.jpg"
            }
        }
    }
    em._apply_state_updates(ha_state_1)
    assert entity.entityPicture.endswith("/local/alice_old.jpg")
    
    # Update with picture 2 (profile photo changed)
    ha_state_2 = {
        "person.alice": {
            "state": "home",
            "attributes": {
                "friendly_name": "Alice",
                "entity_picture": "/local/alice_new.jpg"
            }
        }
    }
    em._apply_state_updates(ha_state_2)
    assert entity.entityPicture.endswith("/local/alice_new.jpg")
    
    # Update with no picture (photo removed)
    ha_state_3 = {
        "person.alice": {
            "state": "away",
            "attributes": {
                "friendly_name": "Alice"
                # No picture
            }
        }
    }
    em._apply_state_updates(ha_state_3)
    assert entity.entityPicture == ""
    assert entity.entityValue == "away"


def test_entity_picture_empty_string_vs_none(qapp):
    """Test that empty string and None both result in empty entityPicture"""
    em = EntityManager()
    
    group = EntityGroupData()
    entity = group.add_entity("camera.front_door", "Front Door", "idle")
    em._entity_groups.append(group)
    
    # State with explicit empty string
    ha_state_empty = {
        "camera.front_door": {
            "state": "idle",
            "attributes": {
                "friendly_name": "Front Door",
                "entity_picture": ""
            }
        }
    }
    em._apply_state_updates(ha_state_empty)
    assert entity.entityPicture == ""
    
    # State with None (missing attribute)
    ha_state_none = {
        "camera.front_door": {
            "state": "recording",
            "attributes": {
                "friendly_name": "Front Door"
                # entity_picture is None (not present)
            }
        }
    }
    em._apply_state_updates(ha_state_none)
    assert entity.entityPicture == ""


def test_multiple_entities_picture_updates_independently(qapp):
    """Test that multiple entities update their pictures independently"""
    em = EntityManager()
    
    # Create three entities
    group1 = EntityGroupData()
    entity1 = group1.add_entity("person.john", "John", "home")
    em._entity_groups.append(group1)
    
    group2 = EntityGroupData()
    entity2 = group2.add_entity("person.jane", "Jane", "away")
    em._entity_groups.append(group2)
    
    group3 = EntityGroupData()
    entity3 = group3.add_entity("media_player.kitchen", "Kitchen", "idle")
    em._entity_groups.append(group3)
    
    # Initial state - all have pictures
    ha_states = {
        "person.john": {
            "state": "home",
            "attributes": {
                "friendly_name": "John",
                "entity_picture": "/local/john.jpg"
            }
        },
        "person.jane": {
            "state": "away",
            "attributes": {
                "friendly_name": "Jane",
                "entity_picture": "/local/jane.jpg"
            }
        },
        "media_player.kitchen": {
            "state": "playing",
            "attributes": {
                "friendly_name": "Kitchen",
                "entity_picture": "https://album.art/kitchen.jpg"
            }
        }
    }
    em._apply_state_updates(ha_states)
    
    assert entity1.entityPicture.endswith("/local/john.jpg")
    assert entity2.entityPicture.endswith("/local/jane.jpg")
    assert entity3.entityPicture == "https://album.art/kitchen.jpg"
    
    # Update only media player (stops playing, loses picture)
    ha_states_updated = {
        "person.john": {
            "state": "home",
            "attributes": {
                "friendly_name": "John",
                "entity_picture": "/local/john.jpg"
            }
        },
        "person.jane": {
            "state": "away",
            "attributes": {
                "friendly_name": "Jane",
                "entity_picture": "/local/jane.jpg"
            }
        },
        "media_player.kitchen": {
            "state": "idle",
            "attributes": {
                "friendly_name": "Kitchen"
                # No picture
            }
        }
    }
    em._apply_state_updates(ha_states_updated)
    
    # Verify only media player picture is cleared
    assert entity1.entityPicture.endswith("/local/john.jpg")  # Still has picture
    assert entity2.entityPicture.endswith("/local/jane.jpg")  # Still has picture
    assert entity3.entityPicture == ""  # Picture cleared
