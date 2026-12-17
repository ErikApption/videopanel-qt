#!/bin/sh
gcc -shared -fPIC -O2 -o /tmp/rkmpp_shim.so rkmpp_shim.c -L$FF/lib -lavcodec

