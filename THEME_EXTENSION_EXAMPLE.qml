// Example: How to add a "Sunset" theme to the Theme.qml system
// This demonstrates the ease of extending the new object-based architecture

// Add this to the Theme.qml file alongside darkTheme and lightTheme:

// Sunset Theme Object - warm orange/red colors
property QtObject sunsetTheme: QtObject {
    readonly property color textPrimary: "#FFE4B5"        // Moccasin - warm light text
    readonly property color textSecondary: "#CCFFE4B5"    // Semi-transparent moccasin
    readonly property color valueDefault: '#FFA500'       // Orange - vibrant accent
    readonly property color border: "#40CD853F"           // Soft forest green border
    readonly property color overlayBackground: '#00000000'   // Transparent
    readonly property color topBarBackground: '#85B22222'    // Semi-transparent firebrick
    readonly property color bottomBarBackground: '#A8B22222' // More opaque firebrick
    // Media/progress colors
    readonly property color progressBackground: "#40FFE4B5"  // Soft moccasin background
    readonly property color progressFill: "#FF6347"          // Tomato red fill
}

// Update the mode validation function:
function setTheme(themeName) {
    if (themeName === "dark" || themeName === "light" || themeName === "sunset") {
        mode = themeName
    }
}

// Update the currentTheme property:
readonly property QtObject currentTheme: {
    switch(mode) {
        case "light": return lightTheme
        case "sunset": return sunsetTheme
        default: return darkTheme  // "dark" or any invalid mode
    }
}

// Update the toggle function to cycle through all themes:
function toggleTheme() {
    switch(mode) {
        case "dark": 
            mode = "light"
            break
        case "light": 
            mode = "sunset"
            break
        case "sunset": 
            mode = "dark"
            break
        default: 
            mode = "light"
    }
}

// Alternative: Add specific theme setter functions
function setDarkTheme() { mode = "dark" }
function setLightTheme() { mode = "light" }
function setSunsetTheme() { mode = "sunset" }

// Usage examples in other QML files remain unchanged:
// Text { color: Theme.textPrimary }  // Automatically uses current theme
// Rectangle { color: Theme.topBarBackground }  // Works with any theme

// Direct access to specific theme objects is also possible:
// Text { color: Theme.sunsetTheme.textPrimary }  // Always sunset colors
// Rectangle { color: Theme.darkTheme.border }    // Always dark theme border