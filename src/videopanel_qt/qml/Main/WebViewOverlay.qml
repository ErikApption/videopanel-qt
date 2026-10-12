import QtQuick
import QtWebEngine
import Main 1.0

Item {
    id: root
    anchors.fill: parent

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
