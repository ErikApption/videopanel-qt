import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Qt5Compat.GraphicalEffects
import Main 1.0

Rectangle {
    id: entityContainer
    
    // Public properties for the component
    property string entityId: ""  // Home Assistant entity ID
    property string entityTitle: "..."
    property string entityValue: "..."
    property string entityIcon: ""  // Home Assistant icon (e.g., "mdi:music")
    property string entityPicture: ""  // Home Assistant entity_picture URL (album art)
    property color backgroundColor: Theme.overlayBackground
    property color titleColor: Theme.textPrimary
    property color channelColor: "#FFFFFF"  // White for channel
    property color artistColor: "#FF5555"  // Red for artist (overridden by image colors)
    property color songColor: Theme.valueDefault  // Default value color for song (overridden by image colors)
    
    // Internal properties for derived colors from entityPicture
    property color _derivedArtistColor: artistColor
    property color _derivedSongColor: songColor
    property bool _useImageColors: true  // Enable automatic color extraction
    
    property color borderColor: Theme.border
    property real borderWidth: 1
    property real cornerRadius: 8
    property real titleFontSize: Theme.titleSize
    property real channelFontSize: Theme.valueSize * 0.9
    property real artistFontSize: Theme.valueSize * 0.8
    property real songFontSize: Theme.valueSize * 0.8
    property bool titleBold: false
    property bool channelBold: false
    property bool artistBold: true
    property bool songBold: true
    property real spacing: 0
    property real padding: 12
    
    // Parsed media components
    property string parsedChannel: ""
    property string parsedArtist: ""
    property string parsedSong: ""
    
    // Size properties
    implicitHeight: calculateHeight()
    
    // Visual styling
    color: backgroundColor
    border.color: borderColor
    border.width: borderWidth
    radius: cornerRadius
    
    // React to Python-driven updates via bound properties
    onEntityValueChanged: parseMediaValue()
    onEntityPictureChanged: extractColorsFromImage()
    
    Component.onCompleted: {
        parseMediaValue()
        extractColorsFromImage()
    }
    
    // Calculate height based on visible elements
    function calculateHeight() {
        var height = padding * 2;
        if (titleText.visible) height += titleText.implicitHeight + spacing;
        if (channelText.visible) height += channelText.implicitHeight + spacing;
        if (artistText.visible) height += artistText.implicitHeight + spacing;
        if (songText.visible) height += songText.implicitHeight;            
        var imageSize = 64;
        if (entityImage.visible) imageSize = entityImage.implicitHeight;
        return Math.max(height, imageSize + padding * 2);
    }
    
    // Parse media value in format: <channel>: <artist> - <song>
    // Also handles variations like just "<artist> - <song>" or plain text
    function parseMediaValue() {
        parsedChannel = "";
        parsedArtist = "";
        parsedSong = "";
        
        if (!entityValue || entityValue === "..." || entityValue === "") {
            return;
        }
        
        var value = entityValue;
        
        // Check for channel format: "Channel: rest"
        var colonIndex = value.indexOf(": ");
        if (colonIndex > 0) {
            parsedChannel = value.substring(0, colonIndex).trim();
            value = value.substring(colonIndex + 2).trim();
        }
        
        // Check for artist - song format
        var dashIndex = value.indexOf(" - ");
        if (dashIndex > 0) {
            parsedArtist = value.substring(0, dashIndex).trim();
            parsedSong = value.substring(dashIndex + 3).trim();
        } else {
            // No dash found, treat entire remaining value as song
            parsedSong = value.trim();
        }
    }
    
    // Extract dominant colors from entity picture
    function extractColorsFromImage() {
        if (!_useImageColors || !entityPicture || entityPicture === "") {
            // Reset to default colors when no image
            _derivedArtistColor = artistColor;
            _derivedSongColor = songColor;
            return;
        }
        
        // Wait for image to load, then extract colors
        if (entityImage.status === Image.Ready) {
            // Request canvas to sample the image
            colorSampler.requestPaint();
        }
    }
    
    // Hidden canvas for color sampling
    Canvas {
        id: colorSampler
        width: 32
        height: 32
        visible: false
        
        property var sampledColors: []
        property bool imageLoaded: false
        
        onPaint: {
            if (!entityPicture || entityPicture === "" || entityImage.status !== Image.Ready) {
                return;
            }
            
            var ctx = getContext("2d");
            if (!ctx) {
                console.warn("Failed to get 2D context");
                return;
            }
            
            // Clear canvas
            ctx.clearRect(0, 0, width, height);
            
            // Load and draw the image using the source URL
            if (isImageLoaded(entityPicture)) {
                console.log("Drawing image to canvas:", entityPicture);
                ctx.drawImage(entityPicture, 0, 0, width, height);
            } else {
                console.log("Image not loaded yet, loading:", entityPicture);
                loadImage(entityPicture);
                return;
            }
            
            // Sample multiple points from the image to find dominant color
            var samplePoints = [
                {x: 8, y: 8},   // Top-left quadrant
                {x: 24, y: 8},  // Top-right quadrant
                {x: 16, y: 16}, // Center
                {x: 8, y: 24},  // Bottom-left quadrant
                {x: 24, y: 24}  // Bottom-right quadrant
            ];
            
            var colorCounts = {};
            var totalSamples = 0;
            
            // Sample pixels at each point
            for (var i = 0; i < samplePoints.length; i++) {
                var imageData = ctx.getImageData(samplePoints[i].x, samplePoints[i].y, 1, 1);
                var data = imageData.data;
                
                var r = data[0];
                var g = data[1];
                var b = data[2];
                var a = data[3];
                
                console.log("Sample", i, "RGB:", r, g, b, "Alpha:", a);
                
                // Skip fully transparent or very dark pixels (likely backgrounds)
                if (a < 50 || (r < 30 && g < 30 && b < 30)) {
                    console.log("  Skipped (transparent or too dark)");
                    continue;
                }
                
                // Quantize to nearest major color family for grouping
                var colorKey = quantizeColor(r, g, b);
                if (colorKey) {
                    console.log("  Quantized to:", colorKey);
                    colorCounts[colorKey] = (colorCounts[colorKey] || 0) + 1;
                    totalSamples++;
                } else {
                    console.log("  Skipped (low saturation)");
                }
            }
            
            console.log("Total samples:", totalSamples, "Color counts:", JSON.stringify(colorCounts));
            
            // Find the most common color
            var dominantColor = null;
            var maxCount = 0;
            for (var key in colorCounts) {
                if (colorCounts[key] > maxCount) {
                    maxCount = colorCounts[key];
                    dominantColor = key;
                }
            }
            
            // If we found a dominant color, use it; otherwise fall back to hash-based selection
            var primaryColor;
            if (dominantColor && totalSamples > 0) {
                primaryColor = dominantColor;
                console.log("Extracted dominant color from image:", primaryColor);
            } else {
                // Fallback to hash-based selection
                var primaryColors = [
                    "#FF6B6B", "#4ECDC4", "#45B7D1", "#FFA07A", "#98D8C8",
                    "#F7DC6F", "#BB8FCE", "#85C1E2", "#F8B739", "#EC7063"
                ];
                var hash = 0;
                for (var j = 0; j < entityPicture.length; j++) {
                    hash = entityPicture.charCodeAt(j) + ((hash << 5) - hash);
                }
                primaryColor = primaryColors[Math.abs(hash) % primaryColors.length];
                console.log("Using fallback color:", primaryColor);
            }
            
            // Create two shades of the primary color
            _derivedArtistColor = Qt.lighter(primaryColor, 1.2);
            _derivedSongColor = Qt.darker(primaryColor, 1.15);
        }
        
        // Helper function to quantize RGB values to nearest color family
        function quantizeColor(r, g, b) {
            // Calculate which channel is dominant
            var max = Math.max(r, g, b);
            var min = Math.min(r, g, b);
            var diff = max - min;
            
            // If it's grayscale or very low saturation, skip it
            if (diff < 20) {
                return null;
            }
            
            // Determine the hue category and return appropriate color
            if (r >= g && r >= b) {
                // Red-ish family (red is dominant or equal highest)
                if (g > b + 20) {
                    return "#FF9966"; // Orange (red + green)
                } else if (b > g + 20) {
                    return "#FF6699"; // Magenta (red + blue)
                } else {
                    return "#FF6666"; // Red
                }
            } else if (g >= r && g >= b) {
                // Green-ish family (green is dominant)
                if (r > b + 20) {
                    return "#CCCC66"; // Yellow-green
                } else if (b > r + 20) {
                    return "#66CCAA"; // Cyan-green (teal)
                } else {
                    return "#66CC66"; // Green
                }
            } else if (b >= r && b >= g) {
                // Blue-ish family (blue is dominant)
                if (r > g + 20) {
                    return "#9966FF"; // Purple (blue + red)
                } else if (g > r + 20) {
                    return "#66AACC"; // Cyan (blue + green)
                } else {
                    return "#6699FF"; // Blue
                }
            }
            
            // Should not reach here, but fallback
            return "#999999";
        }
        
        // Handle when canvas loads the image
        onImageLoaded: {
            imageLoaded = true;
            requestPaint();
        }
    }
    
    // Layout for image and text content
    RowLayout {
        anchors.fill: parent
        anchors.margins: padding
        spacing: 8
        
        // Entity picture image (album art, if available)
        Image {
            id: entityImage
            visible: entityPicture !== ""
            source: entityPicture
            fillMode: Image.PreserveAspectFit
            asynchronous: true
            
            Layout.preferredWidth: visible ? entityContainer.height * 0.8 : 0
            Layout.preferredHeight: visible ? entityContainer.height * 0.8 : 0
            Layout.alignment: Qt.AlignVCenter
            
            // Clip to rounded corners
            layer.enabled: cornerRadius > 0
            layer.effect: OpacityMask {
                maskSource: Item {
                    width: entityImage.width
                    height: entityImage.height
                    Rectangle {
                        anchors.fill: parent
                        radius: cornerRadius
                    }
                }
            }
            
            // Handle loading events
            onStatusChanged: {
                if (status === Image.Error) {
                    console.warn("Failed to load entity picture:", entityPicture)
                } else if (status === Image.Ready) {
                    // Extract colors when image loads
                    extractColorsFromImage()
                }
            }
        }
       
        // Title and media info column
        ColumnLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            Layout.alignment: Qt.AlignVCenter
            spacing: entityContainer.spacing
            
            // Title text (optional, e.g., "Now Playing")
            Text {
                id: titleText
                text: entityTitle
                color: titleColor
                font.pixelSize: titleFontSize
                font.bold: titleBold
                font.family: Theme.family
                font.variableAxes: titleBold ? Theme.fontVariableAxesBold : Theme.fontVariableAxes
                
                visible: entityTitle !== "" && entityTitle !== "..."
                Layout.fillWidth: true
                Layout.preferredHeight: visible ? implicitHeight : 0
                horizontalAlignment: Text.AlignLeft
                   
                wrapMode: Text.WordWrap
                elide: Text.ElideRight
            }
            
            // Channel text
            Text {
                id: channelText
                text: parsedChannel
                color: channelColor
                font.pixelSize: channelFontSize
                font.bold: channelBold
                font.family: Theme.family
                font.variableAxes: channelBold ? Theme.fontVariableAxesBold : Theme.fontVariableAxes
                
                visible: parsedChannel !== ""
                Layout.fillWidth: true
                Layout.preferredHeight: visible ? implicitHeight : 0
                horizontalAlignment: Text.AlignLeft
                
                wrapMode: Text.WordWrap
                elide: Text.ElideRight
            }
            
            // Artist text
            Text {
                id: artistText
                text: parsedArtist
                color: entityPicture !== "" ? _derivedArtistColor : artistColor
                font.pixelSize: artistFontSize
                font.bold: artistBold
                font.family: Theme.family
                font.variableAxes: artistBold ? Theme.fontVariableAxesBold : Theme.fontVariableAxes
                
                visible: parsedArtist !== ""
                Layout.fillWidth: true
                Layout.preferredHeight: visible ? implicitHeight : 0
                horizontalAlignment: Text.AlignLeft
                
                wrapMode: Text.WordWrap
                elide: Text.ElideRight
            }
            
            // Song text
            Text {
                id: songText
                text: parsedSong
                color: entityPicture !== "" ? _derivedSongColor : songColor
                font.pixelSize: songFontSize
                font.bold: songBold
                font.family: Theme.family
                font.variableAxes: songBold ? Theme.fontVariableAxesBold : Theme.fontVariableAxes
                
                visible: parsedSong !== ""
                Layout.fillWidth: true
                Layout.preferredHeight: visible ? implicitHeight : 0
                horizontalAlignment: Text.AlignLeft
                
                wrapMode: Text.WordWrap
                elide: Text.ElideRight
            }
            
            // Spacer to push content to top when no title
            Item {
                Layout.fillHeight: true
                visible: !titleText.visible
            }
        }
    }
    
    // Smooth opacity transitions
    Behavior on opacity {
        NumberAnimation {
            duration: 150
            easing.type: Easing.OutQuad
        }
    }
    
    // Smooth color transitions
    Behavior on channelColor {
        ColorAnimation {
            duration: 300
            easing.type: Easing.OutQuad
        }
    }
    
    Behavior on _derivedArtistColor {
        ColorAnimation {
            duration: 300
            easing.type: Easing.OutQuad
        }
    }
    
    Behavior on _derivedSongColor {
        ColorAnimation {
            duration: 300
            easing.type: Easing.OutQuad
        }
    }
    
    // Function to update entity data (can be called from Python or other QML)
    function updateEntity(title, value) {
        entityTitle = title || entityTitle
        entityValue = value || entityValue
    }
    
    // Function to set custom styling
    function setStyle(titleColor, channelColor, artistColor, songColor, bgColor, borderColor) {
        if (titleColor !== undefined) entityContainer.titleColor = titleColor
        if (channelColor !== undefined) entityContainer.channelColor = channelColor
        if (artistColor !== undefined) entityContainer.artistColor = artistColor
        if (songColor !== undefined) entityContainer.songColor = songColor
        if (bgColor !== undefined) entityContainer.backgroundColor = bgColor
        if (borderColor !== undefined) entityContainer.borderColor = borderColor
    }
}
