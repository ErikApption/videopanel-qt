import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtMultimedia

ColumnLayout {
    property MediaPlayer mediaPlayer
    property string currentPlaylistName: ""
    
    spacing: 20

    Text {
        text: currentPlaylistName ? 
                "Playlist: " + currentPlaylistName : 
                "Video Player - " + (mediaPlayer.source.toString().split('/').pop() || "No media")
        color: "#FFFFFF"  // Fully opaque white
        font.pixelSize: 16
        font.bold: true
    }

    Text {
        text: getPlaybackStatusText()
        color: "#FFFFFF"  // Fully opaque white
        font.pixelSize: 14
        font.bold: true
        Layout.fillWidth: true
    }

    // Progress bar
    Rectangle {
        height: 6
        color: "#40FFFFFF"  // Semi-transparent white background
        radius: 3
        Layout.fillWidth: true

        Rectangle {
            id: progressFill
            anchors.left: parent.left
            anchors.verticalCenter: parent.verticalCenter
            height: parent.height
            width: mediaPlayer.duration > 0 ? (mediaPlayer.position / mediaPlayer.duration) * parent.width : 0
            color: "#FFFFFF"  // White progress fill
            radius: 3
        }
    }

    Text {
        text: getTimeInfo()
        color: "#FFFFFF"  // Changed from light gray to fully opaque white
        font.pixelSize: 12
        Layout.fillWidth: true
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
}
