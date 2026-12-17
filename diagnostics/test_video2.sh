#!/bin/bash
export FF=/usr/lib/jellyfin-ffmpeg
export LD_LIBRARY_PATH=$FF/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}
export PATH=$FF:$PATH
F=/data/Videos/PEhKhACVfaA-The_Evening_Street.mp4

ffprobe -hide_banner -select_streams v:0 -show_entries stream=codec_name,profile,pix_fmt -of default=nw=1 "$F"

ffmpeg -v verbose -c:v h264_rkmpp -i "$F" -f null - >/tmp/dec.log 2>&1 &
sleep 2; sudo lsof /dev/mpp_service 2>/dev/null; wait
grep -Ei 'rkmpp|fps=|error|failed|Invalid' /tmp/dec.log | tail -8
echo "Substitute hevc_rkmpp / vp9_rkmpp / av1_rkmpp if ffprobe says it isn't H.264."
