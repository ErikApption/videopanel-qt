import sys
import os
import argparse
import signal
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtMultimedia import QMediaPlayer
from PySide6.QtCore import QTimer
from src.videopanel_qt.config_models_pydantic import ConfigLoader

class MediaEventHandler:
    """Handles media player events from QML"""
    
    def __init__(self):
        self.media_player = None
    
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
            # Optionally restart playback or load next video
            if self.media_player:
                print("[Python] Restarting playback from beginning...")
                self.media_player.setPosition(0)
                self.media_player.play()

def signal_handler(signum, frame):
    """Handle Ctrl+C signal to gracefully close the application"""
    print("\n[Python] Ctrl+C received, closing application...")
    QGuiApplication.quit()

def main():

    loader = ConfigLoader()
    app_settings, layout_config = loader.load_all()  # Validates automatically    
    os.environ["QT_MEDIA_BACKEND"] = "gstreamer"
    
    # Set up signal handler for Ctrl+C
    signal.signal(signal.SIGINT, signal_handler)
    
    # Parse command line arguments
    parser = argparse.ArgumentParser(description='Video Panel Qt Application')
    parser.add_argument('--fullscreen', '-f', action='store_true', 
                        help='Start the application in fullscreen mode')
    parser.add_argument('--video', '-v', type=str, metavar='PATH',
                        help='Path to the video file to play')
    args = parser.parse_args()
    
    app = QGuiApplication(sys.argv)
    engine = QQmlApplicationEngine()
    
    # Set up a timer to allow Python signal processing
    # This allows Ctrl+C to be handled properly in Qt applications
    timer = QTimer()
    timer.start(500)  # Wake up every 500ms to process Python signals
    timer.timeout.connect(lambda: None)  # Do nothing, just wake up
    
    # Create media event handler
    media_handler = MediaEventHandler()
    
    # Set the video file path (use command line argument if provided, otherwise default)
    if args.video:
        if os.path.exists(args.video):
            video_path = os.path.abspath(args.video)
            print(f"[Python] Using video file: {video_path}")
        else:
            print(f"[Python] Error: Video file not found: {args.video}")
            sys.exit(1)
    else:
        # Use default video file
        project_root = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
        video_path = os.path.join(project_root, "flowers.mp4")
        if os.path.exists(video_path):
            video_path = os.path.abspath(video_path)
            print(f"[Python] Using default video file: {video_path}")
        else:
            print(f"[Python] Warning: Default video file not found at {video_path}")
            video_path = ""
    
    # Make video path available to QML
    from PySide6.QtCore import QUrl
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

