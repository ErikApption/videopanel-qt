#!/bin/sh
export FF=/usr/lib/jellyfin-ffmpeg; export LD_LIBRARY_PATH=$FF/lib; export PATH=$FF:$PATH
ffmpeg -v verbose -c:v h264_rkmpp -i /data/Videos/PEhKhACVfaA-The_Evening_Street.mp4 -f null - >/tmp/dec.log 2>&1 &
sleep 2; sudo fuser -v /dev/mpp_service; wait; tail -5 /tmp/dec.log

