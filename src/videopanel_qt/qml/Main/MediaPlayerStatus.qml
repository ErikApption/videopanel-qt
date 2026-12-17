import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import MPVMediaPlayer 1.0
import Main 1.0

ColumnLayout {
    property var mediaPlayer
    // Horizontal text alignment: "left" | "center" | "right"
    property string alignment: "left"
    
    spacing: 10

    Item {
        Layout.fillWidth: true
        height: playlistRow.height
        
        Row {
            id: playlistRow
            anchors.horizontalCenter: {
                switch (alignment) {
                    case "center": return parent.horizontalCenter
                    default: return undefined
                }
            }
            anchors.left: {
                switch (alignment) {
                    case "left": return parent.left
                    case "center": return undefined
                    default: return parent.left
                }
            }
            anchors.right: {
                switch (alignment) {
                    case "right": return parent.right
                    default: return undefined
                }
            }
            spacing: 8

            // Icon
            Text {
                id: iconText
                text: "\uf87c"
                color: Theme.valueDefault
                font.family: IconMap.family
                font.pixelSize: Theme.titleSize * 1.1
                Layout.preferredWidth: visible ? implicitWidth : 0
                Layout.preferredHeight: visible ? implicitHeight : 0
                Layout.fillWidth: true
                verticalAlignment: Text.AlignVCenter
            }            
            
            Text {
                text: "Playlist:"
                color: Theme.textPrimary
                font.family: Theme.family
                font.pixelSize: Theme.titleSize
                font.variableAxes: Theme.fontVariableAxesBold
            }
            
            Text {
                text: (typeof playlistManager !== "undefined" && playlistManager && playlistManager.currentPlaylistName)
                      ? playlistManager.currentPlaylistName
                      : "Loading..."
                color: Theme.textPrimary
                font.bold: true
                font.family: Theme.family
                font.pixelSize: Theme.titleSize
                font.variableAxes: Theme.fontVariableAxes
            }
        }
    }

    Text {
        text: {
            // Directly bind to properties to ensure updates when they change
            var playbackState = mediaPlayer.playbackState;
            var currentTitle = (typeof playlistInfo !== "undefined" && playlistInfo.currentItemTitle !== "") 
                              ? playlistInfo.currentItemTitle 
                              : "";
            return getPlaybackStatusText(playbackState, currentTitle);
        }
        color: Theme.valueDefault    
        font.family: Theme.family
        font.pixelSize: Theme.titleSize
        font.bold: true
        font.variableAxes: Theme.fontVariableAxesBold
        wrapMode: Text.WordWrap
        Layout.fillWidth: true
        horizontalAlignment: {
            switch (alignment) {
                case "center": return Text.AlignHCenter
                case "right": return Text.AlignRight
                default: return Text.AlignLeft
            }
        }
    }

    // Progress bar
    Rectangle {
        height: 6
        color: Theme.progressBackground
        radius: 3
        Layout.fillWidth: true

        Rectangle {
            id: progressFill
            anchors.left: parent.left
            anchors.verticalCenter: parent.verticalCenter
            height: parent.height
            width: mediaPlayer.duration > 0 ? (mediaPlayer.position / mediaPlayer.duration) * parent.width : 0
            color: Theme.progressFill
            radius: 3
        }
    }

    Text {
        text: getTimeInfo()
        color: Theme.textPrimary
        font.family: Theme.family
        font.pixelSize: Theme.uiSize
        font.variableAxes: Theme.fontVariableAxes
        Layout.fillWidth: true
        horizontalAlignment: {
            switch (alignment) {
                case "center": return Text.AlignHCenter
                case "right": return Text.AlignRight
                default: return Text.AlignLeft
            }
        }
    }

    function getPlaybackStatusText(playbackState, currentTitle) {
        switch (playbackState) {
        case MPVMediaPlayer.PlayingState:
            // Show play symbol with current video title
            var title = "";
            if (currentTitle !== "") {
                title = currentTitle;
            } else {
                // Fallback: extract filename from URL
                var source = mediaPlayer.source.toString();
                title = source.substring(source.lastIndexOf('/') + 1);
            }
            return "▶ " + title;
        case MPVMediaPlayer.PausedState:
            return "⏸ Paused";
        case MPVMediaPlayer.StoppedState:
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
