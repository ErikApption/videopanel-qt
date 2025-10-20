# Fullscreen Exit Functionality

## Overview
The video panel application now supports easy exit from fullscreen mode using mouse clicks or keyboard input. This is essential for kiosk-style applications where users need a simple way to exit fullscreen mode.

## Features

### 1. Mouse Click Exit
- **Activation**: Click anywhere on the screen while in fullscreen mode
- **Mouse Buttons**: Supports left, right, and middle mouse button clicks
- **Scope**: Only active when `mainWindow.isFullScreen` is true
- **Behavior**: Immediately calls `Qt.quit()` to close the application

### 2. Keyboard Exit
- **Activation**: Press any key while in fullscreen mode
- **Keys Supported**: All keys (Escape, Space, Enter, letters, numbers, function keys, etc.)
- **Logging**: Key presses are logged for debugging purposes
- **Event Handling**: Uses `Keys.onPressed` event handler

### 3. Visual User Feedback
- **Location**: Bottom-right corner of the screen
- **Message**: "Click or press any key to exit"
- **Appearance**: Semi-transparent black background with white text
- **Auto-fade**: Fades to 30% opacity after 5 seconds
- **Re-activation**: Reappears when entering fullscreen mode

### 4. Focus Management
- **Auto-focus**: Window automatically gains focus when entering fullscreen
- **Activation**: Calls `requestActivate()` to ensure window can receive events
- **Debug Output**: Console logging when focus changes occur

## Implementation Details

### QML Components Added

#### MouseArea for Click Detection
```qml
MouseArea {
    anchors.fill: parent
    enabled: mainWindow.isFullScreen
    acceptedButtons: Qt.LeftButton | Qt.RightButton | Qt.MiddleButton
    onClicked: function(mouse) {
        if (mainWindow.isFullScreen) {
            console.log("Mouse clicked in fullscreen mode, closing application")
            Qt.quit()
        }
    }
    propagateComposedEvents: !mainWindow.isFullScreen
}
```

#### Key Event Handler
```qml
Keys.onPressed: function(event) {
    if (mainWindow.isFullScreen) {
        console.log("Key pressed in fullscreen mode (" + event.key + "), closing application")
        event.accepted = true
        Qt.quit()
    }
}
```

#### Visual Exit Hint
```qml
Rectangle {
    // Semi-transparent overlay with exit instructions
    visible: mainWindow.isFullScreen
    // Auto-fade timer and focus management
}
```

### Window Properties Added
- `focus: true` - Enables key event handling
- `onIsFullScreenChanged` - Handles fullscreen mode transitions
- Focus management in `Component.onCompleted`

## Usage Instructions

### Starting in Fullscreen Mode
```bash
# Command line argument
python -m src.videopanel_qt.main --fullscreen

# Or programmatically
mainWindow.showFullScreen()
```

### Exiting Fullscreen Mode
1. **Mouse**: Click anywhere on the screen
2. **Keyboard**: Press any key (Escape, Space, Enter, etc.)
3. **Result**: Application closes immediately

### Normal Window Mode
- Mouse clicks and key presses work normally
- Exit functionality is disabled (enabled = false)
- No visual hint overlay appears
- Standard window controls remain available

## Behavior in Different Modes

| Mode | Mouse Clicks | Key Presses | Visual Hint | Window Controls |
|------|-------------|-------------|-------------|-----------------|
| **Windowed** | Normal UI interaction | Normal UI interaction | Hidden | Standard (minimize, maximize, close) |
| **Fullscreen** | Exit application | Exit application | Visible | None (hidden by fullscreen) |

## Safety Features

### Non-Interference Design
- MouseArea only enabled in fullscreen mode
- `propagateComposedEvents` ensures normal UI interaction in windowed mode
- Key handler only responds when `isFullScreen` is true

### Focus Management
- Automatic focus activation prevents missed key events
- Window activation ensures proper event handling
- Debug logging helps troubleshoot focus issues

### User Feedback
- Clear visual instruction prevents user confusion
- Auto-fade prevents permanent UI clutter
- Re-activation on fullscreen entry provides consistent UX

## Testing

Use the provided test script:
```bash
python test_fullscreen_exit.py
```

### Test Scenarios
1. **Fullscreen Entry**: Verify hint appears and focus is gained
2. **Mouse Exit**: Click anywhere - application should close
3. **Keyboard Exit**: Press any key - application should close
4. **Windowed Mode**: Verify normal operation is unaffected
5. **Focus Management**: Check console output for focus events

## Customization Options

### Exit Hint Styling
```qml
// Modify in exitHint Rectangle
color: "#80000000"        // Background color/opacity
anchors.bottomMargin: 20  // Distance from edge
font.pixelSize: globalFontConfig.uiSize  // Text size
```

### Fade Timing
```qml
// Modify in exitHintTimer
interval: 5000  // Time before fade (milliseconds)
onTriggered: exitHint.opacity = 0.3  // Faded opacity level
```

### Key Event Logging
```qml
// Modify in Keys.onPressed
console.log("Key pressed: " + event.key + " (" + event.text + ")")
```

## Compatibility

- **Qt Version**: Compatible with Qt 6.x
- **Platforms**: Works on Linux, Windows, macOS
- **Input Methods**: Mouse, keyboard, touch (on supported devices)
- **Existing Code**: No breaking changes to existing functionality