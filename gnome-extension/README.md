# VideoPanel Window Activator - GNOME Shell Extension

This GNOME Shell extension enables proper window activation for VideoPanel on Wayland by providing a DBus interface that bypasses Wayland's focus restrictions.

## Why This Extension?

Wayland's security model prevents applications from stealing focus. This is normally good, but for kiosk-style applications like VideoPanel, you want the app to automatically return to the foreground when an external browser closes. This extension provides a privileged DBus interface that VideoPanel can call to properly activate its window.

## Installation

### Quick Install

```bash
cd gnome-extension
chmod +x install.sh
./install.sh
```

Then restart GNOME Shell:
- **On X11**: Press `Alt+F2`, type `r`, press Enter
- **On Wayland**: Log out and log back in

### Manual Install

1. Copy extension files:
```bash
EXTENSION_UUID="videopanel-activator@videopanel-qt"
mkdir -p ~/.local/share/gnome-shell/extensions/$EXTENSION_UUID
cp metadata.json extension.js stylesheet.css ~/.local/share/gnome-shell/extensions/$EXTENSION_UUID/
```

2. Enable the extension:
```bash
gnome-extensions enable videopanel-activator@videopanel-qt
```

3. Restart GNOME Shell (see above)

## Verify Installation

Check the extension is running:
```bash
gnome-extensions info videopanel-activator@videopanel-qt
```

Test the DBus interface:
```bash
gdbus call --session \
  --dest org.gnome.Shell.Extensions.VideoPanelActivator \
  --object-path /org/gnome/Shell/Extensions/VideoPanelActivator \
  --method org.gnome.Shell.Extensions.VideoPanelActivator.ActivateWindow \
  'Video Panel'
```

You should see: `(true,)` if the window was found and activated.

## Usage with VideoPanel

Once the extension is installed and enabled, VideoPanel will automatically detect and use it. No configuration needed - just close the browser and the VideoPanel window will activate.

## Debugging

View extension logs:
```bash
journalctl -f -o cat /usr/bin/gnome-shell
```

Look for messages starting with "VideoPanel Activator:"

## Uninstallation

```bash
cd gnome-extension
chmod +x uninstall.sh
./uninstall.sh
```

## DBus API

The extension exposes two methods:

### ActivateWindow(title: string) -> success: boolean
Activates a window by its exact title.

### FindAndActivate(wmClass: string) -> success: boolean
Finds and activates a window by WM_CLASS (case-insensitive partial match).

## Security Note

This extension only works for windows that already exist and belong to applications running under your user session. It cannot activate windows from other users or create new windows.

## Compatibility

Tested with GNOME Shell versions 40-47 on Wayland and X11.

## License

Same as VideoPanel project.
