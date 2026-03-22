import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Qt5Compat.GraphicalEffects
import Main 1.0

Rectangle {
    id: entityContainer
    
    // Public properties for the component
    property string entityId: ""  // Home Assistant entity ID
    property string entityTitle: "..."
    property string entityValue: "..."
    property string entityIcon: ""  // Home Assistant icon (e.g., "mdi:thermometer")
    property string entityPicture: ""  // Home Assistant entity_picture URL
    property color backgroundColor: Theme.overlayBackground
    property color titleColor: Theme.textPrimary
    property color valueColor: Theme.valueDefault
    property color borderColor: Theme.border
    property real borderWidth: 1
    property real cornerRadius: 8
    property real titleFontSize: Theme.titleSize
    property real valueFontSize: Theme.valueSize
    property bool titleBold: true
    property bool valueBold: true
    property string titleAlignment: "left"  // "left", "center", "right"
    property string valueAlignment: "right" // "left", "center", "right"
    property real spacing: 10
    property real padding: 12
    property real imageSize: 64  // Size of the entity picture
    
    // Track when image has finished loading to enable responsive sizing
    property bool _imageLoaded: false
    property string _lastReadySource: ""
    
    // Size properties
    //implicitWidth: 200
    implicitHeight: titleText.height + valueText.height + spacing + (padding * 2)
    
    // Visual styling
    color: backgroundColor
    border.color: borderColor
    border.width: borderWidth
    radius: cornerRadius
    
    // React to Python-driven updates via bound properties
    onEntityValueChanged: updateValueColor()
    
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
    
    // Initial values should be provided by Python via bound properties
    


    // Layout for icon, title and value
    RowLayout {
        anchors.fill: parent
        anchors.margins: padding
        spacing: entityContainer.spacing
        
        // Entity picture image (if available)
        Image {
            id: entityImage
            visible: entityPicture !== ""
            source: entityPicture
            fillMode: Image.PreserveAspectFit
            asynchronous: true
            cache: true
            
            // Initial fixed size to avoid circular dependency; will be resized when loaded
            Layout.preferredWidth: _imageLoaded && entityContainer.height > 0 ? entityContainer.height * 0.8 : 64
            Layout.preferredHeight: _imageLoaded && entityContainer.height > 0 ? entityContainer.height * 0.8 : 64
            Layout.minimumWidth: 64
            Layout.minimumHeight: 64
            Layout.maximumWidth: _imageLoaded ? (entityContainer.height * 0.8) : 64
            Layout.maximumHeight: _imageLoaded ? (entityContainer.height * 0.8) : 64
            Layout.alignment: Qt.AlignVCenter
            
            // Clip to rounded corners
            layer.enabled: cornerRadius > 0
            layer.effect: OpacityMask {
                maskSource: Item {
                    width: entityImage.width
                    height: entityImage.height
                    Rectangle {
                        anchors.fill: parent
                        radius: cornerRadius
                    }
                }
            }
            
            // Handle loading errors gracefully
            onStatusChanged: {
                if (status === Image.Error) {
                    console.warn("[ImageEntity] Failed to load entity picture id=", entityContainer.entityId,
                                 "source=", source, "status=", status)
                    _imageLoaded = false
                } else if (status === Image.Ready) {
                    if (source === entityContainer._lastReadySource) {
                        if (Theme.colorExtractionDebug) {
                            console.log("[ImageEntity] Duplicate Ready ignored id=", entityContainer.entityId,
                                        "source=", source)
                        }
                        _imageLoaded = true
                        return
                    }
                    entityContainer._lastReadySource = source
                    console.debug("[ImageEntity] Successfully loaded entity picture id=", entityContainer.entityId,
                                  "source=", source)
                    _imageLoaded = true
                }
            }
            
            // Reset loaded flag when source changes
            onSourceChanged: {
                _imageLoaded = false
                entityContainer._lastReadySource = ""
            }
        }
       
        // Title and value column
        ColumnLayout {
            Layout.fillWidth: true
            spacing: entityContainer.spacing
            
            // Title text
            Text {
                id: titleText
                text: entityTitle
                color: titleColor
                font.pixelSize: titleFontSize
                font.bold: titleBold
                font.family: Theme.family
                font.variableAxes: titleBold ? Theme.fontVariableAxesBold : Theme.fontVariableAxes
                
                visible: entityTitle !== ""
                Layout.fillWidth: true
                Layout.preferredHeight: visible ? implicitHeight : 0
                horizontalAlignment: Text.AlignLeft
                   
                wrapMode: Text.WordWrap
                elide: Text.ElideRight
            }
            
            // Value text
            Text {
                id: valueText
                text: entityValue
                color: valueColor == "" ? Theme.valueDefault : valueColor
                font.pixelSize: valueFontSize
                font.bold: valueBold
                font.family: Theme.family
                font.variableAxes: valueBold ? Theme.fontVariableAxesBold : Theme.fontVariableAxes
                
                Layout.fillWidth: true
                horizontalAlignment: Text.AlignLeft
                
                wrapMode: Text.WordWrap
                elide: Text.ElideRight
            }
        }
    }
    
    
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
