# Title Synchronization - Before & After

## Visual Comparison

### ❌ BEFORE: Title Gets Stuck

```
Time  | Action                  | Video Playing | Title Displayed
------|-------------------------|---------------|------------------
T0    | Load Video 1            | -             | "Video 1"
T1    | Video 1 loads OK        | Video 1       | "Video 1" ✅
T2    | End of Video 1          | -             | "Video 1"
T3    | Start loading Video 2   | -             | "Video 1" ⚠️  <- STUCK!
T4    | Video 2 FAILS           | -             | "Video 1" ⚠️  <- STILL STUCK!
T5    | Start loading Video 3   | -             | "Video 1" ⚠️  <- STILL STUCK!
T6    | Video 3 FAILS           | -             | "Video 1" ⚠️  <- STILL STUCK!
T7    | Start loading Video 4   | -             | "Video 1" ⚠️  <- STILL STUCK!
T8    | Video 4 loads OK        | Video 4       | "Video 4" ✅  <- Finally updates!
```

**Problem**: Title only updates when video reaches `LoadedMedia` status. Failed videos never reach this state, so title remains stuck until a video successfully loads.

---

### ✅ AFTER: Title Always In Sync

```
Time  | Action                  | Video Playing | Title Displayed
------|-------------------------|---------------|------------------
T0    | Load Video 1            | -             | "Video 1" ✅  <- Updated immediately
T1    | Video 1 loads OK        | Video 1       | "Video 1" ✅  <- Confirmed
T2    | End of Video 1          | -             | "Video 1"
T3    | Start loading Video 2   | -             | "Video 2" ✅  <- Updated immediately
T4    | Video 2 FAILS           | -             | "Video 2" ✅  <- Still shows correct title
T5    | Start loading Video 3   | -             | "Video 3" ✅  <- Updated immediately
T6    | Video 3 FAILS           | -             | "Video 3" ✅  <- Still shows correct title
T7    | Start loading Video 4   | -             | "Video 4" ✅  <- Updated immediately
T8    | Video 4 loads OK        | Video 4       | "Video 4" ✅  <- Confirmed
```

**Solution**: Title updates **immediately** when `load_video_item()` is called. Failed videos don't prevent subsequent title updates. Each video gets its title displayed regardless of load success.

---

## Real-World Example

### Scenario: Playing Through a Playlist with Corrupted Files

Playlist contains:
1. `morning_news.mp4` ✅
2. `weather_update.mp4` ❌ (corrupted)
3. `traffic_report.mp4` ❌ (corrupted)  
4. `sports_highlights.mp4` ❌ (missing file)
5. `afternoon_show.mp4` ✅

### ❌ Old Behavior (User Experience)

```
[Playing morning_news.mp4]
Title: "Morning News" ✅

[morning_news.mp4 ends, trying weather_update.mp4...]
Title: "Morning News" ⚠️  <- User sees wrong title!
[weather_update.mp4 fails, trying traffic_report.mp4...]
Title: "Morning News" ⚠️  <- Still wrong!
[traffic_report.mp4 fails, trying sports_highlights.mp4...]
Title: "Morning News" ⚠️  <- Still wrong!
[sports_highlights.mp4 fails, trying afternoon_show.mp4...]
Title: "Morning News" ⚠️  <- Still wrong!

[afternoon_show.mp4 loads successfully]
Title: "Afternoon Show" ✅  <- Finally correct!
```

**User thinks**: "Why is it still showing 'Morning News' when that finished ages ago?"

### ✅ New Behavior (User Experience)

```
[Playing morning_news.mp4]
Title: "Morning News" ✅

[morning_news.mp4 ends, trying weather_update.mp4...]
Title: "Weather Update" ✅  <- Updates immediately!
[weather_update.mp4 fails quickly, trying traffic_report.mp4...]
Title: "Traffic Report" ✅  <- Updates immediately!
[traffic_report.mp4 fails quickly, trying sports_highlights.mp4...]
Title: "Sports Highlights" ✅  <- Updates immediately!
[sports_highlights.mp4 fails quickly, trying afternoon_show.mp4...]
Title: "Afternoon Show" ✅  <- Updates immediately!

[afternoon_show.mp4 loads successfully]
Title: "Afternoon Show" ✅  <- Confirmed!
```

**User sees**: Titles changing rapidly as the system skips through bad files, then settles on the working video. Clear indication that the system is working through problems.

---

## Technical Comparison

### Old Implementation Flow

