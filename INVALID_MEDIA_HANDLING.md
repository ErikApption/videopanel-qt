# Invalid Media File Handling Improvements

## Problem Description
When the MediaPlayer encounters invalid video files, users experience:
- Verbose Qt multimedia error messages like "Your platform doesn't support hardware accelerated AV1 decoding"
- "Get current frame error" messages flooding the console
- Poor user experience with unclear error handling
- Potential application hanging on severely corrupted files

## Solutions Implemented

### 1. Qt Logging Suppression
**File**: `src/videopanel_qt/main.py` (lines 12-18)

Added Qt environment variables to suppress verbose multimedia logging:
```python
os.environ["QT_LOGGING_RULES"] = (
    "qt.multimedia.ffmpeg*=false;"
    "qt.multimedia.decoder*=false;"
    "qt.multimedia.mediaformat*=false;"
    "default=true"
)
```

**Benefits**:
- Eliminates noisy "AV1 decoding" and "Get current frame error" messages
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
- Improved logging consistency throughout

### 6. Public API for Validation
**File**: `src/videopanel_qt/main.py` (MediaEventHandler class)

Added `is_video_file_valid()` method:
- Public interface for playlist manager to validate files
- Can be used for batch validation of playlist items
- Enables proactive filtering of invalid files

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
- Same API for external integrations