#!/bin/sh
cd "$(dirname "$0")"
export QT_ENABLE_EXPERIMENTAL_CODECS=1
export QT_FFMPEG_HW_ALLOW_PROFILE_MISMATCH=1
export QT_MEDIA_BACKEND=ffmpeg
#export QT_MEDIA_BACKEND=gstreamer
export QT_FFMPEG_ENCODING_HW_DEVICE_TYPES=rkmpp

# Suppress FFmpeg decoder errors to stderr (redirect to /dev/null)
# This hides "Packet corrupt", "Invalid NAL unit", "partial file" errors
# while still allowing application logs through
poetry run start -p /data/Videos/playlist.yaml -f 2>&1 | grep -v "mov,mp4,m4a,3gp,3g2,mj2\|h264\|Invalid NAL\|Packet corrupt\|partial file" 

