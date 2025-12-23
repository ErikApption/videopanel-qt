# Theme Dynamic Color Extraction

## Overview

The Theme singleton now supports dynamic color extraction from images using the `ImageColorSampler`. This allows `valueDefault` and `valueSecondary` colors to be automatically derived from image sources (such as video thumbnails, album art, or any other image).

## Features

- **Automatic Color Extraction**: Extract dominant colors from images using K-means clustering
- **Theme-Aware**: Works with both dark and light themes
  - Dark theme: Uses extracted colors directly
  - Light theme: Automatically darkens extracted colors for better contrast
- **Fallback Support**: Falls back to default theme colors when no image is provided
- **Easy Integration**: Simple API for enabling/disabling color extraction

## API

### Properties

- `colorSourceImage: string` - Set this to an image path to extract colors
- `_useExtractedColors: bool` (internal) - Indicates if extracted colors are being used
- `_extractedPrimaryColor: color` (internal) - The primary extracted color
- `_extractedSecondaryColor: color` (internal) - The secondary derived color

### Functions

```qml
// Extract colors from an image
Theme.extractColorsFromImage("path/to/image.jpg")

// Reset to default theme colors
Theme.resetToDefaultColors()
```

## Usage Examples

### Basic Usage

```qml
import QtQuick
import Main 1.0

Rectangle {
    color: Theme.overlayBackground
    
    Text {
        text: "Dynamic colored text"
        color: Theme.valueDefault  // Will use extracted color if available
    }
    
    // Extract colors from an image
    Component.onCompleted: {
        Theme.extractColorsFromImage("file:///path/to/image.jpg")
    }
}
```

### Video Thumbnail Integration

```qml
// Extract colors from the current video thumbnail
MediaPlayer {
    id: player
    source: videoSource
    
    onSourceChanged: {
        // Extract colors from video thumbnail or poster
        if (videoThumbnailPath) {
            Theme.extractColorsFromImage(videoThumbnailPath)
        }
    }
}
```

### Media Entity Album Art

```qml
HomeAssistantMediaEntity {
    entityPicture: "https://example.com/album-art.jpg"
    
    onEntityPictureChanged: {
        // Extract theme colors from album art
        if (entityPicture !== "") {
            Theme.extractColorsFromImage(entityPicture)
        } else {
            Theme.resetToDefaultColors()
        }
    }
}
```

### Conditional Usage

```qml
// Only extract colors in certain conditions
Rectangle {
    property bool enableDynamicColors: true
    
    onSomePropertyChanged: {
        if (enableDynamicColors && imagePath !== "") {
            Theme.extractColorsFromImage(imagePath)
        }
    }
}
```

## How It Works

### Color Extraction Process

1. **Image Source Set**: When `colorSourceImage` is set, the `ImageColorSampler` is triggered
2. **K-means Clustering**: The sampler analyzes the image using K-means clustering (5 clusters by default)
3. **Dominant Color**: The most frequent color cluster is selected as the primary color
4. **Secondary Color**: A lighter variant (1.3x lighter) is calculated for the secondary color
5. **Theme Update**: Both `valueDefault` and `valueSecondary` are updated with the extracted colors

### Theme Mode Handling

- **Dark Theme**: 
  - `valueDefault` = extracted primary color (as-is)
  - `valueSecondary` = extracted secondary color (as-is)

- **Light Theme**: 
  - `valueDefault` = extracted primary color darkened by 1.5x
  - `valueSecondary` = extracted secondary color darkened by 1.5x

This ensures proper contrast in both theme modes.

## Configuration

The `ImageColorSampler` in Theme.qml is configured with:

```qml
ImageColorSampler {
    sampleSize: 32        // Image is resized to 32x32 for analysis
    n_clusters: 5         // Extract 5 dominant colors
    enableDebug: false    // Set to true for debugging output
}
```

You can modify these values in [Theme.qml](../src/videopanel_qt/qml/Main/Theme.qml) if needed.

## Testing

Run the test script to verify color extraction:

```bash
python test_theme_color_extraction.py
```

This will open a window where you can:
1. Click "Extract from test image" to test color extraction
2. Click "Reset to defaults" to restore default colors
3. See the current `valueDefault` and `valueSecondary` colors displayed

## Troubleshooting

### Colors Not Updating

- Ensure the image path is absolute or uses `file://` protocol
- Check console for `ImageColorSampler` errors
- Verify the image file exists and is readable

### Colors Look Wrong

- Try adjusting `n_clusters` (more clusters = more precise colors)
- Check if the image has transparent areas (RGBA handling)
- Enable debug mode: `Theme.colorSampler.enableDebug = true`

### Performance Issues

- The sampler resizes images to 32x32 by default for efficiency
- Increase `sampleSize` for more accurate colors (may be slower)
- Extraction happens asynchronously, so UI remains responsive

## Integration with Existing Code

The implementation maintains backward compatibility:

- **No changes required**: Existing code using `Theme.valueDefault` and `Theme.valueSecondary` will continue to work
- **Default behavior**: Without setting `colorSourceImage`, colors use the original static values
- **Opt-in**: Color extraction only happens when explicitly triggered

## Architecture Notes

- **Singleton Pattern**: Theme.qml is a QML singleton, so color changes affect all components
- **Python Backend**: Color extraction uses Python's scikit-learn for K-means clustering
- **Signal-Based**: Color updates trigger property change signals, causing automatic UI updates
- **Thread-Safe**: Image loading and color extraction happen on background threads

## Future Enhancements

Potential improvements:

1. **Multiple Color Extraction**: Extract more than 2 colors from images
2. **Palette Generation**: Generate complete color schemes with complementary colors
3. **Animation**: Smooth color transitions when switching between images
4. **Caching**: Cache extracted colors to avoid re-processing the same image
5. **Region Selection**: Extract colors from specific regions of images
