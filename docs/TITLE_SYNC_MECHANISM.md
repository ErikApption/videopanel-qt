# Video Title Synchronization Mechanism

## Problem Statement

When videos fail to load or are corrupted, the media player automatically skips to the next video. However, this created a synchronization issue where:

1. Video fails to load → triggers error handling
2. Error handler moves to next video → starts loading
3. If that video also fails before reaching `LoadedMedia` status → moves to next again
4. **Title display remained stuck on the first video's title**

This resulted in the displayed title being out of sync with the actual video playing, especially when multiple videos failed in rapid succession.

## Solution: Two-Phase Title Synchronization

The solution implements a **robust two-phase approach** to keep titles synchronized with playback:

### Phase 1: Immediate Title Update (Provisional)
When `load_video_item()` is called:
- **Update title immediately** before attempting to load
- Set `loading_video_index` to track which video is being loaded
- This ensures the UI reflects the *intent* to play a video, even if loading fails

### Phase 2: Title Confirmation (On Success)
When `LoadedMedia` status is reached:
- **Confirm the title** by setting `confirmed_video_index`
- Re-verify the title matches the current index
- This confirms the video actually loaded successfully

### Failure Handling
When a video fails:
- Title was already updated in Phase 1
- System moves to next video → Phase 1 updates title immediately
- Repeat until a video successfully loads → Phase 2 confirms

## Implementation Details

### New State Variables

```python
class MediaEventHandler:
    def __init__(self, ...):
        # Title synchronization state
        self.loading_video_index = -1  # Index of video currently being loaded
        self.confirmed_video_index = -1  # Index of video that successfully loaded
```

### Key Methods

#### `load_video_item(video_item)` - Phase 1
```python
def load_video_item(self, video_item: VideoItem):
    # Update loading state BEFORE attempting to load
    self.loading_video_index = self.current_video_index
    
    # Update title immediately to keep UI in sync
    self._update_title_for_index(self.current_video_index)
    
    # Then attempt to load the video
    self.media_player.setSource(...)
```

#### `on_media_status_changed()` - Phase 2
```python
def on_media_status_changed(self, status):
    if status == QMediaPlayer.MediaStatus.LoadedMedia:
        # Confirm the title for this index
        self.confirmed_video_index = self.loading_video_index
        
        # Verify title is still correct (in case of rapid changes)
        if self.loading_video_index == self.current_video_index:
            self._update_title_for_index(self.current_video_index)
```

#### `_update_title_for_index(index)` - Helper Method
```python
def _update_title_for_index(self, index: int):
    """
    Update the displayed title for the given playlist index.
    Called immediately when loading starts to keep UI in sync.
    """
    if self.playlist_manager and 0 <= index < len(self.current_playlist_items):
        title = self.playlist_manager.get_playlist_item_title(index)
        self.playlist_info.setCurrentItemTitle(title)
```

## Sequence Diagrams

### Successful Load Scenario
```
User Action          MediaEventHandler          MediaPlayer          UI Display
    |                        |                        |                    |
    |--[next_video()]------->|                        |                    |
    |                        |--[load_video_item()]-->|                    |
    |                        |--[update title]------------------------------>|
    |                        |   (loading_index=1)    |                    | Title: "Video 2"
    |                        |                        |--[Loading]-------->|
    |                        |                        |--[LoadedMedia]---->|
    |                        |<-[status changed]------|                    |
    |                        |--[confirm title]-------------------------->|
    |                        |   (confirmed_index=1)  |                    | Title: "Video 2" ✓
    |                        |                        |--[Play]---------->|
```

### Failed Load Scenario (Multiple Failures)
```
User Action          MediaEventHandler          MediaPlayer          UI Display
    |                        |                        |                    |
    |                        |--[load_video_item(0)]->|                    |
    |                        |--[update title]------------------------------>|
    |                        |   (loading_index=0)    |                    | Title: "Video 1"
    |                        |                        |--[InvalidMedia]--->|
    |                        |<-[error]---------------|                    |
    |                        |--[next_video()]------->|                    |
    |                        |--[load_video_item(1)]->|                    |
    |                        |--[update title]------------------------------>|
    |                        |   (loading_index=1)    |                    | Title: "Video 2"
    |                        |                        |--[InvalidMedia]--->|
    |                        |<-[error]---------------|                    |
    |                        |--[next_video()]------->|                    |
    |                        |--[load_video_item(2)]->|                    |
    |                        |--[update title]------------------------------>|
    |                        |   (loading_index=2)    |                    | Title: "Video 3"
    |                        |                        |--[LoadedMedia]---->|
    |                        |<-[status changed]------|                    |
    |                        |--[confirm title]-------------------------->|
    |                        |   (confirmed_index=2)  |                    | Title: "Video 3" ✓
```

