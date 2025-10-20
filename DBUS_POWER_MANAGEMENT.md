# D-Bus Power Management Integration

This document describes the enhanced power management and screen saver prevention system in VideoPanel Qt that uses D-Bus for more reliable screen blanking prevention.

## Overview

The `ScreenSaverManager` class now uses a multi-layered approach to prevent power management from blanking the screen:

1. **D-Bus methods** (Primary) - Most reliable across different desktop environments
2. **Legacy command-line methods** (Fallback) - For compatibility with older systems
3. **Activity simulation** (Last resort) - Simulates user activity to prevent idle detection

## D-Bus Services Supported

The application attempts to use the following D-Bus services in order of preference:

### 1. org.freedesktop.ScreenSaver
- **Standard**: FreeDesktop.org standard screensaver interface
- **Desktop**: Works across multiple desktop environments
- **Method**: `Inhibit(application_name, reason) -> cookie`

### 2. org.freedesktop.PowerManagement
- **Standard**: FreeDesktop.org power management interface
- **Desktop**: General power management inhibition
- **Method**: `Inhibit(reason) -> cookie`

### 3. org.gnome.SessionManager
- **Desktop**: GNOME desktop environment
- **Method**: `Inhibit(app_id, toplevel_xid, reason, flags) -> cookie`
- **Flags**: 8 (idle) + 4 (suspend) = 12 for comprehensive inhibition

### 4. org.kde.Solid.PowerManagement
- **Desktop**: KDE desktop environment
- **Method**: `AddInhibition(types, name, reason) -> cookie`
- **Types**: 1 (sleep) + 2 (screensaver) = 3 for comprehensive inhibition

### 5. org.freedesktop.login1 (systemd-logind)
- **System**: systemd-based systems
- **Method**: `Inhibit("idle:sleep", name, reason, "block") -> file_descriptor`
- **Note**: Requires PolicyKit permissions for user applications

## How It Works

### Inhibition Process
1. When fullscreen mode is activated, the application tries each D-Bus service in order
2. Successfully obtained inhibition "cookies" are stored for later cleanup
3. If all D-Bus methods fail, the system falls back to legacy methods
4. As a last resort, activity simulation is started

### Cleanup Process
1. All active D-Bus inhibitions are properly released using their cookies
2. Legacy command-line settings are restored
3. Activity simulation is stopped
4. This happens automatically when:
   - Exiting fullscreen mode
   - Application shutdown
   - Signal handling (SIGTERM/SIGINT)

## Installation Requirements

Add to your `pyproject.toml`:
```toml
[tool.poetry.dependencies]
dbus-python = "^1.3.2"
```

## Usage

The enhanced screen saver manager is automatically integrated into the existing application flow:

```python
# Application automatically creates the manager
screen_saver_manager = ScreenSaverManager(app)

# QML can control it as before
screenSaverManager.setScreenSaverPrevention(true)  // Enable
screenSaverManager.setScreenSaverPrevention(false) // Disable
```

## Debugging

Enable debug logging to see which methods are being used:

```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

Debug output will show:
- Which D-Bus services are available
- Which inhibition methods succeeded
- Fallback method usage
- Cleanup operations

## Testing

Run the test script to verify functionality:

```bash
poetry run python test_dbus_power_management.py
```

This will:
- Check which D-Bus services are available on your system
- Test inhibition and restoration
- Verify cleanup functionality

## Environment Compatibility

### Works Best On:
- **GNOME**: Uses org.gnome.SessionManager
- **KDE**: Uses org.kde.Solid.PowerManagement  
- **XFCE**: Uses org.freedesktop.ScreenSaver
- **systemd systems**: Uses org.freedesktop.login1

### Fallback Support:
- **X11 systems**: Uses xset commands
- **Any desktop**: Uses gsettings for GNOME compatibility
- **All systems**: Activity simulation as last resort

## Security Considerations

- D-Bus methods are preferred as they work within the user session
- systemd-logind requires additional permissions for user applications
- Legacy methods modify global system settings temporarily
- All changes are properly reverted when the application exits

## Troubleshooting

### Common Issues:

1. **"Permission denied" for systemd-logind**
   - Expected for user applications
   - Fallback methods will be used automatically

2. **"Service not available" errors**
   - Normal when desktop services aren't running
   - Application will try other methods

3. **Screen still blanks**
   - Check if multiple power management systems are active
   - Some systems may override application requests
   - Activity simulation should still work as last resort

### Manual Testing:

Check which services are available:
```bash
# Check session bus services
dbus-send --session --dest=org.freedesktop.DBus --type=method_call --print-reply /org/freedesktop/DBus org.freedesktop.DBus.ListNames

# Check for specific services
busctl --user list | grep -E "(ScreenSaver|PowerManagement|SessionManager)"
```

## Future Enhancements

Potential improvements:
- **Wayland support**: Add support for Wayland-specific inhibition protocols
- **Battery awareness**: Adjust behavior based on power status
- **User preferences**: Allow users to choose preferred inhibition methods
- **System tray integration**: Show inhibition status in system tray