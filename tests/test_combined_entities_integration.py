"""
Integration test for combined entities to verify title and value display correctly.
"""
import pytest
from PySide6.QtWidgets import QApplication
from videopanel_qt.entity_manager import EntityManager


@pytest.fixture
def qapp():
    """Create QApplication instance for tests."""
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    yield app


def test_slot_props_dont_show_qvariant(qapp):
    """Test that slot props show actual values, not QVariant objects"""
    manager = EntityManager()
    
    # Create a combined group
    group = manager.add_group(position="top", format_str="{0:.1f} {0:unit} - {1}")
    
    # Add two entities
    entity1 = group.add_entity(
        entity_id="sensor.temperature",
        title="Temperature Sensor",
        value="22.5"
    )
    entity2 = group.add_entity(
        entity_id="sensor.trend",
        title="Trend Indicator",
        value="Rising"
    )
    
    # Mark as combined and set up data
    group._is_combined = True
    entity1._raw_value = 22.5
    entity1._attributes = {"unit_of_measurement": "°C"}
    entity2._raw_value = "Rising"
    entity2._attributes = {}
    
    # Get slot props as QML would
    slot = manager._slot_from_entity(group)
    
    # Verify title is a proper string, not "QVariant" or Property object
    assert isinstance(slot['props']['entityTitle'], str)
    assert slot['props']['entityTitle'] == "Temperature Sensor"
    assert "QVariant" not in slot['props']['entityTitle']
    assert "Property" not in slot['props']['entityTitle']
    
    # Verify value is properly formatted
    assert isinstance(slot['props']['entityValue'], str)
    assert "22.5" in slot['props']['entityValue']
    assert "°C" in slot['props']['entityValue']
    assert "Rising" in slot['props']['entityValue']
    assert "QVariant" not in slot['props']['entityValue']


def test_single_entity_slot_props(qapp):
    """Test that single entity slots also work correctly"""
    manager = EntityManager()
    
    # Create a single entity group
    group = manager.add_group(position="top", format_str="{0}")
    entity = group.add_entity(
        entity_id="sensor.temperature",
        title="Temperature",
        value="22.5"
    )
    
    # Get slot props
    slot = manager._slot_from_entity(group)
    
    # Verify title and value are proper strings
    assert isinstance(slot['props']['entityTitle'], str)
    assert slot['props']['entityTitle'] == "Temperature"
    assert isinstance(slot['props']['entityValue'], str)
    assert "QVariant" not in slot['props']['entityTitle']
    assert "QVariant" not in slot['props']['entityValue']


def test_title_override_in_slot_props(qapp):
    """Test that title override shows correctly in slot props"""
    manager = EntityManager()
    
    # Create combined group with title override
    group = manager.add_group(position="top", format_str="{0} - {1}")
    group._title_override = "Custom Combined Title"
    group.add_entity("sensor.a", "A", "value_a")
    group.add_entity("sensor.b", "B", "value_b")
    group._is_combined = True
    
    # Get slot props
    slot = manager._slot_from_entity(group)
    
    # Verify custom title appears
    assert slot['props']['entityTitle'] == "Custom Combined Title"
    assert "QVariant" not in slot['props']['entityTitle']


def test_combined_entities_marked_before_adding(qapp, tmp_path):
    """Test that combined entities are marked as combined BEFORE entities are added"""
    # Create a test layout config
    config_content = """
URLRotation: []
Layouts:
  - Position: "BottomRight"
    Items:
      - Entities: ["sensor.temperature", "sensor.humidity"]
        Format: "{0:.1f} {0:unit} / {1:.0f} {1:unit}"
"""
    config_file = tmp_path / "test_layout.yaml"
    config_file.write_text(config_content)
    
    # Load config
    from videopanel_qt.config_models_pydantic import LayoutConfig
    config = LayoutConfig.load_from_yaml(str(config_file))
    
    # Create manager and load config
    manager = EntityManager()
    manager.load_from_layout_config(config)
    
    # Find the group
    assert len(manager._entity_groups) == 1
    group = manager._entity_groups[0]
    
    # Verify it's marked as combined
    assert group._is_combined == True
    
    # Verify it has both entities
    assert len(group.all_entities()) == 2
    
    # Get slot props - should show combined value, not single entity
    slot = manager._slot_from_entity(group)
    
    # Title should be from first entity (or loading state)
    assert isinstance(slot['props']['entityTitle'], str)
    assert "QVariant" not in slot['props']['entityTitle']
    
    # Value should be combined (or loading state if data not yet received)
    # The key is that it should NOT be cycling through individual entities
    assert isinstance(slot['props']['entityValue'], str)


def test_combined_entities_display_immediately(qapp):
    """Test that combined entities display combined value immediately, not individual entities"""
    manager = EntityManager()
    
    # Create a combined group
    group = manager.add_group(position="top", format_str="{0} + {1}")
    
    # Mark as combined BEFORE adding entities (simulating config load order)
    group._is_combined = True
    
    # Add entities
    entity1 = group.add_entity("sensor.a", "Sensor A", "10")
    entity2 = group.add_entity("sensor.b", "Sensor B", "20")
    
    # Set up raw values
    entity1._raw_value = "10"
    entity1._attributes = {}
    entity2._raw_value = "20"
    entity2._attributes = {}
    
    # Get slot props immediately after setup
    slot = manager._slot_from_entity(group)
    
    # Should show combined value
    assert "10" in slot['props']['entityValue']
    assert "20" in slot['props']['entityValue']
    
    # Should show first entity's title
    assert slot['props']['entityTitle'] == "Sensor A"
    
    # Entity index should stay at 0 (not cycling)
    assert group._entity_index == 0

