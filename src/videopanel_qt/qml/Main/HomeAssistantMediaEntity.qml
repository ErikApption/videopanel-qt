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
    property bool _colorsExtracted: false  // Track when color extraction is complete
    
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
    onEntityPictureChanged: {
        if (_useImageColors && entityPicture !== "") {
            colorSampler.imageSource = entityPicture;
            _colorsExtracted = false;  // Reset when new image loads
        } else {
            // Reset to default colors when no image
            _derivedArtistColor = artistColor;
            _derivedSongColor = songColor;
            _colorsExtracted = true;  // No extraction needed, show text immediately
        }
    }
    
    Component.onCompleted: {
        parseMediaValue()
        if (_useImageColors && entityPicture !== "") {
            colorSampler.imageSource = entityPicture;
            _colorsExtracted = false;  // Wait for extraction
        } else {
            _colorsExtracted = true;  // No extraction needed
        }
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
    
    // Image color sampler for extracting dominant colors
    ImageColorSampler {
        id: colorSampler
        enableDebug: false  // Set to true to see sampling details
        
        onColorExtracted: function(primaryColor) {
            // Create two shades of the primary color
            _derivedArtistColor = Qt.lighter(primaryColor, 1.2);
            _derivedSongColor = Qt.darker(primaryColor, 1.15);
            _colorsExtracted = true;  // Signal that colors are ready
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
                }
                // Note: Color extraction happens automatically via ImageColorSampler
                // when entityPicture changes, no need to call it here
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
                opacity: _colorsExtracted ? 1.0 : 0.0  // Hidden until colors extracted
                Layout.fillWidth: true
                Layout.preferredHeight: visible ? implicitHeight : 0
                horizontalAlignment: Text.AlignLeft
                
                wrapMode: Text.WordWrap
                elide: Text.ElideRight
                
                // Fade in animation
                Behavior on opacity {
                    NumberAnimation {
                        duration: 400
                        easing.type: Easing.OutQuad
                    }
                }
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
                opacity: _colorsExtracted ? 1.0 : 0.0  // Hidden until colors extracted
                Layout.fillWidth: true
                Layout.preferredHeight: visible ? implicitHeight : 0
                horizontalAlignment: Text.AlignLeft
                
                wrapMode: Text.WordWrap
                elide: Text.ElideRight
                
                // Fade in animation
                Behavior on opacity {
                    NumberAnimation {
                        duration: 400
                        easing.type: Easing.OutQuad
                    }
                }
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
