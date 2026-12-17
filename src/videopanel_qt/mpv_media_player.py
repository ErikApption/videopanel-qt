"""QML video item backed by libmpv (via python-mpv).

``MPVMediaPlayer`` replaces both ``QtMultimedia.MediaPlayer`` and ``VideoOutput``:
it is a visual item (rendered with the libmpv OpenGL render API into a
``QQuickFramebufferObject``) that also exposes the subset of the ``MediaPlayer``
API the application uses. Child items can be placed inside it as overlays.

Requirements:
  * libmpv installed on the system (e.g. ``libmpv2`` on Debian/Ubuntu).
  * The Qt Quick scene graph must use OpenGL (see ``configure_graphics_api``).
"""
from __future__ import annotations

import ctypes
import locale
import logging
from enum import IntEnum
from typing import Optional

from PySide6.QtCore import Property, QEnum, QObject, Qt, QUrl, Signal, Slot
from PySide6.QtGui import QOpenGLContext
from PySide6.QtQml import QmlElement
from PySide6.QtQuick import (
    QQuickFramebufferObject,
    QQuickOpenGLUtils,
    QQuickWindow,
    QSGRendererInterface,
)

logger = logging.getLogger(__name__)

QML_IMPORT_NAME = "MPVMediaPlayer"
QML_IMPORT_MAJOR_VERSION = 1

# mpv error codes (mpv/client.h) used to classify load failures
_MPV_ERROR_LOADING_FAILED = -13
_MPV_ERROR_NOTHING_TO_PLAY = -16
_MPV_ERROR_UNKNOWN_FORMAT = -17


def configure_graphics_api() -> None:
    """Force the OpenGL scene graph backend. Call before any window is created."""
    QQuickWindow.setGraphicsApi(QSGRendererInterface.GraphicsApi.OpenGL)


def _create_mpv(**options):
    # libmpv requires the C numeric locale; Qt may have changed it.
    locale.setlocale(locale.LC_NUMERIC, "C")
    import mpv  # imported lazily so the app can start and report a clear error

    return mpv.MPV(
        vo="libmpv",
        input_default_bindings=False,
        input_vo_keyboard=False,
        osc=False,
        **options,
    )


class _Renderer(QQuickFramebufferObject.Renderer):
    def __init__(self, item: "MPVMediaPlayer"):
        super().__init__()
        self._item = item

    def synchronize(self, item):
        self._item = item

    def render(self):
        item = self._item
        ctx = item._ensure_render_context()
        if ctx is None:
            return
        fbo = self.framebufferObject()
        ctx.render(
            opengl_fbo={"fbo": int(fbo.handle()), "w": fbo.width(), "h": fbo.height()},
            flip_y=False,
            # Never stall Qt's render thread waiting for mpv's frame timing
            block_for_target_time=False,
        )
        QQuickOpenGLUtils.resetOpenGLState()


