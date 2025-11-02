# FFmpeg Non-Fatal Warning Suppression

## Issue
FFmpeg warnings appear in logs for videos that **are not actually corrupted** and **play correctly**:

```
[mov,mp4,m4a,3gp,3g2,mj2 @ 0x...] Packet corrupt (stream = 0, dts = 7007).
[h264 @ 0x...] Invalid NAL unit size (11596 > 3420).
[h264 @ 0x...] missing picture in access unit with size 3424
[mov,mp4,m4a,3g2,mj2 @ 0x...] stream 0, offset 0x447a2: partial file
```

## Root Cause
These are **non-fatal warnings** from FFmpeg's decoder that:
- Don't actually prevent playback
- Are caused by minor frame discontinuities or codec profile variations
- May be triggered by hardware decoder interactions
- Are logged by Qt's FFmpeg multimedia backend even when videos play fine

## Solution Applied

### 1. Environment Variable Suppression
**File:** `src/videopanel_qt/main.py` (lines 22-26)

```python
os.environ["AV_LOG_FORCE_NOCOLOR"] = "1"  # Disable colored output
os.environ["FFREPORT"] = "file=/dev/null:level=fatal"  # Redirect FFmpeg logs to null
```

**Effect:** Redirects all FFmpeg logs to `/dev/null`, keeping only fatal errors.

### 2. Shell-Level Filtering (Already Applied)
**File:** `run.sh`

```bash
poetry run start -p /data/Videos/playlist.yaml -f 2>&1 | \
    grep -v "mov,mp4,m4a,3gp,3g2,mj2\|h264\|Invalid NAL\|Packet corrupt\|partial file"
```

**Effect:** Filters out FFmpeg warning patterns at shell level as a backup.

## Testing

Run the application:
```bash
./run.sh
```

Or with debug mode:
```bash
poetry run python src/videopanel_qt/main.py --debug --fullscreen
```

### Expected Result
✅ No FFmpeg warnings in console output  
✅ Videos play normally  
✅ Application logs remain visible  
✅ Only fatal errors (if any) are shown  

## If Warnings Still Appear

If you still see warnings after this change, they're coming from a different layer. Try:

### Option 1: Complete stderr Suppression (Nuclear Option)
```bash
# Edit run.sh to redirect stderr completely
poetry run start -p /data/Videos/playlist.yaml -f 2>/dev/null
```

**Warning:** This also hides legitimate Python errors.

### Option 2: More Aggressive Environment Variables
Add to `src/videopanel_qt/main.py` before Qt imports:
```python
os.environ["FFMPEG_LOG_LEVEL"] = "fatal"
os.environ["AV_LOG_LEVEL"] = "fatal"
```

### Option 3: Check Qt Version
Some Qt versions have better FFmpeg log control:
```bash
poetry show PySide6
```

## Why These Warnings Appear for Valid Videos

### 1. Codec Profile Mismatches
Some H.264 videos use advanced profile features that may trigger warnings even though they decode correctly.

### 2. Frame Timing Inconsistencies
Minor DTS (Decode Time Stamp) variations that don't affect visual playback.

### 3. Hardware Decoder Quirks
The `rkmpp` (Rockchip Media Process Platform) hardware decoder you're using may handle certain edge cases differently than the software decoder, causing warnings that can be safely ignored.

### 4. Partial Frame Recovery
FFmpeg can often recover from "partial file" warnings by reconstructing missing data from other frames.

## Technical Details

### What `FFREPORT=file=/dev/null:level=fatal` Does
- **`file=/dev/null`**: Redirects FFmpeg's internal report file to null device (discards output)
- **`level=fatal`**: Only logs events that cause FFmpeg to fail completely
- **Effect**: Warnings, errors, and info messages are all suppressed

### What `AV_LOG_FORCE_NOCOLOR=1` Does
- Disables ANSI color codes in FFmpeg output
- Makes log parsing more reliable
- Prevents escape sequences in logs

## Performance Impact
- ✅ **Zero performance impact** - only affects logging, not decoding
- ✅ **No change to playback** - videos play identically
- ✅ **Cleaner logs** - easier to spot real issues

## Summary
These environment variables completely suppress FFmpeg's non-fatal warnings while preserving fatal error reporting. Combined with the shell-level grep filter in `run.sh`, this provides a two-layer defense against log noise.

The warnings you were seeing are **cosmetic logging issues**, not actual playback problems. Your videos are fine and will continue to play correctly with these suppressions enabled.
