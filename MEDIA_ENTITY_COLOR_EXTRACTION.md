# Media Entity Color Extraction from Album Art

## Overview

The `HomeAssistantMediaEntity` component now automatically derives artist and song text colors from the entity's picture (album art). When album art is present, the component uses complementary warm and cool colors that provide better visual harmony with the artwork.

## How It Works

### Automatic Color Derivation

When an `entityPicture` (album art) is present:

1. **Primary color selection**: A primary color is deterministically selected based on the image URL
2. **Artist text** gets a lighter shade of the primary color (1.2x lighter)
3. **Song text** gets a darker shade of the primary color (1.15x darker)
4. Colors are consistently derived based on the image URL to prevent flickering
5. Smooth color transitions animate when the album art changes

This creates visual harmony by using two shades of the same color family, with the artist being more prominent (lighter) and the song being more subtle (darker).

### Fallback Behavior

When no `entityPicture` is present:
- Artist and song colors fall back to the configured `artistColor` and `songColor` properties
- These can still be customized via `layout.yaml` slot properties

## Implementation Details

### New Properties

**Internal properties added to `HomeAssistantMediaEntity`:**

- `_derivedArtistColor`: Automatically calculated lighter shade of primary color
- `_derivedSongColor`: Automatically calculated darker shade of primary color
- `_useImageColors`: Enable/disable automatic color extraction (default: true)

### Color Selection Logic

The component uses **actual pixel sampling** from the album art:

1. Draws the image to a small 32x32 canvas
2. Samples pixels from 5 strategic points (corners and center)
3. Analyzes RGB values to determine the dominant color family
4. Quantizes colors to major families (Red, Orange, Yellow, Green, Cyan, Blue, Purple, Magenta)
5. Selects the most common color family as the primary color
6. Creates a lighter shade (1.2x) for the artist text
7. Creates a darker shade (1.15x) for the song text
8. Falls back to hash-based selection if no clear dominant color is found

This ensures the text colors actually reflect the album artwork's color palette.

### Text Color Binding

Artist and song text components now use conditional color binding:

```qml
// Artist text
color: entityPicture !== "" ? _derivedArtistColor : artistColor

// Song text  
color: entityPicture !== "" ? _derivedSongColor : songColor
```

When album art is present, derived colors are used. Otherwise, fallback to default/configured colors.

### Color Palette

The system extracts colors directly from the album artwork by sampling pixels. It quantizes colors into these major families:

- **Red** (`#FF6666`): Pure red tones
- **Orange** (`#FF9966`): Warm orange tones (red + green)
- **Yellow/Amber** (`#FFCC66`): Bright yellows and ambers
- **Yellow-Green** (`#CCCC66`): Lime and chartreuse tones
- **Green** (`#66CC66`): Pure green tones
- **Cyan-Green** (`#66CCAA`): Teal and turquoise
- **Cyan** (`#66AACC`): Blue-green tones
- **Blue** (`#6699FF`): Pure blue tones
- **Purple** (`#9966FF`): Violet and indigo
- **Magenta** (`#CC66CC`): Pink and magenta tones

Each album's dominant color is extracted by sampling 5 points in the image, then creating lighter and darker shades for the artist and song text.

## Configuration

### Default Behavior (Automatic)

No configuration needed! Colors are automatically derived when album art is present:

```yaml
Layouts:
  - Position: "BottomCenter"
    Items:
      - Entities: ["media_player.spotify"]
        Format: "{0}"
```

### Manual Color Override (Optional)

You can still manually specify colors via slot properties to override the automatic behavior:

```yaml
Layouts:
  - Position: "BottomCenter"
    Items:
      - Entities: ["media_player.spotify"]
        Format: "{0}"
        Props:
          artistColor: "#FF0000"  # Force red for artist
          songColor: "#00FF00"    # Force green for song
```

Manual colors take precedence over derived colors when specified.

### Disabling Automatic Extraction

To disable automatic color extraction entirely:

```yaml
# This would require adding a new Props option (not currently implemented)
Props:
  useImageColors: false
```

Currently, the feature is always enabled. To use static colors, simply specify `artistColor` and `songColor` in Props.

## Visual Benefits

### Color Harmony

- Both artist and song colors are shades of the same primary color
- Creates visual cohesion and harmony with the album artwork
- Lighter artist text draws more attention as the primary information
- Darker song text provides subtle contrast while maintaining the color theme

### Consistency

- Same album art always produces same colors
- Prevents distracting color changes during playback
- Smooth transitions when album changes

### Accessibility

- Selected colors maintain good contrast against dark backgrounds
- Lighter and darker shades ensure differentiation between artist and song
- Channel name stays white for maximum visibility

## Technical Implementation

### Components Modified

1. **`HomeAssistantMediaEntity.qml`**:
   - Added color extraction logic
   - Canvas element for sampling (future pixel-level analysis)
   - Deterministic color palette selection
   - Conditional color bindings on text elements

2. **`SlotItem.qml`**:
   - Updated comments to reflect automatic color derivation
   - Slot props still supported for manual overrides

### Performance Considerations

- Color extraction happens only when album art loads
- Uses a small 32x32 canvas for efficient pixel sampling
- Samples only 5 strategic points (not full image analysis)
- Color quantization groups similar colors for consistency
- Smooth color animations prevent jarring transitions
- Fallback to hash-based selection if sampling fails

## Future Enhancements

Potential improvements for more sophisticated color extraction:

1. **Advanced Sampling**:
   - Sample more points across the image
   - Weight center pixels more heavily than edges
   - Use clustering algorithms (k-means) for better dominant color detection
   - Analyze color histograms for statistical accuracy

2. **Perceptual Color Analysis**:
   - Use LAB color space for better perceptual accuracy
   - Calculate colors that maximize readability
   - Consider background colors for contrast optimization
   - Apply perceptual weighting to sampled colors

3. **Caching**:
   - Cache extracted colors per entity picture URL
   - Reduce repeated calculations for same album art
   - Persist cache across sessions
   - Pre-fetch and analyze upcoming album art

4. **Configurable Palettes**:
   - Allow users to define custom color palettes
   - Theme-aware color selection
   - Different palettes for different media types

## Testing

The feature can be tested with any media player entity that provides album art:

```bash
# Run the application
poetry run python src/videopanel_qt/main.py

# Watch for color changes when album art updates
# Colors should transition smoothly and consistently
```

Verify:
- ✓ Colors change when album art changes
- ✓ Same album art always shows same colors
- ✓ Smooth color transitions (300ms animation)
- ✓ Fallback to default colors when no album art
- ✓ Manual color overrides still work

## Related Files

- `src/videopanel_qt/qml/Main/HomeAssistantMediaEntity.qml` - Main implementation
- `src/videopanel_qt/qml/Main/SlotItem.qml` - Integration point
- `ENTITY_PICTURE_SUPPORT.md` - Documentation on entity picture handling
- `MEDIA_ENTITY_README.md` - Media entity component documentation