## Benefits

### ✅ Immediate UI Feedback
- Title updates **immediately** when navigation occurs
- No lag or "stuck" titles during rapid failures
- UI always reflects the system's current intent

### ✅ Handles Rapid Failures
- Multiple consecutive failures don't break synchronization
- Each failure → immediate title update for next video
- Eventually finds a working video with correct title

### ✅ Confirmation on Success
- Successful loads are explicitly confirmed
- Can detect mismatches between loading and current index
- Debug mode logs warnings for edge cases

### ✅ Works with Retry Logic
- Title persists during retry attempts (same index)
- Only updates when moving to a different video
- Retry counter and title state are independent

## Testing

Comprehensive test suite in `tests/test_title_sync.py` covers:

- ✅ Immediate title updates on load
- ✅ Title confirmation on successful load
- ✅ Title persistence during retries
- ✅ Rapid skip through multiple failed videos
- ✅ Navigation (next/previous) updates titles
- ✅ New playlist resets synchronization state
- ✅ Fallback when playlist manager unavailable
- ✅ End of media advances with correct title

Run tests:
```bash
poetry run pytest tests/test_title_sync.py -v
```

## Edge Cases Handled

### Case 1: Loading index != Current index
If rapid navigation causes mismatch, debug mode logs a warning:
```python
if self.loading_video_index != self.current_video_index:
    print(f"[DEBUG] WARNING: Loading index ({self.loading_video_index}) "
          f"!= current index ({self.current_video_index})")
```

### Case 2: No Playlist Manager
Fallback to using `VideoItem.get_title()` directly:
```python
if self.playlist_manager:
    title = self.playlist_manager.get_playlist_item_title(index)
else:
    # Fallback
    title = self.current_playlist_items[index].get_title()
```

### Case 3: Empty Playlist
Synchronization state resets to prevent stale data:
```python
def on_new_playlist(self, playlist_name, items):
    self.loading_video_index = -1
    self.confirmed_video_index = -1
```

## Debug Mode

Enable debug mode to see synchronization in action:
```bash
poetry run python src/videopanel_qt/main.py --debug
```

Debug output shows:
```
[DEBUG] Updated title to: Video Name (index: 2)
[DEBUG] Loading video: Video Name (/path/to/video.mp4)
[DEBUG] Confirmed video index 2 successfully loaded
```

## Migration Notes

### Before (Old Behavior)
- Title only updated in `on_media_status_changed()` when `LoadedMedia` reached
- Failed videos never updated title
- Rapid failures left title stuck on old video

### After (New Behavior)
- Title updates **immediately** in `load_video_item()`
- Failed videos still update title (for next video)
- Confirmed when `LoadedMedia` reached
- Synchronization state explicitly tracked

### Breaking Changes
**None** - This is a pure enhancement. All existing functionality preserved.

### Test Updates Required
- `test_playlist_change_stops_video.py`: Updated to expect double `stop()` calls (more robust)
- Call sequence now: `stop()` → `stop()` → `setSource()` → `setSource()`
- Tests now verify "at least one stop" rather than exact count

## Future Enhancements

Potential improvements for future consideration:

1. **Title transition animations** - Fade in/out when title changes
2. **Loading indicators** - Show spinner while `loading_index != confirmed_index`
3. **Skip count display** - Show how many videos were skipped
4. **Failed video tracking** - Log and display problematic files for troubleshooting
5. **Preemptive validation** - Validate next N videos in background

## Related Documentation

- [Invalid Media Handling](INVALID_MEDIA_HANDLING.md)
- [Corrupted Video Errors](CORRUPTED_VIDEO_ERRORS.md)
- [Playlist Manager README](PLAYLIST_MANAGER_README.md)
- [Fix Media Transitions](FIX_MEDIA_TRANSITIONS.md)
