"""
Enhanced configuration models using Pydantic for validation and type safety.
"""
from typing import List, Optional, Union
from pathlib import Path
import yaml
import logging
from pydantic import BaseModel, Field, field_validator, model_validator, ConfigDict


logger = logging.getLogger(__name__)


class HomeAssistantConfig(BaseModel):
    """Configuration for Home Assistant connection."""
    model_config = ConfigDict(populate_by_name=True)
    
    instance: str = Field(..., description="Home Assistant instance URL", alias='Instance')
    api_key: str = Field(..., description="Home Assistant API key", alias='ApiKey')

    @field_validator('instance')
    @classmethod
    def validate_instance(cls, v: str) -> str:
        """Validate that instance is a valid URL."""
        if not v.startswith(('http://', 'https://')):
            raise ValueError('Instance must be a valid HTTP/HTTPS URL')
        return v

    @field_validator('api_key')
    @classmethod
    def validate_api_key(cls, v: str) -> str:
        """Validate that API key is not empty."""
        if not v.strip():
            raise ValueError('API key cannot be empty')
        return v

class URLRotationItem(BaseModel):
    """Configuration for URL rotation item."""
    model_config = ConfigDict(populate_by_name=True)
    
    duration_seconds: int = Field(..., alias='DurationSeconds', gt=0)
    url: Optional[str] = Field(None, alias='URL')
    home_assistant: Optional[str] = Field(
        None,
        alias='HomeAssistant',
        description="Path on the configured Home Assistant instance (e.g. '/dashboard-birds2/panel?kiosk'). "
                    "Mutually exclusive with URL. The transparent-background script is injected for these pages.",
    )
    preload: bool = Field(False, alias='Preload', description='Load the URL in background before displaying')
    zoom_factor: Optional[float] = Field(None, alias='ZoomFactor', gt=0, description='Zoom level for the web page (e.g. 1.5 for 150%)')
    refresh_seconds: Optional[int] = Field(None, alias='RefreshSeconds', gt=0, description='Reload the web page at this interval (in seconds) to keep content fresh; omit to disable')

    tm_script: Optional[str] = Field(
        None,
        alias='TMScript',
        description="Path to a Tampermonkey-style .js user script injected into this page. "
                    "Relative paths are resolved against the layout directory.",
    )

    @field_validator('url')
    @classmethod
    def validate_url(cls, v: Optional[str]) -> Optional[str]:
        """Validate URL if provided."""
        if v is not None and not v.startswith(('http://', 'https://')):
            raise ValueError('URL must be a valid HTTP/HTTPS URL')
        return v

    @field_validator('home_assistant')
    @classmethod
    def validate_home_assistant(cls, v: Optional[str]) -> Optional[str]:
        """HomeAssistant is a path relative to the instance URL."""
        if v is not None and not v.startswith('/'):
            raise ValueError("HomeAssistant must be a path starting with '/'")
        return v

    @model_validator(mode='after')
    def validate_url_or_home_assistant(self) -> 'URLRotationItem':
        if self.url and self.home_assistant:
            raise ValueError("Specify either URL or HomeAssistant, not both")
        return self


class MenuItem(BaseModel):
    """Configuration for a menu item."""
    model_config = ConfigDict(populate_by_name=True)
    
    name: str = Field(..., alias='Name')
    url: Optional[str] = Field(None, alias='URL')
    icon: Optional[str] = Field(None, alias='Icon')

    @field_validator('url')
    @classmethod
    def validate_url(cls, v: Optional[str]) -> Optional[str]:
        """Validate URL if provided."""
        if v is not None and not v.startswith(('http://', 'https://')):
            raise ValueError('URL must be a valid HTTP/HTTPS URL')
        return v


class MenuConfig(BaseModel):
    """Configuration for menu buttons."""
    model_config = ConfigDict(populate_by_name=True)
    
    items: List[MenuItem] = Field(..., alias='Items')
    inactivity_seconds: int = Field(60, alias='InactivitySeconds', gt=0)
    zoom_factor: Optional[float] = Field(None, alias='ZoomFactor', description='Optional browser UI scale factor (>0)')
    full_screen: Optional[bool] = Field(True, alias='FullScreen', description='Open browser in fullscreen (non-kiosk) when supported')

    @field_validator('items')
    @classmethod
    def validate_items(cls, v: List[MenuItem]) -> List[MenuItem]:
        """Validate that items list is not empty."""
        if len(v) == 0:
            raise ValueError('Menu items list cannot be empty')
        return v


class LayoutItem(BaseModel):
    """Configuration for a layout item."""
    model_config = ConfigDict(populate_by_name=True)
    
    entities: Optional[List[str]] = Field(None, alias='Entities')
    format: Optional[str] = Field(None, alias='Format')
    title: Optional[str] = Field(None, alias='Title')
    icon: Optional[str] = Field(None, alias='Icon')
    item_provider: Optional[str] = Field(None, alias='ItemProvider')
    page_provider: Optional[str] = Field(None, alias='PageProvider')  # Support both names

    @field_validator('entities')
    @classmethod
    def validate_entities(cls, v: Optional[List[str]]) -> Optional[List[str]]:
        """Validate that entities list is not empty if provided."""
        if v is not None and len(v) == 0:
            raise ValueError('Entities list cannot be empty')
        return v

    def model_post_init(self, __context) -> None:
        """Validate that either entities or item_provider/page_provider is provided."""
        # Support both ItemProvider and PageProvider (legacy)
        if self.page_provider and not self.item_provider:
            # Map PageProvider to ItemProvider for backwards compatibility
            object.__setattr__(self, 'item_provider', self.page_provider)
        
        if not self.entities and not self.item_provider:
            raise ValueError('Either entities or item_provider must be provided')


