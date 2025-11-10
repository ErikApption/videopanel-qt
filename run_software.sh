#!/bin/sh
# Alternative run script with software video decoding
# Use this if hardware decoding causes texture issues
cd "$(dirname "$0")"
export QT_ENABLE_EXPERIMENTAL_CODECS=1
export QT_MEDIA_BACKEND=ffmpeg
export QT_QPA_PLATFORM=eglfs
export QT_FFMPEG_PATH="/usr/lib/aarch64-linux-gnu"

# Disable hardware decoding to avoid texture issues
# This will use more CPU but should work reliably
unset QT_FFMPEG_HW_ACCEL
unset QT_FFMPEG_DECODING_HW_DEVICE_TYPES
unset QT_FFMPEG_ENCODING_HW_DEVICE_TYPES

# Enable debug output to see what's happening
export QSG_INFO=1
export QT_LOGGING_RULES="qt.multimedia*=true;qt.scenegraph*=true"

poetry run start -p /data/Videos/playlist.yaml -f
