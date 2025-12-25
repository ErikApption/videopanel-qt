#!/bin/bash
# Uninstall script for VideoPanel GNOME Shell Extension

EXTENSION_UUID="videopanel-activator@videopanel-qt"
EXTENSION_DIR="$HOME/.local/share/gnome-shell/extensions/$EXTENSION_UUID"

echo "Uninstalling VideoPanel Window Activator GNOME Shell Extension..."

# Disable the extension
gnome-extensions disable "$EXTENSION_UUID" 2>/dev/null

# Remove extension directory
if [ -d "$EXTENSION_DIR" ]; then
    rm -rf "$EXTENSION_DIR"
    echo "Extension removed from: $EXTENSION_DIR"
else
    echo "Extension directory not found"
fi

echo "✓ Uninstallation complete!"
