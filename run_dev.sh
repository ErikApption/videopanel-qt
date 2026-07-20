#!/bin/sh
cd "$(dirname "$0")"
export FFMPEG=/usr/lib/jellyfin-ffmpeg
export LD_LIBRARY_PATH=$FFMPEG/lib:$LD_LIBRARY_PATH
export PATH=$FFMPEG:$PATH
export QT_ENABLE_EXPERIMENTAL_CODECS=1
export QT_FFMPEG_HW_ALLOW_PROFILE_MISMATCH=1
export QT_MEDIA_BACKEND=ffmpeg
export QT_FFMPEG_HW_ACCEL=rkmpp
export QT_FFMPEG_AV1_DECODER=av1_rkmpp
export LIBVA_DRIVER_NAME=rkmpp
#export QT_FFMPEG_PATH=$FFMPEG/lib
#export QT_MEDIA_BACKEND=gstreamer
export QT_FFMPEG_ENCODING_HW_DEVICE_TYPES=rkmpp

#so Qt knows to use ES
export QT_XCB_GL_SUB_TARGET=gles2
# or depending on your Qt version, this is highly recommended for Wayland/Mali:
export QT_QTPA_PLATFORM=wayland

poetry run start 
