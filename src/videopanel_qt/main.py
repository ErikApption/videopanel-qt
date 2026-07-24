import sys
import os
import argparse
import signal
import asyncio
import logging
import time
import yaml
import typing
from pathlib import Path


# Set Qt plugin paths BEFORE importing Qt modules
# Note: Removed GStreamer backend setting to use default FFmpeg backend

# Set additional Qt environment variables for multimedia
# Suppress verbose Qt multimedia logging to reduce noise from invalid files
os.environ["QT_LOGGING_RULES"] = (
    "qt.multimedia.ffmpeg*=false;"
    "qt.multimedia.decoder*=false;"
    "qt.multimedia.mediaformat*=false;"
    "default=true"
)
# Suppress FFmpeg's internal warnings/errors that leak through to stderr
# These are often non-fatal decoder warnings that don't prevent playback
os.environ["AV_LOG_FORCE_NOCOLOR"] = "1"  # Disable colored output

# Ensure proper platform
os.environ["QT_QPA_PLATFORM"] = os.environ.get("QT_QPA_PLATFORM", "wayland;xcb")  

# Optional mitigation for systems with unstable dma-buf handling (e.g., some ARM GPUs)
# Enable by setting VIDEOPANEL_DISABLE_DMABUF=1 in the environment before launching
if os.environ.get("VIDEOPANEL_DISABLE_DMABUF", "0") == "1":
    # Disables linux-dmabuf buffer integration on Qt Wayland to avoid DMA sync FD churn
    os.environ.setdefault("QT_WAYLAND_DISABLE_DMABUF", "1")

# Raise the soft file-descriptor limit to reduce EMFILE (errno 24) risk during rapid transitions
try:
    import resource  # type: ignore
    soft, hard = resource.getrlimit(resource.RLIMIT_NOFILE)
    # Try to raise soft to hard (or keep as-is if already high)
    if hard is not None and soft < hard:
        resource.setrlimit(resource.RLIMIT_NOFILE, (hard, hard))
except Exception:
    # Ignore if not supported on this platform or permission denied
    pass

# Early layout config read: extract Qt/Chromium env vars that must be set before Qt imports
try:
    import yaml as _yaml
    from pathlib import Path as _Path
    _layout_path = _Path("layout.yaml")
    if _layout_path.exists():
        with _layout_path.open("r", encoding="utf-8") as _f:
            _layout_raw = _yaml.safe_load(_f) or {}
        _chromium_flags = _layout_raw.get("ChromiumFlags")
        if _chromium_flags:
            os.environ["QTWEBENGINE_CHROMIUM_FLAGS"] = _chromium_flags
        _sg_backend = _layout_raw.get("SceneGraphBackend")
        if _sg_backend:
            os.environ["QSG_RHI_BACKEND"] = _sg_backend
        # If URLRotation is configured, disable Wayland dma-buf to prevent texture sharing failures
        _url_rotation = _layout_raw.get("URLRotation")
        if _url_rotation:
            os.environ.setdefault("QT_WAYLAND_DISABLE_DMABUF", "1")
except Exception:
    pass

from PySide6.QtGui import QGuiApplication, QFontDatabase
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtMultimedia import QMediaPlayer
from PySide6.QtCore import QTimer, QUrl, QObject, Signal, QCoreApplication, QSocketNotifier, Property, Slot, QEventLoop
from PySide6.QtWebEngineQuick import QtWebEngineQuick
from videopanel_qt.config_models_pydantic import ConfigLoader
from videopanel_qt.playlist_manager import PlaylistManager, VideoItem, HomeAssistantService
from videopanel_qt.entity_manager import EntityManager, register_entity_types
from videopanel_qt.screensaver_manager import ScreenSaverManager, SystemIdleMonitor
from videopanel_qt.image_color_sampler import ImageColorSampler
from videopanel_qt.browser_launcher import BrowserLauncher
from videopanel_qt.url_rotation_manager import URLRotationManager


def truncate_title(title: str, max_words: int = 10) -> str:
    """
    Truncate title if it has more than max_words words.
    
    Args:
        title: The title to truncate
        max_words: Maximum number of words before truncation (default: 10)
        
    Returns:
        Truncated title with '...' appended if truncated, otherwise original title
    """
    if not title:
        return title
    
    words = title.split()
    if len(words) > max_words:
        return ' '.join(words[:max_words]) + '...'
    return title

class PlaylistInfo(QObject):
    """QObject to expose playlist information to QML"""
    
    playlistNameChanged = Signal()
    currentItemTitleChanged = Signal()
    
    def __init__(self):
        super().__init__()
        self._playlist_name = ""
        self._current_item_title = ""
    
    @Property(str, notify=playlistNameChanged)
    def playlistName(self):
        return self._playlist_name
    
    def setPlaylistName(self, name: str):
        if self._playlist_name != name:
            self._playlist_name = name
            self.playlistNameChanged.emit()

    @Property(str, notify=currentItemTitleChanged)
    def currentItemTitle(self):
        return self._current_item_title

    def setCurrentItemTitle(self, title: str):
        # Truncate title if it has more than 10 words
        truncated_title = truncate_title(title)
        if self._current_item_title != truncated_title:
            self._current_item_title = truncated_title
            self.currentItemTitleChanged.emit()

