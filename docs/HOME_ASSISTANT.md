# Home Assistant Integration

VideoPanel Qt integrates with Home Assistant via WebSocket to display real-time entity data in the overlay bars.

## Configuration

Create `homeassistant.yaml` in the project root:

```yaml
URL: "http://homeassistant.local:8123"
Token: "your-long-lived-access-token"
```

## Layout Configuration

Entities are configured in `layout.yaml`:

```yaml
Layouts:
  - Position: "TopLeft"
    Items:
      - Entities: ["sensor.living_room_temperature"]
        Format: "{0:.1f} {0:unit}"
        Title: "Living Room"

  - Position: "BottomRight"
    Items:
      - Entities: ["sensor.pressure", "sensor.pressure_trend"]
        Format: "{0:.1f} {0:unit} - {1}"
        Title: "Pressure"
```

### Position Values

`TopLeft`, `TopCenter`, `TopRight`, `BottomLeft`, `BottomCenter`, `BottomRight`

### Entity Reference Formats

- **State value**: `sensor.temperature` — displays the entity's state
- **Attribute value**: `sensor.temperature.attribute.unit_of_measurement`
- **Full attribute path**: `sun.sun.attribute.next_setting`

## Display Components

The system automatically selects the display component based on entity attributes:

| Condition | Component | Behavior |
|-----------|-----------|----------|
| `media_content_type == "music"` | `HomeAssistantMediaEntity` | Formatted music display with album art |
| Entity has `entity_picture` | `HomeAssistantImageEntity` | Entity with image |
| Default | `HomeAssistantEntity` | Standard text display |

This detection is dynamic — it updates in real-time as entity states change.

### Manual Override

```yaml
Items:
  - Type: "homeassistantmedia"  # Force media entity type
    Entities: ["media_player.spotify"]
    Title: "Spotify"
```

Available types: `homeassistant`, `homeassistantimage`, `homeassistantmedia`

## Entity Types

### Standard Sensors

```yaml
- Entities: ["sensor.temperature"]
  Format: "{0:.1f}°C"
  Title: "Temperature"
```

### Combined Entities

Multiple entities in one slot display together using a format string. They do **not** rotate:

```yaml
- Entities: ["sensor.temperature", "sensor.humidity"]
  Format: "{0:.1f}°C / {1:.0f}%"
  Title: "Climate"
```

Format string placeholders:
- `{0}` — first entity value
- `{1}` — second entity value
- `{0:.1f}` — float with 1 decimal place
- `{0:unit}` — first entity's `unit_of_measurement` attribute
- `{0:friendly_name}` — first entity's friendly name
- `{0:hh:mm tt}` — time with AM/PM
- `{0:HH:mm}` — 24-hour time

With a custom title:
```yaml
- Entities: ["sensor.bedroom_temp", "sensor.bedroom_humidity"]
  Format: "{0:.1f}°C / {1}%"
  Title: "Bedroom Climate"
```

### Rotating Entities

A single-entity slot will rotate through entities if you configure multiple items at the same position (using the rotation interval). Single entity = displayed indefinitely.

### Media Player Entities

For media players playing music (`media_content_type: music`), the display automatically switches to `HomeAssistantMediaEntity`, which parses the media title and shows:

- **Channel** (light blue, `#4FC3F7`) — from `Channel: Artist - Song` format
- **Artist** (green, `#81C784`)
- **Song title** (theme value color)
- **Album art** — from `entity_picture` attribute

Supported media title formats:
- `Radio Station: Artist - Song Title`
- `Artist - Song Title`
- `Song Title`

```yaml
- Entities: ["media_player.kitchen_mpd.attribute.media_title"]
  Title: "Now Playing"
```

Customize colors and image size:
```yaml
- Type: "homeassistantmedia"
  Entities: ["media_player.spotify"]
  Title: "Spotify"
  Props:
    imageSize: 96
    channelColor: "#1DB954"
    artistColor: "#FFFFFF"
    songColor: "#B3B3B3"
```

### Entity Pictures

Entities with an `entity_picture` attribute (persons, cameras, media players) automatically use the image display component. The image (64px by default) appears to the left of the title/value text.

```yaml
- Entities: ["person.john_doe"]
  Format: "{0}"
```

Customize image size:
```yaml
- Entities: ["person.john_doe"]
  Props:
    imageSize: 80
```

The slot type switches dynamically:
- Media player starts playing → album art appears
- Media player stops → reverts to text-only
- Person entity picture updates → new picture loads automatically

## HomeAssistantEntity QML Component

The `HomeAssistantEntity` component supports these properties:

### Core Properties

| Property | Default | Description |
|----------|---------|-------------|
| `entityId` | `""` | HA entity ID |
| `entityTitle` | `""` | Display title |
| `entityValue` | `""` | Current value |
| `entityUnit` | `""` | Unit of measurement |
| `isClickable` | `true` | Enable click interaction |
| `isToggleable` | `false` | Auto-toggle on click (lights/switches) |

### Styling Properties

| Property | Default | Description |
|----------|---------|-------------|
| `backgroundColor` | `"#2E2E2E"` | Background color |
| `titleColor` | `"#FFFFFF"` | Title text color |
| `valueColor` | `"#4A9EFF"` | Value text color |
| `borderColor` | `"#555555"` | Border color |
| `borderWidth` | `1` | Border width |
| `cornerRadius` | `8` | Corner radius |
| `titleFontSize` | `14` | Title font size |
| `valueFontSize` | `18` | Value font size |
| `titleAlignment` | `"left"` | Title alignment: `"left"`, `"center"`, `"right"` |
| `valueAlignment` | `"left"` | Value alignment |
| `padding` | `12` | Internal padding |
| `spacing` | `5` | Space between title and value |

### Methods

- `updateEntity(title, value, unit)` — Manually update entity display data
- `setStyle(titleColor, valueColor, bgColor, borderColor)` — Apply custom styling
- `updateFromHA()` — Refresh data from the Home Assistant backend

### Signals

- `clicked()` — Emitted when the entity is clicked

### Entity State Styling

- **Lights/switches ON**: yellow (`#FFC107`)
- **Lights/switches OFF**: gray (`#757575`)
- **Motion detected**: red (`#F44336`), Clear: green (`#4CAF50`)
- **Door/window Open**: orange (`#FF9800`), Closed: green (`#4CAF50`)

## WebSocket Connection

The `EntityManager` connects via WebSocket and:
- Authenticates with the long-lived access token
- Subscribes to all entity state changes
- Auto-reconnects if the connection drops
- Updates `EntityData` QObject properties which trigger QML bindings

Cross-thread UI updates use `QMetaObject.invokeMethod`.

## Troubleshooting

**Entities not updating**: Check `homeassistant.yaml` URL and token. Watch for WebSocket errors in the console.

**Wrong entity_picture component**: Verify the entity actually has an `entity_picture` attribute in Home Assistant → Developer Tools → States.

**Media player not showing formatted view**: Check that `media_content_type: "music"` is present in the entity's attributes. Other content types use the standard display.

**Combined entities not working**: Ensure indices are correct (`{0}`, `{1}`), check attribute names (`{0:unit}` not `{0:units}`).
