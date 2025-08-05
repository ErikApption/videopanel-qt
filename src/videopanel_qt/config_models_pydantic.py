"""
Enhanced configuration models using Pydantic for validation and type safety.
"""
from typing import List, Optional, Union
from pathlib import Path
import yaml
from pydantic import BaseModel, Field, field_validator, ConfigDict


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


class AppSettings(BaseModel):
    """Application settings configuration."""
    model_config = ConfigDict(populate_by_name=True)
    
    home_assistant: HomeAssistantConfig = Field(..., alias='HomeAssistant')

    @classmethod
    def load_from_yaml(cls, file_path: Union[str, Path]) -> 'AppSettings':
        """Load app settings from YAML file."""
        with open(file_path, 'r', encoding='utf-8') as file:
            data = yaml.safe_load(file)
        return cls(**data)


class URLRotationItem(BaseModel):
    """Configuration for URL rotation item."""
    model_config = ConfigDict(populate_by_name=True)
    
    duration_seconds: int = Field(..., alias='DurationSeconds', gt=0)
    url: Optional[str] = Field(None, alias='URL')

    @field_validator('url')
    @classmethod
    def validate_url(cls, v: Optional[str]) -> Optional[str]:
        """Validate URL if provided."""
        if v is not None and not v.startswith(('http://', 'https://')):
            raise ValueError('URL must be a valid HTTP/HTTPS URL')
        return v


class LayoutItem(BaseModel):
    """Configuration for a layout item."""
    model_config = ConfigDict(populate_by_name=True)
    
    entities: Optional[List[str]] = Field(None, alias='Entities')
    format: Optional[str] = Field(None, alias='Format')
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
    
    layout_timer_seconds: int = Field(..., alias='LayoutTimerSeconds', gt=0)
    url_rotation: List[URLRotationItem] = Field(..., alias='URLRotation')
    layouts: List[Layout] = Field(..., alias='Layouts')

    @field_validator('layouts')
    @classmethod
    def validate_unique_positions(cls, v: List[Layout]) -> List[Layout]:
        """Validate that layout positions are unique."""
        positions = [layout.position for layout in v]
        if len(positions) != len(set(positions)):
            raise ValueError('Layout positions must be unique')
        return v

    @classmethod
    def load_from_yaml(cls, file_path: Union[str, Path]) -> 'LayoutConfig':
        """Load layout configuration from YAML file."""
        with open(file_path, 'r', encoding='utf-8') as file:
            data = yaml.safe_load(file)
        return cls(**data)


class ConfigLoader:
    """Enhanced utility class for loading all configuration files with validation."""
    
    def __init__(self, config_dir: Union[str, Path] = '.'):
        """Initialize with configuration directory path."""
        self.config_dir = Path(config_dir)
    
    def load_app_settings(self, filename: str = 'appsettings.secrets.yaml') -> AppSettings:
        """Load and validate application settings."""
        file_path = self.config_dir / filename
        if not file_path.exists():
            raise FileNotFoundError(f"App settings file not found: {file_path}")
        return AppSettings.load_from_yaml(file_path)
    
    def load_layout_config(self, filename: str = 'layout.yaml') -> LayoutConfig:
        """Load and validate layout configuration."""
        file_path = self.config_dir / filename
        if not file_path.exists():
            raise FileNotFoundError(f"Layout config file not found: {file_path}")
        return LayoutConfig.load_from_yaml(file_path)
    
    def load_all(self) -> tuple[AppSettings, LayoutConfig]:
        """Load and validate all configuration files."""
        return (
            self.load_app_settings(),
            self.load_layout_config()
        )
    
    def validate_configs(self) -> dict[str, bool]:
        """Validate all configuration files and return validation status."""
        results = {}
        
        try:
            self.load_app_settings()
            results['app_settings'] = True
        except Exception as e:
            results['app_settings'] = False
            results['app_settings_error'] = str(e)
        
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
            app_settings, layout_config = loader.load_all()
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
