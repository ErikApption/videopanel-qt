#!/bin/bash
# Shell script to run the Qt WebView test application through poetry
#
# Usage:
#   ./run_webview_test.sh [URL]
#
# Examples:
#   ./run_webview_test.sh
#   ./run_webview_test.sh https://github.com
#   ./run_webview_test.sh https://www.youtube.com

# Get the directory of this script
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"

# Change to the script directory
cd "$SCRIPT_DIR" || exit 1

#export QT_DIR=$HOME/Qt/6.10.1/gcc_arm64
#export QT_QPA_PLATFORM_PLUGIN_PATH=$QT_DIR/plugins
#export QT_PLUGIN_PATH=$QT_DIR/plugins
#export QML2_IMPORT_PATH=$QT_DIR/qml
#export LD_LIBRARY_PATH=$QT_DIR/lib:$LD_LIBRARY_PATH  # Linux

# Qt environment variables for ARM devices (RK3588S) with Wayland
#export QT_QPA_PLATFORM=wayland
#export QSG_RHI_BACKEND=opengl
#export QT_WAYLAND_DISABLE_WINDOWDECORATION=0

#export QT_WAYLAND_FORCE_DPI=physical
#export QT_WAYLAND_SHELL_INTEGRATION=xdg-shell
#export QT_QPA_EGLFS_INTEGRATION=eglfs_kms
#export QTWEBENGINE_CHROMIUM_FLAGS="--enable-features=UseOzonePlatform --no-sandbox --disable-dev-shm-usage --ignore-gpu-blocklist --enable-gpu-rasterization --enable-accelerated-video-decode --enable-quic --enable-zero-copy --enable-features=VaapiVideoDecoder,VaapiVideoEncoder,WebRTCPipeWireCapturer,OverlayScrollbar --disable-accelerated-2d-canvas"
#export QTWEBENGINE_CHROMIUM_FLAGS="--show-component-extension-options --enable-gpu-rasterization --no-default-browser-check --disable-pings --media-router=0 --ozone-platform-hint=wayland --enable-features=AcceleratedVideoDecoder,AcceleratedVideoDecodeLinuxGL,AcceleratedVideoDecodeLinuxZeroCopyGL --disable-dev-shm-usage --enable-remote-extensions --load-extension --flag-switches-begin --flag-switches-end --ozone-platform=wayland --origin-trial-disabled-features=CanvasTextNg|WebAssemblyCustomDescriptors"
export QTWEBENGINE_CHROMIUM_FLAGS="--use-gl=angle --gpu --gpu-launcher --in-process-gpu --ignore-gpu-blacklist --ignore-gpu-blocklist"

# Use the URL from argument or default to Windy
URL="${1:-https://embed.windy.com/embed.html?type=map&location=coordinates&metricRain=default&metricTemp=default&metricWind=default&zoom=11&overlay=wind&product=ecmwf&level=surface&lat=45.436&lon=-75.585}"

# Pass any arguments to the Python script
poetry run python src/videopanel_qt/webview_test.py "${URL}"
