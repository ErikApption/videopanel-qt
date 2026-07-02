"""
Configuration models for loading YAML configuration files.
"""
from dataclasses import dataclass
from typing import List, Optional, Union
import yaml
import logging
from pathlib import Path


logger = logging.getLogger(__name__)


@dataclass
class HomeAssistantConfig:
    """Configuration for Home Assistant connection."""
    instance: str
    api_key: str

    @classmethod
    def from_dict(cls, data: dict) -> 'HomeAssistantConfig':
        """Create HomeAssistantConfig from dictionary."""
        ha_data = data.get('HomeAssistant', {})
        return cls(
            instance=ha_data.get('Instance', ''),
            api_key=ha_data.get('ApiKey', '')
        )


@dataclass
class AppSettings:
    """Application settings configuration."""
    home_assistant: HomeAssistantConfig

    @classmethod
    def load_from_yaml(cls, file_path: Union[str, Path]) -> 'AppSettings':
        """Load app settings from YAML file."""
        with open(file_path, 'r', encoding='utf-8') as file:
            data = yaml.safe_load(file)
        
        return cls(
            home_assistant=HomeAssistantConfig.from_dict(data)
        )


@dataclass
class URLRotationItem:
    """Configuration for URL rotation item."""
    duration_seconds: int
    url: Optional[str] = None

    @classmethod
    def from_dict(cls, data: dict) -> 'URLRotationItem':
        """Create URLRotationItem from dictionary."""
        return cls(
            duration_seconds=data.get('DurationSeconds', 0),
            url=data.get('URL')
        )


@dataclass
class LayoutItem:
    """Configuration for a layout item."""
    entities: Optional[List[str]] = None
    format: Optional[str] = None
    item_provider: Optional[str] = None

    @classmethod
    def from_dict(cls, data: dict) -> 'LayoutItem':
        """Create LayoutItem from dictionary."""
        return cls(
            entities=data.get('Entities'),
            format=data.get('Format'),
            item_provider=data.get('ItemProvider')
        )


@dataclass
class Layout:
    """Configuration for a layout position."""
    position: str
    items: List[LayoutItem]
    text_size: Optional[int] = None

    @classmethod
    def from_dict(cls, data: dict) -> 'Layout':
        """Create Layout from dictionary."""
        items_data = data.get('Items', [])
        items = [LayoutItem.from_dict(item) for item in items_data]
        
        return cls(
            position=data.get('Position', ''),
            items=items,
            text_size=data.get('TextSize')
        )


@dataclass
class LayoutConfig:
    """Main layout configuration."""
    layout_timer_seconds: int
    url_rotation: List[URLRotationItem]
    layouts: List[Layout]

    @classmethod
    def load_from_yaml(cls, file_path: Union[str, Path]) -> 'LayoutConfig':
        """Load layout configuration from YAML file."""
        with open(file_path, 'r', encoding='utf-8') as file:
            data = yaml.safe_load(file)
        
        # Parse URL rotation
        url_rotation_data = data.get('URLRotation', [])
        url_rotation = [URLRotationItem.from_dict(item) for item in url_rotation_data]
        
        # Parse layouts
        layouts_data = data.get('Layouts', [])
        layouts = [Layout.from_dict(layout) for layout in layouts_data]
        
        return cls(
            layout_timer_seconds=data.get('LayoutTimerSeconds', 0),
            url_rotation=url_rotation,
            layouts=layouts
        )


class ConfigLoader:
    """Utility class for loading all configuration files."""
    
    def __init__(self, config_dir: Union[str, Path] = '.', playlist_path: Union[str, Path, None] = None):
        """Initialize with configuration directory path.
        
        Args:
            config_dir: Base directory for configuration files.
            playlist_path: Path to the playlist file. If provided, load_layout_config
                          will look for layout.yaml in the same directory as the playlist.
        """
        self.config_dir = Path(config_dir)
        self.playlist_dir: Optional[Path] = None
        if playlist_path is not None:
            resolved = Path(playlist_path).resolve()
            self.playlist_dir = resolved.parent
    
    def load_app_settings(self, filename: str = 'appsettings.secrets.yaml') -> AppSettings:
        """Load application settings."""
        file_path = self.config_dir / filename
        return AppSettings.load_from_yaml(file_path)
    
    def load_layout_config(self, filename: str = 'layout') -> LayoutConfig:
        """Load layout configuration.
        
        Looks for the layout file in the playlist's directory first (if a playlist
        path was provided to ConfigLoader), then falls back to config_dir.
        Searches for both .yaml and .json extensions.
        
        Args:
            filename: Base name of the layout config file without extension (default: 'layout')
        """
        # Determine candidate filenames (support both yaml and json)
        base = Path(filename)
        if base.suffix in ('.yaml', '.yml', '.json'):
            candidates = [filename]
            if base.suffix == '.json':
                candidates.append(str(base.with_suffix('.yaml')))
            else:
                candidates.append(str(base.with_suffix('.json')))
        else:
            candidates = [f"{filename}.yaml", f"{filename}.json"]
        
        # Check playlist directory first if available
        if self.playlist_dir is not None:
            for candidate in candidates:
                preferred_path = self.playlist_dir / candidate
                if preferred_path.exists():
                    resolved = preferred_path.resolve()
                    logger.info(f"Loading layout config from playlist directory: {resolved}")
                    return LayoutConfig.load_from_yaml(resolved)
            logger.debug(f"No layout config found in playlist directory: {self.playlist_dir.resolve()}")
        
        # Fall back to default config directory
        for candidate in candidates:
            file_path = self.config_dir / candidate
            if file_path.exists():
                resolved = file_path.resolve()
                logger.info(f"Loading layout config from default directory: {resolved}")
                return LayoutConfig.load_from_yaml(resolved)
        
        raise FileNotFoundError(
            f"Layout config file not found. Searched for {candidates} in: "
            f"{self.playlist_dir.resolve() if self.playlist_dir else '[no playlist dir]'}, "
            f"{self.config_dir.resolve()}"
        )
    
    def load_all(self) -> tuple[AppSettings, LayoutConfig]:
        """Load all configuration files."""
        return (
            self.load_app_settings(),
            self.load_layout_config()
        )


# Example usage
if __name__ == "__main__":
    # Load configurations
    loader = ConfigLoader()
    
    try:
        app_settings = loader.load_app_settings()
        layout_config = loader.load_layout_config()
        
        print("App Settings loaded successfully:")
        print(f"  Home Assistant Instance: {app_settings.home_assistant.instance}")
        print(f"  API Key: {app_settings.home_assistant.api_key[:20]}...")
        
        print(f"\nLayout Config loaded successfully:")
        print(f"  Timer: {layout_config.layout_timer_seconds} seconds")
        print(f"  URL Rotation items: {len(layout_config.url_rotation)}")
        print(f"  Layout positions: {len(layout_config.layouts)}")
        
        # Print layout positions
        for layout in layout_config.layouts:
            print(f"    - {layout.position}: {len(layout.items)} items")
            
    except Exception as e:
        print(f"Error loading configuration: {e}")
