#!/bin/sh
cd "$(dirname "$0")"
export QT_ENABLE_EXPERIMENTAL_CODECS=1
export QT_FFMPEG_HW_ALLOW_PROFILE_MISMATCH=1
export QT_MEDIA_BACKEND=ffmpeg

export QT_QPA_PLATFORM=wayland-egl
export QT_XCB_GL_INTEGRATION=xcb_egl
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
