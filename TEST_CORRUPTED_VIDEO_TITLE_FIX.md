# Testing the Corrupted Video Title Display Fix

## Test Setup

### 1. Create Test Media Files

Run the test media generator to create corrupted files:
```bash
cd /home/erik/videopanel-qt
python create_test_media.py
```

This creates files in `test_media/` directory including:
- `empty_video.mp4` - 0 bytes (empty file)
- `fake_video.mp4` - text file with .mp4 extension
- `corrupted_header.mp4` - file with invalid MP4 header
- Various valid video files for comparison

### 2. Create Test Playlist

Create a `test_corrupted_playlist.yaml`:
```yaml
Playlists:
  - Name: Test Corrupted
    StartTime: "00:00"
    Videos:
      - test_media/fake_video.mp4          # Will fail immediately
      - test_media/corrupted_header.mp4    # Will stall
      - test_media/empty_video.mp4         # Will fail immediately
      - waterdrop.mp4                      # Valid video (if exists)
```

### 3. Run Application

```bash
poetry run python src/videopanel_qt/main.py --debug --playlist test_corrupted_playlist.yaml --fullscreen
```

## Expected Behavior (After Fix)

### Scenario 1: Single Corrupted Video Followed by Valid Video

**Playlist:**
1. corrupted.mp4 (corrupted)
2. valid.mp4 (valid)

**Expected Console Output:**
```
[DEBUG] Loading video: corrupted.mp4 (...)
[Python] Media status changed: LoadingMedia
[Python] Started load timeout timer (5s)
[Python] Media status changed: InvalidMedia
[Python] Invalid media detected - file format unsupported or corrupted
[Python] Handling invalid media - attempting to skip to next video
[Python] Skipping to next video in playlist
[DEBUG] Switching to next video: valid.mp4
[DEBUG] Loading video: valid.mp4 (...)
[Python] Media status changed: LoadingMedia
[Python] Media status changed: LoadedMedia
[Python] Media loaded successfully and ready to play
[DEBUG] Updated display title to: valid.mp4  ← IMPORTANT: Title updates here
[Python] Starting automatic playback...
```

**Expected UI Behavior:**
- ❌ Title should **NOT** show "corrupted.mp4" at any point
- ✅ Title should show "valid.mp4" once it starts playing
- ✅ Progress bar should start moving when valid.mp4 plays

### Scenario 2: Multiple Consecutive Corrupted Videos

**Playlist:**
1. corrupted1.mp4 (corrupted)
2. corrupted2.mp4 (corrupted)
3. corrupted3.mp4 (corrupted)
4. valid.mp4 (valid)

**Expected Behavior:**
- All three corrupted videos are skipped automatically
- Title display shows **nothing** or remains at previous valid video title
- When valid.mp4 loads successfully, title updates to "valid.mp4"
- **No flickering** through corrupted video titles

### Scenario 3: Stalled Media (Partial File)

**When media enters `StalledMedia` state:**

**Expected Console Output:**
```
[Python] Media status changed: StalledMedia
[Python] Media playback stalled - possible corruption or incomplete file
[Python] Started stall recovery timer (3s)
... 3 seconds pass ...
[Python] Handling invalid media - attempting to skip to next video
```

**Expected UI Behavior:**
- Stalled video's title is **NOT** displayed
- After 3-second recovery timer, skips to next video
- Next video's title shows only when it successfully loads

### Scenario 4: Playlist Change During Corrupted Video

**Steps:**
1. Currently playing: valid1.mp4
2. Time-based playlist change occurs
3. New playlist starts with corrupted.mp4
4. Auto-skips to valid2.mp4

**Expected Behavior:**
- Playlist name updates immediately to new playlist
- Title shows "valid1.mp4" until valid2.mp4 successfully loads
- Title **does not** briefly show "corrupted.mp4"
- Smooth transition from valid1.mp4 title → valid2.mp4 title

## Verification Checklist

### ✅ Title Update Timing
- [ ] Title updates **only** when `LoadedMedia` status is reached
- [ ] Title does **not** update during `LoadingMedia` status
- [ ] Title does **not** update when `InvalidMedia` occurs
- [ ] Title does **not** update when `StalledMedia` occurs

### ✅ Error Recovery
- [ ] Corrupted videos are automatically skipped
- [ ] Stall recovery timer (3s) triggers for stalled media
- [ ] Load timeout timer (5s) triggers for hanging loads
- [ ] Application continues to next video after errors

### ✅ UI Display Consistency
- [ ] MediaPlayerStatus widget shows correct title
- [ ] No title flickering when skipping corrupted videos
- [ ] Progress bar corresponds to displayed video
- [ ] Playback controls work correctly

