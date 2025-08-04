import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtMultimedia

Window {
    width: 800
    height: 600
    visible: true
    title: "Video Panel"
   
    readonly property list<string> texts: ["Hallo Welt", "Hei maailma",
                                           "Hola Mundo", "Привет мир"]
    property string currentVideo: Qt.resolvedUrl("../../../../flowers.mp4")

    MediaPlayer {
        id: mediaPlayer
        objectName: "mediaPlayer"  // Add objectName for Python to find it
        source: currentVideo
        videoOutput: videoOutput
        audioOutput: AudioOutput {
            id: audioOutput
        }
        
        // Event handlers moved to Python
    }

    function setText() {
        var i = Math.round(Math.random() * 3)
        text.text = texts[i]
    }
    
    function togglePlayback() {
        if (mediaPlayer.playbackState === MediaPlayer.PlayingState) {
            mediaPlayer.pause()
        } else {
            mediaPlayer.play()
        }
    }

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 10

        // Video player area
        VideoOutput {
            id: videoOutput
            Layout.fillWidth: true
            Layout.fillHeight: true
            Layout.minimumHeight: 300
        }

        // Status information
        Text {
            text: "Status: " + getStatusText() + " | Source: " + mediaPlayer.source
            Layout.alignment: Qt.AlignHCenter
            wrapMode: Text.WordWrap
            Layout.fillWidth: true
            
            function getStatusText() {
                switch(mediaPlayer.playbackState) {
                    case MediaPlayer.PlayingState: return "Playing"
                    case MediaPlayer.PausedState: return "Paused"
                    case MediaPlayer.StoppedState: return "Stopped"
                    default: return "Unknown"
                }
            }
        }

        // Control panel
        RowLayout {
            Layout.fillWidth: true
            Layout.alignment: Qt.AlignHCenter
            
            Button {
                text: mediaPlayer.playbackState === MediaPlayer.PlayingState ? "Pause" : "Play"
                onClicked: togglePlayback()
            }
            
            Button {
                text: "Stop"
                onClicked: mediaPlayer.stop()
            }
            
            Button {
                text: "Load flowers.mp4"
                onClicked: {
                    mediaPlayer.source = Qt.resolvedUrl("../../../../flowers.mp4")
                    currentVideo = Qt.resolvedUrl("../../../../flowers.mp4")
                }
            }
            
            Button {
                text: "Load waterdrop.mp4"
                onClicked: {
                    mediaPlayer.source = Qt.resolvedUrl("../../../../waterdrop.mp4")
                    currentVideo = Qt.resolvedUrl("../../../../waterdrop.mp4")
                }
            }
        }

        // Original text demo
        Text {
            id: text
            text: "Hello World"
            Layout.alignment: Qt.AlignHCenter
        }
        Button {
            text: "Click me"
            Layout.alignment: Qt.AlignHCenter
            onClicked: setText()
        }

    }
}
