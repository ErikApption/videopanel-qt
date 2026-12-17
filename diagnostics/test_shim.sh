#!/bin/bash
timeout 10 env LD_PRELOAD=/tmp/rkmpp_shim.so \
  LD_LIBRARY_PATH=/usr/lib/jellyfin-ffmpeg/lib python3 - <<'EOF'
import ctypes
lib = ctypes.CDLL(None)          # RTLD_DEFAULT: sees the preloaded shim
f = lib.avcodec_find_decoder
f.restype = ctypes.c_void_p; f.argtypes = [ctypes.c_int]
name = lambda p: ctypes.cast(p, ctypes.POINTER(ctypes.c_char_p)).contents.value.decode() if p else None
print("av1:", name(f(226)))      # expect av1_rkmpp
print("aac:", name(f(86018)))    # expect aac — pass-through, must NOT hang
EOF
