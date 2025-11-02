#!/bin/sh
cd "$(dirname "$0")"
export QT_ENABLE_EXPERIMENTAL_CODECS=1
export QT_FFMPEG_HW_ALLOW_PROFILE_MISMATCH=1
export QT_MEDIA_BACKEND=ffmpeg
export QT_FFMPEG_HW_ACCEL=rkmpp
export QT_FFMPEG_AV1_DECODER=av1_rkmpp
export LIBVA_DRIVER_NAME=rkmpp
export GST_VAAPI_DRM_DEVICE="/dev/dri/renderD128"
export QT_FFMPEG_PATH="/usr/lib/aarch64-linux-gnu"
#export QT_MEDIA_BACKEND=gstreamer
#export QT_FFMPEG_ENCODING_HW_DEVICE_TYPES=rkmpp

poetry run start -p /data/Videos/playlist.yaml -f