class Layout(BaseModel):
    """Configuration for a layout position."""
    model_config = ConfigDict(populate_by_name=True)
    
    position: str = Field(..., alias='Position')
    items: List[LayoutItem] = Field(..., alias='Items')
    text_size: Optional[int] = Field(None, alias='TextSize', gt=0)

    @field_validator('position')
    @classmethod
    def validate_position(cls, v: str) -> str:
        """Validate position value."""
        valid_positions = {
            'TopLeft', 'TopCenter', 'TopRight',
            'BottomLeft', 'BottomCenter', 'BottomRight'
        }
        if v not in valid_positions:
            raise ValueError(f'Position must be one of: {", ".join(valid_positions)}')
        return v

    @field_validator('items')
    @classmethod
    def validate_items(cls, v: List[LayoutItem]) -> List[LayoutItem]:
        """Validate that items list is not empty."""
        if len(v) == 0:
            raise ValueError('Items list cannot be empty')
        return v


class LayoutConfig(BaseModel):
    """Main layout configuration."""
    model_config = ConfigDict(populate_by_name=True)
    
    rotation_timer_seconds: Optional[int] = Field(10, alias='RotationTimerSeconds', gt=0)
    scene_graph_backend: Optional[str] = Field(None, alias='SceneGraphBackend', description='Qt scene graph RHI backend: opengl, vulkan, metal, d3d11, or software')
    url_rotation: List[URLRotationItem] = Field(default_factory=list, alias='URLRotation')
    url_rotation_inactivity_seconds: int = Field(30, alias='URLRotationInactivitySeconds', gt=0, description='Seconds of inactivity before rotation auto-resumes after user interaction')
    url_rotation_profile: str = Field("videopanel", alias='URLRotationProfile', description='WebEngine storage profile name for persistent sessions')
    layouts: List[Layout] = Field(..., alias='Layouts')
    menu: Optional[MenuConfig] = Field(None, alias='Menu')

    @field_validator('layouts')
    @classmethod
    def validate_unique_positions(cls, v: List[Layout]) -> List[Layout]:
        """Validate that layout positions are unique."""
        positions = [layout.position for layout in v]
        if len(positions) != len(set(positions)):
            raise ValueError('Layout positions must be unique')
        return v

    @property
    def effective_rotation_seconds(self) -> int:
        """Return rotation timer seconds, preferring RotationTimerSeconds if provided, else LayoutTimerSeconds."""
        return int(self.rotation_timer_seconds or self.layout_timer_seconds)

    @classmethod
    def load_from_yaml(cls, file_path: Union[str, Path]) -> 'LayoutConfig':
        """Load layout configuration from YAML file."""
        with open(file_path, 'r', encoding='utf-8') as file:
            data = yaml.safe_load(file)
        return cls(**data)


class ConfigLoader:
    """Enhanced utility class for loading all configuration files with validation."""
    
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
    
    def load_layout_config(self, filename: str = 'layout') -> LayoutConfig:
        """Load and validate layout configuration.
        
        Looks for the layout file in the playlist's directory first (if a playlist
        path was provided to ConfigLoader), then falls back to config_dir.
        Searches for both .yaml and .json extensions.
        
        Args:
            filename: Base name of the layout config file without extension (default: 'layout')
        """
        # Determine candidate filenames (support both yaml and json)
        base = Path(filename)
        if base.suffix in ('.yaml', '.yml', '.json'):
            # If an explicit extension was provided, use it as-is then try alternatives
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
        
    def validate_configs(self) -> dict[str, bool]:
        """Validate all configuration files and return validation status."""
        results = {}    
        
        try:
            self.load_layout_config()
            results['layout_config'] = True
        except Exception as e:
            results['layout_config'] = False
            results['layout_config_error'] = str(e)
        
        return results


# Example usage
if __name__ == "__main__":
    # Load configurations with validation
    loader = ConfigLoader()
    
    try:
        print("Validating configuration files...")
        validation_results = loader.validate_configs()
        
        for config_name, is_valid in validation_results.items():
            if config_name.endswith('_error'):
                continue
            if is_valid:
                print(f"✅ {config_name}: Valid")
            else:
                error_key = f"{config_name}_error"
                error_msg = validation_results.get(error_key, "Unknown error")
                print(f"❌ {config_name}: Invalid - {error_msg}")
        
        if all(v for k, v in validation_results.items() if not k.endswith('_error')):
            app_settings, layout_config = loader.load_layout()
            print("\n🎉 All configurations are valid and loaded successfully!")
            
            # Show some stats
            print(f"📊 Configuration Summary:")
            print(f"   Home Assistant: {app_settings.home_assistant.instance}")
            print(f"   Layout timer: {layout_config.layout_timer_seconds}s")
            print(f"   URL rotations: {len(layout_config.url_rotation)}")
            print(f"   Layout positions: {len(layout_config.layouts)}")
        else:
            print("\n❌ Some configurations are invalid. Please fix the errors above.")
            
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
