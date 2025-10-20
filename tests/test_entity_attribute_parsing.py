from src.videopanel_qt.entity_manager import EntityManager


def test_split_entity_and_attribute_legacy():
    em = EntityManager.__new__(EntityManager)
    base, path = EntityManager._split_entity_and_attribute(em, "sun.sun.attribute.next_rising")
    assert base == "sun.sun"
    assert path == ["next_rising"]


def test_split_entity_and_attribute_none():
    em = EntityManager.__new__(EntityManager)
    base, path = EntityManager._split_entity_and_attribute(em, "sensor.humidity")
    assert base == "sensor.humidity"
    assert path is None
