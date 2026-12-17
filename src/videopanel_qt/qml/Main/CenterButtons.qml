import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import MPVMediaPlayer 1.0
import QtQuick.Window

Row {
    id: centerButtonsContainer
    z: 2
    spacing: 20
    // Parent passes mainWindow reference
    property var mainWindow
    // Parent passes mediaPlayer reference
    property var mediaPlayer
    // Parent passes browserLauncher reference
    property var browserLauncher

    opacity: (mainWindow && !mainWindow.barsVisible && mainWindow.isFullScreen) ? 1.0 : 0.0
    visible: opacity > 0
    
    Behavior on opacity {
        NumberAnimation { duration: 300; easing.type: Easing.InOutQuad }
    }
    
    // Dynamically create buttons from menuItems
    Repeater {
        model: typeof menuItems !== "undefined" ? menuItems : []
        
        Rectangle {
            id: menuButton
            width: 250
            height: 100
            radius: 10
            color: Theme.topBarBackground
            border.color: Theme.border
            border.width: 2

            // Bind the item data from model
            property var item: modelData
            
            Column {
                anchors.centerIn: parent
                spacing: 6
                width: parent.width - 12
                
                // Icon (emoji or text), optional
                Text {
                    anchors.horizontalCenter: parent.horizontalCenter
                    text: (item && item.icon) ? item.icon : ""
                    font.pixelSize: 40
                    font.family: Theme.iconFamily
                    visible: item && item.icon && item.icon !== ""
                    color: Qt.darker(Theme.textPrimary, 1.2)
                }
                
                // Label
                Text {
                    anchors.horizontalCenter: parent.horizontalCenter
                    text: (item && item.name) ? item.name : ""
                    font.pixelSize: 20
                    font.bold: true
                    color: Theme.textPrimary
                    font.family: Theme.family
                    font.variableAxes: Theme.fontVariableAxesBold
                    wrapMode: Text.WordWrap
                    width: parent.width
                    horizontalAlignment: Text.AlignHCenter
                }
            }
            
            MouseArea {
                anchors.fill: parent
                hoverEnabled: true
                cursorShape: Qt.PointingHandCursor
                
                onEntered: {
                    parent.color = Qt.lighter(Theme.topBarBackground, 1.2)
                }
                
                onExited: {
                    parent.color = Theme.topBarBackground
                }
                
                acceptedButtons: Qt.LeftButton
                onClicked: {
                    console.log("Menu button clicked:", item ? item.name : "")
                    
                    // Handle URL-based menu items (open in browser)
                    if (item && item.url && item.url !== "" && centerButtonsContainer.browserLauncher) {
                        console.log("Opening browser to:", item.url)
                        // Track playback state
                        if (centerButtonsContainer.mediaPlayer && centerButtonsContainer.mediaPlayer.playbackState === MPVMediaPlayer.PlayingState) {
                            centerButtonsContainer.mainWindow.pausedPlaybackState = "playing"
                            centerButtonsContainer.mediaPlayer.pause()
                        } else {
                            centerButtonsContainer.mainWindow.pausedPlaybackState = "paused"
                        }
                        
                        // For GNOME/Wayland compatibility, minimize window first, then launch browser
                        // This prevents focus fighting between the Qt window and the browser
                        centerButtonsContainer.mainWindow.isBrowserMinimized = true
                        centerButtonsContainer.mainWindow.visibility = Window.Minimized
                        
                        // Small delay to ensure minimize takes effect before launching browser
                        var launchTimer = Qt.createQmlObject("import QtQuick; Timer { interval: 100; running: true; repeat: false }", centerButtonsContainer)
                        launchTimer.onTriggered.connect(function() {
                            console.log("Launching browser after window minimize")
                            centerButtonsContainer.browserLauncher.openChromiumFullscreen(item.url)
                            launchTimer.destroy()
                        })
                    }
                }
            }
        }
    }
    
    // Close Application button (always present)
    Rectangle {
        id: closeButton
        width: 250
        height: 100
        radius: 10
        color: Theme.topBarBackground
        border.color: Theme.border
        border.width: 2
        
        Column {
            anchors.centerIn: parent
            spacing: 6
            
            Text {
                anchors.horizontalCenter: parent.horizontalCenter
                text: "✖"
                font.pixelSize: 40
                color: Qt.darker(Theme.textPrimary, 1.2)
            }
            
            Text {
                anchors.horizontalCenter: parent.horizontalCenter
                text: "Close"
                color: Theme.textPrimary
                font.pixelSize: 20
                font.bold: true
                font.family: Theme.family
                font.variableAxes: Theme.fontVariableAxesBold
            }
        }
        
        MouseArea {
            anchors.fill: parent
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            
            onEntered: {
                parent.color = Qt.lighter(Theme.topBarBackground, 1.2)
            }
            
            onExited: {
                parent.color = Theme.topBarBackground
            }
            
            onClicked: {
                console.log("Close App button clicked")
                Qt.quit()
            }
        }
    }
}

