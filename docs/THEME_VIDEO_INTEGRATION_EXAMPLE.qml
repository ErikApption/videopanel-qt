import QtQuick
import QtQuick.Controls
import Main 1.0

/**
 * Example: Integrating Theme color extraction with video playback
 * 
 * This example shows how to extract colors from video sources
 * to dynamically theme the UI.
 */

Rectangle {
    width: 800
    height: 600
    color: Theme.overlayBackground
    
    Column {
        anchors.centerIn: parent
        spacing: 20
        
        // Video player (simplified)
        Rectangle {
            width: 640
            height: 360
            color: "black"
            
            Text {
                anchors.centerIn: parent
                text: "Video Player"
                color: "white"
                font.pixelSize: 24
            }
        }
        
        // Video title with dynamic color
        Text {
            text: "Current Video Title"
            color: Theme.valueDefault
            font.pixelSize: 28
            font.bold: true
            font.family: Theme.family
            
            // Smooth color transitions
            Behavior on color {
                ColorAnimation {
                    duration: 300
                    easing.type: Easing.InOutQuad
                }
            }
        }
        
        // Video metadata with secondary color
        Text {
            text: "Artist - Album (2024)"
            color: Theme.valueSecondary
            font.pixelSize: 20
            font.family: Theme.family
            
            Behavior on color {
                ColorAnimation {
                    duration: 300
                    easing.type: Easing.InOutQuad
                }
            }
        }
        
        // Control buttons
        Row {
            spacing: 10
            
            Button {
                text: "Load Video 1"
                onClicked: {
                    // Simulate loading a video with thumbnail
                    Theme.extractColorsFromImage("test_media/video1_thumbnail.jpg")
                }
            }
            
            Button {
                text: "Load Video 2"
                onClicked: {
                    Theme.extractColorsFromImage("test_media/video2_thumbnail.jpg")
                }
            }
            
            Button {
                text: "Reset Theme"
                onClicked: {
                    Theme.resetToDefaultColors()
                }
            }
        }
        
        // Status display
        Rectangle {
            width: 400
            height: 100
            color: Theme.topBarBackground
            border.color: Theme.border
            radius: 8
            
            Column {
                anchors.centerIn: parent
                spacing: 5
                
                Text {
                    text: "Using Extracted Colors: " + Theme._useExtractedColors
                    color: Theme.textPrimary
                    font.family: Theme.family
                }
                
                Text {
                    text: "Primary: " + Theme._extractedPrimaryColor
                    color: Theme.valueDefault
                    font.family: Theme.family
                }
                
                Text {
                    text: "Secondary: " + Theme._extractedSecondaryColor
                    color: Theme.valueSecondary
                    font.family: Theme.family
                }
            }
        }
    }
}
