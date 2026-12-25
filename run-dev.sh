#!/bin/sh
cd "$(dirname "$0")"

# 1. Hardware Video Acceleration (Jellyfin FFmpeg + RKMPP)
# export FFMPEG=/usr/lib/jellyfin-ffmpeg
# export LD_LIBRARY_PATH=$FFMPEG/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}
# export PATH=$FFMPEG:$PATH

export QT_ENABLE_EXPERIMENTAL_CODECS=1
export QT_FFMPEG_HW_ALLOW_PROFILE_MISMATCH=1
export QT_MEDIA_BACKEND=ffmpeg

export LIBVA_DRIVER_NAME=rockchip
export LIBVA_DRIVERS_PATH=/usr/lib/aarch64-linux-gnu/dri


export QT_ENABLE_EXPERIMENTAL_CODECS=1
export QT_FFMPEG_HW_ALLOW_PROFILE_MISMATCH=1
export QT_MEDIA_BACKEND=ffmpeg

# Note: LIBVA_DRIVER_NAME is removed because Rockchip handles VPU 
# decoding via MPP/V4L2, not Intel's VA-API interface.

# 2. Qt Platform & Hardware Rendering Strategy (libmali GLES)
export QT_QPA_PLATFORM=wayland
export QSG_RHI_BACKEND=opengl

# Forces Chromium's Ozone engine auto-detection on modern builds (Chromium 130+)
export ELECTRON_OZONE_PLATFORM_HINT=auto
export CHROMIUM_OZONE_PLATFORM_HINT=auto
export QTWEBENGINE_CHROMIUM_FLAGS="--use-gl=angle --use-angle=swiftshader-webgl --enable-unsafe-swiftshader"
# Optional: Add this if libmali stutters during heavy UI rendering
export QSG_RENDER_LOOP=basic

# 3. Launch Application
exec poetry run start
