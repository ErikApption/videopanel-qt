#!/bin/sh
cd "$(dirname "$0")"

# Set Qt plugin paths to PySide6's plugin directory
# This fixes "Could not create scene graph context" errors
PYSIDE6_PLUGINS=$(poetry run python -c "import PySide6, os; print(os.path.join(os.path.dirname(PySide6.__file__), 'Qt', 'plugins'))" 2>/dev/null)
if [ -n "$PYSIDE6_PLUGINS" ] && [ -d "$PYSIDE6_PLUGINS" ]; then
    export QT_PLUGIN_PATH="$PYSIDE6_PLUGINS"
    export QT_QPA_PLATFORM_PLUGIN_PATH="$PYSIDE6_PLUGINS/platforms"
fi

export QT_ENABLE_EXPERIMENTAL_CODECS=1
export QT_FFMPEG_HW_ALLOW_PROFILE_MISMATCH=1
export QT_MEDIA_BACKEND=ffmpeg

# Platform settings
export QT_QPA_PLATFORM=wayland
export QT_WAYLAND_CLIENT_BUFFER_INTEGRATION=wayland-egl

# Force OpenGL ES and disable Vulkan
export QSG_BACKEND=opengl
export QT_QUICK_BACKEND=opengl
export QT_OPENGL=es2
export QT_VULKAN_IMPLEMENTATION=no

# Force ANGLE with EGL (as required by the platform)
export QTWEBENGINE_CHROMIUM_FLAGS="--use-gl=egl-angle --use-angle=default --in-process-gpu --disable-gpu-sandbox --enable-accelerated-2d-canvas --num-raster-threads=2"

# Required for Orange Pi 5
export QTWEBENGINE_DISABLE_SANDBOX=1
export QSG_RENDER_LOOP=basic

#export QT_FFMPEG_HW_ACCEL=rkmpp
export QT_FFMPEG_DECODING_HW_DEVICE_TYPES=rkmpp
#export QT_FFMPEG_HW_ACCEL=vaapi
#export QT_WAYLAND_DISABLE_DMABUF=1
export QT_FFMPEG_PATH="/usr/lib/aarch64-linux-gnu"
#export QT_MEDIA_BACKEND=gstreamer
#export QT_FFMPEG_ENCODING_HW_DEVICE_TYPES=rkmpp

# Fix for "Compositor returned null texture" on RK3588S/Mali GPU
# Forces Qt to use software texture upload path instead of zero-copy DMA-BUF
export QSG_RHI_PREFER_SOFTWARE_RENDERER=0
export QSG_INFO=1
# Alternative: disable hardware video surfaces to avoid texture issues
export QT_QUICK_NO_TEXTURE_VIDEO_FRAMES=1

poetry run start -p /data/Videos/playlist.yaml -f
