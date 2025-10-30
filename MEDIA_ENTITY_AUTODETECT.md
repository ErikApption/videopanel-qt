# HomeAssistantMediaEntity Auto-Detection

## Overview

The `HomeAssistantMediaEntity` component is **automatically selected** when a Home Assistant entity has the attribute `media_content_type: music`. This provides an enhanced display for music playback without requiring manual configuration.

## How It Works

The `EntityManager` automatically detects entity attributes and selects the appropriate display component:

1. **Media Player Check** (Priority 1): If `media_content_type == "music"` → Use `HomeAssistantMediaEntity`
2. **Image Check** (Priority 2): If entity has `entity_picture` → Use `HomeAssistantImageEntity`  
3. **Default** (Priority 3): Use standard `HomeAssistantEntity`

## Configuration

No special configuration is needed! Just reference your media player entity in `layout.yaml`:

```yaml
Layouts:
  - Position: "TopCenter"
    Items:
      - Entities: ["media_player.kitchen_mpd.attribute.media_title"]
        Title: "Now Playing"
```

When Home Assistant reports that `media_player.kitchen_mpd` has:
```json
{
  "attributes": {
    "media_content_type": "music",
    "media_title": "BBC Radio 1: Coldplay - Yellow"
  }
}
```

The system will **automatically**:
- Use the `HomeAssistantMediaEntity` component
- Parse the media string format
- Display channel, artist, and song on separate colored lines
- Show album art if available via `entity_picture`

## Manual Override (Optional)

If you need to force the media entity type regardless of the attribute, you can explicitly specify:

```yaml
- Type: "homeassistantmedia"  # Force media entity type
  Entities: ["media_player.spotify"]
  Title: "Spotify"
```

## Supported Media Formats

The auto-detection works best with media players that:

1. Set `media_content_type: "music"` attribute
2. Provide media title in one of these formats:
   - `Channel: Artist - Song`
   - `Artist - Song`
   - `Song Title`

## Example: Common Media Players

### Home Assistant MPD Integration
```yaml
- Entities: ["media_player.mpd"]
  Title: "Music"
```
Auto-detects when playing music (sets `media_content_type: music`)

### Spotify Integration
```yaml
- Entities: ["media_player.spotify"]
  Title: "Spotify"
```
Auto-detects when playing (sets `media_content_type: music`)

### Sonos
```yaml
- Entities: ["media_player.living_room_sonos"]
  Title: "Living Room"
```
Auto-detects when playing music content

## Implementation Details

The auto-detection is handled in `entity_manager.py` → `_slot_from_entity()` method:

```python
# Check if entity has media_content_type attribute set to 'music'
entity_attributes = getattr(cur, '_attributes', {})
media_content_type = entity_attributes.get('media_content_type', '')

if media_content_type == 'music':
    slot_type = 'homeassistantmedia'
elif entity_picture:
    slot_type = 'homeassistantimage'
else:
    slot_type = 'homeassistant'
```

The attributes are populated from Home Assistant's WebSocket API in real-time, ensuring the display type updates automatically as media plays or stops.

## Benefits

✅ **Zero Configuration**: Works automatically with standard Home Assistant media players  
✅ **Real-time Detection**: Switches component type based on current playback state  
✅ **Graceful Fallback**: Uses standard entity display if music detection fails  
✅ **Album Art Support**: Automatically displays entity_picture if provided  
✅ **Smart Parsing**: Intelligently formats common media string patterns

## Troubleshooting

**Q: My media player isn't showing the formatted view**  
A: Check that your media player entity has `media_content_type: "music"` in its attributes. Use Home Assistant Developer Tools → States to verify.

**Q: Can I use this for other media types (videos, podcasts)?**  
A: Currently only `media_content_type: "music"` triggers the media entity. Other types use the standard or image entity display.

**Q: The parsing isn't working correctly**  
A: The component expects format `Channel: Artist - Song`. Check your media player's `media_title` attribute format. You can also manually specify the entity type and customize parsing in the future.
