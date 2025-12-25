# GNOME Wayland Window Activation Fix

## Problem
On GNOME Wayland, VideoPanel cannot automatically activate its window when the browser closes due to Wayland's security restrictions that prevent focus stealing.

## Solution
Install the included GNOME Shell extension that provides a privileged DBus interface for window activation.

## Installation Steps

### 1. Install the Extension

```bash
cd gnome-extension
./install.sh
```

### 2. Restart GNOME Shell

**On Wayland (most common):**
- Log out and log back in

**On X11 (if using GNOME on Xorg):**
- Press `Alt+F2`
- Type `r` and press Enter

### 3. Verify Installation

```bash
gnome-extensions list | grep videopanel
```

You should see: `videopanel-activator@videopanel-qt`

Check it's enabled:
```bash
gnome-extensions info videopanel-activator@videopanel-qt
```

### 4. Test the Extension

While VideoPanel is running:
```bash
gdbus call --session \
  --dest org.gnome.Shell.Extensions.VideoPanelActivator \
  --object-path /org/gnome/Shell/Extensions/VideoPanelActivator \
  --method org.gnome.Shell.Extensions.VideoPanelActivator.ActivateWindow \
  'Video Panel'
```

If working, you'll see `(true,)` and the VideoPanel window will activate.

### 5. Run VideoPanel

The application will automatically use the extension when available. You'll see log messages like:
```
[GNOME Extension] Window activated successfully via extension
```

## Troubleshooting

### Extension Not Loading

Check GNOME Shell logs:
```bash
journalctl -f -o cat /usr/bin/gnome-shell | grep -i videopanel
```

### DBus Interface Not Found

Ensure the extension is enabled:
```bash
gnome-extensions enable videopanel-activator@videopanel-qt
```

Then restart GNOME Shell.

### Still Not Working

1. Check you're on Wayland:
```bash
echo $XDG_SESSION_TYPE
```

2. Check you're on GNOME:
```bash
echo $XDG_CURRENT_DESKTOP
```

3. Check extension compatibility:
```bash
gnome-shell --version
```
(Should be 40 or higher)

## Alternative: Use X11 Instead

If you prefer not to use the extension, switch to X11:
1. Log out
2. At the login screen, click the gear icon
3. Select "GNOME on Xorg"
4. Log in

VideoPanel works without the extension on X11.

## Uninstallation

```bash
cd gnome-extension
./uninstall.sh
```

## How It Works

The extension:
1. Registers a DBus service: `org.gnome.Shell.Extensions.VideoPanelActivator`
2. Provides `ActivateWindow` method that accepts a window title
3. Uses GNOME Shell's privileged APIs to activate the window
4. Bypasses Wayland's focus restrictions

VideoPanel automatically detects and uses this DBus interface when the browser closes.
