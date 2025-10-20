# VideoPanel Qt - AI Coding Assistant Instructions

## Architecture Overview

This is a **Qt/QML multimedia application** built with PySide6 for managing scheduled video playlists with Home Assistant integration. The core architecture follows a **Python backend + QML frontend** pattern with real-time playlist management.

### Key Components
- **PlaylistManager**: Time-based playlist scheduling with sunrise/sunset support (`src/videopanel_qt/playlist_manager.py`)
- **EntityManager**: Home Assistant WebSocket integration for displaying sensor data (`src/videopanel_qt/entity_manager.py`)
- **QML UI**: Video playback and overlay system (`src/videopanel_qt/qml/Main/`)
- **Config Models**: Pydantic-based YAML configuration validation (`src/videopanel_qt/config_models_pydantic.py`)

## Essential Development Patterns

### Configuration System
- **Dual YAML configs**: `playlist.yaml` (scheduling) + `layout.yaml` (UI layout)
- **Pydantic validation**: All config uses type-safe models with field validation
- **Sunrise/sunset calculations**: Use `sunrise`, `sunset` keywords with time offsets (`sunrise+01:30:00`)
- **Time constraints**: `NotBefore`/`NotAfter` limit playlist activation windows

### Qt/Python Integration
- **QObject bridges**: Python classes inherit QObject for QML exposure (see `PlaylistInfo`, `EntityData`)
- **Signal/Property pattern**: Use `@Property` + `Signal` for QML data binding
- **Custom QML types**: Register with `qmlRegisterType` in `entity_manager.py`
- **Thread-safe updates**: Use `QMetaObject.invokeMethod` for cross-thread UI updates

### Testing Approach
- **Comprehensive pytest suite**: Run with `poetry run pytest` or use `run_tests.py`
- **Mocking external deps**: Mock Home Assistant API calls and file system operations
- **Time-based testing**: Use `freezegun` for date/time dependent playlist scheduling
- **Async patterns**: Tests use `pytest-asyncio` for WebSocket and async playlist operations

## Development Workflows

### Running the Application
```bash
# Standard development
poetry run python src/videopanel_qt/main.py

# With debug mode (shows detailed console output)
poetry run python src/videopanel_qt/main.py --debug

# Production script with Qt environment vars
./run.sh
```

### Testing Commands
```bash
# All tests with coverage
poetry run pytest --cov=src/videopanel_qt --cov-report=html

# Specific test patterns (use run_tests.py wrapper)
python run_tests.py -t TestVideoItem::test_creation -v

# Integration tests (require mock HA setup)
pytest tests/test_playlist_manager.py::TestAsyncPlaylistManager -v
```

### Configuration Debugging
- **Layout debugging**: Check `layout.yaml` entity references match Home Assistant
- **Playlist validation**: Verify video file paths and time format (`HH:MM` or `sunrise`/`sunset`)
- **Qt environment**: Set `QT_LOGGING_RULES` to control multimedia backend logging

## Critical Integration Points

### Home Assistant WebSocket
- **Authentication**: Requires `homeassistant.yaml` with Instance URL + API key
- **Entity format**: Use full entity IDs (`sensor.temperature`, not `temperature`)
- **Attribute access**: Format as `entity.attribute` (e.g., `sun.sun.attribute.next_setting`)
- **Connection handling**: Auto-reconnect logic in `EntityManager.connect_websocket()`

### Video File Management
- **Path resolution**: Supports both absolute paths and URLs in playlist configs
- **M3U support**: Can reference external playlist files (`M3U: morning.m3u`)
- **Format validation**: Qt Multimedia backend (FFmpeg) handles format compatibility
- **Invalid media handling**: Gracefully skips corrupted/missing files

### QML-Python Communication
- **Media events**: `MediaEventHandler` class bridges QML MediaPlayer events to Python
- **Property exposure**: Use `PlaylistInfo` QObject to expose playlist state to QML
- **Debug integration**: QML debug property syncs with Python debug mode flag

## Project-Specific Conventions

### Error Handling
- **Custom exceptions**: Use `InvalidConfigurationException` for config errors
- **Logging strategy**: Module-level loggers with structured debug output
- **Graceful degradation**: Continue operation when non-critical services (HA) fail

### File Organization
- **Flat module structure**: Core logic in `src/videopanel_qt/` root (not nested packages)
- **QML co-location**: QML files mirror Python module structure
- **Config separation**: YAML configs in project root, not in src/
- **Documentation pattern**: Separate `.md` files for major features (see `PLAYLIST_MANAGER_README.md`)

### Time Handling
- **UTC internally**: All datetime calculations in UTC, convert for display
- **Local time display**: Use `format_datetime_local()` for user-facing times
- **Scheduling precision**: Minute-level precision for playlist switching
- **Timezone awareness**: Handle both naive and timezone-aware datetime objects

## When Making Changes

1. **Config changes**: Update both Pydantic models AND example YAML files
2. **QML integration**: Register new Python types in `main.py` before QML engine creation
3. **Playlist logic**: Test edge cases with `freezegun` for date/time scenarios
4. **Home Assistant features**: Mock API responses in tests; validate with real instance
5. **Video handling**: Test with various formats; check Qt Multimedia compatibility