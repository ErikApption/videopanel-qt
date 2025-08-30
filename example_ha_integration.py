#!/usr/bin/env python3
"""
Example script demonstrating how to use the HomeAssistantEntity QML component
with Home Assistant data integration.
"""

import sys
import json
from pathlib import Path
from PySide6.QtCore import QObject, QUrl, Slot, Signal, QTimer, Property
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine, qmlRegisterType

class HomeAssistantConnector(QObject):
    """
    Python backend for managing Home Assistant entity data.
    This would typically connect to Home Assistant API.
    """
    
    # Signals to notify QML of data changes
    entityUpdated = Signal(str, str, str)  # entityId, title, value
    
    def __init__(self):
        super().__init__()
        self._entities = {}
        self._update_timer = QTimer()
        self._update_timer.timeout.connect(self.simulate_data_update)
        self._update_timer.start(5000)  # Update every 5 seconds for demo
        
        # Initialize some demo entities
        self.init_demo_entities()
    
    def init_demo_entities(self):
        """Initialize demo entities with sample data."""
        self._entities = {
            "temperature": {
                "title": "Living Room",
                "value": "22.5"
            },
            "humidity": {
                "title": "Humidity", 
                "value": "45"
            },
            "light": {
                "title": "Kitchen Light",
                "value": "ON"
            },
            "motion": {
                "title": "Motion Sensor",
                "value": "Clear"
            }
        }
    
    @Slot(str, result=str)
    def getEntityValue(self, entity_id):
        """Get current value for an entity."""
        entity = self._entities.get(entity_id, {})
        return entity.get("value", "Unknown")
    
    @Slot(str, result=str) 
    def getEntityTitle(self, entity_id):
        """Get title for an entity."""
        entity = self._entities.get(entity_id, {})
        return entity.get("title", "Unknown Entity")
    
    @Slot(str, str)
    def toggleEntity(self, entity_id, current_value):
        """Toggle an entity state (e.g., light switch)."""
        if entity_id in self._entities:
            if current_value == "ON":
                new_value = "OFF"
            elif current_value == "OFF":
                new_value = "ON"
            else:
                new_value = current_value
            
            self._entities[entity_id]["value"] = new_value
            self.entityUpdated.emit(
                entity_id,
                self._entities[entity_id]["title"],
                new_value
            )
    
    @Slot()
    def simulate_data_update(self):
        """Simulate receiving updates from Home Assistant."""
        import random
        
        # Update temperature (simulate small changes)
        current_temp = float(self._entities["temperature"]["value"])
        new_temp = current_temp + random.uniform(-0.5, 0.5)
        self._entities["temperature"]["value"] = f"{new_temp:.1f}"
        
        # Update humidity
        current_humidity = int(self._entities["humidity"]["value"])
        new_humidity = max(30, min(70, current_humidity + random.randint(-2, 2)))
        self._entities["humidity"]["value"] = str(new_humidity)
        
        # Occasionally trigger motion sensor
        if random.random() < 0.3:  # 30% chance
            self._entities["motion"]["value"] = "Detected" if self._entities["motion"]["value"] == "Clear" else "Clear"
        
        # Emit updates
        for entity_id, entity_data in self._entities.items():
            self.entityUpdated.emit(
                entity_id,
                entity_data["title"],
                entity_data["value"]
            )

def main():
    """Main application entry point."""
    app = QGuiApplication(sys.argv)
    
    # Create Home Assistant connector
    ha_connector = HomeAssistantConnector()
    
    # Create QML engine
    engine = QQmlApplicationEngine()
    
    # Register the connector with QML
    engine.rootContext().setContextProperty("homeAssistant", ha_connector)
    
    # Load the QML file
    qml_file = Path(__file__).parent / "src" / "videopanel_qt" / "qml" / "Main" / "Main.qml"
    engine.load(QUrl.fromLocalFile(str(qml_file)))
    
    if not engine.rootObjects():
        return -1
    
    return app.exec()

if __name__ == "__main__":
    sys.exit(main())
