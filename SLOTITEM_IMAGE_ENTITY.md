# Using HomeAssistantImageEntity in SlotItem

## Overview

`SlotItem.qml` now supports the `HomeAssistantImageEntity` component for displaying Home Assistant entities with images (like person entities with profile pictures).

## Slot Types

SlotItem now supports these types:

1. **`homeassistant`** - Standard entity display (text only)
2. **`homeassistantimage`** - Entity display with image support
3. **`datetime`** - Date/time display
4. **`mediaplayer`** - Media player status

## Using HomeAssistantImageEntity

### Method 1: Direct Slot Configuration (Python)

If you're configuring slots programmatically in Python:

```python
# Configure a slot to use the image entity component
entity_manager.setTopSlots([
    {
        'type': 'homeassistantimage',
        'props': {
            'entityId': 'person.john_doe',
            'imageSize': 80  # Optional: customize image size (default: 64)
        }
    },
    None,  # Center slot empty
    None   # Right slot empty
])
```

### Method 2: Layout Configuration (YAML)

To use this feature in your `layout.yaml`, you would need to add a field to specify the entity type. Currently, the layout system automatically creates `homeassistant` type slots for all entities.

**Proposed enhancement** (for future implementation):
```yaml
Layouts:
  - Position: "TopLeft"
    Items:
      - Entities: ["person.john_doe"]
        Format: "{0}"
        EntityType: "image"  # or "standard"
        ImageSize: 80
```

### Method 3: Auto-detection

For the simplest user experience, we could make the system automatically use `HomeAssistantImageEntity` when it detects an `entity_picture` attribute. This would require modifying `EntityManager._slot_from_entity()` to check for the presence of `entityPicture`.

## Current Implementation

The `HomeAssistantImageEntity` in SlotItem will:

- Display when slot `type` is `"homeassistantimage"`
- Bind to the same entity properties as the standard component
- Additionally bind `entityPicture` property
- Support customizable `imageSize` from slot props (default: 64px)
- Align text according to slot alignment settings
- Handle missing images gracefully (they simply don't display)

## Properties Bound from Entity

```javascript
{
    entityId: "person.john_doe",      // Entity ID
    entityTitle: "John Doe",          // Friendly name from HA
    entityValue: "home",               // Current state
    entityIcon: "mdi:account",        // Icon (if available)
    entityPicture: "/local/john.jpg", // Picture URL
    valueColor: "#4A9EFF",            // Computed color
    imageSize: 64                     // Image dimensions
}
```

## Example: Person Tracking Panel

```python
# In your Python code
entity_manager.setTopSlots([
    {
        'type': 'homeassistantimage',
        'props': {
            'entityId': 'person.john',
            'imageSize': 72,
            'alignment': 'left'
        }
    },
    {
        'type': 'homeassistantimage',
        'props': {
            'entityId': 'person.jane',
            'imageSize': 72,
            'alignment': 'center'
        }
    },
    {
        'type': 'homeassistantimage',
        'props': {
            'entityId': 'person.alice',
            'imageSize': 72,
            'alignment': 'right'
        }
    }
])
```

This would display three person entities across the top bar, each with their profile picture and current location.

## Next Steps

To make this feature more accessible via YAML configuration:

1. Add `EntityType` field to `LayoutItem` in `config_models_pydantic.py`
2. Update `EntityManager._slot_from_column_item()` to check EntityType
3. Update `EntityManager._slot_from_entity()` to support image type
4. Update documentation with YAML examples

Or, implement auto-detection:

1. Modify `EntityManager._slot_from_entity()` to check if entity has picture
2. Automatically set type to `"homeassistantimage"` when picture exists
3. No configuration changes needed - works automatically!

## Debug Mode

When debug mode is enabled, the green overlay will show slot type information, making it easy to verify which component type is being used for each slot.
