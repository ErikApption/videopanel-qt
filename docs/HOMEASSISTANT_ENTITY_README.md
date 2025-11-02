# HomeAssistantEntity QML Component

A generic, reusable QML component for displaying Home Assistant entity information with title and value pairs.

## Overview

The `HomeAssistantEntity` component provides a clean, customizable way to display Home Assistant entity data in your QML application. It supports automatic updates from a Python backend and can handle various entity types including sensors, switches, lights, and more.

## Features

- **Generic Design**: Works with any Home Assistant entity type
- **Real-time Updates**: Automatically updates when connected to Python backend
- **Interactive**: Supports click handling and toggleable entities
- **Customizable**: Extensive styling options
- **Responsive**: Smooth animations and visual feedback
- **Type-aware**: Different styling for different entity types

## Component Properties

### Core Properties

- `entityId: string` - Home Assistant entity ID for backend integration
- `entityTitle: string` - Display title for the entity
- `entityValue: string` - Current value of the entity
- `entityUnit: string` - Unit of measurement (e.g., "°C", "%", "kWh")

### Visual Styling

- `backgroundColor: color` - Background color (default: "#2E2E2E")
- `titleColor: color` - Title text color (default: "#FFFFFF")
- `valueColor: color` - Value text color (default: "#4A9EFF")
- `borderColor: color` - Border color (default: "#555555")
- `borderWidth: real` - Border width (default: 1)
- `cornerRadius: real` - Corner radius (default: 8)

### Typography

- `titleFontSize: real` - Title font size (default: 14)
- `valueFontSize: real` - Value font size (default: 18)
- `titleBold: bool` - Bold title text (default: true)
- `valueBold: bool` - Bold value text (default: false)
- `titleAlignment: string` - Title alignment: "left", "center", "right"
- `valueAlignment: string` - Value alignment: "left", "center", "right"

### Layout

- `spacing: real` - Space between title and value (default: 5)
- `padding: real` - Internal padding (default: 12)
- `implicitWidth: real` - Preferred width (default: 200)
- `implicitHeight: real` - Calculated based on content

### Behavior

- `isClickable: bool` - Enable/disable click interactions (default: true)
- `isToggleable: bool` - Enable automatic toggle behavior for switches/lights (default: false)

## Basic Usage

### Simple Entity Display

```qml
HomeAssistantEntity {
    entityTitle: "Living Room"
    entityValue: "22.5"
    entityUnit: "°C"
    width: 150
    height: 80
}
```

### With Home Assistant Integration

```qml
HomeAssistantEntity {
    id: temperatureSensor
    entityId: "sensor.living_room_temperature"
    entityTitle: "Living Room"
    entityValue: "22.5"
    entityUnit: "°C"
    width: 150
    height: 80
    isClickable: false  // Read-only sensor
}
```

### Toggleable Light Switch

```qml
HomeAssistantEntity {
    id: kitchenLight
    entityId: "light.kitchen"
    entityTitle: "Kitchen Light"
    entityValue: "ON"
    width: 150
    height: 80
    isToggleable: true
    backgroundColor: "#1E1E1E"
    
    onClicked: {
        console.log("Light toggled")
    }
}
```

### Custom Styled Entity

```qml
HomeAssistantEntity {
    entityTitle: "Humidity"
    entityValue: "45"
    entityUnit: "%"
    width: 150
    height: 80
    
    // Custom colors
    backgroundColor: "#1A1A1A"
    titleColor: "#E0E0E0"
    valueColor: "#4CAF50"
    borderColor: "#4CAF50"
    borderWidth: 2
    
    // Custom typography
    titleFontSize: 12
    valueFontSize: 20
    titleAlignment: "center"
    valueAlignment: "center"
}
```

## Python Backend Integration

### HomeAssistantConnector Class

The component works with a Python backend that provides Home Assistant data:

```python
from PySide6.QtCore import QObject, Signal, Slot

class HomeAssistantConnector(QObject):
    entityUpdated = Signal(str, str, str, str)  # id, title, value, unit
    
    @Slot(str, result=str)
    def getEntityValue(self, entity_id):
        # Return current value for entity
        pass
    
    @Slot(str, result=str) 
    def getEntityTitle(self, entity_id):
        # Return title for entity
        pass
    
    @Slot(str, result=str)
    def getEntityUnit(self, entity_id):
        # Return unit for entity
        pass
    
    @Slot(str, str)
    def toggleEntity(self, entity_id, current_value):
        # Toggle entity state
        pass
```

