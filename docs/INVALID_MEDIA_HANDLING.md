# Invalid Media File Handling Improvements

## Problem Description
When the MediaPlayer encounters invalid video files, users experience:
- Verbose Qt multimedia error messages like "Your platform doesn't support hardware accelerated AV1 decoding"
- "Get current frame error" messages flooding the console
- FFmpeg decoder errors: "Packet corrupt", "Invalid NAL unit size", "missing picture in access unit", "partial file"
- Poor user experience with unclear error handling
- Potential application hanging on severely corrupted files
- Errors when files are being written/copied while accessed by the player

## Solutions Implemented

### 1. Qt Logging Suppression
**File**: `src/videopanel_qt/main.py` (lines 12-21)

Added Qt environment variables to suppress verbose multimedia logging:
```python
os.environ["QT_LOGGING_RULES"] = (
    "qt.multimedia.ffmpeg*=false;"
    "qt.multimedia.decoder*=false;"
    "qt.multimedia.mediaformat*=false;"
    "default=true"
)
# Suppress FFmpeg's internal warnings/errors that leak through to stderr
# This reduces noise from corrupted/partial video files during playlist changes
os.environ["FFREPORT"] = "level=fatal"  # Only show fatal FFmpeg errors
```

**Benefits**:
- Eliminates noisy "AV1 decoding" and "Get current frame error" messages
- Suppresses FFmpeg decoder warnings about packet corruption, NAL unit errors
- Reduces stderr noise from "partial file" and "stream offset" messages
- Keeps application logs clean and focused
- Maintains important error information while hiding implementation details

### 2. Enhanced Error Handling
**File**: `src/videopanel_qt/main.py` (MediaEventHandler class)

#### Improved `on_error_occurred` method:
- Uses proper logging instead of print statements
- Categorizes different error types (Resource, Format, Network, Access)
- Automatically attempts recovery by skipping to next video
- Calls `_handle_invalid_media()` for consistent error recovery

#### New `_handle_invalid_media` method:
- Centralized handling of invalid media files
- Automatically skips to next video in playlist if available
- Gracefully stops playback when no alternatives exist
- Stops timeout timers to prevent resource leaks

### 3. File Validation
**File**: `src/videopanel_qt/main.py` (MediaEventHandler class)

#### New `_validate_video_file` method checks:
- File existence and readability
- File size (rejects 0-byte files)
- File permissions
- Common video file extensions (with warnings for uncommon types)

#### Pre-loading validation:
- Files are validated before attempting to load into MediaPlayer
- Invalid files trigger immediate recovery without Qt multimedia errors
- Reduces system resource usage on problematic files

### 4. Timeout Protection
**File**: `src/videopanel_qt/main.py` (MediaEventHandler class)

#### Features:
- 10-second timeout timer for media loading operations
- Automatically triggered when loading any media file
- Stops timer on successful load or error
- Prevents application hanging on severely corrupted files

#### Implementation:
- `load_timeout_timer`: QTimer instance with single-shot configuration
- `_on_load_timeout()`: Handler that triggers recovery on timeout
- Integrated with existing error handling flow

### 5. Status Change Improvements
**File**: `src/videopanel_qt/main.py` (MediaEventHandler class)

#### Enhanced `on_media_status_changed`:
- Uses debug logging for status changes (reduces console noise)
- Automatically handles `InvalidMedia` status
- Stops timeout timer on successful media loading
- **NEW**: Detects and handles `StalledMedia` status (corrupted/incomplete files)
- **NEW**: Starts timeout timer on `LoadingMedia` to catch hanging operations
- Improved logging consistency throughout

### 6. Public API for Validation
**File**: `src/videopanel_qt/main.py` (MediaEventHandler class)

Added `is_video_file_valid()` method:
- Public interface for playlist manager to validate files
- Can be used for batch validation of playlist items
- Enables proactive filtering of invalid files

## Common FFmpeg Errors and Their Causes

### Packet Corruption Errors
```
[mov,mp4,m4a,3gp,3g2,mj2 @ 0x...] Packet corrupt (stream = 0, dts = ...)
```
**Cause**: Video file data integrity issue - usually from:
- File being accessed while still being written/copied
- Incomplete download or interrupted transfer
- Disk corruption or bad sectors
- File format incompatibility

**Resolution**: Application automatically skips to next video via `_handle_invalid_media()`

