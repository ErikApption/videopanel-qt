import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtMultimedia
import QtQml
import Main 1.0

Item {
    id: root

    // Parameters
    property string position: "top"   // "top" or "bottom"
    property int slotIndex: 0
    property MediaPlayer mediaPlayer
    // Vertical margins as a ratio of the parent height to achieve ~90% fill
    property real verticalMarginRatio: 0.05
    
    // Horizontal alignment for the content within this slot: "left" | "center" | "right"
    property string alignment: "center"
    readonly property string effectiveAlignment: (getSlot() && getSlot().props && getSlot().props.alignment) ? getSlot().props.alignment : alignment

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
        anchors.left: root.effectiveAlignment === "left" ? parent.left : undefined
        anchors.horizontalCenter: root.effectiveAlignment === "center" ? parent.horizontalCenter : undefined
        anchors.right: root.effectiveAlignment === "right" ? parent.right : undefined
        visible: getSlot() && getSlot().type === "homeassistant"
        // Make inner text alignment match slot alignment
        titleAlignment: root.effectiveAlignment
        valueAlignment: root.effectiveAlignment
        property var _obj: (entityManager && getSlot() && getSlot().props) ? entityManager.getEntityObject(getSlot().props.entityId) : null
        entityId: getSlot() && getSlot().props ? getSlot().props.entityId : ""
        entityTitle: _obj ? _obj.entityTitle : (getSlot() && getSlot().props ? getSlot().props.entityTitle : "")
        entityValue: _obj ? _obj.entityValue : (getSlot() && getSlot().props ? getSlot().props.entityValue : "")
    width: 220
    }

    // Date/Time view
    DateTimeStatus {
        anchors.top: parent.top
        anchors.bottom: parent.bottom
        anchors.topMargin: parent.height * root.verticalMarginRatio
        anchors.bottomMargin: parent.height * root.verticalMarginRatio
        anchors.left: root.effectiveAlignment === "left" ? parent.left : undefined
        anchors.horizontalCenter: root.effectiveAlignment === "center" ? parent.horizontalCenter : undefined
        anchors.right: root.effectiveAlignment === "right" ? parent.right : undefined
        visible: getSlot() && getSlot().type === "datetime"
        alignment: root.effectiveAlignment
    }

    // Media Player status view
    MediaPlayerStatus {
        anchors.top: parent.top
        anchors.bottom: parent.bottom
        anchors.topMargin: parent.height * root.verticalMarginRatio
        anchors.bottomMargin: parent.height * root.verticalMarginRatio
        anchors.left: root.effectiveAlignment === "left" ? parent.left : undefined
        anchors.horizontalCenter: root.effectiveAlignment === "center" ? parent.horizontalCenter : undefined
        anchors.right: root.effectiveAlignment === "right" ? parent.right : undefined
        visible: getSlot() && getSlot().type === "mediaplayer"
        mediaPlayer: root.mediaPlayer
        alignment: root.effectiveAlignment
    }
}
