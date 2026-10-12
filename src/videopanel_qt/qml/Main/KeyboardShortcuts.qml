import QtQuick
import QtQuick.Controls
import Main 1.0

Item {
    id: root

    // Required properties from parent
    required property var mainWindow
    required property var mediaPlayer

    // Toggle debug overlay with Ctrl+D
    Shortcut {
        sequences: [ StandardKey.Unknown ] // placeholder to keep structure
        enabled: false
    }
    Shortcut {
        sequences: [ "Ctrl+D" ]
        onActivated: mainWindow.debug = !mainWindow.debug
    }

    // Theme toggle shortcut
    Shortcut {
        sequence: "T"
        onActivated: {
            console.log("Toggling theme from " + Theme.mode + " to " + (Theme.mode === "dark" ? "light" : "dark"))
            Theme.toggleTheme()
            root.themeToggled()
        }
    }

    // Previous video shortcut (Left Arrow)
    Shortcut {
        sequence: "Left"
        onActivated: {
            if (typeof mediaHandler !== "undefined") {
                console.log("Previous video requested via keyboard")
                mediaHandler.previousVideo()
            }
        }
    }

    // Next video shortcut (Right Arrow)
    Shortcut {
        sequence: "Right"
        onActivated: {
            if (typeof mediaHandler !== "undefined") {
                console.log("Next video requested via keyboard")
                mediaHandler.nextVideo()
            }
        }
    }

    // Close application in fullscreen mode with specific key combinations
    Shortcut {
        sequences: [ StandardKey.Cancel, StandardKey.Quit ]
        enabled: mainWindow.isFullScreen
        onActivated: Qt.quit()
    }

    // Additional shortcuts for common exit keys
    Shortcut {
        sequence: "Escape"
        enabled: mainWindow.isFullScreen
        onActivated: {
            console.log("Escape pressed in fullscreen mode, closing application")
            Qt.quit()
        }
    }

    Shortcut {
        sequence: "Space"
        enabled: mainWindow.isFullScreen
        onActivated: {
            console.log("Space pressed in fullscreen mode, closing application")
            Qt.quit()
        }
    }

    Shortcut {
        sequence: "Return"
        enabled: mainWindow.isFullScreen
        onActivated: {
            console.log("Enter pressed in fullscreen mode, closing application")
            Qt.quit()
        }
    }

    Item {
        // Universal key handler for any key press in fullscreen mode
        Keys.onPressed: function(event) {
            // Escape key - exit fullscreen or quit
            if (event.key === Qt.Key_Escape) {
                console.log("Escape key pressed")
                if (mainWindow.isFullScreen) {
                    console.log("Exiting fullscreen mode")
                    mainWindow.visibility = Window.Windowed
                }
                event.accepted = true
                return
            }

            // Q key - quit application (in fullscreen)
            if (mainWindow.isFullScreen && event.key === Qt.Key_Q) {
                console.log("Q key pressed in fullscreen mode, closing application")
                event.accepted = true
                Qt.quit()
                return
            }

            // Theme toggle shortcut (T key)
            if (event.key === Qt.Key_T && event.modifiers === Qt.NoModifier) {
                console.log("Toggling theme from " + Theme.mode + " to " + (Theme.mode === "dark" ? "light" : "dark"))
                Theme.toggleTheme()
                root.themeToggled()
                event.accepted = true
                return
            }

            // Previous video (Left Arrow)
            if (event.key === Qt.Key_Left && event.modifiers === Qt.NoModifier) {
                if (typeof mediaHandler !== "undefined") {
                    console.log("Previous video requested via keyboard (fullscreen)")
                    mediaHandler.previousVideo()
                    event.accepted = true
                    return
                }
            }

            // Next video (Right Arrow)
            if (event.key === Qt.Key_Right && event.modifiers === Qt.NoModifier) {
                if (typeof mediaHandler !== "undefined") {
                    console.log("Next video requested via keyboard (fullscreen)")
                    mediaHandler.nextVideo()
                    event.accepted = true
                    return
                }
            }
        }
    }

    // Signal emitted when theme is toggled (so parent can show toast)
    signal themeToggled()
}