class MediaEventHandler(QObject):
    """Handles media player events from QML"""
    
    def __init__(self, playlist_info: PlaylistInfo, debug_mode: bool = False):
        super().__init__()
        self.media_player = None
        self.playlist_manager = None
        self.current_playlist_items = []
        self.current_video_index = 0
        self.current_playlist_name = ""
        self.playlist_info = playlist_info
        self.debug_mode = debug_mode
        self.logger = logging.getLogger(__name__)
        self.load_timeout_timer = None
        self.load_timeout_duration = 10000  # 10 seconds timeout for loading
        self.retry_count = 0  # Track retry attempts for current video
        self.max_retries = 2  # Maximum retries for a video before skipping
        # Single-video override mode (CLI --video)
        self.single_video_mode = False
        
        # Title synchronization state
        self.loading_video_index = -1  # Index of video currently being loaded
        self.confirmed_video_index = -1  # Index of video that successfully loaded

        # Playback progress watchdog to detect silent failures
        self.progress_watchdog_timer = None
        self.progress_watchdog_ms = 4000  # 4 seconds to observe playback progress
        self._position_progress_seen = False
        self._position_at_load = -1

        # Transition guard to avoid overlapping loads and excessive rapid switching
        self._load_in_progress = False
        self._switch_guard = False
        self._switch_guard_timer = QTimer()
        self._switch_guard_timer.setSingleShot(True)
        self._switch_guard_timer.timeout.connect(self._clear_switch_guard)
        # Queue a pending index if user requests a change during a load
        self._pending_index = None
    
    def set_playlist_manager(self, playlist_manager: PlaylistManager):
        """Set the playlist manager for this handler."""
        self.playlist_manager = playlist_manager
        # Set up callback for new playlists
        playlist_manager.on_new_playlist(self.on_new_playlist)
    
    def on_new_playlist(self, playlist_name: str, items: list[VideoItem]):
        """Handle new playlist activation."""
        # Ignore playlist updates when in single-video override mode
        if self.single_video_mode:
            if self.debug_mode:
                print(f"[DEBUG] Ignoring playlist '{playlist_name}' due to single-video mode")
            return
        self.current_playlist_items = items
        self.current_playlist_name = playlist_name
        self.current_video_index = 0
        
        # Reset synchronization state
        self.loading_video_index = -1
        self.confirmed_video_index = -1
        self._load_in_progress = False
        self._switch_guard = False
        
        # Update the QML-exposed playlist info
        self.playlist_info.setPlaylistName(playlist_name)
        
        log_msg = f"New playlist '{playlist_name}' activated with {len(items)} items"
        self.logger.info(log_msg)
        
        if self.debug_mode:
            print(f"[DEBUG] {log_msg}")
            for i, item in enumerate(items):
                print(f"[DEBUG]   {i+1}. {item.get_title()}")
        
        # Stop the current video when playlist changes
        if self.media_player:
            self.media_player.stop()
            if self.debug_mode:
                print(f"[DEBUG] Stopped current video due to playlist change")

        # Use the single, unified load path
        self.load_current_index()

    def enable_single_video_mode(self, video_path: str):
        """Enable single-video mode and prepare a one-item playlist for unified loading."""
        self.single_video_mode = True
        try:
            item = VideoItem(video_uri=str(video_path))
        except Exception:
            item = VideoItem(video_uri=str(video_path))
        self.current_playlist_items = [item]
        self.current_playlist_name = "Video"
        self.current_video_index = 0
        self.playlist_info.setPlaylistName(self.current_playlist_name)
        if self.debug_mode:
            print(f"[DEBUG] Single-video mode enabled for: {video_path}")

    def load_current_index(self):
        """Load the video at current_video_index using the unified path (also updates the title)."""
        if not self.media_player:
            # Will be attempted again after media_player is connected
            if self.debug_mode:
                print("[DEBUG] load_current_index skipped: media_player not connected yet")
            return
        if not self.current_playlist_items:
            if self.debug_mode:
                print("[DEBUG] load_current_index skipped: no current playlist items")
            return
        idx = max(0, min(self.current_video_index, len(self.current_playlist_items) - 1))
        self.current_video_index = idx
        self.load_video_item(self.current_playlist_items[idx])
    
    def load_video_item(self, video_item: VideoItem):
        """Load a video item into the media player with proper cleanup."""
        if self.media_player and video_item:
            if self._load_in_progress:
                if self.debug_mode:
                    print("[DEBUG] load_video_item ignored: load already in progress")
                return
            self._load_in_progress = True
            # Stop any existing timeout timer
            if self.load_timeout_timer and self.load_timeout_timer.isActive():
                self.load_timeout_timer.stop()
            
            # IMPORTANT: Properly stop and reset media player before loading new source
            # This prevents decoder state corruption when transitioning between videos
            if self.media_player.playbackState() != QMediaPlayer.PlaybackState.StoppedState:
                self.media_player.stop()
                if self.debug_mode:
                    print(f"[DEBUG] Stopped previous video before loading new source")
            
            # Clear the current source to reset decoder state
            # This ensures clean transition between videos
            self.media_player.setSource(QUrl())
            if self.debug_mode:
                print(f"[DEBUG] Cleared media source to reset decoder")

            # Yield to the event loop briefly to give the backend a chance to release
            # any in-flight video frames and associated file descriptors (DMA sync FDs)
            self._yield_to_event_loop(20)
            
            # Update loading state BEFORE attempting to load
            # This tracks which video we're attempting to load
            self.loading_video_index = self.current_video_index
            
            # Update title immediately to keep UI in sync
            # This ensures title changes even if video fails to load
            self._update_title_for_index(self.current_video_index)
            
            if video_item.is_file():
                video_path = video_item.local_path or video_item.video_uri
                
                # Validate file exists and has a reasonable size
                if not self._validate_video_file(video_path):
                    self.logger.warning(f"Video file validation failed: {video_path}")
                    self._handle_invalid_media()
                    return
                    
                self.media_player.setSource(QUrl.fromLocalFile(video_path))
                log_msg = f"Loading video: {video_item.get_title()} ({video_path})"
                self.logger.info(log_msg)
                
                # Print debug information if debug mode is enabled
                if self.debug_mode:
                    print(f"[DEBUG] {log_msg}")
                    print(f"[DEBUG] Video file path: {video_path}")
                    print(f"[DEBUG] Video title: {video_item.get_title()}")
                    print(f"[DEBUG] Playlist: {self.current_playlist_name}")
                    print(f"[DEBUG] Video index: {self.current_video_index + 1}/{len(self.current_playlist_items)}")
            else:
                self.media_player.setSource(QUrl(video_item.video_uri))
                log_msg = f"Loading video URL: {video_item.get_title()} ({video_item.video_uri})"
                self.logger.info(log_msg)
                
                # Print debug information if debug mode is enabled
                if self.debug_mode:
                    print(f"[DEBUG] {log_msg}")
                    print(f"[DEBUG] Video URL: {video_item.video_uri}")
                    print(f"[DEBUG] Video title: {video_item.get_title()}")
                    print(f"[DEBUG] Playlist: {self.current_playlist_name}")
                    print(f"[DEBUG] Video index: {self.current_video_index + 1}/{len(self.current_playlist_items)}")

            # Start timeout timer to handle problematic files
            if self.load_timeout_timer:
                self.load_timeout_timer.start(self.load_timeout_duration)
            # Start progress watchdog to catch silent failures
            self._start_progress_watchdog()
        # Note: we do not clear _load_in_progress here; it is cleared on a terminal
        # state like LoadedMedia/InvalidMedia/timeout/error to prevent overlap

    def _yield_to_event_loop(self, ms: int = 10):
        """Process pending events for a short duration to allow cleanup to proceed."""
        try:
            loop = QEventLoop()
            QTimer.singleShot(max(0, int(ms)), loop.quit)
            loop.exec()
        except Exception:
            # As a fallback, process any immediate posted events
            try:
                QCoreApplication.processEvents()
            except Exception:
                pass
    
    def _validate_video_file(self, video_path: str) -> bool:
        """Validate a video file before attempting to load it."""
        try:
            from pathlib import Path
            path = Path(video_path)
            
            # Check if file exists
            if not path.exists():
                self.logger.error(f"Video file does not exist: {video_path}")
                return False
            
            # Check if file is readable
            if not os.access(video_path, os.R_OK):
                self.logger.error(f"Video file is not readable: {video_path}")
                return False
            
            # Check file size (avoid 0-byte files)
            file_size = path.stat().st_size
            if file_size == 0:
                self.logger.error(f"Video file is empty: {video_path}")
                return False
            
            # Check for common video file extensions
            valid_extensions = {'.mp4', '.avi', '.mkv', '.mov', '.wmv', '.flv', '.webm', '.m4v', '.3gp'}
            if path.suffix.lower() not in valid_extensions:
                self.logger.warning(f"Video file has uncommon extension: {video_path}")
                # Don't return False here - let Qt try to handle it
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error validating video file {video_path}: {e}")
            return False
    
    def _update_title_for_index(self, index: int):
        """
        Update the displayed title for the given playlist index.
        This is called immediately when loading starts to keep UI in sync.
        """
        if 0 <= index < len(self.current_playlist_items):
            # Always use the handler's current list to avoid mismatch with manager's internal shuffle
            title = self.current_playlist_items[index].get_title()
            self.playlist_info.setCurrentItemTitle(title)
            if self.debug_mode:
                print(f"[DEBUG] Updated title to: {title} (index: {index})")
    
    def is_video_file_valid(self, video_path: str) -> bool:
        """Public method to check if a video file is valid - can be used by playlist manager"""
        return self._validate_video_file(video_path)
    
    def next_video(self):
        """Move to the next video in the current playlist."""
        if self.current_playlist_items:
            # Simple throttle to avoid spamming transitions (and FD churn)
            if self._switch_guard:
                if self.debug_mode:
                    print("[DEBUG] next_video throttled (guard active)")
                return
            self._switch_guard = True
            self._switch_guard_timer.start(300)
            # Reset retry counter when moving to next video
            self.retry_count = 0

            target_index = (self.current_video_index + 1) % len(self.current_playlist_items)
            if self._load_in_progress:
                # Queue the desired index and wait until current load completes
                self._pending_index = target_index
                if self.debug_mode:
                    print(f"[DEBUG] Queued next index {target_index} while load in progress")
                return

            self.current_video_index = target_index
            next_item = self.current_playlist_items[self.current_video_index]
            if self.debug_mode:
                print(f"[DEBUG] Switching to next video: {next_item.get_title()}")
            self.load_video_item(next_item)
    
    def previous_video(self):
        """Move to the previous video in the current playlist."""
        if self.current_playlist_items:
            if self._switch_guard:
                if self.debug_mode:
                    print("[DEBUG] previous_video throttled (guard active)")
                return
            self._switch_guard = True
            self._switch_guard_timer.start(300)
            target_index = (self.current_video_index - 1) % len(self.current_playlist_items)
            if self._load_in_progress:
                self._pending_index = target_index
                if self.debug_mode:
                    print(f"[DEBUG] Queued previous index {target_index} while load in progress")
                return

            self.current_video_index = target_index
            prev_item = self.current_playlist_items[self.current_video_index]
            if self.debug_mode:
                print(f"[DEBUG] Switching to previous video: {prev_item.get_title()}")
            self.load_video_item(prev_item)
    
    @Slot()
    def nextVideo(self):
        """QML-callable slot for next video"""
        self.next_video()
    
    @Slot()
    def previousVideo(self):
        """QML-callable slot for previous video"""
        self.previous_video()
    
    def connect_media_player(self, media_player):
        """Connect to the media player signals"""
        self.media_player = media_player
        if media_player:
            media_player.errorOccurred.connect(self.on_error_occurred)
            media_player.mediaStatusChanged.connect(self.on_media_status_changed)
            # Observe playback to detect silent failures
            media_player.positionChanged.connect(self.on_position_changed)
            media_player.playbackStateChanged.connect(self.on_playback_state_changed)
            
            # Set up load timeout timer
            self.load_timeout_timer = QTimer()
            self.load_timeout_timer.setSingleShot(True)
            self.load_timeout_timer.timeout.connect(self._on_load_timeout)

            # Set up progress watchdog timer
            self.progress_watchdog_timer = QTimer()
            self.progress_watchdog_timer.setSingleShot(True)
            self.progress_watchdog_timer.timeout.connect(self._on_progress_watchdog_timeout)

    def _clear_switch_guard(self):
        self._switch_guard = False

    def _load_pending_if_any(self):
        """If user queued a target index during an in-flight load, start it now."""
        if self._pending_index is None:
            return
        if not self.current_playlist_items:
            self._pending_index = None
            return
        idx = self._pending_index % len(self.current_playlist_items)
        self._pending_index = None
        self.current_video_index = idx
        item = self.current_playlist_items[idx]
        if self.debug_mode:
            print(f"[DEBUG] Loading pending index {idx}: {item.get_title()}")
        self.load_video_item(item)
    
    def play_video(self):
        """Start video playback"""
        if self.media_player:
            self.media_player.play()
            self.logger.info("[Python] Playback started manually")
    
    def pause_video(self):
        """Pause video playback"""
        if self.media_player:
            self.media_player.pause()
            self.logger.info("[Python] Playback paused manually")
    
    def stop_video(self):
        """Stop video playback"""
        if self.media_player:
            self.media_player.stop()
            self.logger.info("[Python] Playback stopped manually")
    
    def load_video(self, video_path):
        """Load a new video file"""
        # Route all loads through the unified path to keep UI/title in sync
        try:
            item = VideoItem(video_uri=str(video_path))
        except Exception:
            # Fallback to naive construction
            item = VideoItem(video_uri=str(video_path))
        self.current_playlist_items = [item]
        self.current_playlist_name = self.current_playlist_name or "Video"
        self.current_video_index = 0
        self.playlist_info.setPlaylistName(self.current_playlist_name)
        self.load_current_index()
    
    def on_error_occurred(self, error, error_string):
        """Handle media player errors"""
        error_msg = f"[Python] Media error occurred: {error} - {error_string}"
        self.logger.error(error_msg)
        # Cancel any pending watchdog since we've received an explicit error
        self._cancel_progress_watchdog()

        # Handle different error types with appropriate actions
        if error == QMediaPlayer.Error.ResourceError:
            self.logger.error("[Python] Resource error: Media file missing or inaccessible")
            self._handle_invalid_media(fatal=False)
        elif error == QMediaPlayer.Error.FormatError:
            self.logger.error("[Python] Format error: Media format not supported or file corrupted")
            # Unsupported codec/format is a fatal condition for this item; skip immediately, no retries
            self._handle_invalid_media(fatal=True)
        elif error == QMediaPlayer.Error.NetworkError:
            self.logger.error("[Python] Network error: Problem with network connection")
            self._handle_invalid_media(fatal=False)
        elif error == QMediaPlayer.Error.AccessDeniedError:
            self.logger.error("[Python] Access denied: Permission error accessing the media")
            # Access denied won't recover by retrying
            self._handle_invalid_media(fatal=True)
        else:
            self.logger.error(f"[Python] Unknown error type: {error}")
            self._handle_invalid_media(fatal=False)
    
    def _handle_invalid_media(self, fatal: bool = False):
        """Handle invalid media by retrying or moving to next video.
        
        Args:
            fatal: If True, do not retry this item (e.g., unsupported codec/format). Skip immediately.
        """
        self.logger.info("[Python] Handling invalid media - checking retry count (%s)", "fatal" if fatal else "non-fatal")
        
        # Stop the timeout timer if running
        if self.load_timeout_timer and self.load_timeout_timer.isActive():
            self.load_timeout_timer.stop()
        # Cancel progress watchdog if running
        self._cancel_progress_watchdog()
        # Allow new loads to proceed
        self._load_in_progress = False

        # Check if we should retry (file might have been temporarily locked/writing)
        if not fatal and self.retry_count < self.max_retries:
            self.retry_count += 1
            self.logger.warning(
                f"[Python] Retrying video (attempt {self.retry_count}/{self.max_retries}) "
                "- file may have been temporarily locked or incomplete"
            )
            QTimer.singleShot(1000, self._retry_current_video)
            if self.debug_mode:
                print(f"[DEBUG] Waiting 1 second before retry attempt {self.retry_count}")
            return

        # Max retries reached or fatal condition, reset counter and skip to next video
        self.logger.warning(
            f"[Python] Max retries ({self.max_retries}) reached for current video" if not fatal else "[Python] Fatal media error - skipping current video"
        )
        self.retry_count = 0  # Reset for next video

        # If we have a playlist, try to move to the next video
        if self.current_playlist_items and len(self.current_playlist_items) > 1:
            self.logger.info("[Python] Skipping to next video in playlist")
            self.next_video()
        else:
            # No other videos available, stop playback
            self.logger.warning("[Python] No alternative videos available")
            if self.media_player:
                self.media_player.stop()
                
    def _start_progress_watchdog(self):
        """Start a short timer to ensure playback makes progress; otherwise treat as failure."""
        if not self.media_player or not self.progress_watchdog_timer:
            return
        if self.progress_watchdog_timer.isActive():
            self.progress_watchdog_timer.stop()
        try:
            self._position_at_load = int(self.media_player.position())
        except Exception:
            self._position_at_load = -1
        self._position_progress_seen = False
        self.progress_watchdog_timer.start(self.progress_watchdog_ms)
        if self.debug_mode:
            print(f"[DEBUG] Started progress watchdog ({self.progress_watchdog_ms} ms), position at load: {self._position_at_load}")

    def _cancel_progress_watchdog(self):
        if self.progress_watchdog_timer and self.progress_watchdog_timer.isActive():
            self.progress_watchdog_timer.stop()
            if self.debug_mode:
                print("[DEBUG] Canceled progress watchdog")

    def _on_progress_watchdog_timeout(self):
        """If no playback progress observed soon after load, treat as fatal invalid media."""
        if self._position_progress_seen:
            return
        self.logger.warning("[Python] Playback progress watchdog triggered - assuming silent failure")
        # Treat as fatal to avoid useless retries on unsupported codec/format
        self._handle_invalid_media(fatal=True)

    def on_position_changed(self, position: int):
        """Observe playback position to cancel watchdog when progress is seen."""
        try:
            pos = int(position)
        except Exception:
            pos = -1
        if self._position_at_load >= 0 and pos > self._position_at_load:
            if not self._position_progress_seen:
                self._position_progress_seen = True
                if self.debug_mode:
                    print(f"[DEBUG] Playback progress observed (pos {pos} > {self._position_at_load})")
                self._cancel_progress_watchdog()

    def on_playback_state_changed(self, state):
        """Optional hook: debug log playback state transitions."""
        if self.debug_mode:
            try:
                state_name = {QMediaPlayer.PlaybackState.PlayingState: 'Playing',
                              QMediaPlayer.PlaybackState.PausedState: 'Paused',
                              QMediaPlayer.PlaybackState.StoppedState: 'Stopped'}.get(state, str(state))
                print(f"[DEBUG] Playback state changed: {state_name}")
            except Exception:
                pass
    
    def _retry_current_video(self):
        """Retry loading the current video after a brief delay"""
        if self.current_playlist_items and self.media_player:
            current_item = self.current_playlist_items[self.current_video_index]
            self.logger.info(f"[Python] Retrying video: {current_item.get_title()}")
            if self.debug_mode:
                print(f"[DEBUG] Retry attempt for: {current_item.get_title()}")
            self.load_video_item(current_item)
    
    def _on_load_timeout(self):
        """Handle timeout when media takes too long to load"""
        self.logger.warning("[Python] Media load timeout - file may be corrupted or too large")
        self._handle_invalid_media()
    
    def on_media_status_changed(self, status):
        """Handle media status changes"""
        status_names = {
            QMediaPlayer.MediaStatus.NoMedia: "NoMedia",
            QMediaPlayer.MediaStatus.LoadingMedia: "LoadingMedia", 
            QMediaPlayer.MediaStatus.LoadedMedia: "LoadedMedia",
            QMediaPlayer.MediaStatus.StalledMedia: "StalledMedia",
            QMediaPlayer.MediaStatus.BufferingMedia: "BufferingMedia",
            QMediaPlayer.MediaStatus.BufferedMedia: "BufferedMedia",
            QMediaPlayer.MediaStatus.EndOfMedia: "EndOfMedia",
            QMediaPlayer.MediaStatus.InvalidMedia: "InvalidMedia"
        }
        
        status_name = status_names.get(status, f"Unknown({status})")
        self.logger.debug(f"[Python] Media status changed: {status_name}")
        
        # You can add custom logic for different statuses
        if status == QMediaPlayer.MediaStatus.LoadedMedia:
            self.logger.info("[Python] Media loaded successfully and ready to play")
            # Stop the timeout timer since media loaded successfully
            if self.load_timeout_timer and self.load_timeout_timer.isActive():
                self.load_timeout_timer.stop()
            # Cancel watchdog once media is ready
            self._cancel_progress_watchdog()
            
            # Reset retry counter on successful load
            self.retry_count = 0
            
            # CONFIRM the title for this index
            # The title was already updated in load_video_item(), but now we confirm it's valid
            self.confirmed_video_index = self.loading_video_index
            
            if self.debug_mode:
                print(f"[DEBUG] Confirmed video index {self.confirmed_video_index} successfully loaded")
                if self.loading_video_index != self.current_video_index:
                    print(f"[DEBUG] WARNING: Loading index ({self.loading_video_index}) != current index ({self.current_video_index})")
            
            # Verify title is still correct (in case of rapid changes)
            if self.loading_video_index == self.current_video_index:
                self._update_title_for_index(self.current_video_index)
            
            # Automatically start playback when media is loaded
            if self.media_player:
                self.logger.info("[Python] Starting automatic playback...")
                self.media_player.play()
            # Allow subsequent loads
            self._load_in_progress = False
            # If user queued another index while we were loading, start it now
            QTimer.singleShot(0, self._load_pending_if_any)
        elif status == QMediaPlayer.MediaStatus.LoadingMedia:
            # Start timeout timer when media begins loading (5 second timeout)
            if self.load_timeout_timer:
                self.load_timeout_timer.start(5000)
                self.logger.debug("[Python] Started load timeout timer (5s)")
            # Ensure watchdog is running during load
            self._start_progress_watchdog()
        elif status == QMediaPlayer.MediaStatus.InvalidMedia:
            self.logger.warning("[Python] Invalid media detected - file format unsupported or corrupted")
            # Treat as fatal: skip immediately to keep UI and playback in sync
            self._cancel_progress_watchdog()
            self._handle_invalid_media(fatal=True)
        elif status == QMediaPlayer.MediaStatus.StalledMedia:
            self.logger.warning("[Python] Media playback stalled - possible corruption or incomplete file")
            # Give it a moment to recover before taking action
            if self.load_timeout_timer and not self.load_timeout_timer.isActive():
                self.load_timeout_timer.start(3000)
                self.logger.debug("[Python] Started stall recovery timer (3s)")
        elif status == QMediaPlayer.MediaStatus.EndOfMedia:
            self.logger.info("[Python] Playback finished - media reached the end")
            # Move to next video in playlist
            if self.current_playlist_items:
                self.next_video()
            else:
                # Optionally restart current video if no playlist
                if self.media_player:
                    self.logger.info("[Python] Restarting playback from beginning...")
                    self.media_player.setPosition(0)
                    self.media_player.play()

