"""
Python implementation of PlaylistManager for the VideoPanel Qt application.
This class manages video playlists with scheduling and sunrise/sunset timing support.
"""

import json
import yaml
import re
import asyncio
import logging
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import List, Optional, Callable, Dict, Any, Tuple
from dataclasses import dataclass, field
from urllib.parse import urlparse
import random
import threading
from copy import deepcopy

from .exceptions import InvalidConfigurationException
from PySide6.QtCore import QObject, Signal, Slot, Property, QMetaObject, Qt

# Configure logging
logger = logging.getLogger(__name__)


def format_datetime_local(dt: datetime) -> str:
    """
    Convert a UTC datetime to local time and format it for display.
    
    Args:
        dt: Datetime object (assumed to be in UTC)
        
    Returns:
        String representation of the datetime in local time
    """
    if dt is None:
        return "None"
    
    # If the datetime is timezone-aware and in UTC, convert to local
    if dt.tzinfo is not None:
        local_dt = dt.astimezone()  # Convert to local timezone
        return local_dt.strftime("%Y-%m-%d %H:%M:%S %Z")
    else:
        # If timezone-naive, assume it's already local time
        return dt.strftime("%Y-%m-%d %H:%M:%S")


@dataclass
class VideoItem:
    """Represents a video item in the playlist."""
    video_uri: str
    title: Optional[str] = None
    
    def get_title(self) -> str:
        """Get the title of the video item."""
        if self.title:
            return self.title
        # Extract filename from URI if no title provided
        if self.is_file():
            return Path(self.video_uri).name
        return self.video_uri
    
    def is_file(self) -> bool:
        """Check if the video URI is a local file."""
        parsed = urlparse(self.video_uri)
        return parsed.scheme in ('', 'file') or Path(self.video_uri).exists()
    
    @property
    def local_path(self) -> Optional[str]:
        """Get the local file path if this is a file URI."""
        if self.is_file():
            parsed = urlparse(self.video_uri)
            if parsed.scheme == 'file':
                return parsed.path
            return self.video_uri
        return None


@dataclass
class VideoPlaylist:
    """Represents a video playlist with scheduling information."""
    name: str
    start_time: str
    not_before: Optional[str] = None
    not_after: Optional[str] = None
    video_items: List[VideoItem] = field(default_factory=list)
    current_file_path: Optional[str] = None
    
    # Calculated fields for scheduling
    actual_start_time: Optional[datetime] = None
    actual_min: Optional[datetime] = None
    actual_max: Optional[datetime] = None
    
    def get_video_uris(self) -> List[VideoItem]:
        """Get all video items in this playlist."""
        return self.video_items.copy()
    
    @classmethod
    def _parse_m3u_file(cls, m3u_path: str) -> List[VideoItem]:
        """
        Parse an M3U file and return a list of VideoItem objects.
        
        Args:
            m3u_path: Path to the M3U file
            
        Returns:
            List of VideoItem objects parsed from the M3U file
        """
        video_items = []
        
        try:
            with open(m3u_path, 'r', encoding='utf-8') as file:
                lines = file.readlines()
            
            current_title = None
            m3u_dir = Path(m3u_path).parent
            
            for line in lines:
                line = line.strip()
                
                # Skip empty lines and comments (except EXTINF)
                if not line or line.startswith('#EXTM3U'):
                    continue
                
                # Parse EXTINF lines for title information
                if line.startswith('#EXTINF:'):
                    # Extract title from EXTINF line
                    # Format: #EXTINF:duration,title
                    parts = line.split(',', 1)
                    if len(parts) > 1:
                        current_title = parts[1].strip()
                    continue
                
                # Skip other comment lines
                if line.startswith('#'):
                    continue
                
                # This should be a video URI/path
                video_uri = line
                
                # If it's a relative path, resolve it relative to the M3U file directory
                if not Path(video_uri).is_absolute() and not video_uri.startswith(('http://', 'https://', 'ftp://')):
                    video_uri = str(m3u_dir / video_uri)
                
                video_items.append(VideoItem(
                    video_uri=video_uri,
                    title=current_title
                ))
                
                # Reset title for next item
                current_title = None
                
            logger.debug(f"Parsed M3U file '{m3u_path}' with {len(video_items)} items")
            
        except FileNotFoundError:
            logger.warning(f"M3U file not found: {m3u_path}")
        except Exception as e:
            logger.error(f"Error parsing M3U file '{m3u_path}': {e}")
        
        return video_items

    @classmethod
    def from_dict(cls, data: Dict[str, Any], playlist_dir: Optional[Path] = None) -> 'VideoPlaylist':
        """Create VideoPlaylist from dictionary data."""
        video_items = []
        
        # Handle VideoItems (JSON format) or Videos (YAML format)
        video_data = data.get('VideoItems') or data.get('Videos', [])
        for item_data in video_data:
            if isinstance(item_data, str):
                video_items.append(VideoItem(video_uri=item_data))
            elif isinstance(item_data, dict):
                video_items.append(VideoItem(
                    video_uri=item_data.get('VideoUri', ''),
                    title=item_data.get('Title')
                ))
        
        # Handle M3U files (legacy format)
        if 'M3U' in data:
            m3u_path = data['M3U']
            # If M3U path is relative and we have a playlist directory, resolve it relative to playlist
            if playlist_dir and not Path(m3u_path).is_absolute():
                m3u_path = str(playlist_dir / m3u_path)
            
            # Parse the M3U file and add all videos from it
            m3u_items = cls._parse_m3u_file(m3u_path)
            video_items.extend(m3u_items)
            
        logger.debug(f"Loaded playlist '{data.get('Name', '')}' with {len(video_items)} items")
        return cls(
            name=data.get('Name', ''),
            start_time=data.get('StartTime', ''),
            not_before=data.get('NotBefore'),
            not_after=data.get('NotAfter'),
            video_items=video_items
        )


