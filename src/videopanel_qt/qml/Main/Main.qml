import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtMultimedia
import EntityManager 1.0
import Main 1.0

Window {
    id: mainWindow
    width: 1920
    height: 1080
    visible: true
    title: "Video Panel"
    property bool debug: false

    property string currentVideo: Qt.resolvedUrl("../../../../flowers.mp4")
    property bool isFullScreen: visibility === Window.FullScreen
    property string currentPlaylistName: ""

    // Custom font loader for the main window
    property FontLoader montserratFont: FontLoader {
        source: Qt.resolvedUrl("../../../../fonts/Montserrat-VariableFont_wght.ttf")
        onStatusChanged: {
            if (status === FontLoader.Ready) {
                console.log("Main window: Montserrat font loaded successfully. Font name:", name)
            } else if (status === FontLoader.Error) {
                console.warn("Main window: Failed to load Montserrat font from:", source)
            }
        }
    }

    // Global font configuration
    property alias globalFontConfig: fontConfig
    QtObject {
        id: fontConfig
        property string family: montserratFont.status === FontLoader.Ready ? montserratFont.name : "Montserrat"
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

    // Keep Theme font scale proportional to window size (relative to 1920x1080)
    function updateThemeScale() {
        // Use the smaller scale to preserve aspect and avoid oversized text
        var sW = mainWindow.width / 1920.0;
        var sH = mainWindow.height / 1080.0;
        var s = Math.min(sW, sH);
        // Optional clamp to avoid extremes
        Theme.scale = Math.max(0.5, Math.min(s, 2.5));
    }

    onWidthChanged: updateThemeScale()
    onHeightChanged: updateThemeScale()

    // Update video source if provided from Python and initialize Theme scale
    Component.onCompleted: {
        if (typeof videoFilePath !== "undefined" && videoFilePath !== "") {
            currentVideo = videoFilePath;
        }
        updateThemeScale();
    }

    // Toggle debug overlay with Ctrl+D
    Shortcut {
        sequences: [ StandardKey.Unknown ] // placeholder to keep structure
        enabled: false
    }
    Shortcut {
        sequences: [ "Ctrl+D" ]
        onActivated: mainWindow.debug = !mainWindow.debug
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

        // Event handlers moved to Python for better error handling
        // Python MediaEventHandler provides:
        // - Enhanced error handling for invalid media files
        // - Automatic skipping of problematic videos
        // - Timeout protection to prevent hanging
        // - Suppressed Qt multimedia logging noise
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
                color: Theme.topBarBackground
                border.color: Theme.border
                border.width: 1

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
                            debug: mainWindow.debug
                            mediaPlayer: mediaPlayer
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
                            debug: mainWindow.debug
                            mediaPlayer: mediaPlayer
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
                            debug: mainWindow.debug
                            mediaPlayer: mediaPlayer
                        }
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
                color: Theme.bottomBarBackground
                border.color: Theme.border
                border.width: 1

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
                            debug: mainWindow.debug
                            mediaPlayer: mediaPlayer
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
                            debug: mainWindow.debug
                            mediaPlayer: mediaPlayer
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
                            debug: mainWindow.debug
                            mediaPlayer: mediaPlayer
                        }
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
            font.variableAxes: {"wght": 400}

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
