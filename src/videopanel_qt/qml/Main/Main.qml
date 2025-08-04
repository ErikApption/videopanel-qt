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
    
    // Timer to update time display during playback
    Timer {
        id: timeUpdateTimer
        interval: 1000  // Update every second
        running: mediaPlayer.playbackState === MediaPlayer.PlayingState
        repeat: true
        onTriggered: {
            // This will trigger re-evaluation of time bindings
            // No explicit action needed, just forces UI updates
        }
    }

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
    
    function getPlaybackStatusText() {
        switch(mediaPlayer.playbackState) {
            case MediaPlayer.PlayingState: return "▶ Playing"
            case MediaPlayer.PausedState: return "⏸ Paused"
            case MediaPlayer.StoppedState: return "⏹ Stopped"
            default: return "⏹ Ready"
        }
    }
    
    function getTimeInfo() {
        var position = mediaPlayer.position
        var duration = mediaPlayer.duration
        
        function formatTime(ms) {
            var seconds = Math.floor(ms / 1000)
            var minutes = Math.floor(seconds / 60)
            seconds = seconds % 60
            return minutes + ":" + (seconds < 10 ? "0" : "") + seconds
        }
        
        if (duration > 0) {
            return formatTime(position) + " / " + formatTime(duration)
        } else {
            return "Duration unknown"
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
            
            // Top overlay box
            Rectangle {
                id: topOverlay
                anchors.top: parent.top
                anchors.left: parent.left
                anchors.right: parent.right
                height: 60
                color: "#80000000"  // Semi-transparent black (50% opacity)
                
                Text {
                    anchors.centerIn: parent
                    text: "Video Player - " + (mediaPlayer.source.toString().split('/').pop() || "No media")
                    color: "white"
                    font.pixelSize: 16
                    font.bold: true
                }
            }
            
            // Bottom overlay box
            Rectangle {
                id: bottomOverlay
                anchors.bottom: parent.bottom
                anchors.left: parent.left
                anchors.right: parent.right
                height: 80
                color: "#80000000"  // Semi-transparent black (50% opacity)
                
                Column {
                    anchors.centerIn: parent
                    spacing: 5
                    
                    Text {
                        anchors.horizontalCenter: parent.horizontalCenter
                        text: getPlaybackStatusText()
                        color: "white"
                        font.pixelSize: 14
                        font.bold: true
                    }
                    
                    Text {
                        anchors.horizontalCenter: parent.horizontalCenter
                        text: getTimeInfo()
                        color: "#cccccc"
                        font.pixelSize: 12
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
            
            function getStatusText() {
                switch(mediaPlayer.playbackState) {
                    case MediaPlayer.PlayingState: return "Playing"
                    case MediaPlayer.PausedState: return "Paused"
                    case MediaPlayer.StoppedState: return "Stopped"
                    default: return "Unknown"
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
