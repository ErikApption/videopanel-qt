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
    // Toggle to rotate between media player and weather web view
    property bool showWeather: false

    property string currentVideo: ""
    property bool isFullScreen: visibility === Window.FullScreen
    property string currentPlaylistName: ""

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
        // Start in fullscreen when requested from Python
        if (typeof startFullscreen !== "undefined" && startFullscreen) {
            mainWindow.showFullScreen()
        }
    }

    // Rotate display every 30 seconds
    Timer {
        id: rotationTimer
        interval: 30000
        repeat: true
        running: true
        onTriggered: mainWindow.showWeather = !mainWindow.showWeather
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
        
        if (mainWindow.isFullScreen) {
            console.log("Key pressed in fullscreen mode (" + event.key + "), closing application")
            event.accepted = true
            Qt.quit()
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

    // Mouse area for fullscreen mode - click anywhere to close
    MouseArea {
        anchors.fill: parent
        enabled: mainWindow.isFullScreen
        acceptedButtons: Qt.LeftButton | Qt.RightButton | Qt.MiddleButton
        onClicked: function(mouse) {
            if (mainWindow.isFullScreen) {
                console.log("Mouse clicked in fullscreen mode, closing application")
                Qt.quit()
            }
        }
        // Make sure this doesn't block other mouse interactions when not in fullscreen
        propagateComposedEvents: !mainWindow.isFullScreen
    }

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 0

        // Main display area: rotate between video and weather web view
        Item {
            id: displayStack
            Layout.fillWidth: true
            Layout.fillHeight: true
            Layout.minimumHeight: 300

            // Video player area
            VideoOutput {
                id: videoOutput
                anchors.fill: parent
                visible: !mainWindow.showWeather
                fillMode: VideoOutput.PreserveAspectCrop
                onVisibleChanged: {
                    if (visible) {
                        mediaPlayer.play()
                    } else {
                        mediaPlayer.pause()
                    }
                }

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

            } // Close VideoOutput


            WebEngineView {
                id: windyWeb
                anchors.fill: parent
                visible: mainWindow.showWeather
                url: "https://embed.windy.com/embed.html?type=map&location=coordinates&metricRain=default&metricTemp=default&metricWind=default&zoom=8&overlay=wind&product=ecmwf&level=surface&lat=42.618&lon=-75.454&detailLat=45.471&detailLon=-75.474&detail=true"
                // Keep background dark to match video when loading
                backgroundColor: "#000000"
                // Disable hardware acceleration for ARM Mali GPU compatibility
                settings.accelerated2dCanvasEnabled: false
                settings.webGLEnabled: false
                settings.localContentCanAccessRemoteUrls: true
                settings.allowRunningInsecureContent: true
                settings.dnsPrefetchEnabled: true
                zoomFactor: 2.0
                // Track load failures (e.g., WebGL2 blocked); show a friendly overlay
                property bool loadFailed: false
                onLoadingChanged: function(loadRequest) {
                    if (loadRequest.status === 1) { // LoadFailedStatus
                        console.warn("Windy load failed:", loadRequest.errorString)
                        loadFailed = true
                    } else if (loadRequest.status === 0) { // LoadSucceededStatus
                        loadFailed = false
                    }
                }

                // Refresh map when shown to recover from GPU context loss
                onVisibleChanged: if (visible) reload()

                Rectangle {
                    anchors.fill: parent
                    color: "#CC000000"
                    visible: windyWeb.loadFailed
                    z: 10

                    Column {
                        anchors.centerIn: parent
                        spacing: 8
                        Text {
                            text: "Windy failed to load (WebGL blocked). Retrying…"
                            color: "#FFFFFF"
                            font.pixelSize: Theme.valueSize
                            font.family: Theme.family
                        }
                        Rectangle {
                            radius: 4
                            color: "#444"
                            border.color: "#888"
                            width: retryText.width + 24
                            height: retryText.height + 12
                            MouseArea {
                                anchors.fill: parent
                                onClicked: {
                                    windyWeb.loadFailed = false
                                    windyWeb.reload()
                                }
                            }
                            Text {
                                id: retryText
                                anchors.centerIn: parent
                                text: "Retry"
                                color: "#FFFFFF"
                                font.pixelSize: Theme.uiSize
                                font.family: Theme.family
                            }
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
