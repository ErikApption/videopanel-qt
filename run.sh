#!/bin/sh
cd "$(dirname "$0")"

# Set Qt plugin paths to PySide6's plugin directory
# This fixes "Could not create scene graph context" errors
PYSIDE6_PLUGINS=$(poetry run python -c "import PySide6, os; print(os.path.join(os.path.dirname(PySide6.__file__), 'Qt', 'plugins'))" 2>/dev/null)
if [ -n "$PYSIDE6_PLUGINS" ] && [ -d "$PYSIDE6_PLUGINS" ]; then
    export QT_PLUGIN_PATH="$PYSIDE6_PLUGINS"
    export QT_QPA_PLATFORM_PLUGIN_PATH="$PYSIDE6_PLUGINS/platforms"
    echo "Qt plugins path: $PYSIDE6_PLUGINS"
fi

# Enable Qt debugging to diagnose OpenGL context issues
export QT_DEBUG_PLUGINS=1
export QT_LOGGING_RULES="qt.qpa.*=true"

export QT_ENABLE_EXPERIMENTAL_CODECS=1
export QT_FFMPEG_HW_ALLOW_PROFILE_MISMATCH=1
export QT_MEDIA_BACKEND=ffmpeg

# Platform settings
export QT_QPA_PLATFORM=wayland
export QT_WAYLAND_CLIENT_BUFFER_INTEGRATION=wayland-egl

# OpenGL/Graphics Backend Configuration
# Use OpenGL ES 2.0 for scene graph (better ARM Mali support)
export QSG_RENDER_LOOP=basic
export QSG_BACKEND=opengl
export QT_QUICK_BACKEND=opengl
export QT_OPENGL=es2
# Disable Vulkan
export QT_VULKAN_IMPLEMENTATION=no
# Enable more verbose OpenGL debugging
export QSG_INFO=1
export QSG_RHI_PREFER_SOFTWARE_RENDERER=0

# WebEngine Configuration for Orange Pi 5/Mali GPU
# Use swiftshader (software GL) for WebEngine only, not for video
export QTWEBENGINE_CHROMIUM_FLAGS="--disable-gpu --disable-software-rasterizer --in-process-gpu --disable-gpu-sandbox --disable-accelerated-2d-canvas --num-raster-threads=2 --disable-vulkan --disable-webgl --disable-webgl2"

# Disable sandboxing (required for Orange Pi 5)
export QTWEBENGINE_DISABLE_SANDBOX=1

#export QT_FFMPEG_HW_ACCEL=rkmpp
export QT_FFMPEG_DECODING_HW_DEVICE_TYPES=rkmpp
#export QT_FFMPEG_HW_ACCEL=vaapi
#export QT_WAYLAND_DISABLE_DMABUF=1
export QT_FFMPEG_PATH="/usr/lib/aarch64-linux-gnu"
#export QT_MEDIA_BACKEND=gstreamer
#export QT_FFMPEG_ENCODING_HW_DEVICE_TYPES=rkmpp

poetry run start -p /data/Videos/playlist.yaml -f
