import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtMultimedia

Text {

    property MediaPlayer mediaPlayer: mediaPlayer
    property string currentPlaylistName: ""

    text: currentPlaylistName ? 
            "Playlist: " + currentPlaylistName : 
            "Video Player - " + (mediaPlayer.source.toString().split('/').pop() || "No media")
    color: "#FFFFFF"  // Fully opaque white
    font.pixelSize: 16
    font.bold: true
}