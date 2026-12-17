#!/bin/sh
export LD_LIBRARY_PATH=/usr/lib/jellyfin-ffmpeg/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}
python3 - <<'EOF'
import ctypes
ac = ctypes.CDLL("libavcodec.so.61")
ac.avcodec_find_decoder.restype = ctypes.c_void_p
ac.avcodec_find_decoder.argtypes = [ctypes.c_int]
ac.avcodec_find_decoder_by_name.restype = ctypes.c_void_p
ac.avcodec_find_decoder_by_name.argtypes = [ctypes.c_char_p]
for cid, tag in ((226,'av1'), (27,'h264'), (173,'hevc')):
    p = ac.avcodec_find_decoder(cid)
    n = ctypes.cast(p, ctypes.POINTER(ctypes.c_char_p)).contents.value.decode() if p else None
    q = ac.avcodec_find_decoder_by_name((tag+'_rkmpp').encode())
    m = ctypes.cast(q, ctypes.POINTER(ctypes.c_char_p)).contents.value.decode() if q else None
    print(f"{tag}: default={n}  rkmpp={m}")
EOF