### QML Registration

```python
engine = QQmlApplicationEngine()
ha_connector = HomeAssistantConnector()
engine.rootContext().setContextProperty("homeAssistant", ha_connector)
```

## Entity Types and Styling

### Temperature Sensors

```qml
HomeAssistantEntity {
    entityId: "sensor.temperature"
    entityTitle: "Temperature"
    entityValue: "22.5"
    entityUnit: "°C"
    isClickable: false
    valueColor: "#2196F3"
}
```

### Humidity Sensors

```qml
HomeAssistantEntity {
    entityId: "sensor.humidity"
    entityTitle: "Humidity"
    entityValue: "45"
    entityUnit: "%"
    isClickable: false
    valueColor: "#4CAF50"
}
```

### Light Switches

```qml
HomeAssistantEntity {
    entityId: "light.kitchen"
    entityTitle: "Kitchen Light"
    entityValue: "ON"
    isToggleable: true
    // Colors change automatically: ON=#FFC107, OFF=#757575
}
```

### Motion Sensors

```qml
HomeAssistantEntity {
    entityId: "binary_sensor.motion"
    entityTitle: "Motion"
    entityValue: "Clear"
    isClickable: false
    // Colors change automatically: Detected=#F44336, Clear=#4CAF50
}
```

### Opening Sensors (Doors/Windows)

```qml
HomeAssistantEntity {
    entityId: "binary_sensor.front_door"
    entityTitle: "Front Door"
    entityValue: "Closed"  // or "Open"
    isClickable: false
    // With device_class: "opening", on/off states automatically display as Open/Closed
    // Colors change automatically: Open=#FF9800 (orange), Closed=#4CAF50 (green)
}
```

## Layout Examples

### Horizontal Row

```qml
RowLayout {
    spacing: 20
    
    HomeAssistantEntity { entityId: "sensor.temp"; width: 150; height: 80 }
    HomeAssistantEntity { entityId: "sensor.humidity"; width: 150; height: 80 }
    HomeAssistantEntity { entityId: "light.kitchen"; width: 150; height: 80 }
}
```

### Grid Layout

```qml
GridLayout {
    columns: 2
    rowSpacing: 15
    columnSpacing: 15
    
    HomeAssistantEntity { entityId: "sensor.temp" }
    HomeAssistantEntity { entityId: "sensor.humidity" }
    HomeAssistantEntity { entityId: "light.kitchen" }
    HomeAssistantEntity { entityId: "binary_sensor.motion" }
}
```

## Methods

### updateEntity(title, value, unit)

Manually update entity data:

```qml
temperatureEntity.updateEntity("New Title", "25.0", "°C")
```

### setStyle(titleColor, valueColor, bgColor, borderColor)

Apply custom styling:

```qml
temperatureEntity.setStyle("#FFFFFF", "#FF5722", "#1A1A1A", "#FF5722")
```

### updateFromHA()

Refresh data from Home Assistant backend:

```qml
temperatureEntity.updateFromHA()
```

## Signals

### clicked()

Emitted when the entity is clicked:

```qml
HomeAssistantEntity {
    onClicked: {
        console.log("Entity clicked:", entityTitle)
    }
}
```

## Real-time Updates

The component automatically connects to the `homeAssistant.entityUpdated` signal when:

1. A valid `entityId` is provided
2. The `homeAssistant` object is available in the QML context

Updates include automatic color changes for different entity states and smooth transitions.

## Example Application

See `example_ha_integration.py` for a complete example showing:

- Python backend setup
- QML integration
- Simulated Home Assistant data
- Real-time updates
- Multiple entity types

## Files

- `HomeAssistantEntity.qml` - Main component file
- `Main.qml` - Example usage in main application
- `example_ha_integration.py` - Python backend example

## Dependencies

- QtQuick 6.0+
- QtQuick.Controls 6.0+
- QtQuick.Layouts 6.0+
- PySide6 (for Python integration)
