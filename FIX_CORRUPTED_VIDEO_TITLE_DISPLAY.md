# Fix: Media Status Not Displaying During Corrupted Video Playback

## Problem Description

When the application encounters a corrupted video file that triggers FFmpeg errors like:
```
[mov,mp4,m4a,3gp,3g2,mj2 @ 0x...] Packet corrupt (stream = 0, dts = ...)
[h264 @ 0x...] Invalid NAL unit size (... > ...)
[h264 @ 0x...] missing picture in access unit with size ...
[mov,mp4,m4a,3gp,3g2,mj2 @ 0x...] stream 0, offset 0x...: partial file
```

The media status display in the UI would:
1. Show the corrupted video's title
2. Keep showing that title even when the video fails to load
3. Not update the display when automatically skipping to the next video
4. Eventually show the correct title only after the next valid video starts playing

### Root Cause

The `PlaylistInfo.currentItemTitle` was being updated **immediately** when `load_video_item()` was called, **before** confirming that the media could actually be loaded successfully. This meant:

1. Corrupted video's title is set when we **attempt** to load it
2. Video enters `LoadingMedia` state
3. Video encounters corruption → enters `StalledMedia` or `InvalidMedia` state
4. Recovery mechanism triggers → attempts to skip to next video
5. Next video's title is set when we **attempt** to load it
6. Brief window where corrupted video's title is still displayed

The timing issue was especially visible when:
- The corrupted video fails immediately (instant `InvalidMedia`)
- The stall recovery timer takes 3 seconds to trigger
- Multiple corrupted videos appear in sequence

## Solution Implemented

### Defer Title Updates Until Success

Changed the title update logic to only set `playlistInfo.currentItemTitle` **after** the media successfully reaches `LoadedMedia` status, not when we first attempt to load it.

### Changes Made

#### 1. `load_video_item()` Method
**Before:**
```python
self.media_player.setSource(QUrl.fromLocalFile(video_path))
# ... logging ...

# Update the current item title via PlaylistManager
if self.playlist_manager:
    title = self.playlist_manager.get_playlist_item_title(self.current_video_index)
    self.playlist_info.setCurrentItemTitle(title)  # ❌ Sets title before confirming load
```

**After:**
```python
self.media_player.setSource(QUrl.fromLocalFile(video_path))
# ... logging ...

# DO NOT update title here - wait until LoadedMedia status to confirm video is playable
# Title will be updated in on_media_status_changed() when status becomes LoadedMedia
```

#### 2. `next_video()` Method
**Before:**
```python
self.load_video_item(next_item)
if self.playlist_manager:
    title = self.playlist_manager.get_playlist_item_title(self.current_video_index)
    self.playlist_info.setCurrentItemTitle(title)  # ❌ Sets title before confirming load
```

**After:**
```python
self.load_video_item(next_item)
# Title will be updated in on_media_status_changed() when status becomes LoadedMedia
```

#### 3. `previous_video()` Method
Same change as `next_video()` - removed immediate title update.

#### 4. `on_new_playlist()` Method
**Before:**
```python
if items and self.media_player:
    self.load_video_item(items[0])
    # Also set current item title using PlaylistManager API
    if self.playlist_manager:
        title = self.playlist_manager.get_playlist_item_title(self.current_video_index)
        self.playlist_info.setCurrentItemTitle(title)  # ❌ Sets title before confirming load
```

**After:**
```python
if items and self.media_player:
    self.load_video_item(items[0])
    # Title will be updated in on_media_status_changed() when LoadedMedia is reached
```

#### 5. `on_media_status_changed()` Method - **The Key Addition**
**Added** title update logic when media successfully loads:

```python
if status == QMediaPlayer.MediaStatus.LoadedMedia:
    self.logger.info("[Python] Media loaded successfully and ready to play")
    # Stop the timeout timer since media loaded successfully
    if self.load_timeout_timer and self.load_timeout_timer.isActive():
        self.load_timeout_timer.stop()
    
    # NOW update the title - only when we know the media is valid and loaded ✅
    if self.playlist_manager:
        title = self.playlist_manager.get_playlist_item_title(self.current_video_index)
        self.playlist_info.setCurrentItemTitle(title)
        if self.debug_mode:
            print(f"[DEBUG] Updated display title to: {title}")
    
    # Automatically start playback when media is loaded
    if self.media_player:
        self.logger.info("[Python] Starting automatic playback...")
        self.media_player.play()
```

