# VideoPanel Qt

A Qt-based video panel application built with PySide6.

## Prerequisites

- Python 3.12 or 3.13
- Poetry (for dependency management)
-
- python3-dev python3-dbus libdbus-1-dev libdbus-glib-1-dev

## Installation

1. **Clone the repository** (if not already done):

   ```bash
   git clone <repository-url>
   cd videopanel-qt
   ```

2. **Install Poetry** (if not already installed):

   ```bash
   # On Windows (PowerShell)
   (Invoke-WebRequest -Uri https://install.python-poetry.org -UseBasicParsing).Content | python -

   # On macOS/Linux
   curl -sSL https://install.python-poetry.org | python3 -
   ```

3. **Install dependencies**:

   ```bash
   poetry install
   ```

- Prerequisites
  - pulseaudio
  - libpulse0
  - ffmpeg
  - libavcodec-extra
  - gstreamer1.0-plugins-bad
  - gstreamer1.0-plugins-good

```bash
# Qt6 multimedia and related packages

sudo apt install build-essential cmake meson ninja-build
sudo apt install qt6-multimedia-dev libqt6multimedia6 libqt6multimediawidgets6 qml6-module-qtmultimedia gstreamer1.0-qt6 libxcb-cursor0 qt6-wayland

# GStreamer Qt6 integration
sudo apt install libqt6multimedia6-plugins gstreamer1.0-qt6

# Your existing packages (keep these)
sudo apt install pulseaudio libpulse0 ffmpeg libavcodec-extra gstreamer1.0-plugins-bad gstreamer1.0-plugins-good

# Additional GStreamer plugins that might be needed
sudo apt install gstreamer1.0-plugins-base gstreamer1.0-plugins-ugly gstreamer1.0-libav

# Qt6 base packages (if not already installed)
sudo apt install qt6-base-dev libqt6core6 libqt6gui6 libqt6widgets6

sudo apt install python3-dev python3-dbus libdbus-1-dev libdbus-glib-1-dev
```

## Running the Application

### Using Poetry (Recommended)

```bash
poetry run python src/videopanel_qt/main.py
```

### Using Virtual Environment

1. **Activate the virtual environment**:

   ```bash
   poetry shell
   ```

2. **Run the application**:

   ```bash
   python src/videopanel_qt/main.py
   ```

## Development

### Installing Development Dependencies

If you need to add development dependencies:

```bash
poetry add --group dev <package-name>
```

### Running Tests

```bash
poetry run pytest
```

## Project Structure

```
videopanel-qt/
├── src/
│   └── videopanel_qt/
│       ├── __init__.py
│       └── main.py          # Main application entry point
├── tests/
│   └── __init__.py
├── pyproject.toml           # Project configuration and dependencies
├── poetry.lock              # Locked dependency versions
└── README.md                # This file
```

## Dependencies

- **PySide6**: Qt for Python framework for creating the GUI application

## Troubleshooting

### Qt Platform Plugin Issues

If you encounter issues with Qt platform plugins on Linux:

```bash
# Install required system packages (Ubuntu/Debian)
sudo apt-get update
sudo apt-get install qt6-base-dev libgl1-mesa-glx

# Set environment variable if needed
export QT_QPA_PLATFORM=xcb
```

### Python Version Issues

Make sure you're using Python 3.12 or 3.13:

```bash
python --version
```

If you need to specify a different Python version for Poetry:

```bash
poetry env use python3.12
```
