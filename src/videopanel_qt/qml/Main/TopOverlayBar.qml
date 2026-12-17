import QtQuick
import QtQuick.Layouts
import MPVMediaPlayer 1.0
import Main 1.0

Rectangle {
    id: root

    // Required properties
    required property bool debug
    required property var mediaPlayer
    required property bool startupGracePeriod
    required property bool barsVisible

    z: 1 // ensure overlay is above the video
    anchors.top: parent.top
    anchors.left: parent.left
    anchors.right: parent.right
    height: parent.height * 0.15
    color: Theme.topBarBackground
    border.color: Theme.border
    border.width: 1
    opacity: startupGracePeriod || (barsVisible && !(typeof urlRotationManager !== "undefined" && urlRotationManager !== null && urlRotationManager.webViewVisible)) ? 1.0 : 0.0
    visible: opacity > 0

    Behavior on opacity {
        NumberAnimation { duration: 300; easing.type: Easing.InOutQuad }
    }

    // Top bar: 3 configurable slots from Python
    RowLayout {
        id: topRow
        anchors.fill: parent
        anchors.margins: 10
        spacing: 10

        Item {
            // Force exactly one third width accounting for two spacings
            Layout.preferredWidth: (topRow.width - (topRow.spacing * 2)) / 3
            Layout.minimumWidth: (topRow.width - (topRow.spacing * 2)) / 3
            Layout.maximumWidth: (topRow.width - (topRow.spacing * 2)) / 3
            Layout.fillHeight: true
            SlotItem {
                anchors.fill: parent
                alignment: "left"
                position: "top"
                slotIndex: 0
                debug: root.debug
                mediaPlayer: root.mediaPlayer
            }
        }
        Item {
            Layout.preferredWidth: (topRow.width - (topRow.spacing * 2)) / 3
            Layout.minimumWidth: (topRow.width - (topRow.spacing * 2)) / 3
            Layout.maximumWidth: (topRow.width - (topRow.spacing * 2)) / 3
            Layout.fillHeight: true
            SlotItem {
                anchors.fill: parent
                alignment: "center"
                position: "top"
                slotIndex: 1
                debug: root.debug
                mediaPlayer: root.mediaPlayer
            }
        }
        Item {
            Layout.preferredWidth: (topRow.width - (topRow.spacing * 2)) / 3
            Layout.minimumWidth: (topRow.width - (topRow.spacing * 2)) / 3
            Layout.maximumWidth: (topRow.width - (topRow.spacing * 2)) / 3
            Layout.fillHeight: true
            SlotItem {
                anchors.fill: parent
                alignment: "right"
                position: "top"
                slotIndex: 2
                debug: root.debug
                mediaPlayer: root.mediaPlayer
            }
        }
    }
}
