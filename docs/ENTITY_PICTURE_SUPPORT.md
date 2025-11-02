# Entity Picture Support

## Overview

The `HomeAssistantImageEntity` QML component now supports displaying entity pictures from Home Assistant entities that have an `entity_picture` attribute. **The system automatically detects when an entity has a picture and uses the appropriate component** - no configuration needed!

## How It Works

### Automatic Detection

When Home Assistant provides an `entity_picture` attribute for an entity, the system automatically:
1. Extracts the picture URL from the entity attributes
2. Sets the slot type to `homeassistantimage` instead of `homeassistant`
3. Displays the entity with its picture using the `HomeAssistantImageEntity` component

**This means person entities, media players with album art, and other entities with pictures "just work" automatically!**

## How It Works

### Python Backend (`entity_manager.py`)

The `EntityData` class now includes an `entityPicture` property that:
- Stores the URL/path to the entity's picture from Home Assistant
- Emits a `entityPictureChanged` signal when the picture changes
- Is automatically updated when Home Assistant state updates include the `entity_picture` attribute

### QML Frontend (`HomeAssistantImageEntity.qml`)

The component displays the entity picture when available:
- Shows an image to the left of the title/value text
- Uses configurable size (default 64px) via the `imageSize` property
- Loads images asynchronously to avoid blocking the UI
- Applies rounded corners matching the container's `cornerRadius`
- Gracefully handles missing/failed images by hiding them

## Usage Examples

### Automatic Usage (Recommended)

Simply add any entity with a picture to your layout configuration:

```yaml
Layouts:
  - Position: "TopLeft"
    Items:
      - Entities: ["person.john_doe"]
        Format: "{0}"
      - Entities: ["media_player.living_room"]
        Format: "{0}"
```

The system will automatically:
- Display person.john_doe with their profile picture
- Display media_player.living_room with album art when playing
- Fall back to standard display when no picture is available

**No special configuration required!**

### In QML

Direct usage of the component:

```qml
HomeAssistantImageEntity {
    entityId: "person.john_doe"
    entityTitle: "John Doe"
    entityValue: "home"
    entityPicture: "/local/person_john.jpg"
    imageSize: 80  // Customize image size
    width: 300
    height: 120
}
```

## Configuration Properties

New properties added to `HomeAssistantImageEntity`:

- **`entityPicture`** (string): URL or path to the entity picture
  - Empty string ("") means no picture available
  - Can be local paths (`/local/...`) or external URLs
  
- **`imageSize`** (real): Width and height of the entity picture in pixels
  - Default: 64
  - Image preserves aspect ratio

## Supported Entity Types

Entities with `entity_picture` attribute typically include:

- **Person entities** (`person.*`): Profile pictures
- **Camera entities** (`camera.*`): Snapshot URLs
- **Media player entities** (`media_player.*`): Album art
- **Weather entities** (`weather.*`): Weather icons
- **Custom entities**: Any entity with an `entity_picture` attribute set

## Image Loading

- **Asynchronous loading**: Images load in the background without blocking
- **Error handling**: Failed/missing images are hidden automatically
- **Cache**: Qt's Image component caches loaded images
- **Format support**: All Qt-supported formats (PNG, JPG, SVG, etc.)

## Example: Person Tracking Dashboard

```yaml
Layouts:
  - Position: "TopLeft"
    Items:
      - Entities: ["person.john"]
        Format: "{0}"
      - Entities: ["person.jane"]
        Format: "{0}"
      - Entities: ["person.alice"]
        Format: "{0}"
```

Each person entity will display their profile picture alongside their name and current location status.

## Implementation Details

### Signal Flow (Auto-Detection)

1. Home Assistant sends state update with `attributes.entity_picture`
2. `EntityManager._apply_state_updates()` extracts the picture URL
3. `EntityData.entityPicture` property is updated
4. When building slots, `_slot_from_entity()` checks if picture exists
5. Slot type is set to `homeassistantimage` (if picture) or `homeassistant` (if no picture)
6. `SlotItem.qml` shows the appropriate component based on slot type
7. QML `Image` component automatically updates its `source` binding
8. Image loads asynchronously and displays when ready

### Dynamic Updates

The slot type dynamically changes based on the entity's current state:
- **Media player starts playing** → Picture appears (album art)
- **Media player stops** → Picture may disappear (depending on HA configuration)
- **Person entity picture updated** → New picture automatically loads
- **Entity picture removed** → Reverts to standard text-only display

No restarts or configuration changes needed!

### Performance

- Images are loaded asynchronously (non-blocking)
- Qt's Image component caches loaded images
- Hidden images (when `entityPicture` is empty) take zero layout space
- Only visible images consume memory and network bandwidth

## Testing

The feature includes comprehensive tests in `tests/test_entity_picture.py`:

```bash
# Run entity picture tests
poetry run pytest tests/test_entity_picture.py -v

# Run all tests
poetry run pytest
```

## Related Components

- **`HomeAssistantEntity.qml`**: Standard entity display (no image support)
- **`EntityData`**: Python data model for entity properties
- **`EntityManager`**: Manages entity state updates from Home Assistant
