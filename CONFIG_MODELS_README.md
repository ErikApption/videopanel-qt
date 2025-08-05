# Configuration Models for VideoPanel-Qt

This project includes Python classes to load and validate YAML configuration files using both standard dataclasses and Pydantic for enhanced validation.

## Files

- `config_models.py` - Basic configuration models using dataclasses
- `config_models_pydantic.py` - Enhanced models with Pydantic validation
- `example_config_usage.py` - Example of how to use the basic models

## Configuration Files

### appsettings.secrets.yaml
Contains Home Assistant connection settings:

```yaml
HomeAssistant:
  Instance: "http://homeassistant.local:8123"
  ApiKey: "your-api-key-here"
```

### layout.yaml
Contains layout configuration for the video panel:

```yaml
LayoutTimerSeconds: 10
URLRotation:
  - URL: "https://example.com"
    DurationSeconds: 10
  - DurationSeconds: 20

Layouts:
  - Position: "TopLeft"
    Items:
      - Entities: ["sensor.temperature"]
        Format: "{0:0.1f}°C"
      - ItemProvider: "Time"
```

## Usage Examples

### Basic Usage (Dataclasses)

```python
from src.videopanel_qt.config_models import ConfigLoader

# Load configurations
loader = ConfigLoader()
app_settings = loader.load_app_settings()
layout_config = loader.load_layout_config()

# Access the data
print(f"Home Assistant: {app_settings.home_assistant.instance}")
print(f"Timer: {layout_config.layout_timer_seconds} seconds")

for layout in layout_config.layouts:
    print(f"Position {layout.position} has {len(layout.items)} items")
```

### Enhanced Usage (Pydantic with Validation)

```python
from src.videopanel_qt.config_models_pydantic import ConfigLoader

# Load and validate configurations
loader = ConfigLoader()

# Validate all configurations
validation_results = loader.validate_configs()
for config_name, is_valid in validation_results.items():
    if not config_name.endswith('_error'):
        print(f"{config_name}: {'✅ Valid' if is_valid else '❌ Invalid'}")

# Load if valid
if all(v for k, v in validation_results.items() if not k.endswith('_error')):
    app_settings, layout_config = loader.load_all()
    print("All configurations loaded successfully!")
```

## Features

### Basic Models (config_models.py)
- Simple dataclass-based models
- Basic YAML loading
- Minimal dependencies (only PyYAML)

### Enhanced Models (config_models_pydantic.py)
- Pydantic-based validation
- Field validation (URLs, required fields, etc.)
- Type safety and automatic conversion
- Detailed error messages
- Support for both `ItemProvider` and `PageProvider` fields (backwards compatibility)

## Validation Features

The Pydantic models include validation for:

- **URLs**: Must start with http:// or https://
- **API Keys**: Cannot be empty
- **Layout Positions**: Must be valid position names (TopLeft, TopCenter, etc.)
- **Unique Positions**: Layout positions must be unique
- **Required Fields**: Either entities or provider must be specified for layout items
- **Positive Numbers**: Timer seconds and duration must be > 0

## Dependencies

```toml
[tool.poetry.dependencies]
python = ">=3.12,<3.14"
pyside6 = "^6.9.1"
pyyaml = "^6.0"
pydantic = "^2.0"  # Only needed for enhanced models
```

## Running the Examples

```bash
# Basic example
poetry run python example_config_usage.py

# Pydantic validation example
poetry run python src/videopanel_qt/config_models_pydantic.py
```
