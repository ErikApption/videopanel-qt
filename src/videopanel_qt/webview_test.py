#!/usr/bin/env python3
"""
Simple Qt WebView test application.

Usage:
    poetry run python src/videopanel_qt/webview_test.py [URL]

If no URL is provided, opens https://www.google.com
"""

import sys
from PySide6.QtCore import QUrl
from PySide6.QtWidgets import QApplication, QMainWindow
from PySide6.QtWebEngineWidgets import QWebEngineView


class WebViewWindow(QMainWindow):
    """Main window with QWebEngineView."""

    def __init__(self, url: str = "https://www.google.com"):
        super().__init__()
        self.setWindowTitle("Qt WebView Test")
        self.setGeometry(100, 100, 1200, 300)

        # Create and configure web view
        self.web_view = QWebEngineView()
        self.web_view.setUrl(QUrl(url))
        
        # Set as central widget
        self.setCentralWidget(self.web_view)

        # Connect signals for debugging
        self.web_view.loadStarted.connect(self.on_load_started)
        self.web_view.loadProgress.connect(self.on_load_progress)
        self.web_view.loadFinished.connect(self.on_load_finished)

    def on_load_started(self):
        """Called when page load starts."""
        print(f"Loading started: {self.web_view.url().toString()}")

    def on_load_progress(self, progress: int):
        """Called during page load with progress percentage."""
        print(f"Loading progress: {progress}%")

    def on_load_finished(self, success: bool):
        """Called when page load finishes."""
        if success:
            print(f"Loading finished successfully: {self.web_view.url().toString()}")
        else:
            print(f"Loading failed: {self.web_view.url().toString()}")


def main():
    """Entry point for the webview test application."""
    # Get URL from command line or use default
    url = sys.argv[1] if len(sys.argv) > 1 else "https://www.google.com"
    
    print(f"Opening URL: {url}")
    
    # Create application
    app = QApplication(sys.argv)
    
    # Create and show window
    window = WebViewWindow(url)
    window.show()
    
    # Run event loop
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
