import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Window {
    width: 300
    height: 200
    visible: true
    title: "Hello World"

    // Custom font loader
    property FontLoader montserratFont: FontLoader {
        source: Qt.resolvedUrl("../fonts/Montserrat-VariableFont_wght.ttf")
    }

    readonly property list<string> texts: ["Hallo Welt", "Hei maailma",
                                           "Hola Mundo", "Привет мир"]

    function setText() {
        var i = Math.round(Math.random() * 3)
        text.text = texts[i]
    }

    ColumnLayout {
        anchors.fill:  parent

        Text {
            id: text
            text: "Hello World"
            font.family: montserratFont.status === FontLoader.Ready ? montserratFont.name : "Montserrat"
            font.variableAxes: {"wght": 400}
            Layout.alignment: Qt.AlignHCenter
        }
        Button {
            text: "Click me"
            font.family: montserratFont.status === FontLoader.Ready ? montserratFont.name : "Montserrat"
            font.variableAxes: {"wght": 400}
            Layout.alignment: Qt.AlignHCenter
            onClicked:  setText()
        }
    }
}