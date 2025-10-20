#!/bin/sh
cd "$(dirname "$0")"
export QT_ENABLE_EXPERIMENTAL_CODECS=1
export QT_FFMPEG_HW_ALLOW_PROFILE_MISMATCH=1
export QT_MEDIA_BACKEND=ffmpeg
#export QT_MEDIA_BACKEND=gstreamer
export QT_FFMPEG_ENCODING_HW_DEVICE_TYPES=rkmpp
poetry run start -p /data/Videos/playlist.yaml -f 