```python
# main.py - OLD CODE

def load_video_item(self, video_item):
    # Load the video
    self.media_player.setSource(url)
    # DO NOT update title - wait for LoadedMedia
    
def on_media_status_changed(self, status):
    if status == LoadedMedia:
        # NOW update title (only on success)
        self.playlist_info.setCurrentItemTitle(title)
```

**Problem**: Title only updates on success → failures leave title stale

### New Implementation Flow

```python
# main.py - NEW CODE

def load_video_item(self, video_item):
    # Track what we're loading
    self.loading_video_index = self.current_video_index
    
    # Update title IMMEDIATELY (Phase 1)
    self._update_title_for_index(self.current_video_index)
    
    # Then load the video
    self.media_player.setSource(url)
    
def on_media_status_changed(self, status):
    if status == LoadedMedia:
        # Confirm title (Phase 2)
        self.confirmed_video_index = self.loading_video_index
        # Re-verify in case of race conditions
        self._update_title_for_index(self.current_video_index)
```

**Solution**: Two-phase approach → title updates immediately, then confirmed on success

---

## State Machine Diagram

### Before (Single State)
```
┌─────────────┐
│ Waiting to  │
│   Display   │◄───────────┐
│    Title    │            │
└──────┬──────┘            │
       │                   │
       │ LoadedMedia       │
       │  received         │
       │                   │
       ▼                   │
┌─────────────┐            │
│   Display   │            │
│    Title    │────────────┘
└─────────────┘   Next video
```

### After (Two Phases)
```
┌─────────────┐
│  Awaiting   │
│   Video     │
└──────┬──────┘
       │
       │ load_video_item()
       │ called
       │
       ▼
┌─────────────┐
│ Display     │◄──────────┐
│ Provisional │           │
│   Title     │           │
└──────┬──────┘           │
       │                  │
       │ LoadedMedia      │ Next video
       │ received         │ (new provisional)
       │                  │
       ▼                  │
┌─────────────┐           │
│  Display    │           │
│ Confirmed   │           │
│   Title     │───────────┘
└─────────────┘
       │
       │ Video fails
       │ (InvalidMedia)
       │
       └──────────────────┘
```

---

## Debug Output Comparison

### ❌ Old Debug Output (Confusing)
```
[DEBUG] Loading video: weather_update.mp4
[Python] Media status changed: LoadingMedia
[Python] Media error occurred: FormatError
[DEBUG] Loading video: traffic_report.mp4
[Python] Media status changed: LoadingMedia  
[Python] Media error occurred: FormatError
[DEBUG] Loading video: afternoon_show.mp4
[Python] Media status changed: LoadedMedia
[DEBUG] Updated display title to: afternoon_show.mp4
```
*Note: Title updates only appear on successful load*

### ✅ New Debug Output (Clear)
```
[DEBUG] Updated title to: weather_update.mp4 (index: 1)
[DEBUG] Loading video: weather_update.mp4
[Python] Media status changed: LoadingMedia
[Python] Media error occurred: FormatError
[DEBUG] Updated title to: traffic_report.mp4 (index: 2)
[DEBUG] Loading video: traffic_report.mp4
[Python] Media status changed: LoadingMedia
[Python] Media error occurred: FormatError
[DEBUG] Updated title to: afternoon_show.mp4 (index: 4)
[DEBUG] Loading video: afternoon_show.mp4
[Python] Media status changed: LoadedMedia
[DEBUG] Confirmed video index 4 successfully loaded
```
*Note: Title updates appear immediately before each load attempt*

---

## Benefits Summary

| Aspect | Before | After |
|--------|--------|-------|
| **Title Update Timing** | Only on LoadedMedia | Immediately on load start |
| **Failed Video Titles** | Never displayed | Displayed briefly |
| **Multiple Failures** | Title stuck on last good video | Title tracks each attempt |
| **User Experience** | Confusing (stuck title) | Clear (shows progress) |
| **Debug Visibility** | Limited (success only) | Full (every attempt) |
| **Synchronization** | Often out of sync | Always in sync |
| **Edge Cases** | Many failure modes | Handles all cases |

---

## Migration

### For Developers
- No code changes required in calling code
- MediaEventHandler automatically uses new synchronization
- Enable debug mode to see new behavior: `--debug` flag

### For Users  
- Transparent improvement
- No configuration changes needed
- Titles will now update more responsively
- Rapid title changes during failures indicate system is working correctly

### For Testers
- Run: `poetry run pytest tests/test_title_sync.py -v`
- All 14 tests should pass
- Existing tests updated to handle improved behavior