@dataclass
class PlaylistSchedule:
    """Contains the playlist template and calculated schedule."""
    template: List[VideoPlaylist] = field(default_factory=list)
    schedule: List[VideoPlaylist] = field(default_factory=list)


class HomeAssistantService:
    """Home Assistant service for sunrise/sunset calculations using HA API."""
    
    def __init__(self, ha_host: Optional[str] = None, ha_api_key: Optional[str] = None):
        """
        Initialize the Home Assistant service.
        
        Args:
            ha_host: Home Assistant instance URL (e.g., "http://192.168.1.100:8123")
            ha_api_key: Home Assistant long-lived access token
        """
        self.ha_host = ha_host
        self.ha_api_key = ha_api_key
        self._last_sun_data: Optional[Dict[str, Any]] = None
        self._last_fetch_time: Optional[datetime] = None
        
    def _build_auth_headers(self) -> Dict[str, str]:
        """Build authentication headers for Home Assistant API calls."""
        return {
            "Authorization": f"Bearer {self.ha_api_key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
    
    def _fetch_sun_entity(self) -> Optional[Dict[str, Any]]:
        """
        Fetch sun.sun entity data from Home Assistant API.
        
        Returns:
            Dictionary containing sun entity state and attributes, or None if failed
        """
        if not self.ha_host or not self.ha_api_key:
            logger.warning("Home Assistant host or API key not configured, using fallback times")
            return None
            
        try:
            from urllib import request, error
            
            base = self.ha_host.rstrip('/')
            url = f"{base}/api/states/sun.sun"
            req = request.Request(url, headers=self._build_auth_headers(), method="GET")
            
            with request.urlopen(req, timeout=5) as resp:
                if getattr(resp, 'status', 200) != 200:
                    logger.warning(f"Home Assistant API returned HTTP {getattr(resp, 'status', 'unknown')} for sun.sun entity")
                    return None
                    
                payload = resp.read()
                data = json.loads(payload.decode("utf-8"))
                
                logger.debug(f"Successfully fetched sun.sun entity from Home Assistant")
                return data
                
        except error.URLError as e:
            logger.error(f"Failed to reach Home Assistant for sun data: {e}")
        except Exception as e:
            logger.error(f"Unexpected error fetching sun data from Home Assistant: {e}")
            
        return None
    
    def _parse_ha_datetime(self, dt_str: str) -> Optional[datetime]:
        """
        Parse Home Assistant datetime string to UTC datetime object.
        
        Args:
            dt_str: ISO format datetime string from Home Assistant
            
        Returns:
            Parsed datetime object in UTC, or None if parsing failed
        """
        try:
            # Home Assistant typically returns ISO format with timezone info
            # Try parsing with different possible formats
            for fmt in [
                "%Y-%m-%dT%H:%M:%S%z",  # With timezone offset
                "%Y-%m-%dT%H:%M:%S.%f%z",  # With microseconds and timezone
                "%Y-%m-%dT%H:%M:%SZ",  # UTC with Z suffix
                "%Y-%m-%dT%H:%M:%S.%fZ",  # UTC with microseconds and Z suffix
            ]:
                try:
                    dt = datetime.strptime(dt_str, fmt)
                    # Convert to UTC if not already
                    if dt.tzinfo is None:
                        # Assume UTC if no timezone info
                        dt = dt.replace(tzinfo=timezone.utc)
                    else:
                        dt = dt.astimezone(timezone.utc)
                    return dt
                except ValueError:
                    continue
                    
            logger.error(f"Could not parse datetime string: {dt_str}")
            return None
            
        except Exception as e:
            logger.error(f"Error parsing datetime '{dt_str}': {e}")
            return None
    
    def calculate_sunrise_and_sunset(self, date: datetime) -> Tuple[datetime, datetime]:
        """
        Calculate sunrise and sunset times for a given date using Home Assistant API.
        
        Args:
            date: Date to calculate sunrise/sunset for
            
        Returns:
            Tuple of (sunrise, sunset) as UTC datetime objects
        """
        # Check if we need to fetch fresh data (cache for 1 hour)
        now = datetime.now(timezone.utc)
        if (self._last_sun_data is None or 
            self._last_fetch_time is None or 
            (now - self._last_fetch_time).total_seconds() > 3600):
            
            self._last_sun_data = self._fetch_sun_entity()
            self._last_fetch_time = now
        
        # Try to use Home Assistant data
        if self._last_sun_data and 'attributes' in self._last_sun_data:
            attributes = self._last_sun_data['attributes']
            
            next_rising_str = attributes.get('next_rising')
            next_setting_str = attributes.get('next_setting')
            
            if next_rising_str and next_setting_str:
                sunrise = self._parse_ha_datetime(next_rising_str)
                sunset = self._parse_ha_datetime(next_setting_str)
                
                if sunrise and sunset:
                    # Adjust dates if needed - we want times for the requested date
                    # If the HA times are for a different date, we may need to adjust
                    target_date = date.date()
                    
                    # If sunrise is more than 12 hours away from our target date, try previous day's sunset/next day's sunrise
                    if abs((sunrise.date() - target_date).days) > 0:
                        # For now, just use the times as-is since HA provides next_rising/next_setting
                        pass
                    
                    logger.debug(f"Using Home Assistant sunrise: {format_datetime_local(sunrise)}, sunset: {format_datetime_local(sunset)} for date: {date}")
                    return sunrise, sunset
                else:
                    logger.warning("Failed to parse sunrise/sunset times from Home Assistant")
            else:
                logger.warning("Home Assistant sun.sun entity missing next_rising or next_setting attributes")
        
        # Fallback to mock times if Home Assistant is unavailable
        logger.info("Falling back to mock sunrise/sunset times")
        return self._get_fallback_times(date)
    
    def _get_fallback_times(self, date: datetime) -> Tuple[datetime, datetime]:
        """
        Get fallback sunrise/sunset times when Home Assistant is unavailable.
        
        Args:
            date: Date to calculate times for
            
        Returns:
            Tuple of (sunrise, sunset) as UTC datetime objects
        """
        # Create times as timezone-naive local times first
        sunrise_local = datetime.combine(date.date(), datetime.min.time().replace(hour=6, minute=30))
        sunset_local = datetime.combine(date.date(), datetime.min.time().replace(hour=18, minute=30))
        
        # Convert local times to UTC properly by treating them as local time and converting
        # Get the system's local timezone
        local_tz = datetime.now().astimezone().tzinfo
        
        # Create timezone-aware datetime objects in local timezone
        sunrise_local_tz = sunrise_local.replace(tzinfo=local_tz)
        sunset_local_tz = sunset_local.replace(tzinfo=local_tz)
        
        # Convert to UTC
        sunrise = sunrise_local_tz.astimezone(timezone.utc)
        sunset = sunset_local_tz.astimezone(timezone.utc)
        
        logger.debug(f"Using fallback sunrise: {format_datetime_local(sunrise)}, sunset: {format_datetime_local(sunset)} for date: {date}")
        return sunrise, sunset


class PlaylistManager(QObject):
    """
    Manages video playlists with scheduling and automatic playlist switching.
    
    This is the Python equivalent of the C# PlaylistManager class.
    """
    
    SUNSET_REGEX = re.compile(r'^sunset([+-]\d{2}:\d{2}:\d{2})?$', re.IGNORECASE)
    SUNRISE_REGEX = re.compile(r'^sunrise([+-]\d{2}:\d{2}:\d{2})?$', re.IGNORECASE)
    
    # Signals for QML bindings
    currentPlaylistNameChanged = Signal()
    itemsChanged = Signal()

    def __init__(self, configuration: Dict[str, Any], home_assistant_service: HomeAssistantService, 
                 base_directory: str = "."):
        """
        Initialize the PlaylistManager.
        
        Args:
            configuration: Configuration dictionary
            home_assistant_service: Service for sunrise/sunset calculations
            base_directory: Base directory for relative paths
        """
        super().__init__()
        self.configuration = configuration
        self.home_assistant_service = home_assistant_service
        self.base_directory = Path(base_directory).resolve()
        
        self.current_playlist: Optional[VideoPlaylist] = None
        self._next_playlist: Optional[VideoPlaylist] = None
        self._timer: Optional[threading.Timer] = None
        self._new_playlist_action: Optional[Callable[[str, List[VideoItem]], None]] = None
        self.playlist_schedule: Optional[PlaylistSchedule] = None
        self.current_playlist_items: List[VideoItem] = []
        self.playlist_path: str = ""
        self._last_emitted_playlist_name: Optional[str] = None

    # QML-facing property for current playlist name
    @Property(str, notify=currentPlaylistNameChanged)
    def currentPlaylistName(self) -> str:
        if self.current_playlist:
            return self.current_playlist.name or ""
        return ""

    # QML-facing slot to get a playlist item title
    @Slot(int, result=str)
    def get_playlist_item_title(self, index: int) -> str:
        """
        Get the title of a playlist item by index.
        """
        if self.current_playlist is None or not self.current_playlist_items:
            return "No current playlist available"
        if index < 0 or index >= len(self.current_playlist_items):
            return "Invalid playlist status"
        return self.current_playlist_items[index].get_title()

    # QML-facing slot to expose playlist file path
    @Slot(result=str)
    def getPlaylistPath(self) -> str:
        return self.get_playlist_path()
    
    @property
    def playlist_schedule_prop(self) -> Optional[PlaylistSchedule]:
        """Get the current playlist schedule."""
        return self.playlist_schedule
    
    def on_new_playlist(self, action: Callable[[str, List[VideoItem]], None]) -> None:
        """
        Set the callback function to be called when a new playlist becomes active.
        
        Args:
            action: Callback function that receives the playlist name and new playlist items
        """
        self._new_playlist_action = action
    
    def get_current_playlist_items(self) -> Optional[List[VideoItem]]:
        """
        Get the current playlist items, shuffled.
        
        Returns:
            List of shuffled video items or None if no current playlist
        """
        if self.current_playlist is None:
            return None
        
        self.current_playlist_items = self.current_playlist.get_video_uris()
        # Shuffle the list
        random.shuffle(self.current_playlist_items)
        return self.current_playlist_items
    
    # Internal helper to emit change signals safely on the Qt thread
    @Slot()
    def _emitChangeSignals(self) -> None:
        self.currentPlaylistNameChanged.emit()
        self.itemsChanged.emit()
    
    async def initialize(self) -> None:
        """
        Initialize the playlist manager by loading the playlist file.
        
        Raises:
            InvalidConfigurationException: If playlist file is not found
        """
        playlist_file = self.configuration.get("Playlist", "playlist.json")
        
        # Check if file path is absolute
        if not Path(playlist_file).is_absolute():
            # In Python, we'll use the base directory instead of Program.GetAppFolder()
            playlist_file = self.base_directory / playlist_file
        
        self.playlist_path = str(Path(playlist_file).resolve())
        
        if not Path(playlist_file).exists():
            raise InvalidConfigurationException(f"Playlist file {Path(playlist_file).resolve()} not found")
        
        await self.generate_schedule_from_file(str(playlist_file))
    
    async def generate_schedule_from_file(self, file_path: str, schedule_time: Optional[datetime] = None) -> None:
        """
        Generate playlist schedule from a JSON or YAML file.
        
        Args:
            file_path: Path to the playlist JSON or YAML file
            schedule_time: Optional time to use for scheduling (defaults to now)
            
        Raises:
            Exception: If the playlist file cannot be read or parsed
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                file_content = file.read()
            
            # Determine file type and parse accordingly
            file_path_obj = Path(file_path)
            if file_path_obj.suffix.lower() in ['.yaml', '.yml']:
                # Parse as YAML
                playlist_data = yaml.safe_load(file_content)
            else:
                # Parse as JSON (default)
                playlist_data = json.loads(file_content)
            
            if playlist_data is None:
                raise Exception(f"Cannot read playlist {file_path}")
            
            playlist_items = []
            playlist_dir = Path(file_path).parent
            for item_data in playlist_data:
                playlist = VideoPlaylist.from_dict(item_data, playlist_dir)
                playlist.current_file_path = str(Path(file_path).resolve())
                playlist_items.append(playlist)
            
            self.playlist_schedule = PlaylistSchedule(template=playlist_items)
            self._validate_playlist_items()
            self.playlist_schedule.schedule = self._make_schedule(schedule_time)
            
        except json.JSONDecodeError as e:
            raise Exception(f"Invalid JSON in playlist file {file_path}: {e}")
        except yaml.YAMLError as e:
            raise Exception(f"Invalid YAML in playlist file {file_path}: {e}")
        except Exception as e:
            logger.error(f"Error generating schedule from file {file_path}: {e}")
            raise
    
    def _validate_playlist_items(self) -> None:
        """
        Validate that all video files in the playlists exist.
        Logs warnings for missing files instead of raising exceptions.
        """
        if not self.playlist_schedule:
            return
        
        for sub_playlist in self.playlist_schedule.template:
            for video_item in sub_playlist.get_video_uris():
                if video_item.is_file():
                    local_path = video_item.local_path
                    if local_path:
                        # Check if path is relative, if so, make it relative to base directory
                        if not Path(local_path).is_absolute():
                            local_path = str(self.base_directory / local_path)
                        
                        if not Path(local_path).exists():
                            logger.warning(
                                f"Playlist '{sub_playlist.name}' - Video file not found: {local_path}"
                            )
                else:
                    # For non-file URIs (URLs), log info that we can't validate them
                    logger.info(
                        f"Playlist '{sub_playlist.name}' - Cannot validate remote URI: {video_item.video_uri}"
                    )
    
    def _make_schedule_internal(self) -> None:
        """Internal timer callback to recalculate schedule."""
        self._make_schedule(None)
    
    def _make_schedule(self, schedule_time: Optional[datetime] = None) -> List[VideoPlaylist]:
        """
        Calculate the current schedule and set up the next playlist timer.
        
        Args:
            schedule_time: Optional time to use for scheduling (defaults to now)
            
        Returns:
            List of calculated playlists with actual start times
        """
        now = schedule_time or datetime.now(timezone.utc)
        logger.info("Recalculating schedule")
        
        schedule = self._calculate_start_times()
        ordered_playlists = sorted(schedule, key=lambda p: p.actual_start_time, reverse=True)
        
        # Find current playlist
        self.current_playlist = None
        for playlist in ordered_playlists:
            if playlist.actual_start_time <= now:
                self.current_playlist = playlist
                break
        
        if self.current_playlist is None and ordered_playlists:
            self.current_playlist = ordered_playlists[-1]
        
        # Notify about new playlist
        if self.current_playlist is not None:
            current_items = self.get_current_playlist_items()
            # Fire Python callback if set (legacy API)
            if self._new_playlist_action and current_items:
                try:
                    self._new_playlist_action(self.current_playlist.name, current_items)
                except TypeError:
                    self._new_playlist_action(current_items)

            # Emit QML signals if playlist name changed or items updated
            new_name = self.current_playlist.name if self.current_playlist else None
            should_emit = (new_name != self._last_emitted_playlist_name) or True
            self._last_emitted_playlist_name = new_name
            if should_emit:
                if threading.current_thread() is threading.main_thread():
                    self._emitChangeSignals()
                else:
                    # Queue emission on the QObject's thread
                    QMetaObject.invokeMethod(self, "_emitChangeSignals", Qt.QueuedConnection)
        
        # Find next playlist
        if self.current_playlist:
            try:
                current_index = ordered_playlists.index(self.current_playlist)
                if current_index > 0:
                    self._next_playlist = ordered_playlists[current_index - 1]
                else:
                    self._next_playlist = ordered_playlists[-1]
            except ValueError:
                self._next_playlist = None
        
        # Set up timer for next playlist
        if self._next_playlist is not None:
            # If next item is in the past, schedule it for next day
            if self._next_playlist.actual_start_time - now < timedelta(0):
                self._next_playlist.actual_start_time += timedelta(days=1)
            
            # Cancel existing timer
            if self._timer:
                self._timer.cancel()
            
            # Calculate delay until next playlist
            delay = (self._next_playlist.actual_start_time - now).total_seconds()
            if delay > 0:
                self._timer = threading.Timer(delay, self._make_schedule_internal)
                # Mark timer thread as daemon so it won't block application/test process exit
                # Tests were previously hanging because non-daemon Timer threads keep Python alive.
                self._timer.daemon = True
                self._timer.start()
                logger.info(f"Next playlist '{self._next_playlist.name}' scheduled in {delay} seconds (daemon timer)")
        
        return schedule
    
    def _parse_hour(self, time_str: Optional[str], param_name: str, current_day: datetime) -> Optional[datetime]:
        """
        Parse a time string in HH:mm format and combine with current day.
        Treats the input time as local time and converts to UTC.
        
        Args:
            time_str: Time string to parse (assumed to be local time)
            param_name: Parameter name for error reporting
            current_day: Current day to combine with time
            
        Returns:
            Parsed datetime in UTC or None if time_str is None
        """
        if time_str is None:
            return None
        
        try:
            parsed_time = datetime.strptime(time_str, "%H:%M").time()
            # Create datetime as local time first
            local_dt = datetime.combine(current_day.date(), parsed_time)
            
            # Get the system's local timezone
            local_tz = datetime.now().astimezone().tzinfo
            
            # Create timezone-aware datetime in local timezone
            local_dt_tz = local_dt.replace(tzinfo=local_tz)
            
            # Convert to UTC
            utc_dt = local_dt_tz.astimezone(timezone.utc)
            
            return utc_dt
        except ValueError as e:
            logger.error(f"Error parsing time '{time_str}' for {param_name}: {e}")
            return None
    
    def _calculate_start_times(self) -> List[VideoPlaylist]:
        """
        Calculate actual start times for all playlists over two days.
        
        Returns:
            List of playlists with calculated start times
        """
        two_day_playlists = []
        logger.debug("Calculating schedule")
        
        now = datetime.now()
        d1 = (now - timedelta(days=1)).date()
        d2 = now.date()
        
        if now.hour > 12:
            d1 = (datetime.combine(d1, datetime.min.time()) + timedelta(days=1)).date()
            d2 = (datetime.combine(d2, datetime.min.time()) + timedelta(days=1)).date()
        
        self._schedule_day(two_day_playlists, datetime.combine(d1, datetime.min.time()))
        self._schedule_day(two_day_playlists, datetime.combine(d2, datetime.min.time()))
        
        for playlist in two_day_playlists:
            logger.debug(f"Playlist {playlist.name} starts at {format_datetime_local(playlist.actual_start_time)}")
        
        return two_day_playlists
    
    def _schedule_day(self, two_day_playlists: List[VideoPlaylist], current_day: datetime) -> None:
        """
        Schedule playlists for a specific day.
        
        Args:
            two_day_playlists: List to append scheduled playlists to
            current_day: Day to schedule for
        """
        if not self.playlist_schedule:
            return
        
        sunrise, sunset = self.home_assistant_service.calculate_sunrise_and_sunset(current_day)
        logger.debug(f"{current_day.date()} - Sunrise is {format_datetime_local(sunrise)} - Sunset is {format_datetime_local(sunset)}")
        
        for sub_playlist in self.playlist_schedule.template:
            cloned_playlist = deepcopy(sub_playlist)
            
            # Set min/max times (note: not_after is max, not_before is min)
            cloned_playlist.actual_min = self._parse_hour(
                cloned_playlist.not_after, "not_after", current_day
            ) or datetime.max.replace(tzinfo=timezone.utc)
            
            cloned_playlist.actual_max = self._parse_hour(
                cloned_playlist.not_before, "not_before", current_day
            ) or datetime.min.replace(tzinfo=timezone.utc)
            
            # Check for sunset/sunrise times
            sunset_match = self.SUNSET_REGEX.match(cloned_playlist.start_time)
            sunrise_match = self.SUNRISE_REGEX.match(cloned_playlist.start_time)
            
            if sunset_match:
                cloned_playlist.actual_start_time = sunset
                if sunset.date() > current_day.date():
                    cloned_playlist.actual_start_time -= timedelta(days=1)
                
                # Apply offset if present
                if sunset_match.group(1):
                    offset_str = sunset_match.group(1)
                    
                    try:
                        # Parse offset as [+/-]HH:MM:SS
                        is_negative = offset_str.startswith('-')
                        if offset_str.startswith('+') or offset_str.startswith('-'):
                            offset_str = offset_str[1:]
                        
                        offset_parts = offset_str.split(':')
                        hours = int(offset_parts[0])
                        minutes = int(offset_parts[1])
                        seconds = int(offset_parts[2]) if len(offset_parts) > 2 else 0
                        offset = timedelta(hours=hours, minutes=minutes, seconds=seconds)
                        
                        if is_negative:
                            cloned_playlist.actual_start_time -= offset
                        else:
                            cloned_playlist.actual_start_time += offset
                    except (ValueError, IndexError) as e:
                        logger.error(f"Error parsing sunset offset '{sunset_match.group(1)}': {e}")
                
                # Apply min/max constraints
                if cloned_playlist.actual_start_time > cloned_playlist.actual_min:
                    cloned_playlist.actual_start_time = cloned_playlist.actual_min
                if cloned_playlist.actual_start_time < cloned_playlist.actual_max:
                    cloned_playlist.actual_start_time = cloned_playlist.actual_max
                
                logger.debug(f"Playlist {cloned_playlist.name} starts at {format_datetime_local(cloned_playlist.actual_start_time)}")
            
            elif sunrise_match:
                cloned_playlist.actual_start_time = sunrise
                if sunrise.date() > current_day.date():
                    cloned_playlist.actual_start_time -= timedelta(days=1)
                
                # Apply offset if present
                if sunrise_match.group(1):
                    offset_str = sunrise_match.group(1)
                    
                    try:
                        # Parse offset as [+/-]HH:MM:SS
                        is_negative = offset_str.startswith('-')
                        if offset_str.startswith('+') or offset_str.startswith('-'):
                            offset_str = offset_str[1:]
                        
                        offset_parts = offset_str.split(':')
                        hours = int(offset_parts[0])
                        minutes = int(offset_parts[1])
                        seconds = int(offset_parts[2]) if len(offset_parts) > 2 else 0
                        offset = timedelta(hours=hours, minutes=minutes, seconds=seconds)
                        
                        if is_negative:
                            cloned_playlist.actual_start_time -= offset
                        else:
                            cloned_playlist.actual_start_time += offset
                    except (ValueError, IndexError) as e:
                        logger.error(f"Error parsing sunrise offset '{sunrise_match.group(1)}': {e}")
                
                # Apply min/max constraints
                if cloned_playlist.actual_start_time > cloned_playlist.actual_min:
                    cloned_playlist.actual_start_time = cloned_playlist.actual_min
                if cloned_playlist.actual_start_time < cloned_playlist.actual_max:
                    cloned_playlist.actual_start_time = cloned_playlist.actual_max
                
                logger.debug(f"Playlist {cloned_playlist.name} starts at {format_datetime_local(cloned_playlist.actual_start_time)}")
            
            else:
                # Regular time format (HH:mm)
                cloned_playlist.actual_start_time = self._parse_hour(
                    cloned_playlist.start_time, "start_time", current_day
                )
                
                if cloned_playlist.actual_start_time is None:
                    raise ValueError("Start time is missing")
                
                logger.debug(f"Playlist {cloned_playlist.name} starts at {format_datetime_local(cloned_playlist.actual_start_time)}")
            
            two_day_playlists.append(cloned_playlist)
    
    def get_playlist_path(self) -> str:
        """Get the path to the current playlist file."""
        return self.playlist_path
    
    def cleanup(self) -> None:
        """Clean up resources including any running timers."""
        if self._timer:
            self._timer.cancel()
            self._timer = None
            logger.info("PlaylistManager timer cancelled during cleanup")
    
    def __del__(self):
        """Cleanup when the PlaylistManager is destroyed."""
        self.cleanup()

    # -------- Convenience helpers for logging/UX ---------
    def get_daily_schedule_summary(self, day: Optional[datetime] = None) -> list[str]:
        """
        Build a human-friendly summary of the playlists scheduled for the given local day.

        Args:
            day: Local day as a datetime; if None, use current local day. Timezone info
                 on the provided datetime will be respected; if naive, treated as local.

        Returns:
            List of strings, one per scheduled playlist on that day, ordered by start time.
            Example item: "09:00 - Morning (2 items)"
        """
        if not self.playlist_schedule or not self.playlist_schedule.schedule:
            return []

        # Determine target local date
        if day is None:
            local_now = datetime.now().astimezone()
        else:
            # Normalize to local tz
            if day.tzinfo is None:
                local_now = day.astimezone() if hasattr(day, 'astimezone') else datetime.now().astimezone()
            else:
                local_now = day.astimezone()
        target_date = local_now.date()

        # Sort by actual start time ascending
        playlists = sorted(
            (p for p in self.playlist_schedule.schedule if p.actual_start_time is not None),
            key=lambda p: p.actual_start_time  # UTC
        )

        lines: list[str] = []
        for p in playlists:
            try:
                local_dt = p.actual_start_time.astimezone() if p.actual_start_time.tzinfo else p.actual_start_time
            except Exception:
                local_dt = p.actual_start_time
            if local_dt.date() != target_date:
                continue
            count = len(p.video_items) if p.video_items is not None else 0
            lines.append(f"{local_dt.strftime('%H:%M')} - {p.name} ({count} items)")

        return lines

    def get_next_24h_schedule_summary(self) -> list[str]:
        """
        Build a human-friendly summary for the next 24 hours from now (local),
        useful when the current day straddles midnight boundaries.

        Returns:
            List of strings ordered by start time, including entries that start within
            the next 24 hours window from now.
        """
        if not self.playlist_schedule or not self.playlist_schedule.schedule:
            return []

        now_utc = datetime.now(timezone.utc)
        end_utc = now_utc + timedelta(days=1)

        entries = []
        for p in self.playlist_schedule.schedule:
            if not p.actual_start_time:
                continue
            start = p.actual_start_time
            # Include any start between now and +24h (inclusive of wrap-around handled by schedule generation)
            if now_utc <= start <= end_utc:
                try:
                    local_dt = start.astimezone()
                except Exception:
                    local_dt = start
                count = len(p.video_items) if p.video_items is not None else 0
                entries.append((start, f"{local_dt.strftime('%Y-%m-%d %H:%M')} - {p.name} ({count} items)"))

        # Order by UTC start time
        entries.sort(key=lambda t: t[0])
        return [e[1] for e in entries]

    def get_detailed_daily_schedule_lines(self, day: Optional[datetime] = None) -> list[str]:
        """
        Build detailed schedule lines for the given local day, including each playlist's
        start time and all video items with their file name and extracted title.

        Returns a list of lines ready for logging. Example:
            [
              "09:00 - Morning (2 items)",
              "    - waterdrop.mp4 — Morning Video 1",
              "    - clip2.mp4 — Morning Video 2",
              "14:00 - Afternoon (1 items)",
              "    - afternoon.mp4 — Afternoon Video",
            ]
        """
        if not self.playlist_schedule or not self.playlist_schedule.schedule:
            return []

        # Determine target local date
        if day is None:
            local_now = datetime.now().astimezone()
        else:
            local_now = day.astimezone() if day.tzinfo else datetime.combine(day.date(), datetime.min.time()).astimezone()
        target_date = local_now.date()

        # Playlists sorted by start time ascending
        playlists = sorted(
            (p for p in self.playlist_schedule.schedule if p.actual_start_time is not None),
            key=lambda p: p.actual_start_time
        )

        lines: list[str] = []
        for p in playlists:
            try:
                local_dt = p.actual_start_time.astimezone() if p.actual_start_time.tzinfo else p.actual_start_time
            except Exception:
                local_dt = p.actual_start_time
            if local_dt.date() != target_date:
                continue
            count = len(p.video_items) if p.video_items is not None else 0
            lines.append(f"{local_dt.strftime('%H:%M')} - {p.name} ({count} items)")

            # Add each video's file name and extracted title
            for vi in (p.video_items or []):
                file_name = ""
                try:
                    if vi.is_file():
                        lp = vi.local_path or vi.video_uri
                        file_name = Path(lp).name if lp else ""
                    else:
                        parsed = urlparse(vi.video_uri)
                        file_name = Path(parsed.path).name or vi.video_uri
                except Exception:
                    file_name = vi.video_uri
                title = vi.get_title()
                lines.append(f"    - {file_name} — {title}")

        return lines

    def get_detailed_next_24h_schedule_lines(self) -> list[str]:
        """
        Build detailed schedule lines for the next 24 hours from now (local), including
        each playlist with its video items.
        """
        if not self.playlist_schedule or not self.playlist_schedule.schedule:
            return []

        now_utc = datetime.now(timezone.utc)
        end_utc = now_utc + timedelta(days=1)
        entries: list[tuple[datetime, list[str]]] = []

        for p in self.playlist_schedule.schedule:
            if not p.actual_start_time:
                continue
            start = p.actual_start_time
            if not (now_utc <= start <= end_utc):
                continue
            try:
                local_dt = start.astimezone()
            except Exception:
                local_dt = start
            count = len(p.video_items) if p.video_items is not None else 0
            header = f"{local_dt.strftime('%Y-%m-%d %H:%M')} - {p.name} ({count} items)"
            block = [header]
            for vi in (p.video_items or []):
                try:
                    if vi.is_file():
                        lp = vi.local_path or vi.video_uri
                        file_name = Path(lp).name if lp else ""
                    else:
                        parsed = urlparse(vi.video_uri)
                        file_name = Path(parsed.path).name or vi.video_uri
                except Exception:
                    file_name = vi.video_uri
                title = vi.get_title()
                block.append(f"    - {file_name} — {title}")
            entries.append((start, block))

        entries.sort(key=lambda t: t[0])
        # Flatten blocks into lines
        lines: list[str] = []
        for _, block in entries:
            lines.extend(block)
        return lines

