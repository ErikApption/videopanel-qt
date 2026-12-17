#!/bin/bash
# monitor_hw.sh

echo "🔍 Hardware Acceleration Monitor"
echo "Run this script WHILE a video is actively playing."
echo "----------------------------------------------------"

# 1. Check if the VPU is open (Global system-wide check)
# This catches mpv whether it's running inside Python or as a detached subprocess.
echo "1. VPU Device (/dev/mpp_service) status:"
VPU_PIDS=$(sudo find /proc/[0-9]*/fd -lname '*mpp_service*' 2>/dev/null | awk -F'/' '{print $3}' | sort -u)
if [ -n "$VPU_PIDS" ]; then
    echo "   ✅ SUCCESS: VPU is currently in use by PID(s): $VPU_PIDS"
else
    echo "   ❌ FAILURE: No process on the system has /dev/mpp_service open."
fi

# 2. Check the main Python app's memory space
APP_PID=$(pgrep -f "videopanel" | head -n 1)
if [ -z "$APP_PID" ]; then
    echo "   ⚠️  Could not find main 'videopanel' Python process."
    exit 1
fi

echo ""
echo "2. Library mappings in Main App (PID $APP_PID):"
if grep -q "librockchip_mpp.so" /proc/$APP_PID/maps 2>/dev/null; then
    echo "   ✅ librockchip_mpp.so is loaded in memory."
else
    echo "   ❌ librockchip_mpp.so is NOT loaded in memory."
fi

if grep -q "libmpv.so" /proc/$APP_PID/maps 2>/dev/null; then
    echo "   ✅ libmpv.so is loaded (python-mpv integration is active)."
else
    echo "   ❌ libmpv.so is NOT loaded."
fi

# 3. CPU Usage (The ultimate proof)
echo ""
echo "3. CPU Usage (Top 5 threads in main app):"
echo "   (Software decode at 1440p/4K will show 100%+ on multiple threads)"
echo "   (Hardware decode will show very low CPU on decode threads)"
ps -T -p $APP_PID -o pid,tid,%cpu,comm | sort -k3 -nr | head -n 6

echo ""
echo "----------------------------------------------------"
if [ -n "$VPU_PIDS" ]; then
    echo "✅ VERDICT: Hardware Acceleration is WORKING."
else
    echo "❌ VERDICT: Hardware Acceleration is NOT working."
    echo "   (If libmpv is loaded but VPU is empty, check mpv logs for fallback)."
fi

