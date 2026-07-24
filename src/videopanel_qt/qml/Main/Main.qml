import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtMultimedia
import QtWebEngine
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
    // Bridge the global context property to avoid name collision in child components
    property var rootBrowserLauncher: (typeof browserLauncher !== "undefined" ? browserLauncher : null)
    
    // Mouse tracking for overlay auto-hide
    property bool barsVisible: true
    property point lastMousePos: Qt.point(0, 0)
    property real mouseMovementThreshold: 10
    property bool mouseInitialized: false
    property bool startupGracePeriod: true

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
            // Restore window and resume playback with proper timing for GNOME
            // Use a timer to ensure the browser process has exited before attempting window ops
            var restoreTimer = Qt.createQmlObject("import QtQuick; Timer { interval: 300; running: true; repeat: false }", mainWindow)
            restoreTimer.onTriggered.connect(function() {
                console.log("Performing window restoration")
                mainWindow.visibility = Window.Maximized
                // Request focus after visibility change
                mainWindow.requestActivate()
                mainWindow.isBrowserMinimized = false
                
                // Resume video playback if it was playing before
                if (mainWindow.pausedPlaybackState === "playing") {
                    console.log("Resuming video playback")
                    mediaPlayer.play()
                }
                
                restoreTimer.destroy()
            })
        }
    }

    // Inactivity tracking now handled by Python SystemIdleMonitor via DBus
    
    // Startup grace period timer — keeps bars visible for a few seconds on launch
    Timer {
        id: startupGraceTimer
        interval: 3000
        running: true
        repeat: false
        onTriggered: {
            mainWindow.startupGracePeriod = false
        }
    }

    // Mouse inactivity timer to restore bars
    Timer {
        id: mouseInactivityTimer
        interval: 1000  // 3 seconds of no movement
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
            
            // Skip the first event to avoid hiding bars on startup
            if (!mainWindow.mouseInitialized) {
                mainWindow.mouseInitialized = true
                mainWindow.lastMousePos = Qt.point(mouse.x, mouse.y)
                return
            }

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

    // Global click handler disabled - use center buttons instead when bars are hidden
    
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
                opacity: mainWindow.startupGracePeriod || (mainWindow.barsVisible && !(typeof urlRotationManager !== "undefined" && urlRotationManager !== null && urlRotationManager.webViewVisible)) ? 1.0 : 0.0
                visible: opacity > 0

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
                opacity: mainWindow.startupGracePeriod || (mainWindow.barsVisible && !(typeof urlRotationManager !== "undefined" && urlRotationManager !== null && urlRotationManager.webViewVisible)) ? 1.0 : 0.0
                visible: opacity > 0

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
            
            // Center buttons (Open Browser and Close Application)
            CenterButtons {
                anchors.centerIn: parent
                // Pass required references to component
                mainWindow: mainWindow
                mediaPlayer: mediaPlayer
                // Use bridged property to avoid binding loop
                browserLauncher: rootBrowserLauncher
            }

            // URL Rotation WebEngineView overlay
            // Persistent profile preserves cookies/localStorage across sessions
            WebEngineProfile {
                id: urlRotationWebProfile
                storageName: typeof urlRotationProfile !== "undefined" ? urlRotationProfile : "videopanel"
                offTheRecord: false  // Persist data to disk
                httpCacheType: WebEngineProfile.DiskHttpCache

                Component.onCompleted: {
                    var script = WebEngine.script();
                    script.injectionPoint = WebEngineScript.DocumentReady;
                    script.worldId = WebEngineScript.MainWorld;
                    script.name = "OverridePrimaryBackground";
                    script.sourceUrl = Qt.resolvedUrl("transparent_background.js");
                    urlRotationWebProfile.userScripts.insert(script);
                }
            }

            // One persistent WebEngineView per URL item — pages stay loaded in memory
            // and are shown/hidden by toggling visibility (no re-rendering on rotation)
            Repeater {
                id: urlWebViewRepeater
                model: typeof urlRotationItems !== "undefined" ? urlRotationItems : []

                WebEngineView {
                    id: webViewDelegate
                    anchors.fill: parent
                    z: 3
                    opacity: (typeof urlRotationManager !== "undefined"
                             && urlRotationManager !== null
                             && urlRotationManager.webViewVisible
                             && urlRotationManager.currentUrl === modelData.url) ? 1.0 : 0.0
                    visible: opacity > 0
                    profile: urlRotationWebProfile
                    url: modelData.url
                    zoomFactor: modelData.zoomFactor || 1.0
                    backgroundColor: "transparent"

                    Behavior on opacity {
                        NumberAnimation { duration: 500; easing.type: Easing.InOutQuad }
                    }

                    Component.onCompleted: {
                        console.log("URL rotation: loaded persistent view for", modelData.url)
                    }

                    // Detect user interaction to pause rotation
                    MouseArea {
                        anchors.fill: parent
                        propagateComposedEvents: true
                        hoverEnabled: true
                        acceptedButtons: Qt.AllButtons

                        onPressed: function(mouse) {
                            if (typeof urlRotationManager !== "undefined" && urlRotationManager !== null) {
                                urlRotationManager.pauseRotation()
                            }
                            mouse.accepted = false
                        }

                        onPositionChanged: function(mouse) {
                            if (typeof urlRotationManager !== "undefined" && urlRotationManager !== null
                                && urlRotationManager.paused) {
                                urlRotationManager.resetInactivityTimer()
                            }
                            mouse.accepted = false
                        }

                        onWheel: function(wheel) {
                            if (typeof urlRotationManager !== "undefined" && urlRotationManager !== null) {
                                urlRotationManager.pauseRotation()
                            }
                            wheel.accepted = false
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
