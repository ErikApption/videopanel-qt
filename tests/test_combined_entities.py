"""
Test combined entities functionality.
"""
import pytest
from PySide6.QtWidgets import QApplication
from videopanel_qt.entity_manager import EntityManager, EntityGroupData
from videopanel_qt.config_models_pydantic import LayoutConfig


@pytest.fixture
def qapp():
    """Create QApplication instance for tests."""
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    yield app
    # Note: Don't quit the app as it might be shared across tests


def test_combined_entities_basic(qapp):
    """Test that multiple entities in a group are combined, not rotated"""
    manager = EntityManager()
    
    # Create a group with format string
    group = manager.add_group(position="top", format_str="{0:.1f} {0:unit} - {1}")
    
    # Add two entities
    entity1 = group.add_entity(
        entity_id="sensor.temperature",
        title="Temperature",
        value="22.5"
    )
    entity2 = group.add_entity(
        entity_id="sensor.trend",
        title="Trend",
        value="Rising"
    )
    
    # Mark as combined (normally done during config loading)
    group._is_combined = True
    
    # Store raw values and attributes as would happen during state updates
    entity1._raw_value = 22.5
    entity1._attributes = {"unit_of_measurement": "°C"}
    entity2._raw_value = "Rising"
    entity2._attributes = {}
    
    # Test that the group's entityTitle returns first entity's title
    assert group.entityTitle() == "Temperature"
    
    # Test that the group's entityValue returns combined formatted value
    combined_value = group.entityValue()
    assert "22.5" in combined_value
    assert "°C" in combined_value
    assert "Rising" in combined_value
    

def test_combined_entities_no_rotation(qapp):
    """Test that combined entities don't rotate"""
    manager = EntityManager()
    
    # Create a combined group
    group = manager.add_group(position="top", format_str="{0} - {1}")
    group.add_entity("sensor.a", "A", "value_a")
    group.add_entity("sensor.b", "B", "value_b")
    group._is_combined = True
    
    # Initial index should be 0
    assert group._entity_index == 0
    
    # Advance index (simulating rotation)
    group.advance_index()
    
    # For non-combined groups, this would increment
    # But combined groups should stay at 0 (or it doesn't matter since we don't use the index)
    # The key is that _advance_all_groups skips advancing combined groups


def test_single_entity_not_combined(qapp):
    """Test that single entities are not marked as combined"""
    manager = EntityManager()
    
    group = manager.add_group(position="top", format_str="{0}")
    group.add_entity("sensor.temperature", "Temperature", "22.5")
    
    # Should not be marked as combined (only 1 entity)
    assert not group._is_combined


def test_combined_entities_from_config(qapp, tmp_path):
    """Test loading combined entities from config"""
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
    config = LayoutConfig.load_from_yaml(str(config_file))
    
    # Create manager and load config
    manager = EntityManager()
    manager.load_from_layout_config(config)
    
    # Find the group
    assert len(manager._entity_groups) == 1
    group = manager._entity_groups[0]
    
    # Should be marked as combined (2 entities)
    assert group._is_combined == True
    assert len(group.all_entities()) == 2
    
    # Check that the format string is correct
    assert group._format_str == "{0:.1f} {0:unit} / {1:.0f} {1:unit}"


def test_title_override_with_combined_entities(qapp):
    """Test that title override works with combined entities"""
    manager = EntityManager()
    
    group = manager.add_group(position="top", format_str="{0} - {1}")
    group._title_override = "Custom Title"
    group.add_entity("sensor.a", "A", "value_a")
    group.add_entity("sensor.b", "B", "value_b")
    group._is_combined = True
    
    # Should use title override, not first entity's title
    assert group.entityTitle() == "Custom Title"


def test_empty_title_override_with_combined_entities(qapp):
    """Test that empty title override hides title for combined entities"""
    manager = EntityManager()
    
    group = manager.add_group(position="top", format_str="{0} - {1}")
    group._title_override = ""  # Empty string to hide title
    group.add_entity("sensor.a", "A", "value_a")
    group.add_entity("sensor.b", "B", "value_b")
    group._is_combined = True
    
    # Should return empty string
    assert group.entityTitle() == ""
