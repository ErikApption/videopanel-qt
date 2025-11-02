# PlaylistManager - Python Implementation

This document describes the Python implementation of the PlaylistManager class, converted from the original C# version.

## Overview

The PlaylistManager handles video playlists with intelligent scheduling based on time of day, sunrise/sunset calculations, and automatic playlist switching. It's designed to work with the VideoPanel Qt application.

## Features

- **Time-based Scheduling**: Schedule playlists to start at specific times (HH:mm format)
- **Sunrise/Sunset Support**: Use `sunrise` and `sunset` keywords with optional offsets
- **Time Constraints**: Set `NotBefore` and `NotAfter` limits for playlist activation
- **Automatic Switching**: Automatically switches to the next scheduled playlist
- **Video Validation**: Validates that all video files exist before activation
- **Shuffled Playback**: Automatically shuffles video items within playlists
- **Callback Support**: Notifies when new playlists become active

## Classes

### VideoItem
Represents a single video in a playlist.

```python
@dataclass
class VideoItem:
    video_uri: str
    title: Optional[str] = None
```

**Methods:**
- `get_title()`: Returns the video title or filename if no title is set
- `is_file()`: Checks if the URI is a local file
- `local_path`: Property that returns the local file path for file URIs

### VideoPlaylist
Represents a playlist with scheduling information.

```python
@dataclass
class VideoPlaylist:
    name: str
    start_time: str
    not_before: Optional[str] = None
    not_after: Optional[str] = None
    video_items: List[VideoItem] = field(default_factory=list)
```

**Methods:**
- `get_video_uris()`: Returns a copy of all video items
- `from_dict(data)`: Creates a playlist from dictionary data

### PlaylistManager
Main class for managing playlists and scheduling.

**Constructor:**
```python
PlaylistManager(configuration: Dict[str, Any], 
               home_assistant_service: HomeAssistantService, 
               base_directory: str = ".")
```

**Key Methods:**
- `initialize()`: Loads and initializes playlists from JSON file
- `on_new_playlist(callback)`: Sets callback for playlist changes
- `get_current_playlist_items()`: Gets shuffled current playlist items
- `get_playlist_item_title(index)`: Gets title of specific playlist item

## Playlist JSON Format

The playlist file should be in JSON format with the following structure:

```json
[
  {
    "Name": "Morning Playlist",
    "StartTime": "sunrise+01:00:00",
    "NotBefore": "06:00",
    "NotAfter": "12:00",
    "VideoItems": [
      {
        "VideoUri": "morning_video.mp4",
        "Title": "Morning Video"
      },
      "another_video.mp4"
    ]
  }
]
```

### Fields

- **Name**: Human-readable name for the playlist
- **StartTime**: When the playlist should start
  - Time format: `"HH:mm"` (e.g., `"13:30"`)
  - Sunrise: `"sunrise"` or `"sunrise+HH:mm:ss"` or `"sunrise-HH:mm:ss"`
  - Sunset: `"sunset"` or `"sunset+HH:mm:ss"` or `"sunset-HH:mm:ss"`
- **NotBefore** (optional): Earliest time this playlist can start (`"HH:mm"`)
- **NotAfter** (optional): Latest time this playlist can start (`"HH:mm"`)
- **VideoItems**: List of videos in the playlist
  - Can be simple strings (just the URI)
  - Or objects with `VideoUri` and optional `Title`

### Scheduling Examples

```json
{
  "StartTime": "07:30"           // Start at 7:30 AM
}

{
  "StartTime": "sunrise",        // Start at sunrise
  "NotAfter": "08:00"           // But not later than 8:00 AM
}

{
  "StartTime": "sunset-00:30:00", // Start 30 minutes before sunset
  "NotBefore": "17:00"           // But not earlier than 5:00 PM
}
```

## Usage Example

```python
import asyncio
from videopanel_qt.playlist_manager import PlaylistManager, HomeAssistantService

# Configuration
config = {"Playlist": "playlist.json"}
home_assistant = HomeAssistantService()

# Create manager
manager = PlaylistManager(config, home_assistant)

# Set up callback
def on_new_playlist(items):
    print(f"New playlist with {len(items)} videos")
    for item in items:
        print(f"  - {item.get_title()}")

manager.on_new_playlist(on_new_playlist)

# Initialize
async def main():
    await manager.initialize()
    
    # Get current items
    items = manager.get_current_playlist_items()
    if items:
        print(f"Current playlist has {len(items)} items")

asyncio.run(main())
```

## Integration with Qt Application

The PlaylistManager integrates with the main Qt application through the MediaEventHandler:

```python
# In main.py
media_handler = MediaEventHandler()
playlist_manager = PlaylistManager(config, home_assistant_service)

# Connect them
media_handler.set_playlist_manager(playlist_manager)

# The media handler will automatically receive playlist updates
# and load new videos when playlists change
```

## Logging

The PlaylistManager uses Python's built-in logging module. Configure logging to see detailed information:

```python
import logging
logging.basicConfig(level=logging.INFO)
```

Log levels:
- **INFO**: Playlist changes, schedule recalculations
- **DEBUG**: Detailed scheduling calculations, sunrise/sunset times
- **ERROR**: File not found, configuration errors

## Error Handling

The PlaylistManager raises specific exceptions:

- `InvalidConfigurationException`: Configuration problems
- `FileNotFoundError`: Playlist or video files not found
- `ValueError`: Invalid time formats or missing required fields

## Differences from C# Version

### Language-Specific Changes:
- Uses Python data classes instead of C# properties
- Async/await patterns follow Python conventions
- Uses Python's `threading.Timer` instead of .NET `Timer`
- JSON handling uses Python's `json` module instead of `System.Text.Json`
- Path handling uses `pathlib.Path` instead of .NET path methods

### API Differences:
- Constructor takes dictionaries instead of `IConfiguration`
- Callbacks use Python callable types instead of `Func<>` delegates
- Properties are implemented as Python properties or methods
- Time handling uses Python's `datetime` instead of .NET `DateTime`

### Functional Equivalence:
- All scheduling logic is preserved
- Sunrise/sunset calculation patterns are maintained
- Timer-based playlist switching works identically
- File validation and error handling is equivalent

## Testing

Run the example script to test the PlaylistManager:

```bash
poetry run python example_playlist_usage.py
```

This will:
1. Load the configuration
2. Initialize the PlaylistManager
3. Display current schedule and playlists
4. Show playlist switching behavior

## Dependencies

The PlaylistManager requires:
- Python 3.12+
- Standard library modules: `json`, `re`, `asyncio`, `logging`, `datetime`, `pathlib`, `threading`
- No external dependencies for core functionality

For the Qt integration:
- PySide6 (for Qt media player integration)
- PyYAML (for configuration loading)
- Pydantic (for configuration validation)
