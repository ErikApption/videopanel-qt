import QtQuick
import MPVMediaPlayer 1.0
import Main 1.0

Item {
    id: root

    // Required properties
    required property bool debug
    required property var mediaPlayer
    required property var globalFontConfig

    // Debug: Video name overlay
    Rectangle {
        id: videoNameOverlay
        visible: root.debug
        color: root.globalFontConfig.overlayBackground
        anchors.left: parent.left
        anchors.top: parent.top
        anchors.margins: 10
        width: videoNameText.width + 20
        height: videoNameText.height + 20
        radius: 5

        Text {
            id: videoNameText
            anchors.centerIn: parent
            color: root.globalFontConfig.textPrimary
            font.family: root.globalFontConfig.family
            font.pixelSize: root.globalFontConfig.uiSize
            font.bold: true
            text: {
                var info = "Video: ";
                if (typeof playlistInfo !== "undefined" && playlistInfo.currentItemTitle !== "") {
                    info += playlistInfo.currentItemTitle;
                } else {
                    // Extract filename from URL
                    var source = root.mediaPlayer.source.toString();
                    var filename = source.substring(source.lastIndexOf('/') + 1);
                    info += filename;
                }

                if (typeof playlistInfo !== "undefined" && playlistInfo.playlistName !== "") {
                    info += "\nPlaylist: " + playlistInfo.playlistName;
                }

                return info;
            }
        }
    }

    // Debug: Theme indicator
    Rectangle {
        id: themeIndicator
        visible: root.debug
        color: Theme.overlayBackground
        anchors.right: parent.right
        anchors.top: parent.top
        anchors.margins: 10
        width: themeText.width + 20
        height: themeText.height + 20
        radius: 5
        border.width: 2
        border.color: Theme.mode === "dark" ? "#FFFFFF" : "#000000"

        Text {
            id: themeText
            anchors.centerIn: parent
            color: Theme.textPrimary
            font.family: Theme.family
            font.pixelSize: Theme.uiSize
            font.bold: true
            text: "Theme: " + Theme.mode.charAt(0).toUpperCase() + Theme.mode.slice(1) + "\n(Press 'T' to toggle)"
        }
    }

    // Theme change toast notification
    Rectangle {
        id: themeToast
        visible: false
        anchors.centerIn: parent
        width: toastText.width + 40
        height: toastText.height + 20
        radius: 10
        color: Theme.mode === "dark" ? "#CC000000" : "#CCFFFFFF"
        border.width: 2
        border.color: Theme.textPrimary

        Text {
            id: toastText
            anchors.centerIn: parent
            color: Theme.textPrimary
            font.family: Theme.family
            font.pixelSize: Math.round(Theme.valueSize * 0.8)
            font.bold: true
            text: "Switched to " + Theme.mode + " theme"
        }

        Timer {
            id: toastTimer
            interval: 2000
            repeat: false
            onTriggered: themeToast.visible = false
        }

        // Fade out animation
        Behavior on visible {
            NumberAnimation { duration: 300 }
        }
    }

    function showToast() {
        themeToast.visible = true
        toastTimer.restart()
    }
}
