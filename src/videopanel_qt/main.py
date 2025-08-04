import sys
import os
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtMultimedia import QMediaPlayer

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
        elif status == QMediaPlayer.MediaStatus.InvalidMedia:
            print("[Python] Invalid media - check the file format and integrity")
        elif status == QMediaPlayer.MediaStatus.EndOfMedia:
            print("[Python] Playback finished - media reached the end")

def main():
    app = QGuiApplication(sys.argv)
    engine = QQmlApplicationEngine()
    
    # Create media event handler
    media_handler = MediaEventHandler()
    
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
    media_player = root_object.findChild(QMediaPlayer, "mediaPlayer")
    
    if media_player:
        print("[Python] Found MediaPlayer, connecting event handlers...")
        media_handler.connect_media_player(media_player)
    else:
        print("[Python] Warning: MediaPlayer not found!")
    
    exit_code = app.exec()
    del engine
    sys.exit(exit_code)

if __name__ == "__main__":
    main()

