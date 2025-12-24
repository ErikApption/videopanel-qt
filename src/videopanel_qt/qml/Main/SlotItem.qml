import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtMultimedia
import QtQml
import Main 1.0

Item {
    id: root

    // Parameters
    property bool debug: false
    property string position: "top"   // "top" or "bottom"
    property int slotIndex: 0
    property MediaPlayer mediaPlayer
    // Vertical margins as a ratio of the parent height to achieve ~90% fill
    property real verticalMarginRatio: 0.05
    
    // Horizontal alignment for the content within this slot: "left" | "center" | "right"
    property string alignment: "center"
    readonly property string effectiveAlignment: (function(){
        const s = getSlot();
        if (s && s.props && s.props.alignment)
            return String(s.props.alignment);
        return alignment;
    })()

    // Helper to get the slot descriptor
    function getSlot() {
        if (typeof entityManager === "undefined" || !entityManager)
            return null;
        var arr = position === "top" ? (entityManager.topSlots || []) : (entityManager.bottomSlots || []);
        return slotIndex >= 0 && slotIndex < arr.length ? arr[slotIndex] : null;
    }

    // Use Qt's built-in color utility to darken colors when the light theme is active.
    // Qt.darker(color, factor) is preferred over manual hex parsing.
    function _maybeDarkenColor(col) {
        if (!col) return col;
        try {
            if (Theme && Theme.mode === 'light') {
                // factor > 1.0 darkens; 1.2 ~= 20% darker which is similar to prior behaviour
                return Qt.darker(col, 1.2);
            }
        } catch (e) {
            return col;
        }
        return col;
    }

    // Map known device-class override colors to harmonious palette variants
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

    // Home Assistant entity view (bind directly to live QObject)
    HomeAssistantEntity {
        anchors.top: parent.top
        anchors.bottom: parent.bottom
        anchors.topMargin: parent.height * root.verticalMarginRatio
        anchors.bottomMargin: parent.height * root.verticalMarginRatio
        // Fill the full cell width; alignment is handled by inner text
        anchors.left: parent.left
        anchors.right: parent.right
        visible: getSlot() && getSlot().type === "homeassistant"
        // Make inner text alignment match slot alignment
        titleAlignment: root.effectiveAlignment
        valueAlignment: root.effectiveAlignment
        
        // Pass debug flag to child component
        property bool debug: root.debug
        
        // Get the entity object once and bind to its properties
        property var _obj: {
            const s = getSlot();
            const id = s && s.props ? s.props.entityId : "";
            const obj = (entityManager && id) ? entityManager.getEntityObject(String(id)) : null;
            if (root.debug) {
                console.log("[SlotItem-HA] position=" + root.position + " slot=" + root.slotIndex + 
                           " entityId=" + id + " obj=" + (obj ? "found" : "null"));
                if (obj) {
                    console.log("[SlotItem-HA]   obj.entityTitle: '" + obj.entityTitle + "'");
                    console.log("[SlotItem-HA]   obj.entityValue: '" + obj.entityValue + "'");
                } else if (s && s.props) {
                    console.log("[SlotItem-HA]   fallback props.entityTitle: '" + s.props.entityTitle + "'");
                    console.log("[SlotItem-HA]   fallback props.entityValue: '" + s.props.entityValue + "'");
                }
            }
            return obj;
        }
        
        on_ObjChanged: {
            if (root.debug) {
                console.log("[SlotItem-HA] _obj changed! New value: " + (_obj ? "object" : "null"));
                if (_obj) {
                    console.log("[SlotItem-HA]   New obj.entityTitle: '" + _obj.entityTitle + "'");
                    console.log("[SlotItem-HA]   New obj.entityValue: '" + _obj.entityValue + "'");
                }
            }
        }
        
        entityId: {
            const s = getSlot();
            return String(s && s.props ? s.props.entityId : "");
        }
        
        // Always use slot props as source of truth, not the entity object
        // The entity object is only used for reactive updates via signals
        entityTitle: {
            const s = getSlot();
            const title = s && s.props && s.props.entityTitle ? String(s.props.entityTitle) : "";
            if (root.debug) {
                console.log("[SlotItem-HA] entityTitle binding evaluated: '" + title + "'");
            }
            return title;
        }
        
        entityValue: {
            const s = getSlot();
            const value = s && s.props && s.props.entityValue ? String(s.props.entityValue) : "";
            if (root.debug) {
                console.log("[SlotItem-HA] entityValue binding evaluated: '" + value + "'");
            }
            return value;
        }
        
        entityIcon: {
            const s = getSlot();
            return s && s.props && s.props.entityIcon ? String(s.props.entityIcon) : "";
        }
        
        valueColor: _maybeDarkenColor(_harmonizeColor(_obj && _obj.valueColor ? _obj.valueColor : Theme.valueDefault))
        
        // Debug logging for entity property changes
        onEntityTitleChanged: {
            if (root.debug) {
                console.log("[SlotItem-HA] entityTitle changed: '" + entityTitle + "'");
            }
        }
        
        onEntityValueChanged: {
            if (root.debug) {
                console.log("[SlotItem-HA] entityValue changed: '" + entityValue + "'");
            }
        }
        
        Component.onCompleted: {
            if (root.debug) {
                console.log("[SlotItem-HA] Component completed - entityId=" + entityId + 
                           " title='" + entityTitle + "' value='" + entityValue + "'");
            }
        }
    }

    // Home Assistant entity view with image support
    HomeAssistantImageEntity {
        anchors.top: parent.top
        anchors.bottom: parent.bottom
        anchors.topMargin: parent.height * root.verticalMarginRatio
        anchors.bottomMargin: parent.height * root.verticalMarginRatio
        // Fill the full cell width; alignment is handled by inner text
        anchors.left: parent.left
        anchors.right: parent.right
        visible: getSlot() && getSlot().type === "homeassistantimage"
        // Make inner text alignment match slot alignment
        titleAlignment: root.effectiveAlignment
        valueAlignment: root.effectiveAlignment
        
        // Pass debug flag to child component
        property bool debug: root.debug
        
        // Get the entity object once and bind to its properties
        property var _obj: {
            const s = getSlot();
            const id = s && s.props ? s.props.entityId : "";
            return (entityManager && id) ? entityManager.getEntityObject(String(id)) : null;
        }
        
        entityId: {
            const s = getSlot();
            return String(s && s.props ? s.props.entityId : "");
        }
        
        // Bind directly to the entity object's properties for reactive updates
        entityTitle: _obj ? _obj.entityTitle : (function(){
            const s = getSlot();
            return s && s.props && s.props.entityTitle ? String(s.props.entityTitle) : "";
        })()
        
        entityValue: _obj ? _obj.entityValue : (function(){
            const s = getSlot();
            return s && s.props && s.props.entityValue ? String(s.props.entityValue) : "";
        })()
        
        entityIcon: _obj ? _obj.entityIcon : ""
        entityPicture: _obj ? _obj.entityPicture : ""
    valueColor: _maybeDarkenColor(_harmonizeColor(_obj ? _obj.valueColor : Theme.valueDefault))
        
        // Optional custom image size from slot props
        imageSize: {
            const s = getSlot();
            return s && s.props && s.props.imageSize ? Number(s.props.imageSize) : 64;
        }
    }

    // Home Assistant media entity view (for music/media with formatted display)
    HomeAssistantMediaEntity {
        anchors.top: parent.top
        anchors.bottom: parent.bottom
        anchors.topMargin: parent.height * root.verticalMarginRatio
        anchors.bottomMargin: parent.height * root.verticalMarginRatio
        // Fill the full cell width; alignment is handled by inner text
        anchors.left: parent.left
        anchors.right: parent.right
        visible: getSlot() && getSlot().type === "homeassistantmedia"
        
        // Pass debug flag to child component
        property bool debug: root.debug
        
        // Get the entity object once and bind to its properties
        property var _obj: {
            const s = getSlot();
            const id = s && s.props ? s.props.entityId : "";
            return (entityManager && id) ? entityManager.getEntityObject(String(id)) : null;
        }
        
        entityId: {
            const s = getSlot();
            return String(s && s.props ? s.props.entityId : "");
        }
        
        // Bind directly to the entity object's properties for reactive updates
        entityTitle: _obj ? _obj.entityTitle : (function(){
            const s = getSlot();
            return s && s.props && s.props.entityTitle ? String(s.props.entityTitle) : "";
        })()
        
        entityValue: _obj ? _obj.entityValue : (function(){
            const s = getSlot();
            return s && s.props && s.props.entityValue ? String(s.props.entityValue) : "";
        })()
        
        entityIcon: _obj ? _obj.entityIcon : ""
        entityPicture: _obj ? _obj.entityPicture : ""
        
        // Optional custom channel color from slot props
        channelColor: {
            const s = getSlot();
            return s && s.props && s.props.channelColor ? String(s.props.channelColor) : "#FFFFFF";
        }
        
        // Artist and song colors are now automatically derived from entityPicture
        // But can still be overridden via slot props if needed
        artistColor: _maybeDarkenColor((function(){ const s = getSlot(); return s && s.props && s.props.artistColor ? String(s.props.artistColor) : "#ffe2e2ff"; })())
        
        songColor: _maybeDarkenColor((function(){ const s = getSlot(); return s && s.props && s.props.songColor ? String(s.props.songColor) : Theme.valueDefault; })())
    
    }

    // Optional debug overlay showing binding info
    Rectangle {
        anchors.fill: parent
        color: "#00000000"
        visible: root.debug
        border.color: "#44FF00"
        border.width: 1
        Text {
            anchors.left: parent.left
            anchors.bottom: parent.bottom
            anchors.margins: 4
            color: "#A0FF00"
            font.family: Theme.family
            font.pixelSize: 10
            font.variableAxes: Theme.fontVariableAxes
            text: {
                const s = getSlot();
                const id = s && s.props ? s.props.entityId : "";
                const ok = (entityManager && id) ? (entityManager.getEntityObject(id) !== null) : false;
                return position + "[" + slotIndex + "] id=" + id + " obj=" + (ok?"ok":"null");
            }
        }
    }

    // Date/Time view
    DateTimeStatus {
        anchors.top: parent.top
        anchors.bottom: parent.bottom
        anchors.topMargin: parent.height * root.verticalMarginRatio
        anchors.bottomMargin: parent.height * root.verticalMarginRatio + 20
        anchors.left: parent.left
        anchors.right: parent.right
        visible: getSlot() && getSlot().type === "datetime"
        alignment: root.effectiveAlignment
    }

    // Media Player status view
    MediaPlayerStatus {
        anchors.top: parent.top
        anchors.bottom: parent.bottom
        anchors.topMargin: parent.height * root.verticalMarginRatio
        anchors.bottomMargin: parent.height * root.verticalMarginRatio
        anchors.left: parent.left
        anchors.right: parent.right
        visible: getSlot() && getSlot().type === "mediaplayer"
        mediaPlayer: root.mediaPlayer
        alignment: root.effectiveAlignment
    }
}
