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
