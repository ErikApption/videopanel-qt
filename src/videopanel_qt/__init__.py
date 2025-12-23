"""
VideoPanel Qt - A Qt-based video panel application built with PySide6
"""

__version__ = "0.1.0"
__author__ = "Erik"
__email__ = "erik@apption.com"

# Make key classes available at package level
from .playlist_manager import PlaylistManager, VideoItem, HomeAssistantService
from .entity_manager import EntityManager, register_entity_types
from .entity_data import EntityData
from .entity_group import EntityGroupData
from .websocket_client import WebSocketClient
from .screensaver_manager import ScreenSaverManager
from .image_color_sampler import ImageColorSampler

__all__ = [
    "PlaylistManager", 
    "VideoItem",
    "HomeAssistantService",
    "EntityManager",
    "EntityData",
    "EntityGroupData",
    "WebSocketClient",
    "register_entity_types",
    "ScreenSaverManager",
    "ImageColorSampler"
]