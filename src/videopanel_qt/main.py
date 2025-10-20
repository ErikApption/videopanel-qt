import sys
import os
import argparse
import signal
import asyncio
import logging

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
os.environ["QT_QPA_PLATFORM"] = os.environ.get("QT_QPA_PLATFORM", "wayland;xcb")  # Ensure proper platform

from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtMultimedia import QMediaPlayer
from PySide6.QtCore import QTimer, QUrl, QObject, Signal, QCoreApplication, QSocketNotifier, Property, Slot
from src.videopanel_qt.config_models_pydantic import ConfigLoader
from src.videopanel_qt.playlist_manager import PlaylistManager, VideoItem, HomeAssistantService
from src.videopanel_qt.entity_manager import EntityManager, register_entity_types


class ScreenSaverManager(QObject):
    """Manages power management and screen saver prevention using D-Bus"""
    
    def __init__(self, app: QGuiApplication):
        super().__init__()
        self.app = app
        self.screen_saver_disabled = False
        self.logger = logging.getLogger(__name__)
        self.inhibit_cookies = {}  # Store inhibition cookies for cleanup
        self.dbus_available = self._check_dbus_availability()
    
    @Signal
    def screenSaverStateChanged(self):
        """Signal emitted when screen saver state changes"""
        pass
    
    @Property(bool, notify=screenSaverStateChanged)
    def isScreenSaverDisabled(self):
        """Property to check if screen saver is currently disabled"""
        return self.screen_saver_disabled
    
    @Slot(bool)
    def setScreenSaverPrevention(self, prevent: bool):
        """QML-callable method to control screen saver prevention"""
        self.prevent_screen_saver(prevent)
        
    def prevent_screen_saver(self, prevent: bool):
        """Enable or disable screen saver prevention"""
        if prevent and not self.screen_saver_disabled:
            # Disable screen saver
            try:
                # For Linux systems, use system-level inhibition
                self._try_linux_screen_saver_inhibit(True)
                self.screen_saver_disabled = True
                self.screenSaverStateChanged.emit()
                self.logger.info("Screen saver disabled for fullscreen mode")
                
            except Exception as e:
                self.logger.warning(f"Failed to disable screen saver: {e}")
                
        elif not prevent and self.screen_saver_disabled:
            # Re-enable screen saver
            try:
                # For Linux systems, remove inhibition
                self._try_linux_screen_saver_inhibit(False)
                self.screen_saver_disabled = False
                self.screenSaverStateChanged.emit()
                self.logger.info("Screen saver re-enabled")
                
            except Exception as e:
                self.logger.warning(f"Failed to re-enable screen saver: {e}")
    
    def _check_dbus_availability(self):
        """Check if D-Bus is available and usable"""
        try:
            import dbus
            bus = dbus.SessionBus()
            return True
        except Exception as e:
            self.logger.warning(f"D-Bus not available: {e}")
            return False
    
    def _try_linux_screen_saver_inhibit(self, inhibit: bool):
        """Try to inhibit power management and screen saver using D-Bus and fallback methods"""
        if inhibit:
            self._inhibit_power_management()
        else:
            self._uninhibit_power_management()
    
    def _inhibit_power_management(self):
        """Inhibit power management using various D-Bus services"""
        success = False
        
        # Try D-Bus methods first (most reliable)
        if self.dbus_available:
            success = (
                self._try_freedesktop_screensaver_inhibit() or
                self._try_freedesktop_power_management_inhibit() or
                self._try_gnome_session_manager_inhibit() or
                self._try_kde_solid_power_management_inhibit() or
                self._try_systemd_logind_inhibit()
            )
        
        # Fallback to legacy methods if D-Bus failed
        if not success:
            self.logger.info("D-Bus methods failed, falling back to legacy methods")
            self._try_legacy_methods(True)
            self._start_activity_simulation()
    
    def _uninhibit_power_management(self):
        """Remove all power management inhibitions"""
        # Clean up D-Bus inhibitions
        if self.dbus_available:
            self._cleanup_all_inhibitions()
        
        # Clean up legacy methods
        self._try_legacy_methods(False)
        self._stop_activity_simulation()
    
    def _try_freedesktop_screensaver_inhibit(self):
        """Try to inhibit using org.freedesktop.ScreenSaver"""
        try:
            import dbus
            bus = dbus.SessionBus()
            screensaver = bus.get_object('org.freedesktop.ScreenSaver', '/org/freedesktop/ScreenSaver')
            screensaver_iface = dbus.Interface(screensaver, 'org.freedesktop.ScreenSaver')
            
            cookie = screensaver_iface.Inhibit("VideoPanel Qt", "Playing video content")
            self.inhibit_cookies['freedesktop_screensaver'] = (screensaver_iface, cookie)
            self.logger.debug("Successfully inhibited using org.freedesktop.ScreenSaver")
            return True
        except Exception as e:
            self.logger.debug(f"org.freedesktop.ScreenSaver inhibition failed: {e}")
            return False
    
    def _try_freedesktop_power_management_inhibit(self):
        """Try to inhibit using org.freedesktop.PowerManagement"""
        try:
            import dbus
            bus = dbus.SessionBus()
            pm = bus.get_object('org.freedesktop.PowerManagement', '/org/freedesktop/PowerManagement/Inhibit')
            pm_iface = dbus.Interface(pm, 'org.freedesktop.PowerManagement.Inhibit')
            
            cookie = pm_iface.Inhibit("VideoPanel Qt", "Playing video content")
            self.inhibit_cookies['freedesktop_pm'] = (pm_iface, cookie)
            self.logger.debug("Successfully inhibited using org.freedesktop.PowerManagement")
            return True
        except Exception as e:
            self.logger.debug(f"org.freedesktop.PowerManagement inhibition failed: {e}")
            return False
    
    def _try_gnome_session_manager_inhibit(self):
        """Try to inhibit using GNOME Session Manager"""
        try:
            import dbus
            bus = dbus.SessionBus()
            session_manager = bus.get_object('org.gnome.SessionManager', '/org/gnome/SessionManager')
            session_iface = dbus.Interface(session_manager, 'org.gnome.SessionManager')
            
            # GNOME SessionManager inhibit flags:
            # 1: logout, 2: user switching, 4: suspend, 8: idle (screensaver)
            flags = 8 | 4  # Inhibit idle and suspend
            cookie = session_iface.Inhibit("VideoPanel Qt", dbus.UInt32(0), "Playing video content", dbus.UInt32(flags))
            self.inhibit_cookies['gnome_session'] = (session_iface, cookie)
            self.logger.debug("Successfully inhibited using GNOME SessionManager")
            return True
        except Exception as e:
            self.logger.debug(f"GNOME SessionManager inhibition failed: {e}")
            return False
    
    def _try_kde_solid_power_management_inhibit(self):
        """Try to inhibit using KDE Solid Power Management"""
        try:
            import dbus
            bus = dbus.SessionBus()
            solid_pm = bus.get_object('org.kde.Solid.PowerManagement', '/org/kde/Solid/PowerManagement/PolicyAgent')
            solid_iface = dbus.Interface(solid_pm, 'org.kde.Solid.PowerManagement.PolicyAgent')
            
            cookie = solid_iface.AddInhibition(dbus.UInt32(1 | 2), "VideoPanel Qt", "Playing video content")
            self.inhibit_cookies['kde_solid'] = (solid_iface, cookie)
            self.logger.debug("Successfully inhibited using KDE Solid PowerManagement")
            return True
        except Exception as e:
            self.logger.debug(f"KDE Solid PowerManagement inhibition failed: {e}")
            return False
    
    def _try_systemd_logind_inhibit(self):
        """Try to inhibit using systemd-logind"""
        try:
            import dbus
            bus = dbus.SystemBus()
            logind = bus.get_object('org.freedesktop.login1', '/org/freedesktop/login1')
            logind_iface = dbus.Interface(logind, 'org.freedesktop.login1.Manager')
            
            # Inhibit idle and sleep
            fd = logind_iface.Inhibit("idle:sleep", "VideoPanel Qt", "Playing video content", "block")
            self.inhibit_cookies['systemd_logind'] = fd
            self.logger.debug("Successfully inhibited using systemd-logind")
            return True
        except Exception as e:
            self.logger.debug(f"systemd-logind inhibition failed: {e}")
            return False
    
    def _cleanup_all_inhibitions(self):
        """Clean up all active D-Bus inhibitions"""
        for service_name, inhibition_data in list(self.inhibit_cookies.items()):
            try:
                if service_name == 'systemd_logind':
                    # File descriptor - just close it
                    inhibition_data.close()
                else:
                    # D-Bus interface and cookie
                    interface, cookie = inhibition_data
                    if hasattr(interface, 'Uninhibit'):
                        interface.Uninhibit(cookie)
                    elif hasattr(interface, 'ReleaseInhibition'):
                        interface.ReleaseInhibition(cookie)
                    elif hasattr(interface, 'RemoveInhibition'):
                        interface.RemoveInhibition(cookie)
                
                self.logger.debug(f"Successfully cleaned up {service_name} inhibition")
                
            except Exception as e:
                self.logger.debug(f"Failed to clean up {service_name} inhibition: {e}")
            
            finally:
                del self.inhibit_cookies[service_name]
    
    def _try_legacy_methods(self, inhibit: bool):
        """Fallback to legacy command-line methods"""
        try:
            import subprocess
            
            if inhibit:
                self.logger.debug("Attempting legacy screen saver inhibition...")
                
                # Method 1: xset (X11) - disable screen saver and DPMS
                try:
                    result1 = subprocess.run(['xset', 's', 'off'], check=False, capture_output=True, text=True)
                    result2 = subprocess.run(['xset', '-dpms'], check=False, capture_output=True, text=True)
                    if result1.returncode == 0 and result2.returncode == 0:
                        self.logger.debug("Successfully applied xset screen saver inhibition")
                    else:
                        self.logger.debug(f"xset failed: {result1.stderr} {result2.stderr}")
                except (subprocess.SubprocessError, FileNotFoundError) as e:
                    self.logger.debug(f"xset not available: {e}")
                
                # Method 2: gsettings (GNOME)
                try:
                    result = subprocess.run(['gsettings', 'set', 'org.gnome.desktop.screensaver', 'idle-activation-enabled', 'false'], 
                                          check=False, capture_output=True, text=True)
                    if result.returncode == 0:
                        self.logger.debug("Successfully applied GNOME screen saver inhibition")
                    else:
                        self.logger.debug(f"gsettings failed: {result.stderr}")
                except (subprocess.SubprocessError, FileNotFoundError) as e:
                    self.logger.debug(f"gsettings not available: {e}")
                    
            else:
                self.logger.debug("Attempting to restore legacy screen saver settings...")
                
                # Restore screen saver settings
                try:
                    result1 = subprocess.run(['xset', 's', 'on'], check=False, capture_output=True, text=True)
                    result2 = subprocess.run(['xset', '+dpms'], check=False, capture_output=True, text=True)
                    if result1.returncode == 0 and result2.returncode == 0:
                        self.logger.debug("Successfully restored xset screen saver settings")
                    else:
                        self.logger.debug(f"xset restore failed: {result1.stderr} {result2.stderr}")
                except (subprocess.SubprocessError, FileNotFoundError) as e:
                    self.logger.debug(f"xset restore not available: {e}")
                
                try:
                    result = subprocess.run(['gsettings', 'set', 'org.gnome.desktop.screensaver', 'idle-activation-enabled', 'true'], 
                                          check=False, capture_output=True, text=True)
                    if result.returncode == 0:
                        self.logger.debug("Successfully restored GNOME screen saver settings")
                    else:
                        self.logger.debug(f"gsettings restore failed: {result.stderr}")
                except (subprocess.SubprocessError, FileNotFoundError) as e:
                    self.logger.debug(f"gsettings restore not available: {e}")
                    
        except Exception as e:
            self.logger.debug(f"Legacy screen saver methods failed: {e}")
    
    def _start_activity_simulation(self):
        """Start simulating user activity to prevent screen saver"""
        try:
            if not hasattr(self, 'activity_timer'):
                self.activity_timer = QTimer()
                self.activity_timer.timeout.connect(self._simulate_activity)
            
            # Simulate activity every 30 seconds
            self.activity_timer.start(30000)
            self.logger.debug("Started activity simulation timer")
            
        except Exception as e:
            self.logger.debug(f"Failed to start activity simulation: {e}")
    
    def _stop_activity_simulation(self):
        """Stop simulating user activity"""
        try:
            if hasattr(self, 'activity_timer') and self.activity_timer.isActive():
                self.activity_timer.stop()
                self.logger.debug("Stopped activity simulation timer")
        except Exception as e:
            self.logger.debug(f"Failed to stop activity simulation: {e}")
    
    def _simulate_activity(self):
        """Simulate minimal user activity to prevent screen saver"""
        try:
            import subprocess
            
            # Method 1: xdotool (if available) - move mouse by 1 pixel and back
            try:
                # Get current mouse position
                result = subprocess.run(['xdotool', 'getmouselocation'], 
                                      check=False, capture_output=True, text=True)
                if result.returncode == 0:
                    # Move mouse slightly and back to simulate activity
                    subprocess.run(['xdotool', 'mousemove_relative', '1', '0'], 
                                 check=False, capture_output=True)
                    subprocess.run(['xdotool', 'mousemove_relative', '--', '-1', '0'], 
                                 check=False, capture_output=True)
                    self.logger.debug("Simulated mouse activity with xdotool")
                    return
            except (subprocess.SubprocessError, FileNotFoundError):
                pass
            
            # Method 2: Use X11 directly via python-xlib if available
            try:
                from Xlib import display
                from Xlib.ext.xtest import fake_input
                from Xlib import X
                
                disp = display.Display()
                # Simulate a key press/release that shouldn't affect anything (Shift_L)
                fake_input(disp, X.KeyPress, 50)  # Shift_L keycode
                fake_input(disp, X.KeyRelease, 50)
                disp.sync()
                self.logger.debug("Simulated key activity with python-xlib")
                return
                
            except ImportError:
                pass
            
        except Exception as e:
            self.logger.debug(f"Activity simulation failed: {e}")
    
    def cleanup(self):
        """Clean up all inhibitions when the application exits"""
        if self.screen_saver_disabled:
            self.logger.info("Cleaning up power management inhibitions on exit")
            self.prevent_screen_saver(False)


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
        if self._current_item_title != title:
            self._current_item_title = title
            self.currentItemTitleChanged.emit()