def main():

    
    # Parse command line arguments
    parser = argparse.ArgumentParser(description='Video Panel Qt Application')
    parser.add_argument('--fullscreen', '-f', action='store_true', 
                        help='Start the application in fullscreen mode')
    parser.add_argument('--video', '-v', type=str, metavar='PATH',
                        help='Path to the video file to play')
    parser.add_argument('--playlist', '-p', type=str, metavar='PATH',
                        help='Path to the playlist YAML file')
    parser.add_argument('--debug', '-d', action='store_true',
                        help='Enable debug mode to display video file names')
    args = parser.parse_args()
    
    # Show debug mode status
    if args.debug:
        print("[DEBUG] Debug mode enabled - video file names will be displayed")

    # Set up logging with local time
    logging.basicConfig(
        level=logging.INFO if not args.debug else logging.DEBUG,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    # Configure logging to use local time instead of UTC
    logging.Formatter.converter = lambda *args: time.localtime()
    logger = logging.getLogger(__name__)

    # Determine playlist directory for layout config lookup
    playlist_path = args.playlist or "playlist.yaml"
    
    loader = ConfigLoader(playlist_path=playlist_path)
    layout_config = loader.load_layout_config()

    # ChromiumFlags and SceneGraphBackend are applied at module level (before Qt imports)
    # Log them here for visibility
    if layout_config and layout_config.chromium_flags:
        logger.info(f"QtWebEngine chromium flags: {layout_config.chromium_flags}")
    if layout_config and layout_config.scene_graph_backend:
        logger.info(f"Qt scene graph backend: {layout_config.scene_graph_backend}")

    # Initialize QtWebEngine before creating the application (required by Qt)
    QtWebEngineQuick.initialize()

    app = QGuiApplication(sys.argv)

    # Load custom fonts from the fonts/ directory next to the project root
    _fonts_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "fonts")
    _font_file = os.path.join(_fonts_dir, "LeagueSpartan-VariableFont_wght.ttf")
    #_font_file = os.path.join(_fonts_dir, "Montserrat-VariableFont_wght.ttf")    
    _font_awesome_file = os.path.join(_fonts_dir, "Font-Awesome-6-Free-Solid-900.otf")
    _loaded_font_family = ""
    _loaded_icon_font_family = ""
    if os.path.isfile(_font_file):
        _font_id = QFontDatabase.addApplicationFont(_font_file)
        if _font_id != -1:
            _families = QFontDatabase.applicationFontFamilies(_font_id)
            if _families:
                _loaded_font_family = _families[0]
                print(f"Loaded font family: {_loaded_font_family}")
            else:
                print(f"Warning: Font loaded but no families found: {_font_file}")
        else:
            print(f"Warning: Failed to load font: {_font_file}")
    else:
        print(f"Warning: Font file not found: {_font_file}")
    if os.path.isfile(_font_awesome_file):
        _fa_id = QFontDatabase.addApplicationFont(_font_awesome_file)
        if _fa_id != -1:
            _fa_families = QFontDatabase.applicationFontFamilies(_fa_id)
            if _fa_families:
                _loaded_icon_font_family = _fa_families[0]
                print(f"Loaded icon font family: {_loaded_icon_font_family}")
            else:
                print(f"Warning: Icon font loaded but no families found: {_font_awesome_file}")
        else:
            print(f"Warning: Failed to load icon font: {_font_awesome_file}")
    else:
        print(f"Warning: Icon font file not found: {_font_awesome_file}")
    
    # Create screen saver manager
    screen_saver_manager = ScreenSaverManager(app)
    
    # Register QML types
    register_entity_types()
    
    # Ensure the application exits when the last window is closed
    app.setQuitOnLastWindowClosed(True)
       
    engine = QQmlApplicationEngine()

    # enable ctrl-c
    timer = QTimer()
    timer.timeout.connect(lambda: None)
    timer.start(100)

    # Create playlist info object to share with QML
    playlist_info = PlaylistInfo()

    # Create entity manager
    entity_manager = EntityManager()

    # Create media event handler
    media_handler = MediaEventHandler(playlist_info, args.debug)
    
    # Determine single-video mode early (before initializing playlist manager)
    video_path = ""
    if args.video:
        if os.path.exists(args.video):
            video_path = os.path.abspath(args.video)
            print(f"[Python] Using video file: {video_path}")
            # Ensure the media handler is primed with single video before playlists initialize
            media_handler.enable_single_video_mode(video_path)
        else:
            print(f"[Python] Error: Video file not found: {args.video}")
            sys.exit(1)

    # Load Home Assistant configuration for sunrise/sunset
    ha_host = None
    ha_api_key = None
    try:
        config_path = Path("homeassistant.yaml")
        if config_path.exists():
            with config_path.open("r", encoding="utf-8") as f:
                ha_connection = yaml.safe_load(f)
                ha_host = ha_connection["HomeAssistant"]["Instance"]
                ha_api_key = ha_connection["HomeAssistant"]["ApiKey"]
                logger.info(f"Loaded Home Assistant configuration for sunrise/sunset from {ha_host}")
        else:
            logger.warning("homeassistant.yaml not found, using fallback sunrise/sunset times")
    except Exception as e:
        logger.warning(f"Failed to load Home Assistant configuration: {e}, using fallback sunrise/sunset times")

    # Initialize PlaylistManager
    playlist_config = {
        "Playlist": args.playlist or "playlist.yaml"
    }
    home_assistant_service = HomeAssistantService(ha_host=ha_host, ha_api_key=ha_api_key)
    playlist_manager = PlaylistManager(
        configuration=playlist_config,
        home_assistant_service=home_assistant_service,
        base_directory="."
    )
    
    # Connect playlist manager to media handler (registers for playlist changes)
    media_handler.set_playlist_manager(playlist_manager)
    
    # Load entities from layout configuration
    entity_manager.load_from_layout_config(layout_config)
    
    # Initialize playlist manager synchronously and fail fast if it doesn't initialize
    try:
        logger.info("Initializing PlaylistManager...")
        asyncio.run(playlist_manager.initialize())
        logger.info("PlaylistManager initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize PlaylistManager: {e}")
        # Exit with error code when playlist manager cannot be initialized
        print("[Python] Error: PlaylistManager initialization failed.")
        sys.exit(2)

    # Log the playlist schedule with per-item details at startup
    try:
        from datetime import datetime
        today_str = datetime.now().astimezone().strftime("%Y-%m-%d")
        detailed_lines = playlist_manager.get_detailed_daily_schedule_lines()
        if detailed_lines:
            logger.info(f"Playlist schedule for today ({today_str}):")
            for line in detailed_lines:
                logger.info(line)
        else:
            # Fallback to next 24h window if today's list appears empty
            logger.info("No playlists scheduled for the remainder of today; showing next 24h schedule:")
            for line in playlist_manager.get_detailed_next_24h_schedule_lines():
                logger.info(line)
    except Exception as e:
        logger.debug(f"Failed to log detailed schedule: {e}")

    # Verify that a current playlist and items are available; otherwise exit with an error code
    items = playlist_manager.get_current_playlist_items()
    if not items:
        logger.error("No current playlist available or playlist has no items")
        print("[Python] Error: No current playlist available or playlist has no items.")
        # Provide a distinct exit code for missing/empty playlist
        sys.exit(3)

    # Ensure Ctrl+C works by connecting the signal to the default handler
    def signal_handler(signum, frame):
        print(f"[Python] Received signal {signum}, shutting down...")
        # Re-enable screen saver when shutting down
        screen_saver_manager.prevent_screen_saver(False)
        # Clean up playlist manager
        if playlist_manager:
            playlist_manager.cleanup()
        # Clean up entity manager
        if entity_manager:
            entity_manager.cleanup()
        app.quit()
    
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    # Make video path available to QML
    engine.rootContext().setContextProperty("videoFilePath", QUrl.fromLocalFile(video_path).toString() if video_path else "")
    
    # Make loaded font family available to QML
    engine.rootContext().setContextProperty("loadedFontFamily", _loaded_font_family)
    engine.rootContext().setContextProperty("loadedIconFontFamily", _loaded_icon_font_family)
    
    # Make debug flag available to QML
    engine.rootContext().setContextProperty("debugMode", args.debug)
    
    # Make playlist info available to QML
    engine.rootContext().setContextProperty("playlistInfo", playlist_info)
    
    # Make media handler available to QML for keyboard navigation
    engine.rootContext().setContextProperty("mediaHandler", media_handler)
    
    # Make entity manager available to QML
    engine.rootContext().setContextProperty("entityManager", entity_manager)

    # Expose PlaylistManager directly to QML
    engine.rootContext().setContextProperty("playlistManager", playlist_manager)
    
    # Make screen saver manager available to QML
    engine.rootContext().setContextProperty("screenSaverManager", screen_saver_manager)
    
    # Create and expose browser launcher to QML
    browser_launcher = BrowserLauncher()
    engine.rootContext().setContextProperty("browserLauncher", browser_launcher)
    
    # Make Menu items available to QML (new), or fall back to OnClick (deprecated)
    menu_items = []
    inactivity_seconds = 60  # Default
    zoom_factor_cfg: float | None = None
    
    if layout_config and layout_config.menu:
        # Use Menu config (preferred)
        inactivity_seconds = layout_config.menu.inactivity_seconds
        zoom_factor_cfg = layout_config.menu.zoom_factor
        full_screen_cfg = getattr(layout_config.menu, 'full_screen', False)
        for item in layout_config.menu.items:
            menu_items.append({
                "name": item.name,
                "url": item.url or "",
                "icon": item.icon or ""
            })
    elif layout_config and hasattr(layout_config, 'on_click') and layout_config.on_click:
        # Fall back to OnClick config (deprecated)
        inactivity_seconds = layout_config.on_click.inactivity_seconds
        zoom_factor_cfg = layout_config.on_click.zoom_factor
        full_screen_cfg = getattr(layout_config.on_click, 'full_screen', False)
        menu_items.append({
            "name": "Home Assistant",
            "url": layout_config.on_click.url,
            "icon": ""
        })
    
    engine.rootContext().setContextProperty("menuItems", menu_items)
    engine.rootContext().setContextProperty("inactivitySeconds", inactivity_seconds)
    # Apply zoom/fullscreen to browser launcher if configured
    if zoom_factor_cfg is not None:
        try:
            browser_launcher.setZoomFactor(float(zoom_factor_cfg))
        except Exception:
            pass
    try:
        browser_launcher.setFullScreen(bool(full_screen_cfg if 'full_screen_cfg' in locals() else False))
    except Exception:
        pass
    
    # Get the QML directory inside the package
    qml_dir = os.path.join(os.path.dirname(__file__), "qml")
    qml_dir = os.path.abspath(qml_dir)
    print(f"QML directory: {qml_dir}")
    engine.addImportPath(qml_dir)
    
    engine.loadFromModule("Main", "Main")
    if not engine.rootObjects():
        sys.exit(-1)
    
    # Get the root object and find the MediaPlayer
    root_object = engine.rootObjects()[0]
    
    # Connect window closing signal to quit application
    def on_window_closing():
        print("[Python] Window closing, cleaning up...")
        # Clean up screen saver inhibitions
        screen_saver_manager.cleanup()
        # Stop URL rotation
        if url_rotation_manager:
            url_rotation_manager.stop()
        if media_player:
            media_player.stop()
        # Clean up playlist manager
        if playlist_manager:
            playlist_manager.cleanup()
        # Clean up entity manager
        if entity_manager:
            entity_manager.cleanup()
        app.quit()
    
    # Connect the closing signal
    root_object.closing.connect(on_window_closing)
    
    # Set fullscreen mode if requested
    if args.fullscreen:
        print("[Python] Starting in fullscreen mode...")
        root_object.showFullScreen()
        # Prevent screen saver when starting in fullscreen
        screen_saver_manager.prevent_screen_saver(True)
    
    media_player = root_object.findChild(QMediaPlayer, "mediaPlayer")
    
    if media_player:
        print("[Python] Found MediaPlayer, connecting event handlers...")
        media_handler.connect_media_player(media_player)
        # Use unified load path once media player is connected
        media_handler.load_current_index()
        
        # Example: You can programmatically control the video player
        # Uncomment these lines to see different behaviors:
        
        # Load a different video after a delay
        # from PySide6.QtCore import QTimer, QUrl
        # def load_waterdrop():
        #     project_root = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
        #     waterdrop_path = os.path.join(project_root, "waterdrop.mp4")
        #     if os.path.exists(waterdrop_path):
        #         media_player.setSource(QUrl.fromLocalFile(waterdrop_path))
        #         print(f"[Python] Switched to waterdrop.mp4")
        #     else:
        #         print(f"[Python] waterdrop.mp4 not found at {waterdrop_path}")
        # 
        # QTimer.singleShot(15000, load_waterdrop)  # Switch after 15 seconds
        
    else:
        print("[Python] Warning: MediaPlayer not found!")

    # URL Rotation: cycle through URLRotation items using inline WebEngineView
    url_rotation_manager = None
    url_rotation_profile = "videopanel"
    if layout_config and layout_config.url_rotation:
        url_rotation_items = [item for item in layout_config.url_rotation]
        url_rotation_profile = layout_config.url_rotation_profile or "videopanel"
        if url_rotation_items:
            url_rotation_manager = URLRotationManager(
                items=url_rotation_items,
                inactivity_seconds=layout_config.url_rotation_inactivity_seconds,
            )
            engine.rootContext().setContextProperty("urlRotationManager", url_rotation_manager)
            engine.rootContext().setContextProperty("urlRotationProfile", url_rotation_profile)
            # Expose URL items as a list of dicts for QML to create persistent WebEngineViews
            url_items_for_qml = []
            for item in url_rotation_items:
                if item.url:
                    url_items_for_qml.append({
                        "url": item.url,
                        "zoomFactor": item.zoom_factor if item.zoom_factor else 1.0,
                    })
            engine.rootContext().setContextProperty("urlRotationItems", url_items_for_qml)
            url_rotation_manager.start()
            logger.info(f"URL rotation started with {url_rotation_manager.item_count} items, profile='{url_rotation_profile}'")
        else:
            engine.rootContext().setContextProperty("urlRotationManager", None)
            engine.rootContext().setContextProperty("urlRotationProfile", url_rotation_profile)
            engine.rootContext().setContextProperty("urlRotationItems", [])
    else:
        engine.rootContext().setContextProperty("urlRotationManager", None)
        engine.rootContext().setContextProperty("urlRotationProfile", "videopanel")
        engine.rootContext().setContextProperty("urlRotationItems", [])

    # System idle monitor for browser minimize flow (DBus-based)
    idle_monitor = SystemIdleMonitor(inactivity_seconds)

    def is_gnome_session():
        """Check if running under GNOME desktop."""
        return os.environ.get("XDG_CURRENT_DESKTOP", "").lower().startswith("gnome")

    def restore_from_inactivity():
        # Close any browser process if still running
        try:
            browser_launcher.closeChromium()
        except Exception:
            pass
        
        # Restore and activate the app window with proper GNOME/Linux handling
        def do_restore():
            try:
                # First ensure the window is shown and visible
                root_object.show()
                
                # Set property to clear minimized state
                root_object.setProperty("isBrowserMinimized", False)
                
                # Try to bring to front on X11/Wayland if supported
                if hasattr(root_object, 'raise'):
                    try:
                        getattr(root_object, 'raise')()
                    except Exception:
                        pass
                
                # Request focus before fullscreen to ensure proper window manager interaction
                root_object.requestActivate()
                
                # Small delay for the initial activation to register
                QTimer.singleShot(50, lambda: root_object.showFullScreen())
                
                # Request focus again after fullscreen transition (critical for GNOME/Wayland)
                QTimer.singleShot(150, lambda: root_object.requestActivate())
                
                # Re-prevent screen saver in fullscreen
                QTimer.singleShot(200, lambda: screen_saver_manager.prevent_screen_saver(True))
                
                print("[Python] Window restore sequence initiated for GNOME/Linux")
            except Exception as e:
                print(f"[Python] Error during window restoration: {e}")
        
        # Use QTimer to ensure window manager has processed the browser close event
        # GNOME/Wayland requires ~200-300ms for proper event processing
        # Use 300ms to account for window manager latency and event processing
        QTimer.singleShot(300, do_restore)
        
        # Resume playback if QML recorded that it was playing
        try:
            paused_state = root_object.property("pausedPlaybackState")
            if paused_state == "playing" and media_player:
                # Schedule playback resume well after window is fully restored
                QTimer.singleShot(600, media_player.play)
        except Exception:
            pass

    # Hook idle monitor timeout
    idle_monitor.timeoutReached.connect(restore_from_inactivity)
    
    # Hook Chromium process exit detection
    browser_launcher.chromiumClosed.connect(restore_from_inactivity)

    # Track minimize/maximize transitions from QML
    def on_isBrowserMinimizedChanged():
        try:
            minimized = bool(root_object.property("isBrowserMinimized"))
        except Exception:
            minimized = False
        if minimized:
            # Start DBus idle monitoring when minimized for browser
            idle_monitor.start()
        else:
            idle_monitor.stop()

    # Connect notify signal if available; also call once to align state
    try:
        getattr(root_object, 'isBrowserMinimizedChanged').connect(on_isBrowserMinimizedChanged)
    except Exception:
        # If signal not found, rely on explicit calls via QML state changes (best-effort)
        pass
    # Initialize based on current state
    on_isBrowserMinimizedChanged()
    
    # Set up signal handlers for graceful shutdown
    def signal_handler(signum, frame):
        print(f"[Python] Received signal {signum}, shutting down gracefully...")
        screen_saver_manager.cleanup()
        if url_rotation_manager:
            url_rotation_manager.stop()
        try:
            idle_monitor.stop()
        except Exception:
            pass
        app.quit()
    
    signal.signal(signal.SIGINT, signal_handler)  # Ctrl+C
    signal.signal(signal.SIGTERM, signal_handler)  # Termination signal
    
    # Run the application
    exit_code = 0
    try:
        exit_code = app.exec()
    except Exception as e:
        print(f"[Python] Application error: {e}")
        exit_code = 1
    
    # Cleanup AFTER event loop exits (not in finally, to avoid issues with sys.exit)
    print("[Python] Application shutting down, performing cleanup...")
    
    # Stop idle monitor first (it may have pending callbacks)
    try:
        idle_monitor.stop()
    except Exception:
        pass
    
    # Stop timers in media handler before touching media player
    try:
        if media_handler.load_timeout_timer:
            media_handler.load_timeout_timer.stop()
        if media_handler.progress_watchdog_timer:
            media_handler.progress_watchdog_timer.stop()
        if media_handler._switch_guard_timer:
            media_handler._switch_guard_timer.stop()
    except Exception:
        pass
    
    # Clean up screen saver inhibitions
    try:
        screen_saver_manager.cleanup()
    except Exception:
        pass
    
    # Stop media player if it exists and is valid
    try:
        if media_player is not None:
            media_player.stop()
            print("[Python] Media player stopped.")
    except RuntimeError:
        # Object may already be deleted
        pass
    except Exception as e:
        print(f"[Python] Error stopping media player: {e}")
    
    # Clean up playlist manager
    try:
        if playlist_manager:
            playlist_manager.cleanup()
            print("[Python] Playlist manager cleanup complete.")
    except Exception as e:
        print(f"[Python] Error cleaning up playlist manager: {e}")
    
    # Clean up entity manager
    try:
        if entity_manager:
            entity_manager.cleanup()
            print("[Python] Entity manager cleanup complete.")
    except Exception as e:
        print(f"[Python] Error cleaning up entity manager: {e}")
    
    # Note: Do NOT explicitly delete engine - this causes segfaults
    # Let Python's garbage collector handle it after we return
    
    print("[Python] Cleanup complete, exiting.")
    
    # Use os._exit() to avoid Python's atexit handlers which can cause
    # segfaults when Qt objects are destroyed in the wrong order
    os._exit(exit_code)

if __name__ == "__main__":
    main()
