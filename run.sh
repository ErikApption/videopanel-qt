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
export RK_VAAPI_LOG=/tmp/rk-vaapi.log
# whether the client hands over High 10 pic_init_qp with the bit-depth offset added (KI-17)
export RKVA_H264_INITQP=ffmpeg
export QT_LOGGING_RULES="qt.webenginecontext.debug=true"


poetry run start -p /data/Videos/playlist.yaml -f
