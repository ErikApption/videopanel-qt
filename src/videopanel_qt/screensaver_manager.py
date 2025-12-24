import sys
import os
import argparse
import signal
import asyncio
import logging

# Set Qt plugin paths BEFORE importing Qt modules
# Note: Removed GStreamer backend setting to use default FFmpeg backend

from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtMultimedia import QMediaPlayer
from PySide6.QtCore import QTimer, QUrl, QObject, Signal, QCoreApplication, QSocketNotifier, Property, Slot
from videopanel_qt.config_models_pydantic import ConfigLoader
from videopanel_qt.playlist_manager import PlaylistManager, VideoItem, HomeAssistantService
from videopanel_qt.entity_manager import EntityManager, register_entity_types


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


class SystemIdleMonitor(QObject):
    """Monitors system-wide user inactivity using D-Bus and emits a timeout when threshold is reached.

    Primary method:
    - org.freedesktop.ScreenSaver.GetSessionIdleTime (session bus)

    Fallback:
    - Simple countdown if D-Bus is unavailable (best-effort)
    """

    timeoutReached = Signal()
    activityDetected = Signal(int)  # emits current idle seconds

    def __init__(self, threshold_seconds: int):
        super().__init__()
        self.logger = logging.getLogger(__name__)
        self.threshold_seconds = max(1, int(threshold_seconds))
        self._timer = QTimer()
        self._timer.setInterval(1000)
        self._timer.timeout.connect(self._poll_idle_time)
        self._dbus_available = self._check_dbus_available()
        self._fallback_remaining = self.threshold_seconds

    def _check_dbus_available(self) -> bool:
        try:
            import dbus  # type: ignore
            _ = dbus.SessionBus()
            return True
        except Exception as e:
            self.logger.warning(f"SystemIdleMonitor: D-Bus not available, fallback mode: {e}")
            return False

    @Slot()
    def start(self):
        """Start monitoring system idle time."""
        self._fallback_remaining = self.threshold_seconds
        if not self._timer.isActive():
            self._timer.start()
            self.logger.info(f"SystemIdleMonitor started (threshold={self.threshold_seconds}s, dbus={self._dbus_available})")

    @Slot()
    def stop(self):
        """Stop monitoring."""
        if self._timer.isActive():
            self._timer.stop()
            self.logger.info("SystemIdleMonitor stopped")

    def _poll_idle_time(self):
        try:
            if self._dbus_available:
                import dbus  # type: ignore
                bus = dbus.SessionBus()
                obj = bus.get_object('org.freedesktop.ScreenSaver', '/org/freedesktop/ScreenSaver')
                iface = dbus.Interface(obj, 'org.freedesktop.ScreenSaver')
                idle_seconds = int(iface.GetSessionIdleTime())
                # Emit activity signal for observers
                try:
                    self.activityDetected.emit(idle_seconds)
                except Exception:
                    pass
                if idle_seconds >= self.threshold_seconds:
                    self.logger.info(f"SystemIdleMonitor: inactivity threshold reached ({idle_seconds}s)")
                    self.timeoutReached.emit()
                    self.stop()
            else:
                # Fallback: simple countdown (no activity resets)
                self._fallback_remaining -= 1
                if self._fallback_remaining <= 0:
                    self.logger.info("SystemIdleMonitor: fallback timeout reached")
                    self.timeoutReached.emit()
                    self.stop()
        except Exception as e:
            # Log and continue monitoring
            self.logger.debug(f"SystemIdleMonitor poll failed: {e}")

