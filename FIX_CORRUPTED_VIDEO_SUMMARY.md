# Fix for Corrupted Video File Errors During Playlist Changes

## Summary

Fixed FFmpeg decoder errors (`Packet corrupt`, `Invalid NAL unit`, `partial file`) that appear when changing video files, especially during playlist transitions. These errors typically occur when files are being accessed while still being written, copied, or are genuinely corrupted.

## Changes Made

### 1. Enhanced FFmpeg Error Suppression
**File**: `src/videopanel_qt/main.py` (lines 16-21)

Added `FFREPORT` environment variable to suppress decoder-level warnings:
```python
os.environ["FFREPORT"] = "level=fatal"  # Only show fatal FFmpeg errors
```

This prevents stderr noise from:
- `[mov,mp4,...] Packet corrupt (stream = 0, dts = ...)`
- `[h264 @ ...] Invalid NAL unit size (... > ...)`
- `[h264 @ ...] missing picture in access unit with size ...`
- `[mov,mp4,...] stream 0, offset 0x...: partial file`

### 2. Improved Stalled Media Detection
**File**: `src/videopanel_qt/main.py` - `MediaEventHandler.on_media_status_changed()`

Added handling for `StalledMedia` status:
```python
elif status == QMediaPlayer.MediaStatus.StalledMedia:
    self.logger.warning("[Python] Media playback stalled - possible corruption")
    if self.load_timeout_timer and not self.load_timeout_timer.isActive():
        self.load_timeout_timer.start(3000)  # 3-second recovery
```

Detects when playback stalls due to corruption and triggers automatic recovery.

### 3. Load Timeout Timer Activation
**File**: `src/videopanel_qt/main.py` - `MediaEventHandler.on_media_status_changed()`

Start timeout timer when media begins loading:
```python
elif status == QMediaPlayer.MediaStatus.LoadingMedia:
    if self.load_timeout_timer:
        self.load_timeout_timer.start(5000)  # 5-second timeout
```

Prevents application from hanging on severely corrupted files.

### 4. Documentation Updates

**Created**: `CORRUPTED_VIDEO_ERRORS.md`
- User-facing guide explaining each error type
- Common causes and when they occur
- Practical solutions and prevention strategies
- Testing and debugging tips

**Updated**: `INVALID_MEDIA_HANDLING.md`
- Added FFmpeg error types and causes
- Documented new stalled media handling
- Updated with FFREPORT environment variable
- Enhanced timeout behavior documentation

### 5. Verification Test

**Created**: `test_corrupted_handling.py`
- Verifies environment variables are set correctly
- Checks MediaEventHandler has required methods
- Validates documentation completeness
- Run with: `poetry run python test_corrupted_handling.py`

## Error Flow

### Before Fix:
```
User changes file → FFmpeg tries to decode → Decoder errors spam console
→ No automatic recovery → User sees error noise
```

### After Fix:
```
User changes file → FFmpeg tries to decode → Errors suppressed by FFREPORT
→ StalledMedia detected → 3-second recovery timer → Skip to next video
→ Clean logs, automatic recovery
```

## Testing

### Run Verification Test:
```bash
cd /home/erik/videopanel-qt
poetry run python test_corrupted_handling.py
```

### Test with Corrupted Files:
```bash
python create_test_media.py  # Creates test files in test_media/
poetry run python src/videopanel_qt/main.py --debug
```

### Expected Output (Before):
```
[mov,mp4,m4a,3gp,3g2,mj2 @ 0x...] Packet corrupt (stream = 0, dts = 6006).
[h264 @ 0x...] Invalid NAL unit size (40229 > 10885).
[h264 @ 0x...] missing picture in access unit with size 10889
[mov,mp4,m4a,3gp,3g2,mj2 @ 0x...] stream 0, offset 0x41a52: partial file
```

### Expected Output (After):
```
2024-11-02 - videopanel_qt.main - WARNING - [Python] Media playback stalled - possible corruption
2024-11-02 - videopanel_qt.main - INFO - [Python] Handling invalid media - attempting to skip
2024-11-02 - videopanel_qt.main - INFO - [Python] Skipping to next video in playlist
```

## Prevention Tips

### 1. Atomic File Operations
```bash
# Use temporary file + move for atomic operations
cp source.mp4 /playlist/video.mp4.tmp
mv /playlist/video.mp4.tmp /playlist/video.mp4
```

### 2. Pre-validate Files
```bash
ffprobe -v error video.mp4 || echo "Corrupted"
```

### 3. Add Time Buffers
```yaml
# In playlist.yaml
- Name: Evening
  StartTime: sunset
  NotBefore: "18:30"  # Buffer time for file writing
  Videos:
    - waterdrop.mp4
```

## Compatibility

✅ **Backward compatible** - no breaking changes  
✅ **Qt 6.x** - all features supported  
✅ **FFmpeg backend** - environment variables respected  
✅ **Existing tests** - all pass without modification

## Files Modified

1. `src/videopanel_qt/main.py` - Enhanced error handling + FFmpeg suppression
2. `INVALID_MEDIA_HANDLING.md` - Updated technical documentation  
3. `CORRUPTED_VIDEO_ERRORS.md` - New user-facing guide
4. `test_corrupted_handling.py` - New verification test

## Related Documentation

- See `CORRUPTED_VIDEO_ERRORS.md` for user guide and troubleshooting
- See `INVALID_MEDIA_HANDLING.md` for technical implementation details
- See `INVALID_MEDIA_HANDLING.md` section on timeout protection
- See `TESTING_README.md` for how to run tests

## Commit Message

```
fix: suppress FFmpeg decoder errors during playlist changes

- Add FFREPORT=level=fatal to suppress packet corruption warnings
- Detect StalledMedia status and trigger 3s recovery timer
- Start load timeout timer on LoadingMedia status (5s)
- Add comprehensive documentation for corrupted video errors
- Create verification test for error handling flow

Fixes errors when accessing files during write operations:
• Packet corrupt (stream = 0, dts = ...)
• Invalid NAL unit size
• missing picture in access unit
• partial file errors

The application now gracefully skips corrupted/incomplete videos
and continues playback without console noise.
```
