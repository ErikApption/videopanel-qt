# Debug Color Sampling

## How to See What Colors Are Being Sampled

Run the application and watch the console output:

```bash
poetry run python src/videopanel_qt/main.py --debug
```

## Console Output Explained

When album art loads, you'll see detailed sampling information:

### Example 1: Orange Album Art
```
Sample 0 RGB: 255 150 80 Alpha: 255
  Quantized to: #FF9966
Sample 1 RGB: 245 140 75 Alpha: 255
  Quantized to: #FF9966
Sample 2 RGB: 250 145 78 Alpha: 255
  Quantized to: #FF9966
Sample 3 RGB: 248 142 76 Alpha: 255
  Quantized to: #FF9966
Sample 4 RGB: 252 148 79 Alpha: 255
  Quantized to: #FF9966
Total samples: 5 Color counts: {"#FF9966":5}
Extracted dominant color from image: #FF9966
```
✅ All 5 samples detected orange → Final color: Orange

### Example 2: Blue Album Art
```
Sample 0 RGB: 80 120 200 Alpha: 255
  Quantized to: #6699FF
Sample 1 RGB: 75 115 195 Alpha: 255
  Quantized to: #6699FF
Sample 2 RGB: 85 125 205 Alpha: 255
  Quantized to: #6699FF
Sample 3 RGB: 78 118 198 Alpha: 255
  Quantized to: #6699FF
Sample 4 RGB: 82 122 202 Alpha: 255
  Quantized to: #6699FF
Total samples: 5 Color counts: {"#6699FF":5}
Extracted dominant color from image: #6699FF
```
✅ All 5 samples detected blue → Final color: Blue

### Example 3: Mixed Colors
```
Sample 0 RGB: 200 100 80 Alpha: 255
  Quantized to: #FF6666
Sample 1 RGB: 150 180 90 Alpha: 255
  Quantized to: #CCCC66
Sample 2 RGB: 180 120 90 Alpha: 255
  Quantized to: #FF9966
Sample 3 RGB: 195 110 85 Alpha: 255
  Quantized to: #FF6666
Sample 4 RGB: 185 115 88 Alpha: 255
  Quantized to: #FF9966
Total samples: 5 Color counts: {"#FF6666":2,"#CCCC66":1,"#FF9966":2}
Extracted dominant color from image: #FF6666
```
✅ Multiple colors detected → Most common wins (Red: 2, Orange: 2, Yellow-green: 1 → Red wins by tie-breaking)

### Example 4: Dark/Low Saturation
```
Sample 0 RGB: 25 25 25 Alpha: 255
  Skipped (transparent or too dark)
Sample 1 RGB: 120 125 130 Alpha: 255
  Skipped (low saturation)
Sample 2 RGB: 30 28 27 Alpha: 255
  Skipped (transparent or too dark)
Sample 3 RGB: 115 118 120 Alpha: 255
  Skipped (low saturation)
Sample 4 RGB: 28 29 30 Alpha: 255
  Skipped (transparent or too dark)
Total samples: 0 Color counts: {}
Using fallback color: #FF6B6B
```
⚠️ All samples skipped → Fallback to hash-based color

## What Each Line Means

- **Sample N RGB: r g b Alpha: a** - Raw pixel values at sample point N
- **Quantized to: #XXXXXX** - What color family this pixel belongs to
- **Skipped (reason)** - Why this pixel was ignored
- **Total samples: N** - How many valid samples were used
- **Color counts: {...}** - How many times each color appeared
- **Extracted dominant color** - Final color that won the vote
- **Using fallback color** - No valid samples, used hash-based selection

## Troubleshooting

### Problem: Still getting wrong colors

Check the RGB values in the console:

1. **If RGB values don't match the image**: Canvas might not be drawing correctly
   - Try increasing canvas size (currently 32x32)
   - Check if image has loaded properly

2. **If RGB values look correct but quantization is wrong**:
   - The `quantizeColor()` function logic might need adjustment
   - Check the dominant channel detection

3. **If all samples are skipped**:
   - Sample points might be hitting edges/backgrounds
   - Try sampling different points or more points
   - Lower the saturation threshold (currently diff < 20)

### Quick Fixes

**Increase sample points** - Sample more areas of the image:
```javascript
var samplePoints = [
    {x: 8, y: 8}, {x: 16, y: 8}, {x: 24, y: 8},
    {x: 8, y: 16}, {x: 16, y: 16}, {x: 24, y: 16},
    {x: 8, y: 24}, {x: 16, y: 24}, {x: 24, y: 24}
];
```

**Lower saturation threshold** - Accept more colors:
```javascript
if (diff < 15) {  // Was 20
    return null;
}
```

**Increase canvas size** - Better image quality:
```javascript
width: 64   // Was 32
height: 64  // Was 32
```
