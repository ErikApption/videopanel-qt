import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtWebEngine
import Main 1.0

Item {
    id: root
    anchors.fill: parent

    // Emitted (window coordinates) when the mouse moves over a read-only page
    signal mouseMoved(real x, real y)

    readonly property bool interactive: typeof urlRotationManager !== "undefined"
             && urlRotationManager !== null && urlRotationManager.interactive
    readonly property real tabBarHeight: 48
    property string activeTitle: ""

    // Persistent profile preserves cookies/localStorage across sessions
    WebEngineProfile {
        id: urlRotationWebProfile
        storageName: typeof urlRotationProfile !== "undefined" ? urlRotationProfile : "videopanel"
        offTheRecord: false  // Persist data to disk
        httpCacheType: WebEngineProfile.DiskHttpCache
    }

    // One persistent WebEngineView per URL item — pages stay loaded in memory
    // and are shown/hidden by toggling visibility (no re-rendering on rotation)
    Repeater {
        id: urlWebViewRepeater
        model: typeof urlRotationItems !== "undefined" ? urlRotationItems : []

        WebEngineView {
            id: webViewDelegate
            anchors.fill: parent
            anchors.topMargin: shown && root.interactive ? root.tabBarHeight : 0
            z: 3
            readonly property bool shown: typeof urlRotationManager !== "undefined"
                     && urlRotationManager !== null
                     && urlRotationManager.webViewVisible
                     && urlRotationManager.currentUrl === modelData.url
            // Qt Quick treats opacity 0 as "not visible", and WebEngine then reports the page as
            // hidden. Pages (e.g. Home Assistant dashboards) refresh themselves when they become
            // visible again. Keep a practically invisible, non-zero opacity so the page stays
            // "visible" to Chromium while off screen, and disable input while hidden.
            opacity: shown ? 1.0 : 0.004
            // Pages are read-only (no mouse/keyboard input) unless the user chose "Interact"
            enabled: shown && root.interactive
            Binding {
                target: root
                property: "activeTitle"
                value: webViewDelegate.title || modelData.url
                when: webViewDelegate.shown
            }
            profile: urlRotationWebProfile
            // Home Assistant pages get a transparent background (so the video shows through)
            property var transparentBackgroundScript: {
                if (!modelData.homeAssistant)
                    return null
                var script = WebEngine.script()
                script.name = "OverridePrimaryBackground"
                script.injectionPoint = WebEngineScript.DocumentReady
                script.worldId = WebEngineScript.MainWorld
                script.sourceUrl = Qt.resolvedUrl("transparent_background.js")
                return script
            }
            // Optional Tampermonkey-style user script from the layout's TMScript option
            property var userScript: {
                if (!modelData.tmScriptSource)
                    return null
                var script = WebEngine.script()
                script.name = "TMScript " + modelData.tmScriptName
                script.injectionPoint = WebEngineScript[modelData.tmScriptInjectionPoint]
                script.worldId = WebEngineScript.MainWorld
                script.sourceCode = modelData.tmScriptSource
                return script
            }
            userScripts.collection: {
                var list = []
                if (transparentBackgroundScript) list.push(transparentBackgroundScript)
                if (userScript) list.push(userScript)
                return list
            }
            url: modelData.url
            zoomFactor: modelData.zoomFactor || 1.0
            backgroundColor: modelData.homeAssistant ? "transparent" : "white"

            Behavior on opacity {
                NumberAnimation { duration: 500; easing.type: Easing.InOutQuad }
            }

            Component.onCompleted: {
                console.log("URL rotation: loaded persistent view for", modelData.url)
            }
            // Log every real page load; after the first one, further loads mean a reload happened
            onLoadingChanged: function(loadRequest) {
                if (loadRequest.status === WebEngineView.LoadStartedStatus)
                    console.log("URL rotation: page load started for", modelData.url)
            }

            // Periodically reload the page to keep dashboards/content fresh.
            // Disabled when RefreshSeconds is unset or <= 0.
            Timer {
                id: refreshTimer
                interval: (modelData.refreshSeconds || 0) * 1000
                running: interval > 0
                repeat: true
                triggeredOnStart: false
                onTriggered: {
                    console.log("URL rotation: refreshing", modelData.url)
                    webViewDelegate.reload()
                }
            }
        }
    }

    // Swallows mouse input over a read-only page and reports movement so the menu can open
    MouseArea {
        anchors.fill: parent
        z: 4
        visible: typeof urlRotationManager !== "undefined" && urlRotationManager !== null
                 && urlRotationManager.webViewVisible && !root.interactive
        hoverEnabled: true
        acceptedButtons: Qt.AllButtons
        onPositionChanged: function(mouse) {
            var p = mapToItem(null, mouse.x, mouse.y)
            root.mouseMoved(p.x, p.y)
        }
        onWheel: function(wheel) { wheel.accepted = true }
    }

    // Tab holding the page while interacting; the close button returns to read-only rotation
    Rectangle {
        id: tabStrip
        visible: root.interactive
        z: 5
        anchors.top: parent.top
        anchors.left: parent.left
        anchors.right: parent.right
        height: root.tabBarHeight
        color: Theme.topBarBackground

        TabBar {
            id: tabBar
            anchors.left: parent.left
            anchors.top: parent.top
            anchors.bottom: parent.bottom
            width: Math.min(parent.width, 480)
            background: Rectangle { color: "transparent" }

            TabButton {
                id: pageTab
                checked: true
                implicitHeight: root.tabBarHeight
                background: Rectangle {
                    color: Theme.bottomBarBackground
                    border.color: Theme.border
                    border.width: 1
                }
                contentItem: RowLayout {
                    spacing: 8
                    Text {
                        Layout.fillWidth: true
                        Layout.leftMargin: 12
                        text: root.activeTitle
                        elide: Text.ElideRight
                        color: Theme.textPrimary
                        font.family: Theme.family
                        font.pixelSize: 18
                        verticalAlignment: Text.AlignVCenter
                    }
                    ToolButton {
                        id: closeTabButton
                        text: "\u2715"
                        Layout.rightMargin: 4
                        onClicked: urlRotationManager.endInteraction()
                        contentItem: Text {
                            text: closeTabButton.text
                            color: Theme.textPrimary
                            font.pixelSize: 18
                            horizontalAlignment: Text.AlignHCenter
                            verticalAlignment: Text.AlignVCenter
                        }
                        background: Rectangle {
                            radius: 4
                            color: closeTabButton.hovered ? "#40FFFFFF" : "transparent"
                        }
                    }
                }
            }
        }
    }
}