### NAL Unit Errors  
```
[h264 @ 0x...] Invalid NAL unit size (...> ...)
[h264 @ 0x...] missing picture in access unit with size ...
```
**Cause**: H.264 video stream contains malformed Network Abstraction Layer units
- Corrupted video encoder output
- Truncated or modified video file
- Codec incompatibility or version mismatch

**Resolution**: FFmpeg errors are now suppressed via `FFREPORT=level=fatal`

### Partial File Errors
```
[mov,mp4,m4a,3gp,3g2,mj2 @ 0x...] stream 0, offset 0x...: partial file
```
**Cause**: Container format indicates more data than available
- File transfer interrupted mid-operation
- Video file accessed during encoding/writing
- Filesystem issues or disk full during write

**Resolution**: Timeout mechanism triggers skip to next video

## Usage Impact

### Before Improvements:
```
Your platform doesn't support hardware accelerated AV1 decoding
Get current frame error
Get current frame error
Get current frame error
...hundreds of similar messages...
[Application may hang or crash]
```

### After Improvements:
```
2024-10-20 - videopanel_qt.main - ERROR - Video file validation failed: /path/corrupted.mp4
2024-10-20 - videopanel_qt.main - INFO - Handling invalid media - attempting to skip to next video
2024-10-20 - videopanel_qt.main - INFO - Skipping to next video in playlist
2024-10-20 - videopanel_qt.main - INFO - Loading video: Next Video (path/to/valid.mp4)
```

## Testing

Use the provided `create_test_media.py` script to generate test files:
```bash
python create_test_media.py
```

This creates:
- Empty video files (0 bytes)
- Fake video files (text with .mp4 extension)  
- Corrupted video files (invalid headers)

## Configuration

The timeout duration can be adjusted by modifying:
```python
self.load_timeout_duration = 10000  # milliseconds
```

Qt logging rules can be customized by modifying the environment variable in the main.py file.

## Backward Compatibility

All changes are backward compatible:
- Existing functionality is preserved
- No changes to QML interface
- No changes to playlist file formats

---

## Retry Logic for Transient Failures

Files being written/copied while the playlist starts can cause transient errors. The application automatically retries before giving up:

- **2 retries** with **1-second delay** before skipping a video
- Retry count configurable via `self.max_retries` in `MediaEventHandler.__init__()`
- Retry delay configurable via `QTimer.singleShot(1000, ...)` in `_handle_invalid_media()`

**Console output for a transient error that resolves:**
```
[Python] Media status changed: InvalidMedia
[Python] Retrying video (attempt 1/2) - file may have been temporarily locked
[Python] Media status changed: LoadedMedia
[Python] Media loaded successfully and ready to play
```

**Console output for a permanently corrupted file:**
```
[Python] Media status changed: InvalidMedia
[Python] Retrying video (attempt 1/2)
[Python] Retrying video (attempt 2/2)
[Python] Max retries (2) reached for current video
[Python] Skipping to next video in playlist
```

### Adjusting Retry Behavior

```python
# In MediaEventHandler.__init__():
self.max_retries = 2  # Set to 0 to disable retries

# In _handle_invalid_media():
QTimer.singleShot(1000, self._retry_current_video)  # Increase for slow network storage
```

---

## Title Display for Corrupted Videos

Video titles update **immediately** when loading starts, not after load completes. This ensures the UI always reflects what the player is attempting, even through failures.

- Title updates in `load_video_item()` before the media player source is set
- On `LoadedMedia`: title is re-confirmed (guards against rapid concurrent changes)
- Failed videos never "blank out" the title — the next video's title appears immediately

---

## FFmpeg Warning Suppression

Non-fatal FFmpeg warnings appear for videos that play correctly. The application suppresses them:

```python
# In main.py (before Qt imports)
os.environ["AV_LOG_FORCE_NOCOLOR"] = "1"
os.environ["FFREPORT"] = "file=/dev/null:level=fatal"  # Redirect all FFmpeg logs
```

**Shell-level backup filter in `run.sh`:**
```bash
poetry run start -p /data/Videos/playlist.yaml -f 2>&1 | \
    grep -v "mov,mp4,m4a,3gp,3g2,mj2\|h264\|Invalid NAL\|Packet corrupt\|partial file"
```

If warnings still appear, they come from a different layer. Options:
- Redirect stderr completely: `poetry run ... 2>/dev/null` (hides Python errors too)
- For debugging, remove the grep filter from `run.sh`
- Same API for external integrations