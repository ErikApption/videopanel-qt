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
    // Bridge the global context property to avoid name collision in child components
    property var rootBrowserLauncher: (typeof browserLauncher !== "undefined" ? browserLauncher : null)
    
    // Mouse tracking for overlay auto-hide
    property bool barsVisible: true
    property point lastMousePos: Qt.point(0, 0)
    property real mouseMovementThreshold: 10
    property bool mouseInitialized: false
    property bool startupGracePeriod: true

    // Custom font loader for the main window
    // Font is loaded from Python via QFontDatabase.addApplicationFont() for reliability.
    // The family name is exposed as the "loadedFontFamily" context property.

    // Global font configuration
    property alias globalFontConfig: fontConfig
    QtObject {
        id: fontConfig
        property string family: (typeof loadedFontFamily !== "undefined" && loadedFontFamily !== "") ? loadedFontFamily : "League Spartan"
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

    // Keyboard shortcuts component
    KeyboardShortcuts {
        mainWindow: mainWindow
        mediaPlayer: mediaPlayer
        onThemeToggled: debugOverlay.showToast()
    }

    // Timer to update time display during playback
    Timer {
        id: timeUpdateTimer
        interval: 1000  // Update every second
        running: mediaPlayer.playbackState === MediaPlayer.PlayingState
        repeat: true
        onTriggered: {}
    }

    // Pause video while a non-Home-Assistant rotation page covers it; resume afterwards
    Connections {
        target: typeof urlRotationManager !== "undefined" ? urlRotationManager : null
        property bool pausedByRotation: false
        function onPauseVideoChanged() {
            if (urlRotationManager.pauseVideo) {
                if (mediaPlayer.playbackState === MediaPlayer.PlayingState) {
                    pausedByRotation = true
                    mediaPlayer.pause()
                }
            } else if (pausedByRotation) {
                pausedByRotation = false
                if (mediaPlayer.playbackState === MediaPlayer.PausedState) {
                    mediaPlayer.play()
                }
            }
        }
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
            var restoreTimer = Qt.createQmlObject("import QtQuick; Timer { interval: 300; running: true; repeat: false }", mainWindow)
            restoreTimer.onTriggered.connect(function() {
                console.log("Performing window restoration")
                mainWindow.visibility = Window.Maximized
                mainWindow.requestActivate()
                mainWindow.isBrowserMinimized = false
                
                if (mainWindow.pausedPlaybackState === "playing") {
                    console.log("Resuming video playback")
                    mediaPlayer.play()
                }
                
                restoreTimer.destroy()
            })
        }
    }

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
        // Longer over a web page so there is time to reach the menu buttons
        interval: mainWindow.pageShown ? 5000 : 1000
        running: false
        repeat: false
        onTriggered: {
            if (centerButtons.hovered) {
                restart()
            } else if (!mainWindow.barsVisible) {
                console.log("Mouse inactive, showing bars")
                mainWindow.barsVisible = true
            }
        }
    }
    
    // Hide the bars (showing the center menu) after significant mouse movement in fullscreen
    readonly property bool pageShown: typeof urlRotationManager !== "undefined"
            && urlRotationManager !== null && urlRotationManager.webViewVisible
    function handleMouseMove(x, y) {
        if (!isFullScreen && !pageShown) return
        if (!mouseInitialized) {
            mouseInitialized = true
            lastMousePos = Qt.point(x, y)
            return
        }
        var dx = Math.abs(x - lastMousePos.x)
        var dy = Math.abs(y - lastMousePos.y)
        if (Math.sqrt(dx * dx + dy * dy) > mouseMovementThreshold) {
            if (barsVisible) {
                console.log("Significant mouse movement, hiding bars")
                barsVisible = false
            }
            mouseInactivityTimer.restart()
        }
        lastMousePos = Qt.point(x, y)
    }

    // Global mouse area to track movement
    MouseArea {
        id: mouseTracker
        anchors.fill: parent
        z: 0
        hoverEnabled: true
        propagateComposedEvents: true
        
        onPositionChanged: function(mouse) {
            mainWindow.handleMouseMove(mouse.x, mouse.y)
        }
        onClicked: function(mouse) {
            mouse.accepted = false
        }
    }

    MediaPlayer {
        id: mediaPlayer
        objectName: "mediaPlayer"
        source: currentVideo
        videoOutput: videoOutput
        audioOutput: AudioOutput {
            id: audioOutput
            muted: true
        }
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

            // Top overlay bar
            TopOverlayBar {
                debug: mainWindow.debug
                mediaPlayer: mediaPlayer
                startupGracePeriod: mainWindow.startupGracePeriod
                barsVisible: mainWindow.barsVisible
            }

            // Bottom overlay bar
            BottomOverlayBar {
                debug: mainWindow.debug
                mediaPlayer: mediaPlayer
                startupGracePeriod: mainWindow.startupGracePeriod
                barsVisible: mainWindow.barsVisible
            }

            // Center buttons (Open Browser and Close Application)
            CenterButtons {
                id: centerButtons
                anchors.centerIn: parent
                mainWindow: mainWindow
                mediaPlayer: mediaPlayer
                browserLauncher: rootBrowserLauncher
            }

            // URL Rotation WebEngineView overlay
            WebViewOverlay {
                onMouseMoved: function(x, y) { mainWindow.handleMouseMove(x, y) }
            }
        }

        // Status information
        Text {
            text: "Status: " + getStatusText() + " | Source: " + mediaPlayer.source
            Layout.alignment: Qt.AlignHCenter
            wrapMode: Text.WordWrap
            Layout.fillWidth: true
            visible: !mainWindow.isFullScreen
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
        color: "#80000000"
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
            onTriggered: exitHint.visible = false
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
    }

    // Debug overlay (video name, theme indicator, toast)
    DebugOverlay {
        id: debugOverlay
        anchors.fill: parent
        debug: mainWindow.debug
        mediaPlayer: mediaPlayer
        globalFontConfig: mainWindow.globalFontConfig
    }
}
