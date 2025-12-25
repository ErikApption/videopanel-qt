#!/bin/bash
# Install script for VideoPanel GNOME Shell Extension

EXTENSION_UUID="videopanel-activator@videopanel-qt"
EXTENSION_DIR="$HOME/.local/share/gnome-shell/extensions/$EXTENSION_UUID"

echo "Installing VideoPanel Window Activator GNOME Shell Extension..."

# Create extension directory
mkdir -p "$EXTENSION_DIR"

# Copy extension files
cp metadata.json "$EXTENSION_DIR/"
cp extension.js "$EXTENSION_DIR/"
cp stylesheet.css "$EXTENSION_DIR/"

echo "Extension files copied to: $EXTENSION_DIR"

# Enable the extension
echo "Enabling extension..."
gnome-extensions enable "$EXTENSION_UUID"

echo ""
echo "✓ Installation complete!"
echo ""
echo "The extension has been installed and enabled."
echo "You may need to restart GNOME Shell:"
echo "  - On X11: Press Alt+F2, type 'r', press Enter"
echo "  - On Wayland: Log out and log back in"
echo ""
echo "To verify the extension is running:"
echo "  gnome-extensions info $EXTENSION_UUID"
echo ""
echo "To test the DBus interface:"
echo "  gdbus call --session --dest org.gnome.Shell.Extensions.VideoPanelActivator \\"
echo "    --object-path /org/gnome/Shell/Extensions/VideoPanelActivator \\"
echo "    --method org.gnome.Shell.Extensions.VideoPanelActivator.ActivateWindow 'Video Panel'"
