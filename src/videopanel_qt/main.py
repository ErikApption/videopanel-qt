import sys
import os
import argparse
import signal
import asyncio
import logging
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtMultimedia import QMediaPlayer
from PySide6.QtCore import QTimer, QUrl, QObject, Signal, QCoreApplication, QSocketNotifier
from src.videopanel_qt.config_models_pydantic import ConfigLoader
from src.videopanel_qt.playlist_manager import PlaylistManager, VideoItem, HomeAssistantService

class UnixSignalWatcher(QObject):
    """Watch for UNIX signals in a Qt-compatible way"""
    
    def __init__(self):
        super().__init__()
        # self.setup_signal_handlers()
    
    def setup_signal_handlers(self):
        """Set up signal handlers using the Unix signal approach"""
        # Set up signal handlers
        signal.signal(signal.SIGINT, self.signal_handler)
        signal.signal(signal.SIGTERM, self.signal_handler)
        
        # Make sure signals are not ignored
        signal.siginterrupt(signal.SIGINT, False)
        signal.siginterrupt(signal.SIGTERM, False)
        
        # Set up a timer to process pending signals
        self.timer = QTimer()
        self.timer.timeout.connect(self.check_signals)
        self.timer.start(50)  # Check every 50ms
    
    def signal_handler(self, signum, frame):
        """Handle signals by setting a flag and letting Qt handle the rest"""
        print(f"\n[Python] Received signal {signum}, shutting down...")
        
        # Use Qt's mechanisms to quit
        QTimer.singleShot(0, self.quit_application)
    
    def check_signals(self):
        """Process any pending signals - this keeps the signal processing active"""
        pass  # Just having this timer running allows signals to be processed
    
    def quit_application(self):
        """Quit the application gracefully"""
        print("[Python] Quitting application...")
        app = QGuiApplication.instance()        
        sys.exit(app.exec())  # Ensures Python exits cleanly