class MediaEventHandler:
    """Handles media player events from QML"""
    
    def __init__(self, playlist_info: PlaylistInfo, debug_mode: bool = False):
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
    
    def set_playlist_manager(self, playlist_manager: PlaylistManager):
        """Set the playlist manager for this handler."""
        self.playlist_manager = playlist_manager
        # Set up callback for new playlists
        playlist_manager.on_new_playlist(self.on_new_playlist)
    
    def on_new_playlist(self, playlist_name: str, items: list[VideoItem]):
        """Handle new playlist activation."""
        self.current_playlist_items = items
        self.current_playlist_name = playlist_name
        self.current_video_index = 0
        
        # Update the QML-exposed playlist info
        self.playlist_info.setPlaylistName(playlist_name)
        
        log_msg = f"New playlist '{playlist_name}' activated with {len(items)} items"
        self.logger.info(log_msg)
        
        if self.debug_mode:
            print(f"[DEBUG] {log_msg}")
            for i, item in enumerate(items):
                print(f"[DEBUG]   {i+1}. {item.get_title()}")
        
        # Load the first video if available
        if items and self.media_player:
            self.load_video_item(items[0])
            # Also set current item title using PlaylistManager API
            if self.playlist_manager:
                title = self.playlist_manager.get_playlist_item_title(self.current_video_index)
                self.playlist_info.setCurrentItemTitle(title)
    
    def load_video_item(self, video_item: VideoItem):
        """Load a video item into the media player."""
        if self.media_player and video_item:
            # Stop any existing timeout timer
            if self.load_timeout_timer and self.load_timeout_timer.isActive():
                self.load_timeout_timer.stop()
            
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

            # Update the current item title via PlaylistManager to keep usage consistent
            if self.playlist_manager:
                title = self.playlist_manager.get_playlist_item_title(self.current_video_index)
                self.playlist_info.setCurrentItemTitle(title)
    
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
    
    def is_video_file_valid(self, video_path: str) -> bool:
        """Public method to check if a video file is valid - can be used by playlist manager"""
        return self._validate_video_file(video_path)
    
    def next_video(self):
        """Move to the next video in the current playlist."""
        if self.current_playlist_items:
            self.current_video_index = (self.current_video_index + 1) % len(self.current_playlist_items)
            next_item = self.current_playlist_items[self.current_video_index]
            
            if self.debug_mode:
                print(f"[DEBUG] Switching to next video: {next_item.get_title()}")
            
            self.load_video_item(next_item)
            if self.playlist_manager:
                title = self.playlist_manager.get_playlist_item_title(self.current_video_index)
                self.playlist_info.setCurrentItemTitle(title)
    
    def previous_video(self):
        """Move to the previous video in the current playlist."""
        if self.current_playlist_items:
            self.current_video_index = (self.current_video_index - 1) % len(self.current_playlist_items)
            prev_item = self.current_playlist_items[self.current_video_index]
            
            if self.debug_mode:
                print(f"[DEBUG] Switching to previous video: {prev_item.get_title()}")
            
            self.load_video_item(prev_item)
            if self.playlist_manager:
                title = self.playlist_manager.get_playlist_item_title(self.current_video_index)
                self.playlist_info.setCurrentItemTitle(title)
    
    def connect_media_player(self, media_player):
        """Connect to the media player signals"""
        self.media_player = media_player
        if media_player:
            media_player.errorOccurred.connect(self.on_error_occurred)
            media_player.mediaStatusChanged.connect(self.on_media_status_changed)
            
            # Set up load timeout timer
            self.load_timeout_timer = QTimer()
            self.load_timeout_timer.setSingleShot(True)
            self.load_timeout_timer.timeout.connect(self._on_load_timeout)
    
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
        if self.media_player:
            from PySide6.QtCore import QUrl
            self.media_player.setSource(QUrl.fromLocalFile(video_path))
            print(f"[Python] Loading video: {video_path}")
    
    def on_error_occurred(self, error, error_string):
        """Handle media player errors"""
        error_msg = f"[Python] Media error occurred: {error} - {error_string}"
        self.logger.error(error_msg)
        
        # Handle different error types with appropriate actions
        if error == QMediaPlayer.Error.ResourceError:
            self.logger.error("[Python] Resource error: Media file missing or inaccessible")
            self._handle_invalid_media()
        elif error == QMediaPlayer.Error.FormatError:
            self.logger.error("[Python] Format error: Media format not supported or file corrupted")
            self._handle_invalid_media()
        elif error == QMediaPlayer.Error.NetworkError:
            self.logger.error("[Python] Network error: Problem with network connection")
            self._handle_invalid_media()
        elif error == QMediaPlayer.Error.AccessDeniedError:
            self.logger.error("[Python] Access denied: Permission error accessing the media")
            self._handle_invalid_media()
        else:
            self.logger.error(f"[Python] Unknown error type: {error}")
            self._handle_invalid_media()
    
    def _handle_invalid_media(self):
        """Handle invalid media by moving to next video or showing placeholder"""
        self.logger.info("[Python] Handling invalid media - attempting to skip to next video")
        
        # Stop the timeout timer if running
        if self.load_timeout_timer and self.load_timeout_timer.isActive():
            self.load_timeout_timer.stop()
        
        # If we have a playlist, try to move to the next video
        if self.current_playlist_items and len(self.current_playlist_items) > 1:
            self.logger.info("[Python] Skipping to next video in playlist")
            self.next_video()
        else:
            # No other videos available, stop playback and show error state
            self.logger.warning("[Python] No alternative videos available")
            if self.media_player:
                self.media_player.stop()
                # Optionally set a placeholder or default video here
    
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
            # Automatically start playback when media is loaded
            if self.media_player:
                self.logger.info("[Python] Starting automatic playback...")
                self.media_player.play()
        elif status == QMediaPlayer.MediaStatus.InvalidMedia:
            self.logger.warning("[Python] Invalid media detected - file format unsupported or corrupted")
            self._handle_invalid_media()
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
    # Set up logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    logger = logging.getLogger(__name__)

    loader = ConfigLoader()
    layout_config = loader.load_layout_config()  # Validates automatically    
    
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
    
    app = QGuiApplication(sys.argv)
    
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
    
    # Initialize PlaylistManager
    playlist_config = {
        "Playlist": args.playlist or "playlist.yaml"
    }
    home_assistant_service = HomeAssistantService()
    playlist_manager = PlaylistManager(
        configuration=playlist_config,
        home_assistant_service=home_assistant_service,
        base_directory="."
    )
    
    # Connect playlist manager to media handler and fan-out callback
    media_handler.set_playlist_manager(playlist_manager)
    def _fanout_new_playlist(name: str, items: list[VideoItem]):
        media_handler.on_new_playlist(name, items)
    playlist_manager.on_new_playlist(_fanout_new_playlist)
    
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

    # Set the video file path only if provided via command line; otherwise rely on playlist
    video_path = ""
    if args.video:
        if os.path.exists(args.video):
            video_path = os.path.abspath(args.video)
            print(f"[Python] Using video file: {video_path}")
        else:
            print(f"[Python] Error: Video file not found: {args.video}")
            sys.exit(1)
    
    # Make video path available to QML
    engine.rootContext().setContextProperty("videoFilePath", QUrl.fromLocalFile(video_path).toString() if video_path else "")
    
    # Make debug flag available to QML
    engine.rootContext().setContextProperty("debugMode", args.debug)
    
    # Make playlist info available to QML
    engine.rootContext().setContextProperty("playlistInfo", playlist_info)
    
    # Make entity manager available to QML
    engine.rootContext().setContextProperty("entityManager", entity_manager)

    # Expose PlaylistManager directly to QML
    engine.rootContext().setContextProperty("playlistManager", playlist_manager)
    
    # Make screen saver manager available to QML
    engine.rootContext().setContextProperty("screenSaverManager", screen_saver_manager)
    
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
        # Load the first item from the current playlist immediately
        if playlist_manager.current_playlist_items:
            first_item = playlist_manager.current_playlist_items[0]
            media_handler.load_video_item(first_item)
        else:
            # As a fallback, get (and shuffle) items again and load the first
            items = playlist_manager.get_current_playlist_items()
            if items:
                media_handler.load_video_item(items[0])
        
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
    
    # Set up signal handlers for graceful shutdown
    def signal_handler(signum, frame):
        print(f"[Python] Received signal {signum}, shutting down gracefully...")
        screen_saver_manager.cleanup()
        app.quit()
    
    signal.signal(signal.SIGINT, signal_handler)  # Ctrl+C
    signal.signal(signal.SIGTERM, signal_handler)  # Termination signal
    
    # Run the application
    try:
        exit_code = app.exec()
    finally:
        # Cleanup
        print("[Python] Application shutting down, performing cleanup...")
        # Clean up screen saver inhibitions
        screen_saver_manager.cleanup()
        if media_player:
            media_player.stop()
        print("[Python] Media player stopped.")
        if playlist_manager:
            # Clean up playlist manager
            playlist_manager.cleanup()
            print("[Python] Playlist manager cleanup complete.")
        if entity_manager:
            entity_manager.cleanup()
            print("[Python] Entity manager cleanup complete.")
        del engine
    print("[Python] Cleanup complete, exiting.")
    sys.exit(exit_code)

if __name__ == "__main__":
    main()

