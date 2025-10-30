# Real Color Extraction Testing

## How It Works

The updated `HomeAssistantMediaEntity` component now performs **actual pixel sampling** from album artwork:

### Sampling Process

1. **Canvas Rendering**: The album art is drawn to a 32x32 pixel canvas
2. **Strategic Sampling**: 5 points are sampled:
   - Top-left quadrant (8, 8)
   - Top-right quadrant (24, 8)
   - Center (16, 16)
   - Bottom-left quadrant (8, 24)
   - Bottom-right quadrant (24, 24)

3. **Color Analysis**: Each sampled pixel's RGB values are analyzed:
   - Skips transparent pixels (alpha < 50)
   - Skips very dark pixels (likely backgrounds)
   - Quantizes to nearest color family

4. **Dominant Color**: The most common color family becomes the primary color

5. **Shade Generation**:
   - Artist text: 1.2x lighter than primary
   - Song text: 1.15x darker than primary

### Color Quantization Logic

The algorithm determines color families based on RGB channel dominance:

- **Red dominant**: Returns red, orange, or magenta depending on G and B levels
- **Green dominant**: Returns green, yellow-green, or cyan-green
- **Blue dominant**: Returns blue, purple, or cyan
- **Multiple channels high**: Returns yellow, purple/magenta, or cyan

### Example Color Detection

For an orange-dominant album art:
- Sampled RGB might be: (255, 150, 100)
- Red is dominant (255)
- Green > Blue (150 > 100)
- Result: **Orange** (#FF9966)
- Artist color: Lighter orange
- Song color: Darker orange

For a cyan/blue album art:
- Sampled RGB might be: (100, 180, 200)
- Blue is dominant (200)
- Green > Red (180 > 100)
- Result: **Cyan** (#66AACC)
- Artist color: Lighter cyan
- Song color: Darker cyan

## Testing

To test the feature:

1. **Run the application**:
   ```bash
   poetry run python src/videopanel_qt/main.py --debug
   ```

2. **Check console output**: Look for messages like:
   ```
   Extracted dominant color from image: #FF9966
   ```
   or
   ```
   Using fallback color: #FF6B6B
   ```

3. **Verify colors match the artwork**: The artist and song text colors should reflect the dominant color in the album art

4. **Test with various albums**: Try albums with different color schemes:
   - Orange/warm tones (should extract orange/red families)
   - Blue/cool tones (should extract blue/cyan families)
   - Purple artwork (should extract purple/magenta)
   - Yellow/bright (should extract yellow/amber)

## Troubleshooting

If colors don't match the artwork:

1. **Check image format**: Ensure the image is RGB (not indexed or grayscale)
2. **Debug output**: Enable debug mode to see extracted colors in console
3. **Sampling points**: The 5 sample points might miss the dominant area
4. **Background colors**: If edges are sampled and they're dark, they're skipped
5. **Fallback triggered**: If all samples are skipped, fallback uses hash-based selection

## Console Messages

You should see these in the console when debug mode is enabled:

- `Extracted dominant color from image: #FF9966` - Success! Color was sampled
- `Using fallback color: #FF6B6B` - Sampling failed, used fallback

These help you understand what color extraction is actually doing for each album.
