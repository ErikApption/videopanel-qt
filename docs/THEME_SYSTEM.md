# VideoPanel Qt - Theme System

## Overview

VideoPanel Qt now includes a dynamic theme system that supports both dark and light themes with seamless switching during runtime.

## Themes

### Dark Theme (Default)
- **Text Colors**: White primary text (`#FFFFFF`), semi-transparent secondary text (`#CCFFFFFF`)
- **Value Color**: Light blue (`#cde4ff`) for data values
- **Backgrounds**: Semi-transparent black overlays
- **Borders**: Subtle dark borders
- **Progress**: White progress indicators

### Light Theme
- **Text Colors**: Black primary text (`#000000`), semi-transparent secondary text (`#CC000000`)
- **Value Color**: Dark blue (`#1a3557`) for data values  
- **Backgrounds**: Semi-transparent white overlays
- **Borders**: Light gray borders
- **Progress**: Black progress indicators

## Usage

### Switching Themes

**Keyboard Shortcut:**
- Press `T` key to toggle between dark and light themes
- Works in both windowed and fullscreen modes
- A toast notification will confirm the theme switch

**Visual Feedback:**
- Toast notification appears in center of screen for 2 seconds
- Debug mode shows current theme indicator in top-right corner
- Console logging confirms theme switches

### Debug Mode

Enable debug mode to see theme information:
1. Press `Ctrl+D` to toggle debug overlay
2. Theme indicator appears in top-right corner showing:
   - Current theme name (Dark/Light)
   - Toggle instruction

## Technical Implementation

### New Architecture: Separate Theme Objects

The theme system has been refactored to use dedicated Qt objects for each theme, eliminating switch statements and improving maintainability.

```qml
QtObject {
    // Theme mode property
    property string mode: "dark"  // "dark" or "light"
    
    // Toggle function
    function toggleTheme() { ... }
    
    // Dark Theme Object
    property QtObject darkTheme: QtObject {
        readonly property color textPrimary: "#FFFFFF"
        readonly property color textSecondary: "#CCFFFFFF"
        // ... all dark theme colors
    }
    
    // Light Theme Object  
    property QtObject lightTheme: QtObject {
        readonly property color textPrimary: "#000000"
        readonly property color textSecondary: "#CC000000"
        // ... all light theme colors
    }
    
    // Current active theme object
    readonly property QtObject currentTheme: mode === "dark" ? darkTheme : lightTheme
    
    // Convenience properties that delegate to current theme
    readonly property color textPrimary: currentTheme.textPrimary
    readonly property color textSecondary: currentTheme.textSecondary
    // ... other delegated properties
}
```

### Architecture Benefits

- **Cleaner Code**: Eliminated repetitive ternary operators (`mode === "dark" ? ... : ...`)
- **Better Organization**: Colors are logically grouped within theme objects
- **Type Safety**: `readonly` properties prevent accidental modifications
- **Performance**: No repeated condition evaluation for each property access
- **Extensibility**: Easy to add new themes as separate QtObjects
- **Maintainability**: Clear separation of theme-specific color definitions

### Color Properties

All theme colors are dynamically calculated based on the `mode` property:

| Property | Dark Theme | Light Theme |
|----------|------------|-------------|
| `textPrimary` | `#FFFFFF` | `#000000` |
| `textSecondary` | `#CCFFFFFF` | `#CC000000` |
| `valueDefault` | `#cde4ff` | `#1a3557` |
| `border` | `#00555555` | `#40CCCCCC` |
| `overlayBackground` | `#00000000` | `#00FFFFFF` |
| `topBarBackground` | `#85000000` | `#85FFFFFF` |
| `bottomBarBackground` | `#a8000000` | `#a8FFFFFF` |
| `progressBackground` | `#40FFFFFF` | `#40000000` |
| `progressFill` | `#FFFFFF` | `#000000` |

### Integration Points

The theme system integrates with:
- **Main Window**: Background and overlay colors
- **Entity Displays**: Text and value colors  
- **Media Controls**: Progress bar colors
- **Debug Overlays**: Border and background colors
- **Home Assistant Entities**: All text and background styling

## Development

### Adding New Theme Colors

To add new color properties:

1. Add the property to `Theme.qml`:
```qml
property color myNewColor: mode === "dark" ? "#DARK_VALUE" : "#LIGHT_VALUE"
```

2. Use it in QML components:
```qml
Rectangle {
    color: Theme.myNewColor
}
```

