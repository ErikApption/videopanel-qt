pragma Singleton
import QtQml
import QtQuick

QtObject {
    id: theme

    // Theme mode: "dark" or "light"
    property string mode: "dark"
    
    // Function to toggle between themes
    function toggleTheme() {
        mode = (mode === "dark") ? "light" : "dark"
    }
    
    // Function to set specific theme
    function setTheme(themeName) {
        if (themeName === "dark" || themeName === "light") {
            mode = themeName
        }
    }

    // Custom font loader
    property FontLoader montserratFont: FontLoader {
        source: Qt.resolvedUrl("../../../../fonts/Montserrat-VariableFont_wght.ttf")
        onStatusChanged: {
            if (status === FontLoader.Ready) {
                console.log("Montserrat font loaded successfully. Font name:", name)
            } else if (status === FontLoader.Error) {
                console.warn("Failed to load Montserrat font from:", source)
            }
        }
    }

    // Fonts (shared across all themes)
    property string family: montserratFont.status === FontLoader.Ready ? montserratFont.name : "Montserrat"
    property int fontWeight: Font.Normal // 400 weight
    // Variable font axes for weight control
    property var fontVariableAxes: {"wght": 400}
    property var fontVariableAxesBold: {"wght": 500}
    property var fontVariableAxesLight: {"wght": 300}
    // Base sizes (at 1920x1080)
    property real baseTitleSize: 22
    property real baseValueSize: 32
    property real baseUiSize: 18
    // Scale factor (set from Main.qml based on window size)
    property real scale: 1.0
    // Derived sizes
    property int titleSize: Math.max(10, Math.round(baseTitleSize * scale))
    property int valueSize: Math.max(12, Math.round(baseValueSize * scale))
    property int uiSize: Math.max(10, Math.round(baseUiSize * scale))
    property bool defaultBold: false

    // Dark Theme Object
    property QtObject darkTheme: QtObject {
        readonly property color textPrimary: "#FFFFFF"
        readonly property color textSecondary: "#CCFFFFFF"
        readonly property color valueDefault: '#cde4ff'
        readonly property color border: "#00555555"
        readonly property color overlayBackground: '#00000000'
        readonly property color topBarBackground: '#85000000'
        readonly property color bottomBarBackground: '#a8000000'
        // Media/progress colors
        readonly property color progressBackground: "#40FFFFFF"
        readonly property color progressFill: "#FFFFFF"
    }

    // Light Theme Object
    property QtObject lightTheme: QtObject {
        readonly property color textPrimary: "#000000"
        readonly property color textSecondary: "#CC000000"
        readonly property color valueDefault: '#1a3557'
        readonly property color border: "#40CCCCCC"
        readonly property color overlayBackground: '#00FFFFFF'
        readonly property color topBarBackground: '#85FFFFFF'
        readonly property color bottomBarBackground: '#a8FFFFFF'
        // Media/progress colors
        readonly property color progressBackground: "#40000000"
        readonly property color progressFill: "#000000"
    }

    // Current active theme object
    readonly property QtObject currentTheme: mode === "dark" ? darkTheme : lightTheme

    // Convenience properties that delegate to the current theme
    readonly property color textPrimary: currentTheme.textPrimary
    readonly property color textSecondary: currentTheme.textSecondary
    readonly property color valueDefault: currentTheme.valueDefault
    readonly property color border: currentTheme.border
    readonly property color overlayBackground: currentTheme.overlayBackground
    readonly property color topBarBackground: currentTheme.topBarBackground
    readonly property color bottomBarBackground: currentTheme.bottomBarBackground
    readonly property color progressBackground: currentTheme.progressBackground
    readonly property color progressFill: currentTheme.progressFill
}
