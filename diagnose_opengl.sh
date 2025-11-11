#!/bin/bash
# Diagnostic script to check OpenGL/EGL availability on Orange Pi

echo "=== System Information ==="
uname -a

echo -e "\n=== OpenGL/EGL Libraries ==="
ldconfig -p | grep -E "libGL|libEGL|libGLES"

echo -e "\n=== Mali GPU Check ==="
ls -la /dev/mali* 2>/dev/null || echo "No Mali device found"

echo -e "\n=== DRI/DRM Devices ==="
ls -la /dev/dri/ 2>/dev/null || echo "No DRI devices found"

echo -e "\n=== Wayland Display ==="
echo "WAYLAND_DISPLAY=$WAYLAND_DISPLAY"
echo "XDG_RUNTIME_DIR=$XDG_RUNTIME_DIR"

echo -e "\n=== PySide6 Qt Plugins ==="
poetry run python -c "
import PySide6
import os
plugins_dir = os.path.join(os.path.dirname(PySide6.__file__), 'Qt', 'plugins')
print(f'Plugins directory: {plugins_dir}')
print(f'Exists: {os.path.exists(plugins_dir)}')
if os.path.exists(plugins_dir):
    platforms = os.path.join(plugins_dir, 'platforms')
    sceneplugins = os.path.join(plugins_dir, 'scenegraph')
    print(f'  platforms: {os.listdir(platforms) if os.path.exists(platforms) else \"NOT FOUND\"}')
    print(f'  scenegraph: {os.listdir(sceneplugins) if os.path.exists(sceneplugins) else \"NOT FOUND\"}')
"

echo -e "\n=== Test Basic QML Without WebEngine ==="
poetry run python -c "
import os
os.environ['QT_QPA_PLATFORM'] = 'offscreen'
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine
import sys

app = QGuiApplication(sys.argv)
engine = QQmlApplicationEngine()
print('✓ Qt application created successfully')
print(f'✓ Available scene graph backends: {os.environ.get(\"QSG_BACKEND\", \"default\")}')
"