class MediaEventHandler:
    """Handles media player events from QML"""
    
    def __init__(self):
        self.media_player = None
        self.playlist_manager = None
        self.current_playlist_items = []
        self.current_video_index = 0
        self.logger = logging.getLogger(__name__)
    
    def set_playlist_manager(self, playlist_manager: PlaylistManager):
        """Set the playlist manager for this handler."""
        self.playlist_manager = playlist_manager
        # Set up callback for new playlists
        playlist_manager.on_new_playlist(self.on_new_playlist)
    
    def on_new_playlist(self, items: list[VideoItem]):
        """Handle new playlist activation."""
        self.current_playlist_items = items
        self.current_video_index = 0
        self.logger.info(f"New playlist activated with {len(items)} items")
        
        # Load the first video if available
        if items and self.media_player:
            self.load_video_item(items[0])
    
    def load_video_item(self, video_item: VideoItem):
        """Load a video item into the media player."""
        if self.media_player and video_item:
            if video_item.is_file():
                video_path = video_item.local_path or video_item.video_uri
                self.media_player.setSource(QUrl.fromLocalFile(video_path))
                self.logger.info(f"Loading video: {video_item.get_title()} ({video_path})")
            else:
                self.media_player.setSource(QUrl(video_item.video_uri))
                self.logger.info(f"Loading video URL: {video_item.get_title()} ({video_item.video_uri})")
    
    def next_video(self):
        """Move to the next video in the current playlist."""
        if self.current_playlist_items:
            self.current_video_index = (self.current_video_index + 1) % len(self.current_playlist_items)
            next_item = self.current_playlist_items[self.current_video_index]
            self.load_video_item(next_item)
    
    def previous_video(self):
        """Move to the previous video in the current playlist."""
        if self.current_playlist_items:
            self.current_video_index = (self.current_video_index - 1) % len(self.current_playlist_items)
            prev_item = self.current_playlist_items[self.current_video_index]
            self.load_video_item(prev_item)
    
    def connect_media_player(self, media_player):
        """Connect to the media player signals"""
        self.media_player = media_player
        if media_player:
            media_player.errorOccurred.connect(self.on_error_occurred)
            media_player.mediaStatusChanged.connect(self.on_media_status_changed)
    
    def play_video(self):
        """Start video playback"""
        if self.media_player:
            self.media_player.play()
            print("[Python] Playback started manually")
    
    def pause_video(self):
        """Pause video playback"""
        if self.media_player:
            self.media_player.pause()
            print("[Python] Playback paused manually")
    
    def stop_video(self):
        """Stop video playback"""
        if self.media_player:
            self.media_player.stop()
            print("[Python] Playback stopped manually")
    
    def load_video(self, video_path):
        """Load a new video file"""
        if self.media_player:
            from PySide6.QtCore import QUrl
            self.media_player.setSource(QUrl.fromLocalFile(video_path))
            print(f"[Python] Loading video: {video_path}")
    
    def on_error_occurred(self, error, error_string):
        """Handle media player errors"""
        print(f"[Python] Media error occurred: {error} - {error_string}")
        
        # You can add more sophisticated error handling here
        if error == QMediaPlayer.Error.ResourceError:
            print("[Python] Resource error: Check if the media file exists and is accessible")
        elif error == QMediaPlayer.Error.FormatError:
            print("[Python] Format error: The media format is not supported")
        elif error == QMediaPlayer.Error.NetworkError:
            print("[Python] Network error: Problem with network connection")
        elif error == QMediaPlayer.Error.AccessDeniedError:
            print("[Python] Access denied: Permission error accessing the media")
    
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
        print(f"[Python] Media status changed: {status_name}")
        
        # You can add custom logic for different statuses
        if status == QMediaPlayer.MediaStatus.LoadedMedia:
            print("[Python] Media loaded successfully and ready to play")
            # Automatically start playback when media is loaded
            if self.media_player:
                print("[Python] Starting automatic playback...")
                self.media_player.play()
        elif status == QMediaPlayer.MediaStatus.InvalidMedia:
            print("[Python] Invalid media - check the file format and integrity")
        elif status == QMediaPlayer.MediaStatus.EndOfMedia:
            print("[Python] Playback finished - media reached the end")
            # Move to next video in playlist
            if self.current_playlist_items:
                self.next_video()
            else:
                # Optionally restart current video if no playlist
                if self.media_player:
                    print("[Python] Restarting playback from beginning...")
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
    app_settings, layout_config = loader.load_all()  # Validates automatically    
    os.environ["QT_MEDIA_BACKEND"] = "gstreamer"
    
    # Parse command line arguments
    parser = argparse.ArgumentParser(description='Video Panel Qt Application')
    parser.add_argument('--fullscreen', '-f', action='store_true', 
                        help='Start the application in fullscreen mode')
    parser.add_argument('--video', '-v', type=str, metavar='PATH',
                        help='Path to the video file to play')
    parser.add_argument('--playlist', '-p', type=str, metavar='PATH',
                        help='Path to the playlist YAML file')
    args = parser.parse_args()
    
    app = QGuiApplication(sys.argv)
    
    # Set up Unix signal watcher
    signal_watcher = UnixSignalWatcher()
    
    engine = QQmlApplicationEngine()
    
    # Create media event handler
    media_handler = MediaEventHandler()
    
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
    
    # Connect playlist manager to media handler
    media_handler.set_playlist_manager(playlist_manager)
    
    # Initialize playlist manager asynchronously using QTimer
    def init_playlist_manager():
        """Initialize playlist manager synchronously or handle async properly"""
        try:
            # Check if playlist_manager.initialize() is actually async
            # If it is, we need to handle it differently
            result = playlist_manager.initialize()
            if asyncio.iscoroutine(result):
                # If it's a coroutine, we need to run it in an event loop
                try:
                    loop = asyncio.get_event_loop()
                except RuntimeError:
                    # No event loop exists, create one
                    loop = asyncio.new_event_loop()
                    asyncio.set_event_loop(loop)
                
                # Schedule the coroutine to run
                def run_coro():
                    try:
                        loop.run_until_complete(result)
                        logger.info("PlaylistManager initialized successfully")
                    except Exception as e:
                        logger.error(f"Failed to initialize PlaylistManager: {e}")
                
                # Use QTimer to run the coroutine in the next event loop iteration
                QTimer.singleShot(0, run_coro)
            else:
                # It's not a coroutine, just log success
                logger.info("PlaylistManager initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize PlaylistManager: {e}")
    

    # Ensure Ctrl+C works by connecting the signal to the default handler
    signal.signal(signal.SIGINT, signal.SIG_DFL)


    # Run playlist initialization after a short delay to ensure Qt is ready
    QTimer.singleShot(100, init_playlist_manager)
    
    # Set the video file path (use command line argument if provided, otherwise use playlist)
    video_path = ""
    if args.video:
        if os.path.exists(args.video):
            video_path = os.path.abspath(args.video)
            print(f"[Python] Using video file: {video_path}")
        else:
            print(f"[Python] Error: Video file not found: {args.video}")
            sys.exit(1)
    else:
        # Use default video file if no playlist is active yet
        project_root = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
        default_video = os.path.join(project_root, "flowers.mp4")
        if os.path.exists(default_video):
            video_path = os.path.abspath(default_video)
            print(f"[Python] Using default video file: {video_path}")
        else:
            print(f"[Python] Warning: Default video file not found at {default_video}")
    
    # Make video path available to QML
    engine.rootContext().setContextProperty("videoFilePath", QUrl.fromLocalFile(video_path).toString() if video_path else "")
    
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
    
    # Set fullscreen mode if requested
    if args.fullscreen:
        print("[Python] Starting in fullscreen mode...")
        root_object.showFullScreen()
    
    media_player = root_object.findChild(QMediaPlayer, "mediaPlayer")
    
    if media_player:
        print("[Python] Found MediaPlayer, connecting event handlers...")
        media_handler.connect_media_player(media_player)
        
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
    
    exit_code = app.exec()
    del engine
    sys.exit(exit_code)

if __name__ == "__main__":
    main()

