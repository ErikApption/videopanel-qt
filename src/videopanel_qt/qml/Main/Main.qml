import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtMultimedia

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

    function togglePlayback() {
        if (mediaPlayer.playbackState === MediaPlayer.PlayingState) {
            mediaPlayer.pause();
        } else {
            mediaPlayer.play();
        }
    }

    function getPlaybackStatusText() {
        switch (mediaPlayer.playbackState) {
        case MediaPlayer.PlayingState:
            return "▶ Playing";
        case MediaPlayer.PausedState:
            return "⏸ Paused";
        case MediaPlayer.StoppedState:
            return "⏹ Stopped";
        default:
            return "⏹ Ready";
        }
    }

    function getTimeInfo() {
        var position = mediaPlayer.position;
        var duration = mediaPlayer.duration;

        function formatTime(ms) {
            var seconds = Math.floor(ms / 1000);
            var minutes = Math.floor(seconds / 60);
            seconds = seconds % 60;
            return minutes + ":" + (seconds < 10 ? "0" : "") + seconds;
        }

        if (duration > 0) {
            return formatTime(position) + " / " + formatTime(duration);
        } else {
            return "Duration unknown";
        }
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

                // Home Assistant Entities Panel
                RowLayout {
                    anchors.fill: parent
                    anchors.margins: 10
                    spacing: 0  // No spacing, we'll use spacers

                    PlayerInfo {
                        currentPlaylistName: currentPlaylistName
                        mediaPlayer: mediaPlayer
                        Layout.alignment: Qt.AlignLeft
                    }

                    Item {
                        Layout.fillWidth: true  // Spacer
                    }

                    // Motion sensor example
                    HomeAssistantEntity {
                        id: motionEntity
                        entityId: "motion"
                        entityTitle: "Motion Sensor"
                        entityValue: "Clear"
                        width: 150
                        height: 80
                        valueColor: "#2196F3"
                        Layout.alignment: Qt.AlignHCenter
                    }

                    Item {
                        Layout.fillWidth: true  // Spacer
                    }

                    MediaPlayerStatus {
                        mediaPlayer: mediaPlayer
                        Layout.alignment: Qt.AlignRight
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

                // Home Assistant Entities Panel
                RowLayout {
                    anchors.fill: parent  // Fill the entire rectangle
                    anchors.margins: 10   // Optional: add some margins
                    spacing: 0  // No spacing, we'll use spacers

                    // Temperature sensor example (left aligned)
                    HomeAssistantEntity {
                        id: temperatureEntity
                        entityId: "temperature"
                        entityTitle: "Living Room"
                        entityValue: "22.5"
                        width: 150
                        height: 80
                        Layout.alignment: Qt.AlignLeft
                    }

                    Item {
                        Layout.fillWidth: true  // Spacer
                    }

                    // Humidity sensor example (center aligned)
                    HomeAssistantEntity {
                        id: humidityEntity
                        entityId: "humidity"
                        entityTitle: "Humidity"
                        entityValue: "45"
                        width: 150
                        height: 80
                        valueColor: "#4CAF50"
                        Layout.alignment: Qt.AlignHCenter
                    }

                    Item {
                        Layout.fillWidth: true  // Spacer
                    }

                    // Light switch example (right aligned)
                    HomeAssistantEntity {
                        id: lightEntity
                        entityId: "light"
                        entityTitle: "Kitchen Light"
                        entityValue: "ON"
                        width: 150
                        height: 80
                        valueColor: "#FFC107"
                        backgroundColor: "#1E1E1E"
                        Layout.alignment: Qt.AlignRight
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
