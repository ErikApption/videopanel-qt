# Combined Entities Feature

## Overview

The VideoPanel Qt application now supports **combined entities** - displaying multiple Home Assistant entities together in a single UI element using a format string. This is different from **rotating entities**, where multiple entities cycle through and display one at a time.

## How It Works

When you specify **multiple entities** in a layout configuration item, the system automatically combines them instead of rotating through them.

### Example

```yaml
Layouts:
  - Position: "BottomRight"
    Items:
      - Entities: ["sensor.bedroom_temperature", "sensor.temperature_trend"]
        Format: "{0:.1f} {0:unit} - {1}"
```

**Result:** Displays as `"22.5 °C - Rising"` (combined, always visible)

### Key Behaviors

1. **Automatic Detection**: Groups with 2+ entities are automatically marked as "combined"
2. **No Rotation**: Combined entities stay visible - they don't rotate
3. **Format String**: Use `{0}`, `{1}`, `{2}` etc. to reference different entities
4. **First Entity's Title**: The title shown is from the first entity (or use `Title:` to override)

## Format String Syntax

The format string supports various formatting options:

### Basic Reference
- `{0}` - First entity's value
- `{1}` - Second entity's value
- `{2}` - Third entity's value (and so on)

### Numeric Formatting
- `{0:.1f}` - Float with 1 decimal place (e.g., `22.5`)
- `{0:.0f}` - Integer (e.g., `23`)
- `{1:.2f}` - Second entity, 2 decimal places

### Attribute Access
- `{0:unit}` - First entity's `unit_of_measurement` attribute
- `{1:friendly_name}` - Second entity's friendly name
- Any attribute can be accessed this way

### Date/Time Formatting
- `{0:hh:mm tt}` - Time with AM/PM (e.g., `02:30 PM`)
- `{0:HH:mm}` - 24-hour time (e.g., `14:30`)

## Configuration Examples

### Temperature and Humidity
```yaml
- Entities: ["sensor.temperature", "sensor.humidity"]
  Format: "{0:.1f}°C / {1:.0f}%"
```
**Displays:** `22.5°C / 65%`

### Pressure and Trend
```yaml
- Entities: ["sensor.pressure", "sensor.pressure_trend"]
  Format: "{0:.1f} {0:unit} - {1}"
```
**Displays:** `1013.2 hPa - Rising`

### Multiple Temperatures
```yaml
- Entities: ["sensor.indoor_temp", "sensor.outdoor_temp"]
  Format: "In: {0:.1f}° | Out: {1:.1f}°"
```
**Displays:** `In: 22.5° | Out: 15.2°`

### With Custom Title
```yaml
- Entities: ["sensor.bedroom_temp", "sensor.bedroom_humidity"]
  Format: "{0:.1f}°C / {1}%"
  Title: "Bedroom Climate"
```
**Displays:** Title as "Bedroom Climate", value as `22.5°C / 65%`

### Hide Title Completely
```yaml
- Entities: ["sensor.living_room_temp", "sensor.living_room_humidity"]
  Format: "{0:.1f}°C / {1}%"
  Title: ""
```
**Displays:** No title, only the combined value

## Technical Details

### Implementation

1. **EntityGroupData Class** (`entity_manager.py`)
   - Added `_is_combined` flag
   - `entityTitle()` returns first entity's title (or override)
   - `entityValue()` calls `_format_combined_value()` for combined groups
   - `_format_combined_value()` formats all entities together

2. **Config Loading** (`load_from_layout_config()`)
   - Automatically sets `_is_combined = True` when `len(entities) > 1`
   - Logs when combined groups are created

3. **Rotation Logic** (`_advance_all_groups()`)
   - Skips advancing index for combined groups
   - Combined entities remain static, not rotating

4. **Entity Data Storage**
   - Each `EntityData` stores `_raw_value` and `_attributes`
   - Used by `_format_combined_value()` for accurate formatting

### Format String Processing

The `EntityFormatter` class handles format specifications:
- Standard Python format specs (`.1f`, `.0f`, etc.)
- Custom attribute access (`unit`, `friendly_name`, etc.)
- DateTime formatting for temporal data

## Comparison: Combined vs Rotating

| Feature | Combined Entities | Rotating Entities |
|---------|------------------|-------------------|
| **Number of entities** | 2+ | 1+ |
| **Display behavior** | All values shown together | One at a time, rotating |
| **Format string** | `{0} {1} {2}...` | `{0}` only |
| **Title** | From first entity (or override) | From current entity |
| **Rotation** | Never rotates | Rotates every N seconds |
| **Use case** | Related metrics (temp + humidity) | Multiple separate sensors |

## Best Practices

1. **Keep It Concise**: Don't combine too many entities - screen space is limited
2. **Related Data**: Combine entities that logically belong together
3. **Clear Formatting**: Use separators like `/`, `-`, or `|` between values
4. **Unit Labels**: Include units for clarity (`°C`, `%`, `hPa`, etc.)
5. **Title Override**: Use custom titles to clearly describe combined data

## Troubleshooting

### Problem: Values not updating
**Solution**: Ensure entities are receiving updates from Home Assistant. Check logs for WebSocket connection issues.

### Problem: Format string not working
**Solution**: 
- Verify entity indices are correct (`{0}`, `{1}`, not `{2}` if only 2 entities)
- Check for typos in attribute names (`{0:unit}` not `{0:units}`)
- Review format spec syntax (`.1f` not `.1d` for floats)

### Problem: Title shows wrong entity name
**Solution**: Add `Title:` override in your config to specify the desired title

### Problem: Combined entities rotating
**Solution**: This shouldn't happen if configured correctly. Check that:
- Multiple entities are specified in the `Entities:` list
- The group's `_is_combined` flag is set to `True`
- Review the logs for "marked as combined" message

## Examples from layout.yaml

```yaml
- Position: "BottomRight"
  Items:
    # Combined: Pressure with trend
    - Entities: ["sensor.bedroom_bmp390_2", "sensor.pressure_trend"]
      Format: "{0:.1f} {0:unit} - {1}"
    
    # Single entity (not combined, just formatted)
    - Entities: ["sensor.pool_temperature"]
      Format: "{0:.1f} {0:unit}"
    
    # Single entity (not combined)
    - Entities: ["sensor.hottub_temperature"]
      Format: "{0:.1f} {0:unit}"
```

In this example:
- First item: **Combined** - shows pressure and trend together
- Second item: **Not combined** - single entity with formatting
- Third item: **Not combined** - single entity with formatting

## Testing

Tests are available in `tests/test_combined_entities.py` covering:
- Basic combined entity functionality
- Title handling (first entity, override, empty)
- No rotation behavior
- Config loading
- Format string processing

Run tests with:
```bash
poetry run pytest tests/test_combined_entities.py -v
```
