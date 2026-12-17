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
    anchors.bottom: parent.bottom
    anchors.left: parent.left
    anchors.right: parent.right
    height: parent.height * 0.15
    color: Theme.bottomBarBackground
    border.color: Theme.border
    border.width: 1
    opacity: startupGracePeriod || (barsVisible && !(typeof urlRotationManager !== "undefined" && urlRotationManager !== null && urlRotationManager.webViewVisible)) ? 1.0 : 0.0
    visible: opacity > 0

    Behavior on opacity {
        NumberAnimation { duration: 300; easing.type: Easing.InOutQuad }
    }

    // Bottom bar: 3 configurable slots from Python
    RowLayout {
        id: bottomRow
        anchors.fill: parent
        anchors.margins: 10
        spacing: 10

        Item {
            Layout.preferredWidth: (bottomRow.width - (bottomRow.spacing * 2)) / 3
            Layout.minimumWidth: (bottomRow.width - (bottomRow.spacing * 2)) / 3
            Layout.maximumWidth: (bottomRow.width - (bottomRow.spacing * 2)) / 3
            Layout.fillHeight: true
            SlotItem {
                anchors.fill: parent
                alignment: "left"
                position: "bottom"
                slotIndex: 0
                debug: root.debug
                mediaPlayer: root.mediaPlayer
            }
        }
        Item {
            Layout.preferredWidth: (bottomRow.width - (bottomRow.spacing * 2)) / 3
            Layout.minimumWidth: (bottomRow.width - (bottomRow.spacing * 2)) / 3
            Layout.maximumWidth: (bottomRow.width - (bottomRow.spacing * 2)) / 3
            Layout.fillHeight: true
            SlotItem {
                anchors.fill: parent
                alignment: "center"
                position: "bottom"
                slotIndex: 1
                debug: root.debug
                mediaPlayer: root.mediaPlayer
            }
        }
        Item {
            Layout.preferredWidth: (bottomRow.width - (bottomRow.spacing * 2)) / 3
            Layout.minimumWidth: (bottomRow.width - (bottomRow.spacing * 2)) / 3
            Layout.maximumWidth: (bottomRow.width - (bottomRow.spacing * 2)) / 3
            Layout.fillHeight: true
            SlotItem {
                anchors.fill: parent
                alignment: "right"
                position: "bottom"
                slotIndex: 2
                debug: root.debug
                mediaPlayer: root.mediaPlayer
            }
        }
    }
}
