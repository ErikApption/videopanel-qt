pragma Singleton
import QtQml
import QtQuick
import ImageColorSampler 1.0

QtObject {
    id: theme

    // Theme mode: "dark" or "light"
    property string mode: "dark"
    
    // Image source for color extraction (set this to extract colors from an image)
    property string colorSourceImage: ""
    property bool colorExtractionDebug: true
    
    // Internal flags
    property bool _useExtractedColors: false
    property color _extractedPrimaryColor: "#cde4ff"
    property color _extractedSecondaryColor: "#9bbfe6"
    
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

    // Font Awesome icon font loader
    property FontLoader fontAwesome: FontLoader {
        source: Qt.resolvedUrl("../../../../fonts/Font-Awesome-6-Free-Solid-900.otf")
        onStatusChanged: {
            if (status === FontLoader.Ready) {
                console.log("Font Awesome loaded successfully. Font name:", name)
            } else if (status === FontLoader.Error) {
                console.warn("Failed to load Font Awesome from:", source)
            }
        }
    }

    // Fonts (shared across all themes)
    property string family: montserratFont.status === FontLoader.Ready ? montserratFont.name : "Montserrat"
    property string iconFamily: fontAwesome.status === FontLoader.Ready ? fontAwesome.name : "Font Awesome 6 Free"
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
        readonly property color valueDefault: _useExtractedColors ? _extractedPrimaryColor : '#cde4ff'
        readonly property color valueSecondary: _useExtractedColors ? _extractedSecondaryColor : '#9bbfe6'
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
        readonly property color valueDefault: _useExtractedColors ? Qt.darker(_extractedPrimaryColor, 1.5) : '#1a3557'
        readonly property color valueSecondary: _useExtractedColors ? Qt.darker(_extractedSecondaryColor, 1.5) : '#285081'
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
    readonly property color valueSecondary: currentTheme.valueSecondary
    readonly property color border: currentTheme.border
    readonly property color overlayBackground: currentTheme.overlayBackground
    readonly property color topBarBackground: currentTheme.topBarBackground
    readonly property color bottomBarBackground: currentTheme.bottomBarBackground
    readonly property color progressBackground: currentTheme.progressBackground
    readonly property color progressFill: currentTheme.progressFill

    // Palette API (derived from current theme or extracted colors)
    readonly property color palettePrimary: valueDefault
    readonly property color paletteSecondary: valueSecondary
    readonly property color paletteBright: Qt.lighter(palettePrimary, 1.5)
    readonly property color paletteDim: Qt.darker(palettePrimary, 1.3)

    // Helper functions to create variants harmonized with the active palette
    function paletteLight(factor) {
        var f = (factor === undefined || factor === null) ? 1.3 : factor;
        return Qt.lighter(palettePrimary, f);
    }
    function paletteDark(factor) {
        var f = (factor === undefined || factor === null) ? 1.2 : factor;
        return Qt.darker(palettePrimary, f);
    }
    function paletteWarning() {
        // Slightly brighter in dark mode; darker in light mode for contrast
        return mode === "light" ? Qt.darker(palettePrimary, 1.7) : Qt.lighter(palettePrimary, 1.2);
    }
    function paletteSuccess() {
        // Use secondary as a base and adjust per theme
        return mode === "light" ? Qt.darker(paletteSecondary, 1.6) : Qt.lighter(paletteSecondary, 1.2);
    }
    function paletteMuted() {
        return Qt.darker(paletteSecondary, 1.8);
    }
    
    // Image color sampler for dynamic color extraction
    property ImageColorSampler imageSampler: ImageColorSampler {
        image_source: theme.colorSourceImage

        // Keep theme colors in sync with sampler output.
        onColor_extracted: function(primaryColor) {
            if (theme.colorExtractionDebug) {
                console.log("[Theme] color_extracted source=", theme.colorSourceImage,
                            "color=", primaryColor)
            }
            if (!primaryColor || primaryColor === "") {
                _useExtractedColors = false
                return
            }
            _extractedPrimaryColor = Qt.lighter(primaryColor, 1.5)
            _extractedSecondaryColor = primaryColor
            _useExtractedColors = true
        }

        Component.onCompleted: {
            // If a source was set before sampler creation, process it now.
            if (theme.colorSourceImage !== "" && extract_now) {
                if (theme.colorExtractionDebug) {
                    console.log("[Theme] Sampler completed; extracting existing source:", theme.colorSourceImage)
                }
                extract_now(theme.colorSourceImage)
            }
        }
    }

    function _requestColorExtraction(imagePath) {
        if (!imageSampler) {
            if (colorExtractionDebug) {
                console.warn("[Theme] imageSampler missing; cannot extract", imagePath)
            }
            return
        }

        if (colorExtractionDebug) {
            console.log("[Theme] Requesting extraction source=", imagePath)
        }

        // Explicit call path is more robust than relying on property binding timing.
        if (imageSampler.extract_now) {
            imageSampler.extract_now(imagePath)
            return
        }

        imageSampler.image_source = imagePath
        if (imageSampler.refresh) {
            imageSampler.refresh()
        }
    }
    
    // Function to set the image source for color extraction
    function extractColorsFromImage(imagePath) {
        if (!imagePath || imagePath === "") {
            if (colorExtractionDebug) {
                console.warn("[Theme] extractColorsFromImage called with empty path")
            }
            resetToDefaultColors()
            return
        }

        if (colorExtractionDebug) {
            console.log("[Theme] extractColorsFromImage called:", imagePath)
        }

        if (colorSourceImage === imagePath && imageSampler && imageSampler.refresh) {
            _requestColorExtraction(imagePath)
            return
        }

        colorSourceImage = imagePath
        _requestColorExtraction(imagePath)
    }
    
    // Function to reset to default colors
    function resetToDefaultColors() {
        colorSourceImage = ""
        _useExtractedColors = false
    }
}
