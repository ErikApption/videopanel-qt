# Corrupted Video File Errors - Understanding and Resolution

## Error Messages Encountered

When changing video files or during playlist transitions, you may see FFmpeg errors like:

```
[mov,mp4,m4a,3gp,3g2,mj2 @ 0x740dd82d32c0] Packet corrupt (stream = 0, dts = 6006).
[h264 @ 0x740dd8197780] Invalid NAL unit size (40229 > 10885).
[h264 @ 0x740dd8197780] missing picture in access unit with size 10889
[mov,mp4,m4a,3gp,3g2,mj2 @ 0x740dd82d32c0] stream 0, offset 0x41a52: partial file
```

## What These Errors Mean

### 🔴 Packet Corrupt
**Technical**: The MP4 container's packet data is malformed at the decode timestamp (DTS) position.

**Plain English**: The video file's data structure is damaged - like trying to read a book with torn/missing pages.

**Common Causes**:
- File was accessed while still being written by another program
- Incomplete file transfer or download
- Disk corruption or filesystem issues
- File was manually edited or truncated

### 🔴 Invalid NAL Unit Size
**Technical**: H.264 video codec's Network Abstraction Layer unit has incorrect size metadata.

**Plain English**: The video's internal frame data claims to be bigger than the actual available data.

**Common Causes**:
- Video encoding error or corruption during creation
- File modification after encoding
- Codec version mismatch

### 🔴 Missing Picture in Access Unit
**Technical**: Expected video frame data is absent from the access unit.

**Plain English**: The video is missing frames that should be there - like a movie with missing scenes.

**Common Causes**:
- Corrupted video encoder output
- File truncation during writing
- Streaming interruption during capture

### 🔴 Partial File
**Technical**: Container format EOF marker indicates more data should exist than is actually present.

**Plain English**: The file says it should be longer than it actually is - like a book missing its final chapters.

**Common Causes**:
- **Most common**: File accessed during active writing/copying
- Upload/download interrupted
- Disk full during video recording
- Process killed during file save

## When Do These Errors Occur?

### During Playlist Changes
The most common scenario is when the PlaylistManager switches playlists and the new video files are:
1. Still being copied/moved by another process
2. Accessed before write buffers are flushed
3. Located on slow/network storage
4. Being written by a recording application

### Example Timeline:
```
14:00 - Afternoon playlist ends
14:00 - Evening playlist scheduled to start
14:00 - Video file "waterdrop.mp4" accessed
14:00 - ERROR: File was still being written by encoder
```

## Implemented Solutions ✅

### 1. FFmpeg Error Suppression
**File**: `src/videopanel_qt/main.py`

```python
os.environ["FFREPORT"] = "level=fatal"
```

**Effect**: Suppresses decoder-level warnings while still allowing critical errors through.

### 2. Enhanced Media Status Handling
**File**: `src/videopanel_qt/main.py` - `MediaEventHandler.on_media_status_changed()`

```python
elif status == QMediaPlayer.MediaStatus.StalledMedia:
    self.logger.warning("[Python] Media playback stalled - possible corruption")
    if self.load_timeout_timer and not self.load_timeout_timer.isActive():
        self.load_timeout_timer.start(3000)
```

**Effect**: Detects stalled playback and automatically skips to next video after 3 seconds.

### 3. Load Timeout Protection
**Effect**: 5-second timeout prevents hanging on severely corrupted files.

### 4. Automatic Recovery
**Effect**: Application automatically skips corrupted videos and continues with the next item in the playlist.

## How to Fix the Root Cause

### Option 1: Ensure Files Are Complete
If you're copying/generating videos:

```bash
# Bad - might access file while copying
cp source.mp4 /playlist/waterdrop.mp4

# Good - atomic operation
cp source.mp4 /playlist/waterdrop.mp4.tmp && mv /playlist/waterdrop.mp4.tmp /playlist/waterdrop.mp4
```

### Option 2: Pre-validate Videos
Use FFmpeg to verify files before adding to playlist:

```bash
ffmpeg -v error -i waterdrop.mp4 -f null - 2>&1 | grep -q error && echo "Corrupted" || echo "OK"
```

### Option 3: Add NotBefore Time Constraint
In `playlist.yaml`, ensure files have time to finish writing:

```yaml
- Name: Evening
  StartTime: sunset-01:00:00
  NotBefore: "18:30"  # Add 30min buffer after expected sunset time
  Videos:
    - waterdrop.mp4
```

### Option 4: Use M3U with Validation
Create a script that validates files before adding to M3U:

```python
import subprocess
from pathlib import Path

def validate_video(video_path):
    """Returns True if video is playable"""
    result = subprocess.run(
        ['ffprobe', '-v', 'error', video_path],
        capture_output=True,
        timeout=5
    )
    return result.returncode == 0

valid_videos = []
for video in Path('videos/').glob('*.mp4'):
    if validate_video(video):
        valid_videos.append(video)

# Write to M3U
with open('morning.m3u', 'w') as f:
    f.write('#EXTM3U\n')
    for video in valid_videos:
        f.write(f'{video}\n')
```

## Monitoring and Debugging

### Enable Debug Mode
```bash
poetry run python src/videopanel_qt/main.py --debug
```

This shows:
- Current video file being played
- Playlist name and transitions
- Detailed status changes

### Check Application Logs
Look for these indicators of healthy operation:
```
[Python] Media loaded successfully and ready to play
[Python] Starting automatic playback...
```

Versus problematic operation:
```
[Python] Media playback stalled - possible corruption or incomplete file
[Python] Started stall recovery timer (3s)
[Python] Handling invalid media - attempting to skip to next video
```

## Testing with Known-Corrupted Files

Use the test media generator:

```bash
python create_test_media.py
```

This creates various corrupted files in `test_media/` that trigger the error handling.

## Expected Behavior Now

1. **Corrupted video encountered** → FFmpeg errors suppressed (stderr redirected)
2. **Media status changes to `StalledMedia`** → 3-second recovery timer starts
3. **Timer expires or `InvalidMedia` detected** → Skip to next video
4. **Next video loads** → Playback continues seamlessly

## Still Seeing Errors?

If FFmpeg errors still appear in console:

1. **Check environment variables** are set before Qt import
2. **Verify FFmpeg version** supports `FFREPORT` environment variable
3. **Consider redirecting stderr** in `run.sh` script:
   ```bash
   poetry run python src/videopanel_qt/main.py 2>/dev/null
   ```

## Summary

✅ **Errors are normal** when files are accessed during writing  
✅ **Automatic recovery** skips problematic videos  
✅ **FFmpeg warnings suppressed** to keep logs clean  
✅ **Application continues** without user intervention  
✅ **Add file validation** to prevent issues proactively
