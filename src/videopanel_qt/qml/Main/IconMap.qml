pragma Singleton
import QtQml
import QtQuick

QtObject {
    // Custom font loader
    property FontLoader fontAwesome: FontLoader {
        source: Qt.resolvedUrl("../../../../fonts/Font-Awesome-6-Free-Solid-900.otf")
        onStatusChanged: {
            if (status === FontLoader.Ready) {
                console.log("Font-Awesome font loaded successfully. Font name:", name)
            } else if (status === FontLoader.Error) {
                console.warn("Failed to load Font-Awesome font from:", source)
            }
        }
    }
    readonly property string family: fontAwesome.status === FontLoader.Ready ? fontAwesome.name : "sans-serif"

    readonly property var iconMap: {
        "mdi:thermometer": "\uf2c9",    // fa-thermometer-half
        "mdi:water-percent": "\uf773",    // fa-water
        "mdi:lightbulb": "\uf0eb",        // fa-lightbulb
        "mdi:motion-sensor": "\uf21e",    // fa-eye
        "mdi:door-open": "\uf52b",        // fa-door-open
        "mdi:door": "\uf52a",             // fa-door-closed
        "mdi:window-open": "\uf40e",      // fa-window-maximize
        "mdi:window-closed": "\uf410",    // fa-window-minimize
        "mdi:garage": "\uf698",           // fa-warehouse
        "mdi:car": "\uf1b9",              // fa-car
        "mdi:weather-sunny": "\uf185",    // fa-sun
        "mdi:weather-cloudy": "\uf0c2",   // fa-cloud
        "mdi:weather-rainy": "\uf740",    // fa-cloud-showers-heavy
        "mdi:home": "\uf015",             // fa-home
        "mdi:power": "\uf0e7",            // fa-bolt
        "mdi:battery": "\uf240",          // fa-battery-full
        "mdi:wifi": "\uf1eb",             // fa-wifi
        "mdi:temperature": "\uf2c9",      // fa-thermometer-half
        "mdi:humidity": "\uf773",         // fa-water
        "mdi:pressure": "\uf0e4",         // fa-tachometer-alt
        "mdi:sun": "\uf185",              // fa-sun
        "mdi:moon": "\uf186",             // fa-moon
        "mdi:opening": "\uf52b"           // fa-door-open
    }

    readonly property var getIcon: function(iconName) {
        if (!iconName) {
            return "\uf111"; // fa-circle
        }

        for (var key in iconMap) {
            if (iconName.startsWith(key)) {
                return iconMap[key];
            }
        }

        if (iconName !== "") {
            console.warn("Failed to find icon: '" + iconName + "'")
        }
        return "\uf111"; // fa-circle
    }
}