## Behavior After Fix

### Normal Video Playback
1. `load_video_item()` called → starts loading video
2. Media enters `LoadingMedia` state → no title update yet
3. Media reaches `LoadedMedia` state → **title updates now** ✅
4. Playback starts → UI shows correct title

### Corrupted Video Handling
1. `load_video_item()` called for corrupted video → starts loading
2. Media enters `LoadingMedia` state → no title update yet
3. Media detects corruption → enters `StalledMedia` or `InvalidMedia` state
4. **Title never updates** because we never reached `LoadedMedia` ✅
5. Recovery mechanism triggers → `next_video()` called
6. Next video loads → cycle repeats
7. Next valid video reaches `LoadedMedia` → **title updates directly to valid video** ✅

### Benefits
- ✅ No display of corrupted video titles
- ✅ Seamless transition from corrupted to valid videos
- ✅ No confusing title flickering
- ✅ UI only shows titles for videos that actually play
- ✅ Works with stall recovery timer (3s timeout)
- ✅ Works with load timeout timer (5s timeout)

## Edge Cases Handled

### Multiple Consecutive Corrupted Videos
If the playlist has several corrupted videos in a row:
1. Each corrupted video tries to load
2. Each fails before reaching `LoadedMedia`
3. Recovery mechanism skips through them
4. First valid video's title is displayed
5. **Previous corrupted video titles are never shown** ✅

### Playlist Changes
When a new playlist activates:
1. Old video stops
2. First video of new playlist starts loading
3. Title updates only when first video successfully loads
4. If first video is corrupted, it gets skipped and next video's title shows

### Timeout Scenarios
- **5-second load timeout**: If video takes too long to load, recovery triggers before title update
- **3-second stall timeout**: If video stalls, recovery triggers before title update

## Testing

### Manual Testing
1. Create a playlist with corrupted videos:
   ```bash
   python create_test_media.py
   ```

2. Run the application with debug mode:
   ```bash
   poetry run python src/videopanel_qt/main.py --debug
   ```

3. Observe the media status display:
   - Should **not** show corrupted video titles
   - Should smoothly transition to valid video titles
   - Debug output should show "Updated display title to: ..." only for valid videos

### Expected Debug Output
```
[DEBUG] Loading video: corrupted_file.mp4 (...)
[Python] Media status changed: LoadingMedia
[Python] Started load timeout timer (5s)
[Python] Media status changed: InvalidMedia
[Python] Invalid media detected - file format unsupported or corrupted
[Python] Handling invalid media - attempting to skip to next video
[Python] Skipping to next video in playlist
[DEBUG] Switching to next video: valid_video.mp4
[DEBUG] Loading video: valid_video.mp4 (...)
[Python] Media status changed: LoadingMedia
[Python] Media status changed: LoadedMedia
[Python] Media loaded successfully and ready to play
[DEBUG] Updated display title to: valid_video.mp4  ← Title updates HERE
[Python] Starting automatic playback...
```

## Related Issues

This fix complements the existing error handling mechanisms:
- FFmpeg error suppression (`FFREPORT=level=fatal`)
- Invalid media status detection
- Stalled media recovery
- Load timeout protection

All documented in:
- `CORRUPTED_VIDEO_ERRORS.md`
- `INVALID_MEDIA_HANDLING.md`

## Files Modified

- `src/videopanel_qt/main.py`:
  - `MediaEventHandler.load_video_item()` - Removed immediate title update
  - `MediaEventHandler.next_video()` - Removed immediate title update  
  - `MediaEventHandler.previous_video()` - Removed immediate title update
  - `MediaEventHandler.on_new_playlist()` - Removed immediate title update
  - `MediaEventHandler.on_media_status_changed()` - **Added** title update on `LoadedMedia`

## Summary

By deferring the title update until we **confirm** the media is playable (via `LoadedMedia` status), the UI now correctly reflects only successfully loaded videos. Corrupted videos that fail before reaching `LoadedMedia` never have their titles displayed, providing a much cleaner user experience during error recovery scenarios.
