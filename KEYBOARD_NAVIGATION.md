# Keyboard Navigation for Playlist Control

## Overview

This feature adds **Left/Right arrow key navigation** to cycle through videos in the playlist. The navigation works in both normal window mode and fullscreen mode, with automatic wrapping at playlist boundaries.

## Implementation Details

### Architecture Changes

#### Python Backend (`src/videopanel_qt/main.py`)

1. **QObject Integration**
   - Changed `MediaEventHandler` from regular class to `QObject`-based class to enable Qt signal/slot mechanism
   - Required for QML to call Python methods

2. **QML-Callable Slots**
   ```python
   @Slot()
   def nextVideo(self):
       """QML-callable slot for next video"""
       self.next_video()
   
   @Slot()
   def previousVideo(self):
       """QML-callable slot for previous video"""
       self.previous_video()
   ```

3. **Cycling Logic** (already implemented)
   - Uses Python's modulo operator for automatic wrapping
   - Forward: `(index + 1) % playlist_length`
   - Backward: `(index - 1) % playlist_length`
   
4. **QML Context Property**
   ```python
   engine.rootContext().setContextProperty("mediaHandler", media_handler)
   ```

#### QML Frontend (`src/videopanel_qt/qml/Main/Main.qml`)

1. **Keyboard Shortcuts**
   ```qml
   // Previous video shortcut (Left Arrow)
   Shortcut {
       sequence: "Left"
       onActivated: {
           if (typeof mediaHandler !== "undefined") {
               console.log("Previous video requested via keyboard")
               mediaHandler.previousVideo()
           }
       }
   }
   
   // Next video shortcut (Right Arrow)
   Shortcut {
       sequence: "Right"
       onActivated: {
           if (typeof mediaHandler !== "undefined") {
               console.log("Next video requested via keyboard")
               mediaHandler.nextVideo()
           }
       }
   }
   ```

2. **Fullscreen Mode Handler**
   - Enhanced `Keys.onPressed` to intercept arrow keys before the "any key to exit" logic
   - Arrow keys navigate playlist without exiting fullscreen
   - Other keys still exit fullscreen as before

## Usage

### Normal Window Mode
| Key | Action |
|-----|--------|
| **Left Arrow** | Previous video in playlist (cycles to end if at start) |
| **Right Arrow** | Next video in playlist (cycles to beginning if at end) |

### Fullscreen Mode
| Key | Action |
|-----|--------|
| **Left Arrow** | Previous video (does NOT exit fullscreen) |
| **Right Arrow** | Next video (does NOT exit fullscreen) |
| **T** | Toggle theme (does NOT exit fullscreen) |
| **Any other key** | Exit fullscreen and close application |
| **Escape** | Exit application |
| **Space** | Exit application |
| **Mouse click** | Exit application |

## Cycling Behavior

The playlist navigation automatically wraps around:

```
Playlist: [Video 1] [Video 2] [Video 3] [Video 4] [Video 5]
           ^                                          ^
           |                                          |
    Left from here                             Right from here
    goes to Video 5                            goes to Video 1
```

### Examples

**5-video playlist:**
- At Video 1, press Left → Video 5
- At Video 5, press Right → Video 1
- At Video 3, press Right 3 times → Video 1 (wraps around)

**Single-video playlist:**
- Left/Right do nothing (stays on the same video)

## Testing

### Manual Testing

```bash
# Run with debug mode to see navigation messages
poetry run python src/videopanel_qt/main.py --debug

# Test in fullscreen
poetry run python src/videopanel_qt/main.py --fullscreen --debug
```

**Expected console output when navigating:**
```
[DEBUG] Next video requested via keyboard
[DEBUG] Switching to next video: [title]
[DEBUG] Loading video: [title] ([path])
[DEBUG] Stopped previous video before loading new source
[DEBUG] Cleared media source to reset decoder
...
```

### Automated Testing

Run the cycling logic test:
```bash
poetry run python test_keyboard_navigation.py
```

**Test coverage:**
- ✓ Forward cycling through multiple videos
- ✓ Backward cycling through multiple videos
- ✓ Wrap-around from last to first
- ✓ Wrap-around from first to last
- ✓ Single-item playlist handling
- ✓ Index calculations with modulo operator

## Benefits

1. **User Experience**
   - Quick navigation without needing to wait for videos to finish
   - Intuitive arrow key controls
   - Works seamlessly in both windowed and fullscreen modes

2. **Playlist Management**
   - Review entire playlist quickly
   - Skip unwanted videos
   - Repeat favorite videos by navigating backward

3. **Debug/Testing**
   - Rapidly test all videos in a playlist
   - Verify playlist configuration
   - Check video file integrity

## Technical Notes

### Why QObject?

The `MediaEventHandler` needed to inherit from `QObject` to use Qt's `@Slot()` decorator. This enables QML to call Python methods safely across the QML/Python boundary.

### Thread Safety

The navigation is thread-safe because:
- QML shortcuts run on the main Qt thread
- Qt's signal/slot mechanism handles cross-thread calls automatically
- Media player state changes use proper Qt event loop integration

### Performance

Navigation is fast because:
- Python's modulo operator is O(1)
- No playlist re-calculation needed
- Video loading uses existing `load_video_item()` method
- Proper cleanup prevents decoder state corruption

## Future Enhancements

Possible improvements:
- **Up/Down arrows**: Seek forward/backward within current video
- **Number keys**: Jump to specific video by index
- **Page Up/Down**: Skip by multiple videos
- **Visual indicator**: Show current position in playlist (e.g., "3/5")
- **On-screen display**: Brief toast showing video title when navigating
