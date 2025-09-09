"""
Exception classes for the VideoPanel Qt application.
"""


class InvalidConfigurationException(Exception):
    """Exception raised when configuration is invalid or missing."""
    pass


class PlaylistException(Exception):
    """Base exception for playlist-related errors."""
    pass


class PlaylistFileNotFoundException(PlaylistException):
    """Exception raised when a playlist file is not found."""
    pass


class PlaylistValidationException(PlaylistException):
    """Exception raised when playlist validation fails."""
    pass


class VideoFileNotFoundException(PlaylistException):
    """Exception raised when a video file referenced in playlist is not found."""
    pass


class ScheduleCalculationException(PlaylistException):
    """Exception raised when schedule calculation fails."""
    pass


class HomeAssistantConfigNotFoundException(InvalidConfigurationException):
    """Raised when the Home Assistant configuration file (homeassistant.yaml) is not found."""
    pass
