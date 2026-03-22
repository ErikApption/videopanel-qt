# Screen Saver Prevention Implementation

This implementation prevents the system screen saver from activating when your Qt application is running in fullscreen mode.

## How It Works

The `ScreenSaverManager` class provides multi-layered screen saver prevention:

### 1. X11 xset Commands
- **Disable**: `xset s off` and `xset -dpms`
- **Enable**: `xset s on` and `xset +dpms`

### 2. GNOME Settings (via gsettings)
- **Disable**: `gsettings set org.gnome.desktop.screensaver idle-activation-enabled false`
- **Enable**: `gsettings set org.gnome.desktop.screensaver idle-activation-enabled true`

### 3. Activity Simulation
- Runs a QTimer every 30 seconds when screen saver is disabled
- Simulates minimal user activity to prevent idle detection
- Uses `xdotool` for mouse movement or `python-xlib` for key simulation

## Integration

### Python Side (main.py)
```python
# Create screen saver manager
screen_saver_manager = ScreenSaverManager(app)

# Make available to QML
engine.rootContext().setContextProperty("screenSaverManager", screen_saver_manager)

# Automatically prevent when starting in fullscreen
if args.fullscreen:
    screen_saver_manager.prevent_screen_saver(True)
```

### QML Side (Main.qml)
```qml
// Handle fullscreen mode changes
onIsFullScreenChanged: {
    if (isFullScreen) {
        // Prevent screen saver in fullscreen mode
        if (typeof screenSaverManager !== "undefined") {
            screenSaverManager.setScreenSaverPrevention(true);
        }
    } else {
        // Re-enable screen saver when exiting fullscreen
        if (typeof screenSaverManager !== "undefined") {
            screenSaverManager.setScreenSaverPrevention(false);
        }
    }
}
```

## Cleanup

The implementation ensures screen saver is always re-enabled on application exit:

1. **Window closing**: Re-enables in `on_window_closing()`
2. **Signal handling**: Re-enables in `signal_handler()` for SIGINT/SIGTERM
3. **Finally block**: Re-enables in the main function's finally block

## Testing

### Manual Testing
1. Check current screen saver timeout: `xset q | grep timeout`
2. Run application in fullscreen: `poetry run python -m src.videopanel_qt.main --fullscreen`
3. Verify timeout becomes 0 (disabled)
4. Exit application and verify timeout is restored

### Demo Script
Run `python demo_screensaver.py` to see the prevention in action.

## Platform Compatibility

- **Linux X11**: Full support via xset and gsettings
- **Linux Wayland**: Partial support via gsettings and activity simulation
- **WSL**: Works with X11 forwarding
- **Other platforms**: Activity simulation provides fallback

## Troubleshooting

### Check Available Tools
```bash
which xset          # X11 screen saver control
which gsettings     # GNOME settings
which xdotool       # Mouse simulation
which systemd-inhibit  # Modern inhibition (future enhancement)
```

### View Current Settings
```bash
xset q              # Display current X11 settings
gsettings get org.gnome.desktop.screensaver idle-activation-enabled
```

### Debug Logs
The implementation logs all operations at DEBUG level:
- Screen saver state changes
- Command execution results
- Activity simulation events

## Future Enhancements

1. **systemd-inhibit**: For modern Linux systems with proper lifecycle management
2. **Platform-specific**: macOS and Windows support

---

## D-Bus Power Management (Enhanced)

The `ScreenSaverManager` uses D-Bus services as the **primary** inhibition method, with the legacy `xset`/`gsettings` approach as fallback.

### D-Bus Services (tried in order)

| Service | Desktop | Method |
|---------|---------|--------|
| `org.freedesktop.ScreenSaver` | Cross-DE standard | `Inhibit(app, reason) → cookie` |
| `org.freedesktop.PowerManagement` | Cross-DE standard | `Inhibit(reason) → cookie` |
| `org.gnome.SessionManager` | GNOME | `Inhibit(app, xid, reason, flags) → cookie` |
| `org.kde.Solid.PowerManagement` | KDE | `AddInhibition(types, name, reason) → cookie` |
| `org.freedesktop.login1` | systemd | `Inhibit("idle:sleep", ...) → fd` |

Successfully obtained inhibition cookies are stored and released on cleanup (fullscreen exit, app shutdown, SIGTERM).

### Installation

```toml
# pyproject.toml
[tool.poetry.dependencies]
dbus-python = "^1.3.2"
```

### Usage

The D-Bus integration is automatic — no configuration required. The manager tries each service and uses the first one that succeeds.
4. **Configuration**: User-configurable activity simulation intervals