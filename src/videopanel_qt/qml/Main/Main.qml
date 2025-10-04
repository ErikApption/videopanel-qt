import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtMultimedia
import EntityManager 1.0

Window {
    id: mainWindow
    width: 1920
    height: 1080
    visible: true
    title: "Video Panel"

    property string currentVideo: Qt.resolvedUrl("../../../../flowers.mp4")
    property bool isFullScreen: visibility === Window.FullScreen
    property string currentPlaylistName: ""

    // Global font configuration
    property alias globalFontConfig: fontConfig
    QtObject {
        id: fontConfig
        property string family: "Arial"
        property int titleSize: 14
        property int valueSize: 18
        property int uiSize: 12
        property bool defaultBold: false
    // Centralized colors for slot items
    property color textPrimary: "#FFFFFF"
    property color textSecondary: "#CCFFFFFF"
    property color valueDefault: "#4A9EFF"
    property color border: "#555555"
    property color overlayBackground: "#80000000"
    }

    // Update video source if provided from Python
    Component.onCompleted: {
        if (typeof videoFilePath !== "undefined" && videoFilePath !== "") {
            currentVideo = videoFilePath;
        }
    }

    // Timer to update time display during playback
    Timer {
        id: timeUpdateTimer
        interval: 1000  // Update every second
        running: mediaPlayer.playbackState === MediaPlayer.PlayingState
        repeat: true
        onTriggered:
        // This will trigger re-evaluation of time bindings
        // No explicit action needed, just forces UI updates
        {}
    }

    MediaPlayer {
        id: mediaPlayer
        objectName: "mediaPlayer"  // Add objectName for Python to find it
        source: currentVideo
        videoOutput: videoOutput
        audioOutput: AudioOutput {
            id: audioOutput
            muted: true  // Mute all audio
        }

        // Event handlers moved to Python
    }

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 0

        // Video player area
        VideoOutput {
            id: videoOutput
            Layout.fillWidth: true
            Layout.fillHeight: true
            Layout.minimumHeight: 300

            // Top overlay box
            Rectangle {
                id: topOverlay
                anchors.top: parent.top
                anchors.left: parent.left
                anchors.right: parent.right
                height: parent.height * 0.15
                color: "#80000000"  // Semi-transparent black (50% opacity)

                // Top bar: 3 configurable slots from Python
                RowLayout {
                    anchors.fill: parent
                    anchors.margins: 10
                    spacing: 10

                    Item { Layout.fillWidth: true; Layout.preferredWidth: 1;
                        SlotItem { anchors.fill: parent; alignment: "left"; position: "top"; slotIndex: 0; mediaPlayer: mediaPlayer; pm: playlistManager; currentPlaylistName: currentPlaylistName }
                    }
                    Item { Layout.fillWidth: true; Layout.preferredWidth: 1;
                        SlotItem { anchors.fill: parent; alignment: "center"; position: "top"; slotIndex: 1; mediaPlayer: mediaPlayer; pm: playlistManager; currentPlaylistName: currentPlaylistName }
                    }
                    Item { Layout.fillWidth: true; Layout.preferredWidth: 1;
                        SlotItem { anchors.fill: parent; alignment: "right"; position: "top"; slotIndex: 2; mediaPlayer: mediaPlayer; pm: playlistManager; currentPlaylistName: currentPlaylistName }
                    }
                }
            }

            // Bottom overlay box
            Rectangle {
                id: bottomOverlay
                anchors.bottom: parent.bottom
                anchors.left: parent.left
                anchors.right: parent.right
                height: parent.height * 0.15
                color: "#80000000"  // Semi-transparent black (50% opacity)

                // Bottom bar: 3 configurable slots from Python
                RowLayout {
                    anchors.fill: parent
                    anchors.margins: 10
                    spacing: 10

                    Item { Layout.fillWidth: true; Layout.preferredWidth: 1;
                        SlotItem { anchors.fill: parent; alignment: "left"; position: "bottom"; slotIndex: 0; mediaPlayer: mediaPlayer; pm: playlistManager; currentPlaylistName: currentPlaylistName }
                    }
                    Item { Layout.fillWidth: true; Layout.preferredWidth: 1;
                        SlotItem { anchors.fill: parent; alignment: "center"; position: "bottom"; slotIndex: 1; mediaPlayer: mediaPlayer; pm: playlistManager; currentPlaylistName: currentPlaylistName }
                    }
                    Item { Layout.fillWidth: true; Layout.preferredWidth: 1;
                        SlotItem { anchors.fill: parent; alignment: "right"; position: "bottom"; slotIndex: 2; mediaPlayer: mediaPlayer; pm: playlistManager; currentPlaylistName: currentPlaylistName }
                    }
                }
            }
        }

        // Status information
        Text {
            text: "Status: " + getStatusText() + " | Source: " + mediaPlayer.source
            Layout.alignment: Qt.AlignHCenter
            wrapMode: Text.WordWrap
            Layout.fillWidth: true
            visible: !mainWindow.isFullScreen  // Hide when in fullscreen mode
            font.family: globalFontConfig.family
            font.pixelSize: globalFontConfig.uiSize

            function getStatusText() {
                switch (mediaPlayer.playbackState) {
                case MediaPlayer.PlayingState:
                    return "Playing";
                case MediaPlayer.PausedState:
                    return "Paused";
                case MediaPlayer.StoppedState:
                    return "Stopped";
                default:
                    return "Unknown";
                }
            }
        }
    }
}
