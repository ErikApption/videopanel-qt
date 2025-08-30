import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Rectangle {
    id: entityContainer
    
    // Public properties for the component
    property string entityId: ""  // Home Assistant entity ID
    property string entityTitle: "Entity Title"
    property string entityValue: "Unknown"
    property color backgroundColor: "#80000000"  // Semi-transparent black (50% opacity)    
    property color titleColor: "#FFFFFF"
    property color valueColor: "#4A9EFF"
    property color borderColor: "#555555"
    property real borderWidth: 1
    property real cornerRadius: 8
    property real titleFontSize: globalFontConfig.titleSize
    property real valueFontSize: globalFontConfig.valueSize
    property bool titleBold: true
    property bool valueBold: false
    property string titleAlignment: "left"  // "left", "center", "right"
    property string valueAlignment: "right" // "left", "center", "right"
    property real spacing: 5
    property real padding: 12
    
    // Size properties
    implicitWidth: 200
    implicitHeight: titleText.height + valueText.height + spacing + (padding * 2)
    
    // Visual styling
    color: backgroundColor
    border.color: borderColor
    border.width: borderWidth
    radius: cornerRadius
    
    // Connect to Home Assistant updates if available
    Component.onCompleted: {
        if (typeof homeAssistant !== "undefined" && entityId !== "") {
            // Initialize with data from Home Assistant
            updateFromHA()
            
            // Connect to updates
            homeAssistant.entityUpdated.connect(onEntityUpdated)
        }
    }
    
    // Handle entity updates from Home Assistant
    function onEntityUpdated(id, title, value, unit) {
        if (id === entityId) {
            entityTitle = title
            entityValue = value
            
            // Update colors based on value for certain entity types
            updateValueColor()
        }
    }
    
    // Update value color based on entity state
    function updateValueColor() {
        if (entityValue === "ON" || entityValue === "on" || entityValue === "True") {
            valueColor = "#FFC107"  // Yellow/amber for ON
        } else if (entityValue === "OFF" || entityValue === "off" || entityValue === "False") {
            valueColor = "#757575"  // Gray for OFF
        } else if (entityValue === "Detected") {
            valueColor = "#F44336"  // Red for motion detected
        } else if (entityValue === "Clear") {
            valueColor = "#4CAF50"  // Green for motion clear
        }
    }
    
    // Get initial data from Home Assistant
    function updateFromHA() {
        if (typeof homeAssistant !== "undefined" && entityId !== "") {
            entityTitle = homeAssistant.getEntityTitle(entityId)
            entityValue = homeAssistant.getEntityValue(entityId)
            updateValueColor()
        }
    }
    
    // Layout for title and value
    ColumnLayout {
        anchors.fill: parent
        anchors.margins: padding
        spacing: entityContainer.spacing
        
        // Title text
        Text {
            id: titleText
            text: entityTitle
            color: titleColor
            font.pixelSize: titleFontSize
            font.bold: titleBold
            font.family: globalFontConfig.family
            
            Layout.fillWidth: true
            horizontalAlignment: {
                switch(titleAlignment) {
                    case "center": return Text.AlignHCenter
                    case "right": return Text.AlignRight
                    default: return Text.AlignLeft
                }
            }
            
            wrapMode: Text.WordWrap
            elide: Text.ElideRight
        }
        
        // Value text
        Text {
            id: valueText
            text: entityValue
            color: valueColor
            font.pixelSize: valueFontSize
            font.bold: valueBold
            font.family: globalFontConfig.family
            
            Layout.fillWidth: true
            horizontalAlignment: {
                switch(valueAlignment) {
                    case "center": return Text.AlignHCenter
                    case "left": return Text.AlignLeft
                    default: return Text.AlignRight
                }
            }
            
            wrapMode: Text.WordWrap
            elide: Text.ElideRight
        }
    }
    
    // Optional click handler (can be connected from parent)
    signal clicked()
    
    // Smooth opacity transitions
    Behavior on opacity {
        NumberAnimation {
            duration: 150
            easing.type: Easing.OutQuad
        }
    }
    
    // Smooth color transitions
    Behavior on valueColor {
        ColorAnimation {
            duration: 300
            easing.type: Easing.OutQuad
        }
    }
    
    // Function to update entity data (can be called from Python or other QML)
    function updateEntity(title, value) {
        entityTitle = title || entityTitle
        entityValue = value || entityValue
        updateValueColor()
    }
    
    // Function to set custom styling
    function setStyle(titleColor, valueColor, bgColor, borderColor) {
        if (titleColor !== undefined) entityContainer.titleColor = titleColor
        if (valueColor !== undefined) entityContainer.valueColor = valueColor
        if (bgColor !== undefined) entityContainer.backgroundColor = bgColor
        if (borderColor !== undefined) entityContainer.borderColor = borderColor
    }
}
