pragma Singleton
import QtQml
import QtQuick

QtObject {
    id: theme

    // Fonts
    property string family: "Arial"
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

    // Colors
    property color textPrimary: "#FFFFFF"
    property color textSecondary: "#CCFFFFFF"
    property color valueDefault: '#98c6fa'
    property color border: "#00555555"
    property color overlayBackground: '#00000000'
    property color topBarBackground: '#85000000'
    property color bottomBarBackground: '#a8000000'
    // Media/progress colors
    property color progressBackground: "#40FFFFFF"
    property color progressFill: "#FFFFFF"
}
