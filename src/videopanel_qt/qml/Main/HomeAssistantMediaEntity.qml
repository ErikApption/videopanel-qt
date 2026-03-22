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
    // Dynamic color extraction control
    property bool _useImageColors: true
    // Bind extraction completion to Theme state
    property bool _colorsExtracted: Theme._useExtractedColors
    
    // Parsed media components
    property string parsedChannel: ""
    property string parsedArtist: ""
    property string parsedSong: ""
    
    // Track when image has finished loading to enable responsive sizing
    property bool _imageLoaded: false
    property string _lastColorRequestSource: ""
    property string _lastReadySource: ""
    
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
        if (Theme.colorExtractionDebug) {
            console.log("[MediaEntity] entityPicture changed id=", entityId, "source=", entityPicture)
        }
        _lastReadySource = ""
        if (!_useImageColors || entityPicture === "") {
            Theme.resetToDefaultColors()
            _lastColorRequestSource = ""
        }
    }
    
    Component.onCompleted: {
        parseMediaValue()
        if (Theme.colorExtractionDebug) {
            console.log("[MediaEntity] completed id=", entityId, "initial source=", entityPicture)
        }
        // Wait for Image.Ready before requesting extraction.
    }
    
    // Calculate height based on visible elements
    function calculateHeight() {
        var height = padding * 2;
        if (titleText.visible) height += titleText.implicitHeight + spacing;
        if (channelText.visible) height += channelText.implicitHeight + spacing;
        if (artistText.visible) height += artistText.implicitHeight + spacing;
        if (songText.visible) height += songText.implicitHeight;            
        var imageSize = 80;  // Fixed image size to avoid circular dependency
        if (entityPicture !== "") {
            return Math.max(height, imageSize + padding * 2);
        }
        return height;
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
            cache: true
            
            // Initial fixed size to avoid circular dependency; will be resized when loaded
            Layout.preferredWidth: _imageLoaded && entityContainer.height > 0 ? entityContainer.height * 0.8 : 80
            Layout.preferredHeight: _imageLoaded && entityContainer.height > 0 ? entityContainer.height * 0.8 : 80
            Layout.minimumWidth: 80
            Layout.minimumHeight: 80
            Layout.maximumWidth: _imageLoaded ? (entityContainer.height * 0.8) : 80
            Layout.maximumHeight: _imageLoaded ? (entityContainer.height * 0.8) : 80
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
                if (Theme.colorExtractionDebug) {
                    console.log("[MediaEntity] Image status changed id=", entityContainer.entityId, "status=", status, "source=", source)
                }
                if (status === Image.Error) {
                    console.warn("Failed to load entity picture:", source, "- Status:", status)
                    entityContainer._imageLoaded = false
                } else if (status === Image.Ready) {
                    if (source === entityContainer._lastReadySource) {
                        if (Theme.colorExtractionDebug) {
                            console.log("[MediaEntity] Duplicate Ready ignored id=", entityContainer.entityId, "source=", source)
                        }
                        entityContainer._imageLoaded = true
                        return
                    }
                    entityContainer._lastReadySource = source
                    console.debug("Successfully loaded entity picture id=", entityContainer.entityId, "source=", source)
                    entityContainer._imageLoaded = true
                    if (_useImageColors && source !== "" && source !== entityContainer._lastColorRequestSource) {
                        entityContainer._lastColorRequestSource = source
                        Theme.extractColorsFromImage(source)
                    }
                }
            }
            
            // Reset loaded flag when source changes
            onSourceChanged: {
                entityContainer._imageLoaded = false
                entityContainer._lastReadySource = ""
                if (Theme.colorExtractionDebug) {
                    console.log("[MediaEntity] Image source changed id=", entityContainer.entityId, "source=", source, "status=", status)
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
                color: Theme.textPrimary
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
                color: Theme.textPrimary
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
                color: Theme.valueDefault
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
                color: Theme.valueSecondary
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
        }
    }
    
    // Smooth opacity transitions
    Behavior on opacity {
        NumberAnimation {
            duration: 150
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
