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

                // Home Assistant Entities Panel - Dynamic from Python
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

                    // Dynamic entities from Python
                    Repeater {
                        model: entityManager ? entityManager.topEntities : []
                        
                        delegate: HomeAssistantEntity {
                            entityId: modelData.entityId
                            entityTitle: modelData.entityTitle
                            entityValue: modelData.entityValue
                            width: modelData.width
                            height: modelData.height
                            valueColor: modelData.valueColor
                            backgroundColor: modelData.backgroundColor
                            Layout.alignment: {
                                switch(modelData.alignment) {
                                    case "center": return Qt.AlignHCenter
                                    case "right": return Qt.AlignRight
                                    default: return Qt.AlignLeft
                                }
                            }
                        }
                    }

                    // Add spacers between entities based on alignment
                    Item {
                        Layout.fillWidth: true  // Spacer
                        visible: entityManager && entityManager.topEntities.length > 0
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

                // Home Assistant Entities Panel - Dynamic from Python
                RowLayout {
                    anchors.fill: parent  // Fill the entire rectangle
                    anchors.margins: 10   // Optional: add some margins
                    spacing: 0  // No spacing, we'll use spacers

                    // Dynamic entities from Python for bottom row
                    Repeater {
                        model: entityManager ? entityManager.bottomEntities : []
                        
                        delegate: Item {
                            Layout.fillWidth: modelData.alignment === "center"
                            Layout.preferredWidth: modelData.alignment !== "center" ? modelData.width : -1
                            
                            HomeAssistantEntity {
                                anchors.centerIn: parent
                                entityId: modelData.entityId
                                entityTitle: modelData.entityTitle
                                entityValue: modelData.entityValue
                                width: modelData.width
                                height: modelData.height
                                valueColor: modelData.valueColor
                                backgroundColor: modelData.backgroundColor
                            }
                        }
                    }

                    // Add spacers if no entities or for layout
                    Item {
                        Layout.fillWidth: true
                        visible: !entityManager || entityManager.bottomEntities.length === 0
                        
                        // Fallback content when no entities are loaded
                        Text {
                            anchors.centerIn: parent
                            text: "No entities configured"
                            color: "#FFFFFF"
                            font.family: globalFontConfig.family
                            font.pixelSize: globalFontConfig.uiSize
                            visible: !entityManager || entityManager.bottomEntities.length === 0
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
