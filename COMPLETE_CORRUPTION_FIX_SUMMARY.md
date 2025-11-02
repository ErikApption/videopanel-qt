# Summary: Complete Fix for Corrupted Video Handling

## Two Distinct Issues Fixed

### Issue 1: Title Display for Corrupted Videos
**Problem:** Media status showed corrupted video filenames even when they failed to play.

**Root Cause:** Title was set immediately when attempting to load, before confirming the video was valid.

**Solution:** Defer title updates until `LoadedMedia` status is reached.

**Files Modified:**
- `src/videopanel_qt/main.py` - `MediaEventHandler` methods
- Documentation: `FIX_CORRUPTED_VIDEO_TITLE_DISPLAY.md`
- Testing Guide: `TEST_CORRUPTED_VIDEO_TITLE_FIX.md`

### Issue 2: Intermittent Corruption for Previously Working Files
**Problem:** Files that worked before showing corruption errors during playlist switches.

**Root Cause:** Files being accessed while being written/copied, network storage delays, filesystem cache issues.

**Solution:** 
1. Enhanced FFmpeg error suppression
2. Automatic retry logic (2 retries with 1s delay)
3. Shell-level error filtering

**Files Modified:**
- `src/videopanel_qt/main.py` - Added retry logic
- `run.sh` - Added grep filter for FFmpeg errors
- Documentation: `FIX_INTERMITTENT_VIDEO_CORRUPTION.md`

## Quick Reference

### Testing the Fixes

```bash
# Run with debug mode to see detailed behavior
poetry run python src/videopanel_qt/main.py --debug --playlist test_playlist.yaml

# Or use the production script (includes error filtering)
./run.sh
```

### Expected Console Output

**When a file is temporarily corrupt (being written):**
```
[Python] Media status changed: InvalidMedia
[Python] Retrying video (attempt 1/2) - file may have been temporarily locked
[DEBUG] Waiting 1 second before retry attempt 1
[DEBUG] Retry attempt for: example.mp4
[Python] Media status changed: LoadedMedia
[Python] Media loaded successfully and ready to play
[DEBUG] Updated display title to: example.mp4  ← Title appears ONLY after success
```

**When a file is permanently corrupted:**
```
[Python] Media status changed: InvalidMedia
[Python] Retrying video (attempt 1/2)
[Python] Retrying video (attempt 2/2)
[Python] Max retries (2) reached for current video
[Python] Skipping to next video in playlist
← No title ever shown for corrupted video
```

### Key Improvements

1. ✅ **No corrupted video titles displayed** - UI only shows videos that successfully load
2. ✅ **Automatic retry for transient issues** - Files being written/copied get 2 retry attempts
3. ✅ **Clean logs** - FFmpeg errors completely suppressed via environment + shell filtering
4. ✅ **Minimal delays** - Only 1-2 seconds added for failing videos
5. ✅ **Smart skipping** - Permanently corrupted files still skipped after retries
6. ✅ **Seamless transitions** - No flickering or confusing title changes

## Configuration Options

### Adjust Retry Count
In `src/videopanel_qt/main.py`, `MediaEventHandler.__init__()`:
```python
self.max_retries = 2  # Default: 2 retries (3 total attempts)
```

### Adjust Retry Delay
In `_handle_invalid_media()` method:
```python
QTimer.singleShot(1000, self._retry_current_video)  # Default: 1 second
```

### Disable Error Filtering (for debugging)
In `run.sh`, remove the grep filter:
```bash
poetry run start -p /data/Videos/playlist.yaml -f  # No grep filtering
```

## Verification Checklist

- [ ] Title only appears after video successfully loads
- [ ] Corrupted videos never show their titles in UI
- [ ] FFmpeg errors suppressed in console
- [ ] Files being written/copied successfully load after retry
- [ ] Permanently corrupted files skipped after 2 retries
- [ ] Application continues smoothly through error scenarios
- [ ] Debug mode shows retry attempts
- [ ] Normal playback unchanged

## Related Documentation

- `FIX_CORRUPTED_VIDEO_TITLE_DISPLAY.md` - Title display fix details
- `FIX_INTERMITTENT_VIDEO_CORRUPTION.md` - Retry logic details
- `TEST_CORRUPTED_VIDEO_TITLE_FIX.md` - Testing scenarios
- `CORRUPTED_VIDEO_ERRORS.md` - Original error documentation
- `INVALID_MEDIA_HANDLING.md` - Error handling overview

## Rollback Instructions

If you need to revert these changes:

```bash
# Restore original behavior
git checkout main -- src/videopanel_qt/main.py run.sh

# Or manually adjust:
# 1. Set max_retries = 0 in MediaEventHandler.__init__()
# 2. Remove grep filter from run.sh
# 3. Restore old title update locations (see git diff)
```

## Support Scenarios

### "Videos work fine locally but fail on network storage"
→ Increase retry delay to 2-3 seconds and max_retries to 3

### "Too slow when encountering corrupted files"
→ Decrease max_retries to 1 or 0

### "Need to see FFmpeg errors for debugging"
→ Remove grep filter from run.sh or set FFREPORT to log to file

### "Title takes too long to appear"
→ This is expected - title only appears after confirming video loads successfully
