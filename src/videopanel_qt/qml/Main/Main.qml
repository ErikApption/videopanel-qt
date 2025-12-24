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

    property string currentVideo: ""
    property bool isFullScreen: visibility === Window.FullScreen
    property string currentPlaylistName: ""
    property bool isBrowserMinimized: false
    property string pausedPlaybackState: ""
    
    // Mouse tracking for overlay auto-hide
    property bool barsVisible: true
    property point lastMousePos: Qt.point(0, 0)
    property real mouseMovementThreshold: 10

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
        // Set debug mode from Python if available
        if (typeof debugMode !== "undefined" && debugMode) {
            mainWindow.debug = true;
        }
        updateThemeScale();
        // Ensure the window can receive key events
        mainWindow.requestActivate();
    }
    
    // Handle fullscreen mode changes
    onIsFullScreenChanged: {
        if (isFullScreen) {
            // Ensure we can receive key events in fullscreen
            mainWindow.requestActivate();
            console.log("Entered fullscreen mode - click or press any key to exit");
            // Prevent screen saver in fullscreen mode
            if (typeof screenSaverManager !== "undefined") {
                screenSaverManager.setScreenSaverPrevention(true);
            }
        } else {
            // Re-enable screen saver when exiting fullscreen
            if (typeof screenSaverManager !== "undefined") {
                screenSaverManager.setScreenSaverPrevention(false);
            }
        }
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
    
    // Theme toggle shortcut
    Shortcut {
        sequence: "T"
        onActivated: {
            console.log("Toggling theme from " + Theme.mode + " to " + (Theme.mode === "dark" ? "light" : "dark"))
            Theme.toggleTheme()
            themeToast.show()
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
            themeToast.show()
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

    // Inactivity timer for auto-closing browser
    Timer {
        id: inactivityTimer
        interval: (typeof inactivitySeconds !== "undefined" ? inactivitySeconds : 60) * 1000
        running: false
        repeat: false
        onTriggered: {
            console.log("Inactivity timeout reached, closing browser and restoring app")
            // Close the Chromium browser
            if (typeof browserLauncher !== "undefined") {
                browserLauncher.closeChromium()
            }
            // Restore window and resume playback
            mainWindow.visibility = Window.Maximized
            mainWindow.requestActivate()
            mainWindow.isBrowserMinimized = false
            
            // Resume video playback if it was playing before
            if (mainWindow.pausedPlaybackState === "playing") {
                console.log("Resuming video playback")
                mediaPlayer.play()
            }
        }
    }

    // Inactivity tracking now handled by Python SystemIdleMonitor via DBus
    
    // Mouse inactivity timer to restore bars
    Timer {
        id: mouseInactivityTimer
        interval: 3000  // 3 seconds of no movement
        running: false
        repeat: false
        onTriggered: {
            if (!mainWindow.barsVisible) {
                console.log("Mouse inactive, showing bars")
                mainWindow.barsVisible = true
            }
        }
    }
    
    // Global mouse area to track movement
    MouseArea {
        id: mouseTracker
        anchors.fill: parent
        z: 0
        hoverEnabled: true
        propagateComposedEvents: true
        
        onPositionChanged: function(mouse) {
            if (!mainWindow.isFullScreen) return
            
            var dx = Math.abs(mouse.x - mainWindow.lastMousePos.x)
            var dy = Math.abs(mouse.y - mainWindow.lastMousePos.y)
            var movement = Math.sqrt(dx * dx + dy * dy)
            
            if (movement > mainWindow.mouseMovementThreshold) {
                if (mainWindow.barsVisible) {
                    console.log("Significant mouse movement, hiding bars")
                    mainWindow.barsVisible = false
                }
                mouseInactivityTimer.restart()
            }
            
            mainWindow.lastMousePos = Qt.point(mouse.x, mouse.y)
        }
        
        onClicked: function(mouse) {
            // Don't consume clicks, let them propagate
            mouse.accepted = false
        }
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

    // Removed: Blur and effect capture sources

    // Mouse area for fullscreen mode - click anywhere to open browser
    MouseArea {
        anchors.fill: parent
        enabled: mainWindow.isFullScreen
        acceptedButtons: Qt.LeftButton | Qt.RightButton | Qt.MiddleButton
        onClicked: function(mouse) {
            if (mainWindow.isFullScreen && typeof onClickUrl !== "undefined" && onClickUrl !== "" && typeof browserLauncher !== "undefined") {
                console.log("Mouse clicked in fullscreen mode, opening browser to:", onClickUrl)
                // Track the playback state before pausing
                if (mediaPlayer.playbackState === MediaPlayer.PlayingState) {
                    console.log("Pausing video playback")
                    mainWindow.pausedPlaybackState = "playing"
                    mediaPlayer.pause()
                } else {
                    mainWindow.pausedPlaybackState = "paused"
                }
                // Mark that we're minimizing for browser
                mainWindow.isBrowserMinimized = true
                // Minimize the window
                console.log("Minimizing window and starting inactivity timer")
                mainWindow.visibility = Window.Minimized
                // Launch browser
                browserLauncher.openChromiumFullscreen(onClickUrl)
                // Inactivity is tracked via system DBus in Python
            }
        }
        // Make sure this doesn't block other mouse interactions when not in fullscreen
        propagateComposedEvents: !mainWindow.isFullScreen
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
            fillMode: VideoOutput.PreserveAspectCrop

            // Top overlay box
            Rectangle {
                id: topOverlay
                z: 1 // ensure overlay is above the video
                anchors.top: parent.top
                anchors.left: parent.left
                anchors.right: parent.right
                height: parent.height * 0.15
                color: Theme.topBarBackground
                border.color: Theme.border
                border.width: 1
                opacity: mainWindow.barsVisible ? 1.0 : 0.0
                
                Behavior on opacity {
                    NumberAnimation { duration: 300; easing.type: Easing.InOutQuad }
                }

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
                z: 1 // ensure overlay is above the video
                anchors.bottom: parent.bottom
                anchors.left: parent.left
                anchors.right: parent.right
                height: parent.height * 0.15
                color: Theme.bottomBarBackground
                border.color: Theme.border
                border.width: 1
                opacity: mainWindow.barsVisible ? 1.0 : 0.0
                
                Behavior on opacity {
                    NumberAnimation { duration: 300; easing.type: Easing.InOutQuad }
                }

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
            
            // Center button to open browser (visible when bars are hidden)
            Rectangle {
                id: centerButton
                z: 2
                anchors.centerIn: parent
                width: 200
                height: 80
                radius: 10
                color: Theme.topBarBackground
                border.color: Theme.border
                border.width: 2
                opacity: (!mainWindow.barsVisible && mainWindow.isFullScreen && typeof onClickUrl !== "undefined" && onClickUrl !== "") ? 1.0 : 0.0
                visible: opacity > 0
                
                Behavior on opacity {
                    NumberAnimation { duration: 300; easing.type: Easing.InOutQuad }
                }
                
                Text {
                    anchors.centerIn: parent
                    text: "Open Browser"
                    font.pixelSize: 20
                    font.family: mainWindow.montserratFont.name
                    color: Theme.textPrimary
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
                        if (typeof onClickUrl !== "undefined" && onClickUrl !== "" && typeof browserLauncher !== "undefined") {
                            console.log("Center button clicked, opening browser to:", onClickUrl)
                            // Track playback state
                            if (mediaPlayer.playbackState === MediaPlayer.PlayingState) {
                                mainWindow.pausedPlaybackState = "playing"
                                mediaPlayer.pause()
                            } else {
                                mainWindow.pausedPlaybackState = "paused"
                            }
                            mainWindow.isBrowserMinimized = true
                            mainWindow.visibility = Window.Minimized
                            browserLauncher.openChromiumFullscreen(onClickUrl)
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

    // Fullscreen exit hint overlay
    Rectangle {
        id: exitHint
        anchors.bottom: parent.bottom
        anchors.right: parent.right
        anchors.bottomMargin: 20
        anchors.rightMargin: 20
        width: exitHintText.width + 20
        height: exitHintText.height + 10
        color: "#80000000"  // Semi-transparent black
        radius: 5
        visible: mainWindow.isFullScreen
        opacity: 0.7

        Text {
            id: exitHintText
            anchors.centerIn: parent
            text: "Click or press any key to exit"
            color: "#FFFFFF"
            font.family: globalFontConfig.family
            font.pixelSize: globalFontConfig.uiSize
            font.variableAxes: {"wght": 400}
        }

        // Auto-hide after 10 seconds
        Timer {
            id: exitHintTimer
            interval: 10000
            running: mainWindow.isFullScreen
            onTriggered: exitHint.visible = false  // Hide completely
        }

        // Show hint again when entering fullscreen mode
        Connections {
            target: mainWindow
            function onIsFullScreenChanged() {
                if (mainWindow.isFullScreen) {
                    exitHint.visible = true
                    exitHint.opacity = 0.7
                    exitHintTimer.restart()
                }
            }
        }
        
        // Debug: Video name overlay
        Rectangle {
            id: videoNameOverlay
            visible: mainWindow.debug
            color: globalFontConfig.overlayBackground
            anchors.left: parent.left
            anchors.top: parent.top
            anchors.margins: 10
            width: videoNameText.width + 20
            height: videoNameText.height + 20
            radius: 5
            
            Text {
                id: videoNameText
                anchors.centerIn: parent
                color: globalFontConfig.textPrimary
                font.family: globalFontConfig.family
                font.pixelSize: globalFontConfig.uiSize
                font.bold: true
                text: {
                    var info = "Video: ";
                    if (typeof playlistInfo !== "undefined" && playlistInfo.currentItemTitle !== "") {
                        info += playlistInfo.currentItemTitle;
                    } else {
                        // Extract filename from URL
                        var source = mediaPlayer.source.toString();
                        var filename = source.substring(source.lastIndexOf('/') + 1);
                        info += filename;
                    }
                    
                    if (typeof playlistInfo !== "undefined" && playlistInfo.playlistName !== "") {
                        info += "\nPlaylist: " + playlistInfo.playlistName;
                    }
                    
                    return info;
                }
            }
        }
        
        // Debug: Theme indicator
        Rectangle {
            id: themeIndicator
            visible: mainWindow.debug
            color: Theme.overlayBackground
            anchors.right: parent.right
            anchors.top: parent.top
            anchors.margins: 10
            width: themeText.width + 20
            height: themeText.height + 20
            radius: 5
            border.width: 2
            border.color: Theme.mode === "dark" ? "#FFFFFF" : "#000000"
            
            Text {
                id: themeText
                anchors.centerIn: parent
                color: Theme.textPrimary
                font.family: Theme.family
                font.pixelSize: Theme.uiSize
                font.bold: true
                text: "Theme: " + Theme.mode.charAt(0).toUpperCase() + Theme.mode.slice(1) + "\n(Press 'T' to toggle)"
            }
        }
        
        // Theme change toast notification
        Rectangle {
            id: themeToast
            visible: false
            anchors.centerIn: parent
            width: toastText.width + 40
            height: toastText.height + 20
            radius: 10
            color: Theme.mode === "dark" ? "#CC000000" : "#CCFFFFFF"
            border.width: 2
            border.color: Theme.textPrimary
            
            Text {
                id: toastText
                anchors.centerIn: parent
                color: Theme.textPrimary
                font.family: Theme.family
                font.pixelSize: Math.round(Theme.valueSize * 0.8)
                font.bold: true
                text: "Switched to " + Theme.mode + " theme"
            }
            
            Timer {
                id: toastTimer
                interval: 2000
                repeat: false
                onTriggered: themeToast.visible = false
            }
            
            function show() {
                visible = true
                toastTimer.restart()
            }
            
            // Fade out animation
            Behavior on visible {
                NumberAnimation { duration: 300 }
            }
        }
    }
}
