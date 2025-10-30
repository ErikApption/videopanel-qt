# HomeAssistantMediaEntity Component

## Overview

The `HomeAssistantMediaEntity` component is a specialized QML component for displaying media player information from Home Assistant with improved formatting. It parses the common media format `<channel>: <artist> - <song>` and displays each component on separate lines with customizable colors.

## Features

- **Smart Parsing**: Automatically splits media strings into channel, artist, and song components
- **Color-Coded Display**: Each component has its own color for better readability
  - Channel: Light blue (#4FC3F7)
  - Artist: Green (#81C784)
  - Song: Default value color (from Theme)
- **Album Art Support**: Displays entity picture (album art) with rounded corners
- **Flexible Layout**: Adapts to different content formats (with/without channel, artist, etc.)
- **Configurable**: All colors, fonts, and sizes can be customized

## Usage in layout.yaml

To use the `HomeAssistantMediaEntity` component in your layout configuration:

```yaml
bottom:
  - type: homeassistantmedia
    props:
      entityId: media_player.living_room
      entityTitle: "Now Playing"  # Optional title text
      imageSize: 80  # Optional album art size (default: 64)
      channelColor: "#4FC3F7"  # Optional custom channel color
      artistColor: "#81C784"   # Optional custom artist color
      songColor: "#cde4ff"     # Optional custom song color
```

## Supported Format Variations

The component intelligently handles various media string formats:

1. **Full format**: `Radio Station: Artist Name - Song Title`
   - Displays all three components on separate lines

2. **Artist and Song only**: `Artist Name - Song Title`
   - Displays artist and song (no channel line)

3. **Plain text**: `Song Title`
   - Displays as song only (no artist or channel)

## Parsing Logic

- **Channel detection**: Looks for `: ` (colon + space) separator
- **Artist/Song split**: Looks for ` - ` (space + dash + space) separator
- **Fallback**: If no separators found, entire string displays as song

## Examples

### Example 1: Radio Station with Full Info
Input: `BBC Radio 2: The Beatles - Hey Jude`

Display:
```
BBC Radio 2        [light blue]
The Beatles        [green]
Hey Jude           [default]
```

### Example 2: Spotify Playing
Input: `John Mayer - Gravity`

Display:
```
John Mayer         [green]
Gravity            [default]
```

### Example 3: Simple Text
Input: `Classical Music Mix`

Display:
```
Classical Music Mix [default]
```

## Customization

### Colors
You can override the default colors in your layout configuration:

```yaml
- type: homeassistantmedia
  props:
    entityId: media_player.spotify
    channelColor: "#FF6B6B"  # Red
    artistColor: "#4ECDC4"   # Teal
    songColor: "#FFE66D"     # Yellow
```

### Font Sizes
The component uses relative font sizes based on the Theme:
- Channel: 85% of value size
- Artist: 90% of value size
- Song: 100% of value size (standard)

### Image Size
Control the album art size:

```yaml
- type: homeassistantmedia
  props:
    entityId: media_player.sonos
    imageSize: 100  # Larger album art
```

## Comparison with Other Entity Components

| Component | Use Case |
|-----------|----------|
| `HomeAssistantEntity` | Standard sensor display (single line) |
| `HomeAssistantImageEntity` | Sensors with image support (camera, weather) |
| `HomeAssistantMediaEntity` | Media players with formatted song info |

## Integration with Entity Manager

The component works seamlessly with the existing `EntityManager` system:

- Auto-updates when media state changes
- Supports Home Assistant entity pictures (album art)
- Reactive to all entity property changes
- Works with WebSocket real-time updates

## Technical Details

### QML Properties

- `entityId`: Home Assistant entity ID
- `entityTitle`: Optional title text (e.g., "Now Playing")
- `entityValue`: Raw media string from Home Assistant
- `entityPicture`: URL to album art/entity picture
- `channelColor`, `artistColor`, `songColor`: Color customization
- `imageSize`: Album art dimensions (default: 64px)

### Internal Properties

- `parsedChannel`: Extracted channel name
- `parsedArtist`: Extracted artist name
- `parsedSong`: Extracted song title

### Functions

- `parseMediaValue()`: Parses the media string into components
- `updateEntity(title, value)`: Updates entity data programmatically
- `setStyle(...)`: Apply custom styling

## Best Practices

1. **Use specific entity type**: Set type to `homeassistantmedia` in layout.yaml
2. **Provide meaningful title**: Use entityTitle to label the media source
3. **Test with various formats**: Ensure your media player outputs compatible strings
4. **Customize colors**: Match colors to your UI theme for consistency
5. **Appropriate sizing**: Use imageSize to balance album art with text content
