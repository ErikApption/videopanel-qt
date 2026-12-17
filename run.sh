#!/bin/sh
cd "$(dirname "$0")"

# 1. Hardware Video Acceleration (Jellyfin FFmpeg + RKMPP)
export FFMPEG=/usr/lib/jellyfin-ffmpeg
export LD_LIBRARY_PATH=$FFMPEG/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}
# shim for decoder selection
export LD_PRELOAD=/tmp/rkmpp_shim.so${LD_PRELOAD:+:$LD_PRELOAD}

export PATH=$FFMPEG:$PATH

export QT_ENABLE_EXPERIMENTAL_CODECS=1
export QT_FFMPEG_HW_ALLOW_PROFILE_MISMATCH=1
export QT_MEDIA_BACKEND=ffmpeg
#export QT_FFMPEG_HW_ACCEL=rkmpp
#export QT_FFMPEG_AV1_DECODER=av1_rkmpp
#export LIBVA_DRIVER_NAME=rkmpp
#export QT_FFMPEG_PATH=$FFMPEG/lib
#export QT_MEDIA_BACKEND=gstreamer
#export QT_FFMPEG_ENCODING_HW_DEVICE_TYPES=rkmpp

# Note: LIBVA_DRIVER_NAME is removed because Rockchip handles VPU 
# decoding via MPP/V4L2, not Intel's VA-API interface.

# 2. Qt Platform & Hardware Rendering Strategy (libmali GLES)
#export QT_QPA_PLATFORM=wayland
#export QSG_RHI_BACKEND=opengl

# Forces Chromium's Ozone engine auto-detection on modern builds (Chromium 130+)
#export ELECTRON_OZONE_PLATFORM_HINT=auto
#export CHROMIUM_OZONE_PLATFORM_HINT=auto
#export EGL_PLATFORM=x11

#export QTWEBENGINE_CHROMIUM_FLAGS="--ignore-gpu-blocklist --enable-zero-copy --disable-gpu-memory-buffer-video-frames --disable-vulkan --disable-gpu-compositing"
export QT_LOGGING_RULES="qt.webenginecontext.debug=true"


poetry run start -p /data/Videos/playlist.yaml -f
