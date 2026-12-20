"""
URL Rotation Manager - cycles through URLRotation items from layout config.

Each URLRotation item can have an optional URL and a DurationSeconds value.
When a URL is present, the QML WebEngineView displays it.
When no URL is present (video-only period), the WebEngineView is hidden.

Supports:
  - Pause/resume on user interaction (mouse activity on the web view)
  - Preloading URLs before display
  - Persistent browser sessions via WebEngineProfile storage
"""
from __future__ import annotations

import logging
from typing import List, Optional

from PySide6.QtCore import QObject, QTimer, Signal, Slot, Property

from videopanel_qt.config_models_pydantic import URLRotationItem


logger = logging.getLogger(__name__)


class URLRotationManager(QObject):
    """Manages timed rotation between URL display and video playback.

    Exposes properties to QML:
      - currentUrl: the URL to display (empty string means video-only)
      - webViewVisible: whether the WebEngineView should be shown
      - paused: whether rotation is paused due to user interaction

    Cycles through URLRotation items from the layout config on a timer,
    updating the properties so the QML layer can react.
    """

    currentUrlChanged = Signal()
    webViewVisibleChanged = Signal()
    pausedChanged = Signal()
    currentZoomFactorChanged = Signal()
    pauseVideoChanged = Signal()

    def __init__(
        self,
        items: List[URLRotationItem],
        inactivity_seconds: int = 30,
        home_assistant_url: Optional[str] = None,
        parent: Optional[QObject] = None,
    ):
        super().__init__(parent)
        self._ha_base_url = (home_assistant_url or "").rstrip("/")
        self._items = [self._resolve(item) for item in items]
        self._pause_video = False
        self._current_index = 0
        self._current_url = ""
        self._current_zoom_factor = 1.0
        self._web_view_visible = False
        self._running = False
        self._paused = False
        self._inactivity_seconds = inactivity_seconds

        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self._advance)

        # Inactivity timer: resumes rotation after no interaction
        self._inactivity_timer = QTimer(self)
        self._inactivity_timer.setSingleShot(True)
        self._inactivity_timer.setInterval(self._inactivity_seconds * 1000)
        self._inactivity_timer.timeout.connect(self._resume_from_inactivity)

    # --- Qt Properties exposed to QML ---

    @Property(str, notify=currentUrlChanged)
    def currentUrl(self) -> str:
        return self._current_url

    @Property(bool, notify=webViewVisibleChanged)
    def webViewVisible(self) -> bool:
        return self._web_view_visible

    @Property(bool, notify=pausedChanged)
    def paused(self) -> bool:
        return self._paused

    @Property(bool, notify=pauseVideoChanged)
    def pauseVideo(self) -> bool:
        """True while a non-Home-Assistant page is shown; video playback should be paused."""
        return self._pause_video

    @Property(float, notify=currentZoomFactorChanged)
    def currentZoomFactor(self) -> float:
        return self._current_zoom_factor

    # --- Public API ---

    @property
    def item_count(self) -> int:
        return len(self._items)

    @Slot()
    def start(self):
        """Start the URL rotation cycle.
        
        Begins with the first video-only item so the app starts showing
        video + bars rather than immediately displaying a web page.
        """
        if not self._items:
            logger.info("URLRotationManager: no items configured, not starting")
            return
        if self._running:
            return
        self._running = True
        # Find the first video-only item to start with video + bars visible
        video_only_index = next(
            (i for i, item in enumerate(self._items) if not item.url), 0
        )
        self._current_index = video_only_index
        logger.info(f"URLRotationManager: starting rotation with {len(self._items)} items (starting at index {video_only_index})")
        self._activate_current()

    @Slot()
    def stop(self):
        """Stop the URL rotation and hide the web view."""
        self._running = False
        self._paused = False
        self._timer.stop()
        self._inactivity_timer.stop()
        self._set_url("")
        self._set_visible(False)
        self._set_pause_video(False)
        logger.info("URLRotationManager: stopped")

    @Slot()
    def pauseRotation(self):
        """Pause rotation due to user interaction with the web view."""
        if not self._paused and self._running:
            self._paused = True
            self._timer.stop()
            self.pausedChanged.emit()
            logger.info("URLRotationManager: rotation paused (user interaction)")
            # Start inactivity timer to auto-resume
            self._inactivity_timer.start()

    @Slot()
    def resetInactivityTimer(self):
        """Reset the inactivity timer (called on continued user activity)."""
        if self._paused:
            self._inactivity_timer.start()

    @Slot()
    def resumeRotation(self):
        """Resume rotation (e.g. after inactivity timeout)."""
        if self._paused and self._running:
            self._paused = False
            self._inactivity_timer.stop()
            self.pausedChanged.emit()
            logger.info("URLRotationManager: rotation resumed")
            # Advance to next item immediately
            self._advance()

    # --- Private ---

    def _resolve(self, item: URLRotationItem) -> URLRotationItem:
        """Turn a HomeAssistant path into a full URL on the configured instance."""
        if not item.home_assistant:
            return item
        if not self._ha_base_url:
            logger.warning(
                "URLRotationManager: HomeAssistant item '%s' ignored, no Home Assistant instance configured",
                item.home_assistant,
            )
            return item.model_copy(update={"home_assistant": None, "url": None})
        return item.model_copy(update={"url": self._ha_base_url + item.home_assistant})

    @property
    def items(self) -> List[URLRotationItem]:
        """Items with HomeAssistant paths resolved to full URLs."""
        return self._items

    def _set_pause_video(self, pause: bool):
        if self._pause_video != pause:
            self._pause_video = pause
            self.pauseVideoChanged.emit()

    def _resume_from_inactivity(self):
        """Called when inactivity timer fires after user stopped interacting."""
        logger.info(
            f"URLRotationManager: inactivity timeout ({self._inactivity_seconds}s), resuming rotation"
        )
        self.resumeRotation()

    def _set_url(self, url: str):
        if self._current_url != url:
            self._current_url = url
            self.currentUrlChanged.emit()

    def _set_zoom_factor(self, factor: float):
        if self._current_zoom_factor != factor:
            self._current_zoom_factor = factor
            self.currentZoomFactorChanged.emit()

    def _set_visible(self, visible: bool):
        if self._web_view_visible != visible:
            self._web_view_visible = visible
            self.webViewVisibleChanged.emit()

    def _activate_current(self):
        """Activate the current rotation item."""
        if not self._running or not self._items:
            return

        item = self._items[self._current_index]
        duration_ms = item.duration_seconds * 1000

        if item.url:
            logger.info(
                f"URLRotationManager: activating URL [{self._current_index}] "
                f"'{item.url}' for {item.duration_seconds}s"
            )
            self._set_zoom_factor(item.zoom_factor if item.zoom_factor else 1.0)
            self._set_url(item.url)
            self._set_visible(True)
            # Only Home Assistant pages are transparent over the video; others cover it
            self._set_pause_video(not item.home_assistant)
        else:
            logger.info(
                f"URLRotationManager: activating video-only [{self._current_index}] "
                f"for {item.duration_seconds}s"
            )
            self._set_url("")
            self._set_visible(False)
            self._set_pause_video(False)

        # Schedule next item
        self._timer.start(duration_ms)

    def _advance(self):
        """Advance to the next rotation item."""
        if not self._running or self._paused:
            return
        self._current_index = (self._current_index + 1) % len(self._items)
        self._activate_current()
