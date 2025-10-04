pragma Singleton
import QtQml
import QtQuick

QtObject {
    id: theme

    // Fonts
    property string family: "Arial"
    property int titleSize: 18
    property int valueSize: 24
    property int uiSize: 12
    property bool defaultBold: false

    // Colors
    property color textPrimary: "#FFFFFF"
    property color textSecondary: "#CCFFFFFF"
    property color valueDefault: "#4A9EFF"
    property color border: "#00555555"
    property color overlayBackground: '#00ac0909'
    // Media/progress colors
    property color progressBackground: "#40FFFFFF"
    property color progressFill: "#FFFFFF"
}
