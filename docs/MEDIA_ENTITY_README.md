# HomeAssistantMediaEntity Component

A specialized QML component for displaying media player information from Home Assistant. Parses the common `<channel>: <artist> - <song>` format and renders each part on separate colored lines with optional album art.

## Auto-Detection

The `HomeAssistantMediaEntity` component is **automatically selected** by `EntityManager` based on entity attributes — no explicit type configuration required:

1. **Media Player** (Priority 1): `media_content_type == "music"` → `HomeAssistantMediaEntity`
2. **Image Entity** (Priority 2): entity has `entity_picture` → `HomeAssistantImageEntity`
3. **Standard** (Priority 3): → `HomeAssistantEntity`

Just reference your media player in `layout.yaml` and detection is automatic:

```yaml
Layouts:
  - Position: "TopCenter"
    Items:
      - Entities: ["media_player.kitchen_mpd.attribute.media_title"]
        Title: "Now Playing"
```

When Home Assistant reports `media_content_type: music`, the formatted media view activates. Detection re-runs in real-time as playback state changes.

### Manual Override

Force a specific type regardless of attributes:

```yaml
- Type: "homeassistantmedia"
  Entities: ["media_player.spotify"]
  Title: "Spotify"
```

## Configuration

```yaml
Layouts:
  - Position: "TopCenter"
    Items:
      - Type: "homeassistantmedia"
        Entities: ["media_player.kitchen_mpd.attribute.media_title"]
        Title: "Now Playing"
        Props:
          imageSize: 80          # Album art size in pixels (default: 64)
          channelColor: "#4FC3F7"  # Light blue
          artistColor: "#81C784"   # Green
          songColor: "#cde4ff"     # Default song color
```

### Props Reference

| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `imageSize` | number | 64 | Album art size in pixels |
| `channelColor` | string | `"#4FC3F7"` | Channel name color |
| `artistColor` | string | `"#81C784"` | Artist name color |
| `songColor` | string | `Theme.valueDefault` | Song title color |
| `channelFontSize` | number | `Theme.valueSize * 0.85` | Channel font size |
| `artistFontSize` | number | `Theme.valueSize * 0.9` | Artist font size |
| `songFontSize` | number | `Theme.valueSize` | Song font size |

## Supported Media String Formats

| Input | Channel | Artist | Song |
|-------|---------|--------|------|
| `BBC Radio 1: Coldplay - Yellow` | BBC Radio 1 | Coldplay | Yellow |
| `Daft Punk - Get Lucky` | _(none)_ | Daft Punk | Get Lucky |
| `Classical Music Mix` | _(none)_ | _(none)_ | Classical Music Mix |

**Parsing rules:**
- Channel: split on `: ` (colon + space)
- Artist/Song: split on ` - ` (space + dash + space)
- Empty sections are hidden automatically

## Album Art Color Extraction

When album art is present via `entityPicture`, the component automatically derives `artistColor` and `songColor` from the artwork using pixel sampling:

1. Samples 5 strategic pixels from a 32×32 canvas render of the art
2. Quantizes each pixel to a major color family (Red, Orange, Yellow, Green, Cyan, Blue, Purple, Magenta)
3. Selects the most common color family as primary
4. Artist text uses a **lighter** shade (1.2×); song text uses a **darker** shade (1.15×)
5. Smooth color transitions animate when artwork changes

Configured `artistColor`/`songColor` props are used as fallback when no album art is available.

## Component Comparison

| Component | Use Case |
|-----------|----------|
| `homeassistant` | Standard sensor (text only) |
| `homeassistantimage` | Entity with a picture (person, camera, weather) |
| `homeassistantmedia` | Media player with formatted song info |

## QML Properties

- `entityId` — Home Assistant entity ID
- `entityTitle` — Optional title (e.g., `"Now Playing"`)
- `entityValue` — Raw media string from Home Assistant
- `entityPicture` — URL to album art (triggers color extraction when set)
- `channelColor`, `artistColor`, `songColor` — Color overrides
- `imageSize` — Album art dimensions (default: 64px)
- `parsedChannel`, `parsedArtist`, `parsedSong` — Parsed components (internal)

## Troubleshooting

**Formatted view not appearing**: Check that the media player has `media_content_type: "music"` in Home Assistant Developer Tools → States.

**Wrong colors from album art**: Enable debug mode (`--debug`) to see pixel sampling output in the console.

**Parsing not working correctly**: The component expects `: ` and ` - ` separators. Check your media player's `media_title` attribute format.
