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
#export QT_LOGGING_RULES="qt.webenginecontext.debug=true"
#QSG_RHI_BACKEND=vulkan or opengl explicitly in your run.sh (panthor has better Vulkan support than GLES in some Mesa versions).
#export QSG_RHI_BACKEND=vulkan
# qwen recommendations
# --disable-gpu-memory-buffer-compositor-resources Stops Chromium from fighting ffmpeg for DMA-BUFs
#export QT_WEBENGINE_CHROMIUM_FLAGS="--use-gl=angle --use-angle=vulkan --enable-features=Vulkan,UseVulkanRenderCompositor --disable-gpu-memory-buffer-compositor-resources"
# armbian flags
#export QT_WEBENGINE_CHROMIUM_FLAGS="--use-gl=angle --use-angle=egl --ignore-gpu-blocklist --disable-gpu-sandbox --disable-gpu-memory-buffer-compositor-resources --disable-accelerated-2d-canvas --max-active-webgl-contexts=1 --disable-features=CalculateNativeWinOcclusion,WidgetLayering,VizDisplayCompositor"
#not working
#export QT_WEBENGINE_CHROMIUM_FLAGS="--disable-dev-shm-usage --enable-gpu-rasterization --enable-features=AcceleratedVideoDecoder --disable-gpu-memory-buffer-compositor-resources"
#not working
# export QT_WEBENGINE_CHROMIUM_FLAGS="--use-gl=angle --use-angle=egl --ignore-gpu-blocklist --disable-gpu-sandbox --disable-gpu-watchdog --disable-threaded-compositing "    
    # Prevents Chromium from killing its own GPU process on minor delays
    # Reduces the chance of thread deadlocks in the renderer

poetry run start -p /data/Videos/playlist.yaml -f