@QmlElement
class MPVMediaPlayer(QQuickFramebufferObject):
    """Video item with a ``MediaPlayer``-like API, implemented with python-mpv."""

    @QEnum
    class PlaybackState(IntEnum):
        StoppedState = 0
        PlayingState = 1
        PausedState = 2

    @QEnum
    class MediaStatus(IntEnum):
        NoMedia = 0
        LoadingMedia = 1
        LoadedMedia = 2
        StalledMedia = 3
        BufferingMedia = 4
        BufferedMedia = 5
        EndOfMedia = 6
        InvalidMedia = 7

    @QEnum
    class Error(IntEnum):
        NoError = 0
        ResourceError = 1
        FormatError = 2
        NetworkError = 3
        AccessDeniedError = 4

    sourceChanged = Signal()
    playbackStateChanged = Signal(int)
    mediaStatusChanged = Signal(int)
    positionChanged = Signal(int)
    durationChanged = Signal(int)
    mutedChanged = Signal()
    errorOccurred = Signal(int, str)

    # Internal: mpv invokes callbacks on its own threads. These signals hop to the GUI thread.
    _mpvPosition = Signal(float)
    _mpvDuration = Signal(float)
    _mpvFileLoaded = Signal()
    _mpvEndFile = Signal(str, int, str)
    _mpvUpdate = Signal()
    _renderContextReady = Signal()

    def __init__(self, parent: Optional[QObject] = None):
        super().__init__(parent)
        self._source = QUrl()
        self._state = MPVMediaPlayer.PlaybackState.StoppedState
        self._status = MPVMediaPlayer.MediaStatus.NoMedia
        self._position = 0
        self._duration = 0
        self._muted = True
        self._mpv = None
        self._render_ctx = None
        self._closing = False
        self._window_connected = None
        # File to load once the render context exists. mpv disables video for a file
        # if it starts while vo=libmpv has no render context.
        self._pending_load: Optional[str] = None

        self._mpvPosition.connect(self._on_position)
        self._mpvDuration.connect(self._on_duration)
        self._mpvFileLoaded.connect(self._on_file_loaded)
        self._mpvEndFile.connect(self._on_end_file)
        self._mpvUpdate.connect(self.update)
        self._renderContextReady.connect(self._load_pending, Qt.ConnectionType.QueuedConnection)
        self.windowChanged.connect(self._on_window_changed)

        # Video output is fed by mpv; keep the item filling its area
        self.setTextureFollowsItemSize(True)

    # ------------------------------------------------------------------ mpv
    def _ensure_mpv(self):
        if self._mpv is not None or self._closing:
            return self._mpv
        try:
            self._mpv = _create_mpv(
                mute="yes" if self._muted else "no",
                hwdec="auto-safe",
                keep_open="no",
                pause=True,
                idle=True,
                # Match VideoOutput.PreserveAspectCrop used by the previous player
                panscan=1.0,
            )
        except Exception as exc:  # missing libmpv, bad option, ...
            logger.error("Failed to initialise mpv: %s", exc)
            self._mpv = None
            self.errorOccurred.emit(int(MPVMediaPlayer.Error.ResourceError), f"mpv init failed: {exc}")
            return None

        mpv = self._mpv

        @mpv.property_observer("time-pos")
        def _time_pos(_name, value):
            if value is not None:
                _safe_emit(self._mpvPosition, float(value))

        @mpv.property_observer("duration")
        def _duration(_name, value):
            _safe_emit(self._mpvDuration, float(value or 0.0))

        @mpv.event_callback("file-loaded")
        def _file_loaded(_event):
            _safe_emit(self._mpvFileLoaded)

        @mpv.event_callback("end-file")
        def _end_file(event):
            reason, code, text = _parse_end_file(event)
            _safe_emit(self._mpvEndFile, reason, code, text)

        return mpv

    def _ensure_render_context(self):
        """Create the mpv render context. Runs on the render thread with the GL context current."""
        if self._render_ctx is not None:
            return self._render_ctx
        mpv = self._ensure_mpv()
        if mpv is None:
            return None
        import mpv as mpv_module

        gl = QOpenGLContext.currentContext()

        def get_proc_address(_ctx, name):
            addr = gl.getProcAddress(name)
            return ctypes.cast(int(addr), ctypes.c_void_p).value if addr else None

        self._get_proc_address = mpv_module.MpvGlGetProcAddressFn(get_proc_address)
        self._render_ctx = mpv_module.MpvRenderContext(
            mpv,
            "opengl",
            opengl_init_params={"get_proc_address": self._get_proc_address},
        )
        # Called from an mpv thread when a new frame is ready
        self._render_ctx.update_cb = lambda: _safe_emit(self._mpvUpdate)
        self._renderContextReady.emit()
        return self._render_ctx

    def createRenderer(self):
        return _Renderer(self)

    @Slot("QQuickWindow*")
    def _on_window_changed(self, window):
        if window is None:
            return
        # Direct connection: runs on the render thread with the GL context current
        window.sceneGraphInvalidated.connect(self._on_scenegraph_invalidated, Qt.ConnectionType.DirectConnection)

    def _on_scenegraph_invalidated(self):
        if self._render_ctx is not None:
            self._render_ctx.update_cb = None
            self._render_ctx.free()
            self._render_ctx = None
        if self._closing and self._mpv is not None:
            self._terminate_mpv()

    def _terminate_mpv(self):
        mpv, self._mpv = self._mpv, None
        if mpv is not None:
            try:
                mpv.terminate()
            except Exception:
                logger.exception("mpv terminate failed")

    @Slot()
    def shutdown(self):
        """Stop playback and release mpv. Call when the window is closing."""
        self._closing = True
        self.stop()
        if self._render_ctx is None:
            self._terminate_mpv()
        # otherwise mpv is terminated after the render context is freed (scene graph invalidation)

    # --------------------------------------------------------- GUI-thread slots
    def _set_state(self, state):
        if state != self._state:
            self._state = state
            self.playbackStateChanged.emit(int(state))

    def _set_status(self, status):
        if status != self._status:
            self._status = status
            self.mediaStatusChanged.emit(int(status))

    @Slot(float)
    def _on_position(self, seconds):
        if self._status == MPVMediaPlayer.MediaStatus.NoMedia:
            return
        ms = int(seconds * 1000)
        if ms != self._position:
            self._position = ms
            self.positionChanged.emit(ms)

    @Slot(float)
    def _on_duration(self, seconds):
        ms = int(seconds * 1000)
        if ms != self._duration:
            self._duration = ms
            self.durationChanged.emit(ms)

    @Slot()
    def _on_file_loaded(self):
        self._set_status(MPVMediaPlayer.MediaStatus.LoadedMedia)

    @Slot(str, int, str)
    def _on_end_file(self, reason, code, text):
        if reason == "eof":
            self._set_state(MPVMediaPlayer.PlaybackState.StoppedState)
            self._set_status(MPVMediaPlayer.MediaStatus.EndOfMedia)
        elif reason == "error":
            if code in (_MPV_ERROR_UNKNOWN_FORMAT, _MPV_ERROR_NOTHING_TO_PLAY):
                error = MPVMediaPlayer.Error.FormatError
            else:
                error = MPVMediaPlayer.Error.ResourceError
            self._set_state(MPVMediaPlayer.PlaybackState.StoppedState)
            self._set_status(MPVMediaPlayer.MediaStatus.InvalidMedia)
            self.errorOccurred.emit(int(error), text or f"mpv error {code}")
        # 'stop' / 'quit' / 'redirect': caused by us, nothing to report

    # ------------------------------------------------------------ QML API
    def _get_source(self):
        return self._source

    def _set_source(self, url):
        url = QUrl(url)
        self._source = url
        self.sourceChanged.emit()
        self._position = 0
        self._duration = 0
        mpv = self._ensure_mpv()
        if url.isEmpty():
            self._pending_load = None
            if mpv is not None:
                mpv.command("stop")
            self._set_state(MPVMediaPlayer.PlaybackState.StoppedState)
            self._set_status(MPVMediaPlayer.MediaStatus.NoMedia)
            return
        if mpv is None:
            self._set_status(MPVMediaPlayer.MediaStatus.InvalidMedia)
            return
        target = url.toLocalFile() if url.isLocalFile() else url.toString()
        # Load paused. The caller starts playback on LoadedMedia, like QMediaPlayer.
        mpv.pause = True
        self._set_state(MPVMediaPlayer.PlaybackState.StoppedState)
        self._set_status(MPVMediaPlayer.MediaStatus.LoadingMedia)
        if self._render_ctx is None:
            # Defer until the first render pass has created the render context
            self._pending_load = target
            self.update()
            return
        self._pending_load = None
        mpv.loadfile(target)

    @Slot()
    def _load_pending(self):
        target, self._pending_load = self._pending_load, None
        if target and self._mpv is not None:
            self._mpv.loadfile(target)

    source = Property(QUrl, _get_source, _set_source, notify=sourceChanged)

    playbackState = Property(int, lambda self: int(self._state), notify=playbackStateChanged)
    mediaStatus = Property(int, lambda self: int(self._status), notify=mediaStatusChanged)
    position = Property(int, lambda self: self._position, notify=positionChanged)
    duration = Property(int, lambda self: self._duration, notify=durationChanged)

    def _get_muted(self):
        return self._muted

    def _set_muted(self, value):
        value = bool(value)
        if value == self._muted:
            return
        self._muted = value
        if self._mpv is not None:
            self._mpv.mute = value
        self.mutedChanged.emit()

    muted = Property(bool, _get_muted, _set_muted, notify=mutedChanged)

    @Slot()
    def play(self):
        mpv = self._ensure_mpv()
        if mpv is None or self._source.isEmpty():
            return
        mpv.pause = False
        self._set_state(MPVMediaPlayer.PlaybackState.PlayingState)

    @Slot()
    def pause(self):
        if self._mpv is None or self._source.isEmpty():
            return
        self._mpv.pause = True
        self._set_state(MPVMediaPlayer.PlaybackState.PausedState)

    @Slot()
    def stop(self):
        self._pending_load = None
        if self._mpv is not None:
            self._mpv.command("stop")
        self._position = 0
        self.positionChanged.emit(0)
        self._set_state(MPVMediaPlayer.PlaybackState.StoppedState)
        if self._status != MPVMediaPlayer.MediaStatus.NoMedia:
            self._set_status(MPVMediaPlayer.MediaStatus.NoMedia)

    @Slot(int)
    def setPosition(self, position_ms):
        if self._mpv is None or self._source.isEmpty():
            return
        try:
            self._mpv.seek(max(0, position_ms) / 1000.0, reference="absolute")
        except Exception as exc:
            logger.debug("seek failed: %s", exc)

    @Slot(QUrl)
    def setSource(self, url):
        self._set_source(url)


def _safe_emit(signal, *args):
    """Emit from an mpv thread, ignoring a QML item that has already been destroyed."""
    try:
        signal.emit(*args)
    except RuntimeError:
        pass


def _parse_end_file(event) -> tuple[str, int, str]:
    """Extract (reason, error_code, error_text) from a python-mpv end-file event."""
    try:
        data = event.as_dict(decoder=lambda b: b.decode("utf-8", "replace")) if hasattr(event, "as_dict") else dict(event)
    except Exception:
        data = {}
    payload = data.get("event", data)
    if not isinstance(payload, dict):
        payload = data
    reason = payload.get("reason", "")
    if isinstance(reason, bytes):
        reason = reason.decode("utf-8", "replace")
    reason = str(reason).lower()
    error = payload.get("error", 0)
    code = error if isinstance(error, int) else 0
    if reason not in ("eof", "stop", "quit", "error", "redirect"):
        # python-mpv may report numeric reasons: 0=eof 2=stop 3=quit 4=error 5=redirect
        reason = {"0": "eof", "2": "stop", "3": "quit", "4": "error", "5": "redirect"}.get(reason, reason)
    return reason, code, str(payload.get("file_error", "") or "")