### Extending Theme System

The new object-based architecture makes adding themes much easier:

#### Adding a New Theme (e.g., High Contrast)

1. **Add theme object to Theme.qml:**
```qml
// High Contrast Theme Object
property QtObject highContrastTheme: QtObject {
    readonly property color textPrimary: "#FFFF00"
    readonly property color textSecondary: "#CCFFFF00"
    readonly property color valueDefault: '#00FFFF'
    readonly property color border: "#FFFFFF"
    readonly property color overlayBackground: '#CC000000'
    readonly property color topBarBackground: '#FF000000'
    readonly property color bottomBarBackground: '#FF000000'
    readonly property color progressBackground: "#80FFFF00"
    readonly property color progressFill: "#FFFF00"
}
```

2. **Update mode validation:**
```qml
function setTheme(themeName) {
    if (themeName === "dark" || themeName === "light" || themeName === "highContrast") {
        mode = themeName
    }
}
```

3. **Update currentTheme logic:**
```qml
readonly property QtObject currentTheme: {
    switch(mode) {
        case "light": return lightTheme
        case "highContrast": return highContrastTheme
        default: return darkTheme
    }
}
```

4. **Update toggle function (optional):**
```qml
function toggleTheme() {
    switch(mode) {
        case "dark": mode = "light"; break
        case "light": mode = "highContrast"; break
        case "highContrast": mode = "dark"; break
        default: mode = "light"
    }
}
```

#### Benefits of Object-Based Approach

- **No Changes to Existing Components**: All QML files continue to use `Theme.textPrimary`, etc.
- **Centralized Theme Definition**: Each theme's colors are defined in one place
- **Easy Testing**: Can easily compare themes by accessing `Theme.darkTheme.textPrimary` vs `Theme.lightTheme.textPrimary`
- **Runtime Inspection**: Can inspect theme objects in QML debugger
- **Immutable Colors**: `readonly` prevents accidental color modifications

### Testing

Run the application in debug mode to test themes:

```bash
poetry run python src/videopanel_qt/main.py --debug
```

1. Press `Ctrl+D` to enable debug overlay
2. Press `T` to toggle between themes
3. Verify all UI elements change colors appropriately
4. Check console output for theme switch confirmations

## Files Modified

- `src/videopanel_qt/qml/Main/Theme.qml` - Core theme system
- `src/videopanel_qt/qml/Main/Main.qml` - Theme shortcuts and toast notifications

## Compatibility

- All existing QML components automatically inherit theme changes
- No breaking changes to existing color usage

---

## Dynamic Color Extraction from Images

The Theme singleton supports extracting `valueDefault` and `valueSecondary` colors from images (album art, video thumbnails, etc.) using the `ImageColorSampler`.

### API

```qml
// Extract dominant colors from an image
Theme.extractColorsFromImage("file:///path/to/image.jpg")

// Reset to default theme colors
Theme.resetToDefaultColors()
```

Set `colorSourceImage` to trigger extraction automatically:

```qml
Theme.colorSourceImage = "file:///path/to/image.jpg"
```

### How It Works

1. Image is resized to 32×32 and analyzed using K-means clustering (5 clusters)
2. The most frequent color cluster becomes the primary color
3. A secondary color (1.3× lighter) is derived
4. **Dark theme**: extracted colors used as-is
5. **Light theme**: extracted colors darkened 1.5× for proper contrast
6. Both `valueDefault` and `valueSecondary` update, triggering QML bindings

### Usage Examples

**Album art integration:**
```qml
HomeAssistantMediaEntity {
    onEntityPictureChanged: {
        entityPicture !== "" 
            ? Theme.extractColorsFromImage(entityPicture)
            : Theme.resetToDefaultColors()
    }
}
```

**Video thumbnail integration:**
```qml
MediaPlayer {
    onSourceChanged: {
        if (videoThumbnailPath)
            Theme.extractColorsFromImage(videoThumbnailPath)
    }
}
```

### Configuration

Modify in `Theme.qml`:

```qml
ImageColorSampler {
    sampleSize: 32    // Resize to 32×32 for analysis
    n_clusters: 5     // Number of color clusters to extract
    enableDebug: false
}
```

### Troubleshooting

- Ensure image path is absolute or uses `file://` protocol
- Enable debug: `Theme.colorSampler.enableDebug = true`
- Colors not updating: check image is readable and path is correct
- Backwards compatible with existing installations