### ✅ Debug Output
When running with `--debug`:
- [ ] Shows "Loading video: ..." for each attempt
- [ ] Shows "Updated display title to: ..." only for successful loads
- [ ] Shows "Media status changed: ..." for all status transitions
- [ ] Shows "Switching to next video: ..." when skipping

## Manual Testing Steps

### Test 1: Verify No Title for Corrupted Videos

1. Start application with test playlist containing corrupted videos
2. Watch the media status display (usually top-right corner)
3. **Verify:** Status should not display corrupted video filenames
4. **Verify:** Status should jump directly to first valid video's title

### Test 2: Verify Console Output

1. Run with `--debug` flag
2. Watch console for "Updated display title to: ..." messages
3. **Verify:** This message appears **only** for videos that successfully load
4. **Verify:** Message does **not** appear for corrupted videos

### Test 3: Verify Recovery Timing

1. Use a partially corrupted video that causes stalling
2. Watch for "Media playback stalled" message
3. Count approximately 3 seconds
4. **Verify:** Application automatically skips to next video
5. **Verify:** Title updates when next valid video loads

### Test 4: Verify Multiple Corrupted Videos

1. Create playlist with 5+ corrupted videos followed by 1 valid video
2. Start application
3. **Verify:** Application skips through all corrupted videos
4. **Verify:** Title only appears when valid video starts
5. **Verify:** Process takes approximately 15-25 seconds (3-5s per corrupted video)

## Before vs After Comparison

### BEFORE the Fix ❌

**Observed Behavior:**
```
[Title Display] → "corrupted1.mp4" (brief flash)
                → "corrupted2.mp4" (brief flash)
                → "Loading..." or stuck on corrupted name
                → Eventually: "valid.mp4"
```

**User Experience:**
- Confusing flashing of corrupted filenames
- Unclear which video is actually playing
- Title might get "stuck" on corrupted video name

### AFTER the Fix ✅

**Observed Behavior:**
```
[Title Display] → (previous video title or blank)
                → "valid.mp4" (smooth transition)
```

**User Experience:**
- Clean, no flickering
- Title only shows videos that actually play
- Clear indication of current playback

## Automated Test Scenarios

If implementing automated tests, verify:

```python
def test_title_not_set_for_corrupted_video():
    """Title should not update until LoadedMedia status."""
    handler = MediaEventHandler(playlist_info, debug_mode=False)
    handler.media_player = mock_media_player
    
    # Simulate loading a corrupted video
    handler.load_video_item(corrupted_video_item)
    
    # Verify title has NOT been updated yet
    assert playlist_info.currentItemTitle != corrupted_video_item.get_title()
    
    # Simulate LoadedMedia status
    handler.on_media_status_changed(QMediaPlayer.MediaStatus.LoadedMedia)
    
    # NOW title should be updated
    assert playlist_info.currentItemTitle == corrupted_video_item.get_title()

def test_title_not_set_for_invalid_media():
    """Title should not update when media becomes invalid."""
    handler = MediaEventHandler(playlist_info, debug_mode=False)
    handler.media_player = mock_media_player
    handler.current_video_index = 0
    
    # Load corrupted video
    handler.load_video_item(corrupted_video_item)
    previous_title = playlist_info.currentItemTitle
    
    # Simulate InvalidMedia status
    handler.on_media_status_changed(QMediaPlayer.MediaStatus.InvalidMedia)
    
    # Title should remain unchanged
    assert playlist_info.currentItemTitle == previous_title
```

## Success Criteria

The fix is successful if:

1. ✅ **No corrupted video titles appear in the UI**
2. ✅ **Smooth transitions between valid videos**
3. ✅ **Console debug output shows title updates only for successful loads**
4. ✅ **Recovery mechanisms work correctly (3s stall, 5s timeout)**
5. ✅ **Existing functionality unchanged (normal video playback works)**
6. ✅ **Playlist changes work correctly**
7. ✅ **Multiple consecutive corrupted videos handled gracefully**

## Known Limitations

### Brief Delay Before Title Appears
When starting a new playlist or skipping videos, there may be a brief moment (< 1 second) where the title is blank or shows the previous video. This is expected and much better than showing corrupted video names.

### First Video Load
When the application first starts, the title will be blank until the first video successfully loads. This is intentional and provides better UX than showing a title that might not play.

## Related Files

- `src/videopanel_qt/main.py` - MediaEventHandler implementation
- `src/videopanel_qt/qml/Main/MediaPlayerStatus.qml` - UI component
- `FIX_CORRUPTED_VIDEO_TITLE_DISPLAY.md` - Technical documentation
- `CORRUPTED_VIDEO_ERRORS.md` - Error explanation
- `INVALID_MEDIA_HANDLING.md` - Error handling overview
