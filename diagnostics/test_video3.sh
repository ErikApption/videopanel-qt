#!/bin/bash
export FF=/usr/lib/jellyfin-ffmpeg
export LD_LIBRARY_PATH=$FF/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}
export PATH=$FF:$PATH
F=/data/Videos/PEhKhACVfaA-The_Evening_Street.mp4
V=$(poetry run python -c "import PySide6,os;print(os.path.dirname(PySide6.__file__))")

echo "== codec =="
ffprobe -hide_banner -select_streams v:0 -show_entries stream=codec_name,profile,pix_fmt -of default=nw=1 "$F"
echo "== VPU test =="
ffmpeg -v verbose -c:v h264_rkmpp -i "$F" -f null - >/tmp/dec.log 2>&1 &
sleep 2; sudo lsof /dev/mpp_service 2>/dev/null; wait
grep -Ei 'rkmpp|fps=|error|failed' /tmp/dec.log | tail -5
echo "== Qt rkmpp awareness =="
strings $V/Qt/lib/libQt6Multimedia.so.6 | grep -ci rkmpp

