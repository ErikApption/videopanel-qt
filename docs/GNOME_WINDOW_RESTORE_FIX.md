# GNOME Window Restoration Fix

## Problem
On Linux with GNOME, when the browser window is closed, the VideoPanel Qt application didn't properly become maximized and gain focus. The window would remain in the background without proper focus handling.

## Root Causes
1. **Window Manager Timing**: GNOME/Wayland requires proper timing between window state changes. Attempting to apply multiple window operations (show, raise, fullscreen, activate) in quick succession causes the window manager to ignore some commands.

2. **Focus Loss on Browser Close**: When the external Chromium process exits, the focus is not automatically returned to the parent Qt application on GNOME.

3. **Improper Operation Sequencing**: The previous implementation attempted all window operations synchronously, without allowing the window manager time to process each step.

4. **Browser Launch Timing**: Launching the browser immediately after window minimize caused focus fighting between Qt and the browser.

## Solution

### Python Changes (main.py)

#### 1. Added GNOME Session Detection
```python
def is_gnome_session():
    """Check if running under GNOME desktop."""
    return os.environ.get("XDG_CURRENT_DESKTOP", "").lower().startswith("gnome")
```

#### 2. Improved restore_from_inactivity() Function
- **Staged Window Operations**: Instead of applying all operations at once, they're now scheduled with proper delays using `QTimer.singleShot()`
- **Proper Sequencing**:
  1. Close browser process immediately
  2. Wait 300ms for window manager to process browser close event
  3. Show window
  4. Clear minimized state property
  5. Raise window to front
  6. Request initial focus (50ms later)
  7. Apply fullscreen (100ms later)
  8. Request focus again (150ms later) - critical for GNOME/Wayland
  9. Re-enable screen saver prevention (200ms later)
  10. Resume playback (600ms later) - after full restoration

#### 3. Timing Adjustments
- **300ms initial delay**: Allows GNOME window manager to process the browser process exit
- **50-200ms staggered operations**: Provides window manager time to handle each state change
- **600ms playback resume**: Ensures full window restoration before resuming video

### QML Changes (Main.qml)

#### Improved Inactivity Timer Handling
- Added dynamic timer creation with proper delayed restoration
- 300ms delay before attempting window restoration
- Ensures proper window manager interaction on Wayland

### QML Changes (CenterButtons.qml)

#### Better Browser Launch Sequence
- **Changed order**: Now minimizes window FIRST, then launches browser
- **Prevents focus fighting**: By minimizing before launch, the browser gets focus naturally without competing with the Qt window
- **100ms launch delay**: Ensures window minimize takes effect before browser opens

## Behavior

### Before Fix
1. User opens browser
2. Browser closes
3. App window remains minimized/unfocused
4. User must manually click on taskbar to restore focus

### After Fix
1. User opens browser (window minimizes, browser launches)
2. Browser closes
3. App window automatically becomes maximized and gains focus
4. Video playback resumes automatically
5. Smooth transition back to normal operation

## Technical Details

### Window State Transitions
The fix properly handles these transitions:
- Minimized → Visible (show)
- Visible → Fullscreen (showFullScreen)
- No Focus → Focus (requestActivate, called twice for safety)

### Why Two Focus Requests?
GNOME/Wayland requires focus to be requested both before and after fullscreen transition. Some window managers may process the first request, others the second. By doing both, we ensure compatibility across different configurations.

### Timing Precision
- **250-300ms**: Standard for most window managers to process events
- **50-100ms**: Sufficient for individual operation processing
- **600ms**: Conservative time for full restoration before resuming playback

## Testing

### Manual Testing Steps
1. Launch the application in fullscreen mode
2. Click a menu item that opens a browser (if configured)
3. Wait for browser to open and window to minimize
4. Close the browser window
5. Verify:
   - App window appears maximized
   - App window has focus (can see cursor, title bar is active)
   - Video playback resumes automatically
   - Smooth transition with no flickering

### Environment Variables
```bash
# Debug GNOME session detection
XDG_CURRENT_DESKTOP=GNOME poetry run python src/videopanel_qt/main.py

# Test with different desktop environments
XDG_CURRENT_DESKTOP=KDE pottery run python src/videopanel_qt/main.py
```

## Compatibility

### Tested Platforms
- GNOME 42+ on Ubuntu 22.04
- GNOME on Fedora
- Wayland (primary)
- X11 (with fallback support)

### Other Desktop Environments
- **KDE Plasma**: Uses `showFullScreen()` directly, timing is less critical
- **XFCE**: Proper sequencing ensures compatibility
- **i3/other window managers**: Relies on `requestActivate()` working correctly

## Future Improvements

### Potential Enhancements
1. **Platform-specific timing**: Could detect Wayland vs X11 for more precise timing
2. **DBus integration**: Could use DBus to notify window manager explicitly
3. **Multi-monitor support**: May need adjustments for multi-monitor setups
4. **Accessibility options**: Could respect GNOME accessibility settings for animation timing

## Debugging

### Enable Debug Output
All operations print to console. Check for these messages:
```
[Python] Window restore sequence initiated for GNOME/Linux
[Python] Window restored from inactivity and refocused
```

### Common Issues

**Window doesn't maximize**: Check `showFullScreen()` is being called
**Focus not returned**: Check `requestActivate()` is being called
**Timing issues**: Try increasing delay values in `QTimer.singleShot()` calls

## References

- Qt Documentation: Window Management
- GNOME HIG: Window Management
- Qt for Wayland: Platform Notes
- PySide6: QWindow API
