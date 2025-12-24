# VideoPanel Qt

A Qt-based video panel application built with PySide6.

## Prerequisites

- Python 3.12 or 3.13
- Poetry (for dependency management)
- python3-dev python3-dbus libdbus-1-dev libdbus-glib-1-dev
- Configure hardware accelleration according to [Jellyfin](https://jellyfin.org/docs/general/post-install/transcoding/hardware-acceleration/)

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
  - jellyfin-ffmpeg7
  - libxcb-cursor0

```bash
# Qt6 multimedia and related packages

sudo apt install build-essential cmake meson ninja-build
sudo apt install build-essential gcc g++ cmake ninja-build
sudo apt install qt6-multimedia-dev libqt6multimedia6 libqt6multimediawidgets6 qml6-module-qtmultimedia libxcb-cursor0 qt6-wayland qt6-webview-plugins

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

## Packaging (pyside6-deploy)

1. Install dependencies if you have not already:

   ```bash
   poetry install
   ```

2. Generate the app icon (PNG + ICO):

   ```bash
   poetry run python scripts/generate_icon.py
   ```

   This creates [assets/videopanel_icon.png](assets/videopanel_icon.png) (used on Linux) and [assets/videopanel_icon.ico](assets/videopanel_icon.ico) (for Windows). The deploy spec already references the PNG.

3. Build a distributable binary with the project spec file:

   ```bash
   poetry run package
   ```

   The output lives under [src/videopanel_qt/deployment](src/videopanel_qt/deployment). Pass `--keep-deployment-files` if you want to inspect the generated Nuitka build folders instead of letting the tool clean them.

3. Update [pysidedeploy.spec](pysidedeploy.spec) if you add new data files or QML modules. Running the command above will refresh the spec with discovered Qt modules and plugins.

## Features

### Home Assistant Integration

- **Real-time WebSocket Updates**: Live entity state updates from Home Assistant
- **Multiple Entity Types**: Support for sensors, binary sensors, media players, and more
- **Smart Auto-Detection**: Automatically selects the best display component based on entity attributes

### Media Player Display

The application automatically detects music playback and provides enhanced formatting:

- **Auto-Detection**: When `media_content_type: music` is detected, the media entity component is used
- **Smart Parsing**: Formats common media strings like `Channel: Artist - Song`
- **Color-Coded Display**: Channel, artist, and song displayed in different colors
- **Album Art**: Automatically shows album art from `entity_picture` attribute

See [MEDIA_ENTITY_AUTODETECT.md](MEDIA_ENTITY_AUTODETECT.md) for details.

### Playlist Management

- **Time-Based Scheduling**: Schedule playlists based on time of day
- **Sunrise/Sunset Support**: Use natural time references with offsets
- **M3U Playlist Support**: Load external playlist files

See [PLAYLIST_MANAGER_README.md](PLAYLIST_MANAGER_README.md) for details.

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
