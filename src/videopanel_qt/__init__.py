"""
VideoPanel Qt - A Qt-based video panel application built with PySide6
"""

__version__ = "0.1.0"
__author__ = "Erik"
__email__ = "erik@apption.com"

# Make key classes available at package level
from .playlist_manager import PlaylistManager, VideoItem, HomeAssistantService
from .entity_manager import EntityManager
from .screensaver_manager import ScreenSaverManager

__all__ = [
    "PlaylistManager", 
    "VideoItem",
    "HomeAssistantService",
    "EntityManager",
    "ScreenSaverManager"
]