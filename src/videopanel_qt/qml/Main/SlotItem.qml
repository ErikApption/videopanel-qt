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
        // The Python @Property decorators already return strings, just access them
        entityTitle: _obj ? _obj.entityTitle : (function(){
            const s = getSlot();
            return s && s.props && s.props.entityTitle ? String(s.props.entityTitle) : "";
        })()
        
        entityValue: _obj ? _obj.entityValue : (function(){
            const s = getSlot();
            return s && s.props && s.props.entityValue ? String(s.props.entityValue) : "";
        })()
        
        entityIcon: _obj ? _obj.entityIcon : ""
        valueColor: _obj ? _obj.valueColor : Theme.valueDefault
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
        valueColor: _obj ? _obj.valueColor : Theme.valueDefault
        
        // Optional custom image size from slot props
        imageSize: {
            const s = getSlot();
            return s && s.props && s.props.imageSize ? Number(s.props.imageSize) : 64;
        }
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
