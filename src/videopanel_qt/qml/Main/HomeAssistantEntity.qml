import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Main 1.0

Rectangle {
    id: entityContainer
    
    // Public properties for the component
    property string entityId: ""  // Home Assistant entity ID
    property string entityTitle: "..."
    property string entityValue: "..."
    property string entityIcon: ""  // Home Assistant icon (e.g., "mdi:thermometer")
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
    property real spacing: 5
    property real padding: 12
    
    // Size properties
    //implicitWidth: 200
    implicitHeight: titleText.height + valueText.height + spacing + (padding * 2)
    
    // Visual styling
    color: backgroundColor
    border.color: borderColor
    border.width: borderWidth
    radius: cornerRadius
    
    // Properties to hold the actual displayed values (delayed for animation)
    property string _displayTitle: ""
    property string _displayValue: ""
    property string _displayIcon: ""
    property color _displayValueColor: Theme.valueDefault
    property bool _initialized: false
    
    // React to Python-driven updates via bound properties
    onEntityValueChanged: {
        if (typeof debug !== "undefined" && debug) {
            console.log("[HomeAssistantEntity] entityValue changed: '" + entityValue + "' (was: '" + _displayValue + "')");
        }
        if (_initialized && _displayValue !== entityValue) {
            // Always update, even if previous value was empty
            if (_displayValue !== "") {
                // Animate if we had a previous value
                triggerFadeTransition()
            } else {
                // Just update directly if we're coming from empty
                _displayValue = entityValue
            }
        } else if (!_initialized) {
            _displayValue = entityValue
        }
    }
    
    onEntityTitleChanged: {
        if (typeof debug !== "undefined" && debug) {
            console.log("[HomeAssistantEntity] entityTitle changed: '" + entityTitle + "' (was: '" + _displayTitle + "')");
        }
        if (_initialized && _displayTitle !== entityTitle) {
            // Always update, even if previous value was empty
            if (_displayTitle !== "") {
                // Animate if we had a previous value
                triggerFadeTransition()
            } else {
                // Just update directly if we're coming from empty
                _displayTitle = entityTitle
            }
        } else if (!_initialized) {
            _displayTitle = entityTitle
        }
    }
    
    onEntityIconChanged: {
        if (!_initialized) {
            _displayIcon = entityIcon
        }
    }
    
    // Harmonize raw valueColor overrides with Theme palette
    function _harmonizeColor(col) {
        var c = (col || "").toString();
        if (!c) return Theme.palettePrimary;
        var u = c.toUpperCase();
        switch (u) {
            // Warning / Alert tones
            case "#FF9800": // opening:on (orange)
            case "#FFC107": // generic on (amber)
            case "#FF5722": // power (deep orange)
            case "#F44336": // problem/smoke/CO alarm (red)
                return Theme.paletteWarning();
            // Success / OK greens
            case "#4CAF50": // success green
            case "#8BC34A": // occupancy/motion ok
            case "#00E676": // accent green
                return Theme.paletteSuccess();
            // Muted / Disabled grays
            case "#757575": // off/disabled gray
            case "#9E9E9E": // medium gray
            case "#BDBDBD": // light gray
                return Theme.paletteMuted();
            // Primary family (blues/cyans/indigos)
            case "#4A9EFF": // temperature blue
            case "#2196F3": // blue
            case "#03A9F4": // light blue
            case "#00BCD4": // cyan
            case "#3F51B5": // indigo
                return Theme.mode === "light" ? Theme.paletteDark(1.4) : Theme.paletteLight(1.2);
            // Secondary family (purples)
            case "#9C27B0": // energy (purple)
            case "#673AB7": // deep purple
            case "#7E57C2": // purple shade
                return Theme.paletteSecondary;
            // Dim / Surface
            case "#607D8B": // blue gray
                return Theme.paletteDim;
            // Bright accents
            case "#FFFFFF":
                return Theme.paletteBright;
            default:
                // If extracted colors are active, bias to palette; otherwise keep the color
                return Theme._useExtractedColors ? Theme.palettePrimary : c;
        }
    }

    onValueColorChanged: {
        _displayValueColor = _harmonizeColor(valueColor)
    }
    
    // Fade transition when entity cycles
    function triggerFadeTransition() {
        if (!fadeOutAnimation.running) {
            fadeOutAnimation.start()
        }
    }
    
    // Fade out, update content, then fade in
    SequentialAnimation {
        id: fadeOutAnimation
        NumberAnimation {
            target: entityContainer
            property: "opacity"
            to: 0.0
            duration: 200
            easing.type: Easing.InOutQuad
        }
        ScriptAction {
            script: {
                entityContainer._displayTitle = entityContainer.entityTitle
                entityContainer._displayValue = entityContainer.entityValue
                entityContainer._displayIcon = entityContainer.entityIcon
                        entityContainer._displayValueColor = entityContainer._harmonizeColor(entityContainer.valueColor)
            }
        }
        NumberAnimation {
            target: entityContainer
            property: "opacity"
            to: 1.0
            duration: 300
            easing.type: Easing.InOutQuad
        }
    }
    
    // Initialize displayed values
    Component.onCompleted: {
        _displayTitle = entityTitle
        _displayValue = entityValue
        _displayIcon = entityIcon
        // Use Qt.callLater to ensure valueColor binding has been evaluated
        Qt.callLater(function() {
            _displayValueColor = _harmonizeColor(valueColor)
            _initialized = true
        })
        
        // Debug output
        if (typeof debug !== "undefined" && debug) {
            console.log("[HomeAssistantEntity] Component completed");
            console.log("  entityId: " + entityId);
            console.log("  entityTitle: '" + entityTitle + "'");
            console.log("  entityValue: '" + entityValue + "'");
            console.log("  _displayTitle: '" + _displayTitle + "'");
            console.log("  _displayValue: '" + _displayValue + "'");
            console.log("  titleText.visible: " + titleText.visible);
            console.log("  valueText.visible: " + valueText.visible);
        }
    }
    
    // Initial values should be provided by Python via bound properties
    
    // Layout for icon, title and value
    RowLayout {
        anchors.fill: parent
        anchors.margins: padding
        spacing: entityContainer.spacing
               
        // Title and value column
        ColumnLayout {
            Layout.fillWidth: true
            spacing: entityContainer.spacing

            // Icon
            Text {
                id: iconText
                text: IconMap.getIcon(_displayIcon)
                color: Qt.lighter(_displayValueColor == "" ? Theme.valueDefault : _displayValueColor, 1.5)
                font.family: IconMap.family
                font.pixelSize: Math.max(titleFontSize, valueFontSize)
                visible: _displayIcon !== "" && _displayIcon !== null
                Layout.preferredWidth: visible ? implicitWidth : 0
                Layout.preferredHeight: visible ? implicitHeight : 0
                Layout.fillWidth: true
                verticalAlignment: Text.AlignVCenter
                horizontalAlignment: {
                    switch(titleAlignment) {
                        case "center": return Text.AlignHCenter
                        case "right": return Text.AlignRight
                        default: return Text.AlignLeft
                    }
                }                
            }

            // Title text
            Text {
                id: titleText
                text: _displayTitle
                color: titleColor
                font.pixelSize: titleFontSize
                font.bold: titleBold
                font.family: Theme.family
                font.variableAxes: titleBold ? Theme.fontVariableAxesBold : Theme.fontVariableAxes
                
                visible: _displayTitle !== ""
                Layout.fillWidth: true
                Layout.preferredHeight: visible ? implicitHeight : 0
                horizontalAlignment: {
                    switch(titleAlignment) {
                        case "center": return Text.AlignHCenter
                        case "right": return Text.AlignRight
                        default: return Text.AlignLeft
                    }
                }
                
                wrapMode: Text.WordWrap
                elide: Text.ElideRight
                
                onVisibleChanged: {
                    if (typeof debug !== "undefined" && debug) {
                        console.log("[HomeAssistantEntity] titleText.visible changed: " + visible + " (_displayTitle: '" + _displayTitle + "')");
                    }
                }
            }
            
            // Value text
            Text {
                id: valueText
                text: _displayValue
                color: _displayValueColor == "" ? Theme.valueDefault : _displayValueColor
                font.pixelSize: valueFontSize
                font.bold: valueBold
                font.family: Theme.family
                font.variableAxes: valueBold ? Theme.fontVariableAxesBold : Theme.fontVariableAxes
                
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
                
                onTextChanged: {
                    if (typeof debug !== "undefined" && debug) {
                        console.log("[HomeAssistantEntity] valueText.text changed: '" + text + "'");
                    }
                }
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
