#!/bin/bash
set -e

echo "=== Patching PySide6 with Rockchip Mali Libraries ==="

# Get Poetry env path
POETRY_ENV=$(poetry env info --path)

# Find PySide6 Qt/lib directory
PYSIDE_QT_LIB=$(find "$POETRY_ENV" -path "*/PySide6/Qt/lib" -type d | head -n 1)

if [ -z "$PYSIDE_QT_LIB" ]; then
    echo "ERROR: Could not find PySide6 Qt/lib directory."
    echo "Make sure you have run 'poetry install'."
    exit 1
fi

echo "Target directory: $PYSIDE_QT_LIB"
cd "$PYSIDE_QT_LIB"

# CORRECT PATHS to the Mali blob
MALI_DIR="/usr/lib/aarch64-linux-gnu/mali"

# Libraries to replace
LIBS=("libEGL.so.1" "libGLESv2.so.2" "libgbm.so.1")

for lib in "${LIBS[@]}"; do
    SOURCE="$MALI_DIR/$lib"
    
    if [ ! -f "$SOURCE" ]; then
        echo "WARNING: $SOURCE not found. Skipping."
        continue
    fi
    
    # Remove existing file or symlink
    if [ -e "$lib" ] || [ -L "$lib" ]; then
        # Keep a backup of the original PySide6 file if it's not already a backup
        if [ -f "$lib" ] && [[ "$lib" != *.bak ]]; then
            mv "$lib" "${lib}.bak"
        else
            rm "$lib"
        fi
    fi
    
    # Create the new symlink to the Mali library
    ln -s "$SOURCE" "$lib"
    echo "✓ Symlinked: $lib -> $SOURCE"
done

echo "=== Patching complete! ==="