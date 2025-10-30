# Example Layout Configuration for HomeAssistantMediaEntity

## Basic Usage

Here's an example of how to add the new media entity to your `layout.yaml`:

```yaml
Layouts:
  - Position: "TopCenter"
    Items:
      # New media entity with formatted display
      - Type: "homeassistantmedia"
        Entities: ["media_player.kitchen_mpd.attribute.media_title"]
        Title: "Now Playing"  # Optional title
        Props:
          imageSize: 80  # Optional: custom album art size
          channelColor: "#4FC3F7"  # Optional: light blue for channel
          artistColor: "#81C784"   # Optional: green for artist
          songColor: "#cde4ff"     # Optional: default song color

  - Position: "BottomLeft"
    Items:
      # Another example with custom colors
      - Type: "homeassistantmedia"
        Entities: ["media_player.spotify"]
        Title: "Spotify"
        Props:
          imageSize: 96
          channelColor: "#1DB954"  # Spotify green
          artistColor: "#FFFFFF"   # White
          songColor: "#B3B3B3"     # Light gray

  - Position: "BottomRight"
    Items:
      # Minimal configuration (uses defaults)
      - Type: "homeassistantmedia"
        Entities: ["media_player.sonos"]
```

## Migration from Standard Entity

If you currently have:

```yaml
- Entities: ["media_player.kitchen_mpd.attribute.media_title"]
  Format: "{0}"
  Title: ""
```

Change to:

```yaml
- Type: "homeassistantmedia"
  Entities: ["media_player.kitchen_mpd.attribute.media_title"]
  Title: "Now Playing"  # or "" to hide
```

## Expected Media String Format

The component works best with media strings in these formats:

- `Channel Name: Artist Name - Song Title`
- `Artist Name - Song Title`
- `Song Title`

### Examples:

**Radio Station:**
```
BBC Radio 1: Coldplay - Yellow
```
Displays as:
- Channel: "BBC Radio 1" (light blue)
- Artist: "Coldplay" (green)
- Song: "Yellow" (default)

**Music Streaming:**
```
Daft Punk - Get Lucky
```
Displays as:
- Artist: "Daft Punk" (green)
- Song: "Get Lucky" (default)

**Simple:**
```
Classical Favorites
```
Displays as:
- Song: "Classical Favorites" (default)

## Customization Options

### Available Props:

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `imageSize` | number | 64 | Size of album art in pixels |
| `channelColor` | string | "#4FC3F7" | Color for channel name |
| `artistColor` | string | "#81C784" | Color for artist name |
| `songColor` | string | Theme.valueDefault | Color for song title |
| `channelFontSize` | number | Theme.valueSize * 0.85 | Font size for channel |
| `artistFontSize` | number | Theme.valueSize * 0.9 | Font size for artist |
| `songFontSize` | number | Theme.valueSize | Font size for song |

### Color Examples:

```yaml
Props:
  channelColor: "#FF6B6B"  # Coral red
  artistColor: "#4ECDC4"   # Turquoise
  songColor: "#FFE66D"     # Yellow
```

## Notes

- The component automatically hides empty sections (if no channel or artist is detected)
- Album art is displayed if the entity has an `entity_picture` attribute
- Text wraps and truncates gracefully if too long
- All animations are smooth with color transitions
- Works with Home Assistant WebSocket updates in real-time
