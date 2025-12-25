from __future__ import annotations

import logging
import os
import signal
import subprocess
from typing import List

from PySide6.QtCore import QObject, QTimer, Signal, Slot


class BrowserLauncher(QObject):
    """QObject to launch browser from QML"""

    chromiumClosed = Signal()

    def __init__(self):
        super().__init__()
        self.logger = logging.getLogger(__name__)
        self.chromium_process = None
        self._monitor_timer = QTimer()
        self._monitor_timer.setInterval(500)  # Check every 500ms
        self._monitor_timer.timeout.connect(self._check_chromium_alive)
        self.zoom_factor: float | None = None
        self.full_screen: bool = False

    @Slot(float)
    def setZoomFactor(self, factor: float):
        """Set an optional UI/device scale factor for the browser."""
        try:
            if factor and factor > 0:
                self.zoom_factor = float(factor)
                self.logger.info(f"Browser zoom factor set to {self.zoom_factor}")
            else:
                self.zoom_factor = None
                self.logger.info("Browser zoom factor cleared (disabled)")
        except Exception as e:
            self.logger.warning(f"Invalid zoom factor '{factor}': {e}")

    @Slot(bool)
    def setFullScreen(self, enabled: bool):
        """Enable or disable fullscreen flag for Chromium-based browsers."""
        try:
            self.full_screen = bool(enabled)
            self.logger.info(f"Browser fullscreen flag set to {self.full_screen}")
        except Exception as e:
            self.logger.warning(f"Invalid fullscreen flag '{enabled}': {e}")

    @Slot(str)
    def openChromiumFullscreen(self, url: str):
        """Open a browser to the specified URL without kiosk/fullscreen.

        If a zoom factor is set, applies platform-appropriate flags for Chromium-based
        browsers using '--force-device-scale-factor=<factor>'. Firefox will ignore zoom.
        """
        if not url:
            self.logger.warning("No URL provided for browser launch")
            return
        print(f"[Python] BrowserLauncher: requested to open URL: {url}")

        # Close any existing Chromium process first
        self.closeChromium()

        def chromium_args(base: List[str]) -> List[str]:
            args = base.copy()
            # Add UI scale factor for Chromium-based browsers if configured
            if self.zoom_factor and self.zoom_factor > 0:
                args.append(f"--force-device-scale-factor={self.zoom_factor}")
            # Add fullscreen if requested
            if self.full_screen:
                args.append("--start-fullscreen")
            # Prefer opening a new window to avoid reusing existing session
            args.append("--new-window")
            return args

        def try_launch(cmd: List[str]) -> bool:
            try:
                self.chromium_process = subprocess.Popen(
                    cmd,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    start_new_session=True,
                )
                self._monitor_timer.start()
                return True
            except FileNotFoundError:
                return False
            except Exception as e:
                self.logger.error(f"Failed to launch '{cmd[0]}': {e}")
                return False

        candidates: List[List[str]] = [
            chromium_args(['chromium-browser', url]),
            chromium_args(['chromium', url]),
            chromium_args(['google-chrome-stable', url]),
            chromium_args(['google-chrome', url]),
            chromium_args(['brave-browser', url]),
            # Firefox: no kiosk and no device scale flag; open a new window
            ['firefox', '--new-window', url],
        ]

        self.logger.info(f"Attempting to launch browser to: {url}")
        print(f"[Python] BrowserLauncher: attempting candidates for URL: {url}")
        launched = False
        for cmd in candidates:
            if try_launch(cmd):
                self.logger.info(f"Launched browser: {' '.join(cmd[:1])}")
                print(f"[Python] BrowserLauncher: launched {' '.join(cmd[:1])}")
                launched = True
                break

        if not launched:
            # Fallback to xdg-open (not fullscreen but opens the URL)
            self.logger.info("No kiosk-capable browser found; falling back to xdg-open")
            try:
                subprocess.Popen(['xdg-open', url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                print("[Python] BrowserLauncher: xdg-open fallback invoked")
            except Exception as e:
                self.logger.error(f"Failed to open URL via xdg-open: {e}")
                print(f"[Python] BrowserLauncher: xdg-open failed: {e}")

    def _check_chromium_alive(self):
        """Check if Chromium process is still running."""
        if self.chromium_process:
            poll_result = self.chromium_process.poll()
            if poll_result is not None:
                # Process has exited
                self.logger.info(f"Chromium process exited with code {poll_result}")
                self.chromium_process = None
                self._monitor_timer.stop()
                
                # Try to activate window using GNOME Shell extension if available
                self._try_gnome_extension_activation()
                
                self.chromiumClosed.emit()
    
    def _try_gnome_extension_activation(self):
        """Try to activate window using GNOME Shell extension on Wayland."""
        try:
            session_type = os.environ.get('XDG_SESSION_TYPE', '').lower()
            desktop = os.environ.get('XDG_CURRENT_DESKTOP', '').lower()
            
            # Only try on GNOME Wayland
            if session_type != 'wayland' or 'gnome' not in desktop:
                return
            
            self.logger.info("[GNOME Extension] Attempting window activation via extension...")
            
            # Call the GNOME Shell extension DBus method
            result = subprocess.run(
                [
                    'gdbus', 'call', '--session',
                    '--dest', 'org.gnome.Shell.Extensions.VideoPanelActivator',
                    '--object-path', '/org/gnome/Shell/Extensions/VideoPanelActivator',
                    '--method', 'org.gnome.Shell.Extensions.VideoPanelActivator.ActivateWindow',
                    'Video Panel'
                ],
                capture_output=True,
                text=True,
                timeout=2
            )
            
            if result.returncode == 0 and '(true,)' in result.stdout:
                self.logger.info("[GNOME Extension] Window activated successfully via extension")
            else:
                self.logger.info("[GNOME Extension] Extension not available or window not found")
                self.logger.debug(f"[GNOME Extension] stdout: {result.stdout}, stderr: {result.stderr}")
                
        except FileNotFoundError:
            self.logger.debug("[GNOME Extension] gdbus command not available")
        except subprocess.TimeoutExpired:
            self.logger.warning("[GNOME Extension] DBus call timed out")
        except Exception as e:
            self.logger.debug(f"[GNOME Extension] Activation failed: {e}")

    @Slot()
    def closeChromium(self):
        """Close the Chromium browser process if it's running."""
        self._monitor_timer.stop()
        if self.chromium_process:
            try:
                self.logger.info("Closing Chromium process")
                # Kill the process group (all child processes)
                try:
                    os.killpg(os.getpgid(self.chromium_process.pid), signal.SIGTERM)
                except Exception:
                    # Fallback: just terminate the main process
                    self.chromium_process.terminate()
                    self.chromium_process.wait(timeout=5)
                self.chromium_process = None
            except Exception as e:
                self.logger.warning(f"Failed to close Chromium: {e}")
                self.chromium_process = None
