# Debug Mode Implementation

This document describes the debug mode functionality added to the Video Panel Qt application.

## Overview

The debug mode provides detailed information about video playback, including file names, playlist information, and video switching events. It's designed to help with troubleshooting and monitoring the application's behavior.

## Command Line Usage

### Enable Debug Mode
```bash
# Long form
poetry run python -m src.videopanel_qt.main --debug

# Short form  
poetry run python -m src.videopanel_qt.main -d

# Combined with other options
poetry run python -m src.videopanel_qt.main --debug --fullscreen
poetry run python -m src.videopanel_qt.main -d -f
```

### Help
```bash
poetry run python -m src.videopanel_qt.main --help
```

## Features

### 1. Console Debug Output

When debug mode is enabled, the application prints detailed information to the console:

#### Startup Messages
```
[DEBUG] Debug mode enabled - video file names will be displayed
```

#### Playlist Information
```
[DEBUG] New playlist 'Night' activated with 1 items
[DEBUG]   1. waterdrop.mp4
[DEBUG]   2. flowers.mp4
```

#### Video Loading Details
```
[DEBUG] Loading video: waterdrop.mp4 (waterdrop.mp4)
[DEBUG] Video file path: /path/to/waterdrop.mp4
[DEBUG] Video title: waterdrop.mp4
[DEBUG] Playlist: Night
[DEBUG] Video index: 1/3
```

#### Video Navigation
```
[DEBUG] Switching to next video: flowers.mp4
[DEBUG] Switching to previous video: waterdrop.mp4
```

### 2. Visual Debug Overlay (QML)

When debug mode is enabled, a video information overlay appears in the top-left corner of the application window:

- **Video name**: Current video file name or title
- **Playlist name**: Active playlist name
- **Semi-transparent background** for readability
- **Automatically positioned** to avoid interfering with content

#### Overlay Content Example
```
Video: waterdrop.mp4
Playlist: Night
```

### 3. Integration with Existing Debug System

The debug mode integrates with the existing QML debug overlay system:

- **Ctrl+D**: Still toggles the QML debug overlay (existing functionality)
- **Command line debug**: Automatically enables the QML debug overlay on startup
- **Both systems**: Work together harmoniously

## Implementation Details

### Python Side (main.py)

#### Argument Parsing
```python
parser.add_argument('--debug', '-d', action='store_true',
                    help='Enable debug mode to display video file names')
```

#### MediaEventHandler Enhancement
- Added `debug_mode` parameter to constructor
- Enhanced `load_video_item()` with detailed debug output
- Added debug output to `next_video()` and `previous_video()`
- Enhanced `on_new_playlist()` with playlist contents listing

#### Context Property
```python
engine.rootContext().setContextProperty("debugMode", args.debug)
```

### QML Side (Main.qml)

#### Initialization
```qml
Component.onCompleted: {
    // Set debug mode from Python if available
    if (typeof debugMode !== "undefined" && debugMode) {
        mainWindow.debug = true;
    }
}
```

#### Video Name Overlay
```qml
Rectangle {
    id: videoNameOverlay
    visible: mainWindow.debug
    // ... styling and positioning
    
    Text {
        text: {
            var info = "Video: ";
            if (typeof playlistInfo !== "undefined" && playlistInfo.currentItemTitle !== "") {
                info += playlistInfo.currentItemTitle;
            } else {
                // Extract filename from URL
                var source = mediaPlayer.source.toString();
                var filename = source.substring(source.lastIndexOf('/') + 1);
                info += filename;
            }
            
            if (typeof playlistInfo !== "undefined" && playlistInfo.playlistName !== "") {
                info += "\nPlaylist: " + playlistInfo.playlistName;
            }
            
            return info;
        }
    }
}
```

## Use Cases

### Development and Testing
- **Video playback troubleshooting**: See exactly which files are being loaded
- **Playlist verification**: Confirm playlist contents and sequencing
- **Navigation testing**: Monitor video switching behavior

### Production Monitoring
- **Log analysis**: Console output can be captured for analysis
- **User support**: Users can enable debug mode to provide detailed information
- **Performance monitoring**: Track video loading and switching patterns

### Debugging Scenarios
- **File not found errors**: See exact file paths being accessed
- **Playlist issues**: Verify playlist loading and item enumeration
- **Navigation problems**: Monitor next/previous video operations

## Output Examples

### Complete Session Example
```
[DEBUG] Debug mode enabled - video file names will be displayed
[DEBUG] New playlist 'Morning' activated with 3 items
[DEBUG]   1. sunrise.mp4
[DEBUG]   2. birds.mp4  
[DEBUG]   3. nature.mp4
[DEBUG] Loading video: sunrise.mp4 (/path/to/sunrise.mp4)
[DEBUG] Video file path: /path/to/sunrise.mp4
[DEBUG] Video title: sunrise.mp4
[DEBUG] Playlist: Morning
[DEBUG] Video index: 1/3
[DEBUG] Switching to next video: birds.mp4
[DEBUG] Loading video: birds.mp4 (/path/to/birds.mp4)
[DEBUG] Video file path: /path/to/birds.mp4
[DEBUG] Video title: birds.mp4
[DEBUG] Playlist: Morning
[DEBUG] Video index: 2/3
```

## Compatibility

- **Existing functionality**: All existing features continue to work normally
- **Performance impact**: Minimal - debug output only when enabled
- **QML integration**: Seamlessly integrates with existing debug overlay
- **Cross-platform**: Works on all supported platforms (Linux, Windows, macOS)

## Future Enhancements

Potential future additions to debug mode:
- Video codec and format information
- Playback statistics (bitrate, resolution, frame rate)
- Network statistics for streaming videos
- Home Assistant entity debug information
- Performance metrics (loading times, memory usage)