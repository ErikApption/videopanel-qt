# Playlist Manager

The `PlaylistManager` handles time-based scheduling of video playlists with automatic switching, sunrise/sunset support, and M3U playlist integration.

## Configuration Format

Playlists are defined in `playlist.yaml` (YAML format):

```yaml
- Name: Morning Playlist
  StartTime: "sunrise+01:00:00"
  NotBefore: "06:00"
  NotAfter: "12:00"
  Videos:
    - morning_video.mp4
    - { VideoUri: another_video.mp4, Title: "Custom Title" }

- Name: Evening
  StartTime: "sunset-00:30:00"
  NotBefore: "17:00"
  Videos:
    - M3U: /data/Videos/evening.m3u
```

### Fields

| Field | Required | Description |
|-------|----------|-------------|
| `Name` | Yes | Human-readable playlist name |
| `StartTime` | Yes | When the playlist activates (see formats below) |
| `NotBefore` | No | Earliest activation time (`HH:MM`) |
| `NotAfter` | No | Latest activation time (`HH:MM`) |
| `Videos` | Yes | List of video items |

### StartTime Formats

- **Fixed time**: `"07:30"` — activates at 7:30 AM
- **Sunrise**: `"sunrise"`, `"sunrise+01:00:00"`, `"sunrise-00:30:00"`
- **Sunset**: `"sunset"`, `"sunset+01:30:00"`, `"sunset-00:45:00"`

Offsets use `HH:MM:SS` format. Sunrise/sunset times come from Home Assistant when configured; fallback times (6:30 AM / 6:30 PM) are used when HA is unavailable.

### NotBefore / NotAfter

These constrain the activation window. Useful when sunrise/sunset times vary widely across seasons:

```yaml
- Name: Morning
  StartTime: "sunrise"
  NotBefore: "05:30"   # Never start before 5:30 AM
  NotAfter: "09:00"    # Never start after 9:00 AM
```

### Video Items

Videos can be simple strings or objects:

```yaml
Videos:
  - video1.mp4                              # Simple path
  - { VideoUri: video2.mp4, Title: "Video 2" }  # With custom title
  - M3U: /path/to/playlist.m3u             # External M3U playlist
```

Paths are resolved relative to the playlist file's directory. Videos are shuffled on each playlist activation.

## Scheduling Examples

```yaml
# Play at a fixed time
- Name: Noon
  StartTime: "12:00"
  Videos:
    - midday.mp4

# Play starting at sunrise with a 1-hour delay, but no earlier than 7 AM
- Name: Morning
  StartTime: "sunrise+01:00:00"
  NotBefore: "07:00"
  Videos:
    - morning.mp4

# Play starting 30 minutes before sunset, but no earlier than 5 PM
- Name: Evening
  StartTime: "sunset-00:30:00"
  NotBefore: "17:00"
  Videos:
    - M3U: evening.m3u
```

## Python API

```python
from videopanel_qt.playlist_manager import PlaylistManager, HomeAssistantService

config = {"Playlist": "playlist.yaml"}
home_assistant = HomeAssistantService()
manager = PlaylistManager(config, home_assistant)

def on_new_playlist(items):
    for item in items:
        print(item.get_title())

manager.on_new_playlist(on_new_playlist)

async def main():
    await manager.initialize()
    items = manager.get_current_playlist_items()
```

### Key Methods

- `initialize()` — loads playlists and starts scheduling
- `on_new_playlist(callback)` — register a callback for playlist switches
- `get_current_playlist_items()` — returns shuffled items of current playlist
- `get_playlist_item_title(index)` — get title of a specific item

## VideoItem Class

```python
@dataclass
class VideoItem:
    video_uri: str
    title: Optional[str] = None
```

- `get_title()` — returns title or filename if no title set
- `is_file()` — checks if URI is a local file path
- `local_path` — the local filesystem path for file URIs

## VideoPlaylist Class

```python
@dataclass
class VideoPlaylist:
    name: str
    start_time: str
    not_before: Optional[str] = None
    not_after: Optional[str] = None
    video_items: List[VideoItem] = field(default_factory=list)
```

- `get_video_uris()` — returns a copy of all video items
- `from_dict(data)` — creates a playlist from dictionary data

## Integration with Qt Application

```python
# In main.py
media_handler = MediaEventHandler()
playlist_manager = PlaylistManager(config, home_assistant_service)
media_handler.set_playlist_manager(playlist_manager)
```

The `MediaEventHandler` automatically receives playlist change notifications and loads new videos.

## Logging

```python
import logging
logging.basicConfig(level=logging.INFO)  # or DEBUG for detailed scheduling info
```

Log levels:
- **INFO**: Playlist switches, schedule recalculations
- **DEBUG**: Detailed sunrise/sunset calculations
- **ERROR**: Missing files, configuration errors

## DST / Timezone Note

The fallback sunrise/sunset calculation (used when Home Assistant is unavailable) derives timezone from the current system time. When the current system date is in a different DST period than the date being calculated, times may be off by 1 hour. This only affects the HA-unavailable fallback scenario; when Home Assistant is properly configured, accurate sunrise/sunset data is used directly.

## Error Handling

The PlaylistManager raises these exceptions:

- `InvalidConfigurationException` — configuration problems (missing fields, bad format)
- `FileNotFoundError` — playlist file or video file not found
- `ValueError` — invalid time formats or missing required fields
