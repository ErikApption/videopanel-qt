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

# Qt environment variables for ARM devices (RK3588S) with Wayland
export QT_QPA_PLATFORM=wayland
export QSG_RHI_BACKEND=opengl
export QT_WAYLAND_DISABLE_WINDOWDECORATION=0
export QTWEBENGINE_CHROMIUM_FLAGS="--enable-features=UseOzonePlatform --ozone-platform=wayland --no-sandbox --disable-dev-shm-usage"

# Use the URL from argument or default to Windy
URL="${1:-https://embed.windy.com/embed.html?type=map&location=coordinates&metricRain=default&metricTemp=default&metricWind=default&zoom=11&overlay=wind&product=ecmwf&level=surface&lat=45.436&lon=-75.585}"

# Pass any arguments to the Python script
poetry run python src/videopanel_qt/webview_test.py "${URL}"
