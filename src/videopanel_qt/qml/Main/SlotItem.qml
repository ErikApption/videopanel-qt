import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtMultimedia

Item {
    id: root

    // Parameters
    property string position: "top"   // "top" or "bottom"
    property int slotIndex: 0
    property MediaPlayer mediaPlayer
    property var playlistManager
    property string currentPlaylistName: ""

    // Helper to get the slot descriptor
    function getSlot() {
        if (typeof entityManager === "undefined" || !entityManager)
            return null;
        var arr = position === "top" ? (entityManager.topSlots || []) : (entityManager.bottomSlots || []);
        return slotIndex >= 0 && slotIndex < arr.length ? arr[slotIndex] : null;
    }

    // Home Assistant entity view
    HomeAssistantEntity {
        anchors.centerIn: parent
        visible: getSlot() && getSlot().type === "homeassistant"
        entityId: getSlot() && getSlot().props ? getSlot().props.entityId : ""
        entityTitle: getSlot() && getSlot().props ? getSlot().props.entityTitle : ""
        entityValue: getSlot() && getSlot().props ? getSlot().props.entityValue : ""
        valueColor: getSlot() && getSlot().props ? getSlot().props.valueColor : "#4A9EFF"
        backgroundColor: getSlot() && getSlot().props ? getSlot().props.backgroundColor : "#80000000"
        width: 220
        height: 90
    }

    // Date/Time view
    DateTimeStatus {
        anchors.centerIn: parent
        visible: getSlot() && getSlot().type === "datetime"
    }

    // Media Player status view
    MediaPlayerStatus {
        anchors.centerIn: parent
        visible: getSlot() && getSlot().type === "mediaplayer"
        currentPlaylistName: playlistManager ? playlistManager.currentPlaylistName : root.currentPlaylistName
        mediaPlayer: root.mediaPlayer
    }
}
