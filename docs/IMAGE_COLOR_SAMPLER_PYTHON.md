# ImageColorSampler Python Implementation

## Overview

The `ImageColorSampler` has been replaced from a QML Canvas-based implementation to a Python-backed QObject implementation using **K-means clustering** (scikit-learn) for sophisticated color extraction. This provides superior color accuracy, easier maintenance, and more robust error handling.

## Architecture

### Files Changed

1. **New Python Module**: `src/videopanel_qt/image_color_sampler.py`
   - Implements the core `ImageColorSampler` QObject class
   - Uses scikit-learn's KMeans for color palette extraction
   - Handles image loading, clustering, and color selection
   - Exposes signals and properties to QML via PySide6

2. **Updated QML Component**: `src/videopanel_qt/qml/Main/ImageColorSampler.qml`
   - Now a thin wrapper around the Python implementation
   - Maintains the same public API (properties and signals)
   - Forwards QML property changes to Python and emits color extraction signals

3. **Integration Updates**:
   - `src/videopanel_qt/entity_manager.py`: Imports and registers `ImageColorSampler` with QML
   - `src/videopanel_qt/main.py`: Imports `ImageColorSampler` for availability
   - `src/videopanel_qt/__init__.py`: Exports `ImageColorSampler` in package public API
   - `pyproject.toml`: Added Pillow and scikit-learn dependencies

## Public API

The component maintains backward compatibility with the original QML-based implementation:

### Properties

- `imageSource: string` - Path to the image file (supports both file paths and file:// URLs)
- `sampleSize: int` - Canvas sample size in pixels (default: 32)
- `enableDebug: bool` - Enable debug logging output (default: false)
- `n_clusters: int` - Number of clusters for K-means (default: 5)

### Signals

- `colorExtracted(string primaryColor)` - Emitted when color extraction completes with the dominant color hex string

### Usage Example

QML:
```qml
ImageColorSampler {
    id: sampler
    imageSource: "file:///path/to/image.jpg"
    n_clusters: 5          // Extract 5 dominant colors and pick the most frequent
    enableDebug: false
    
    onColorExtracted: function(color) {
        console.log("Dominant color:", color)
        // Use color for theming
    }
}
```

## Implementation Details

### Color Extraction Algorithm (K-means Clustering)

1. **Image Loading**: Uses PIL to load the image file (supports JPEG, PNG, GIF, etc.)

2. **Color Space Conversion**: Converts image to RGB (handles RGBA, grayscale, etc. automatically)

3. **Pixel Reshaping**: Flattens the image into a list of RGB pixel values

4. **K-means Clustering**: 
   - Applies scikit-learn's KMeans algorithm with configurable cluster count
   - Default: 5 clusters (finds 5 representative colors)
   - Algorithm: Uses k-means++ initialization for reproducibility

5. **Cluster Analysis**:
   - Calculates the weight (frequency) of each cluster
   - Identifies which colors appear most frequently in the image
   - Selects the cluster centroid with highest weight as the dominant color

6. **Color Selection**: 
   - Returns the hex value of the most frequent color cluster
   - Fallback: Uses hash-based deterministic color if clustering fails

### Performance Improvements

- **Intelligent clustering**: K-means finds natural color groupings rather than hard-coded quantization
- **Weighted selection**: Prefers colors that appear frequently in the image
- **Efficient sampling**: Only works with a 32x32 resized copy by default
- **Error resilience**: Graceful fallback on any clustering failure

### Advantages over Simple Quantization

1. **Better color accuracy**: K-means discovers actual representative colors in the image
2. **Perceptually meaningful**: Clusters similar colors together naturally
3. **Adaptive**: Works well with any image type without hard-coded rules
4. **Configurable**: `n_clusters` parameter lets you extract multiple colors if needed
5. **Weighted**: Prefers colors that appear more frequently in the image

## Dependencies

The new implementation requires:
- **Pillow** (PIL): For image loading and conversion
- **scikit-learn**: For K-means clustering
  - Both automatically installed via `pyproject.toml`
  - Install with: `pip install Pillow scikit-learn` or `poetry install`

## Thread Safety

The `ImageColorSampler` processes images synchronously. For performance-critical applications with many images, consider:
- Offloading to a separate thread
- Using Qt's thread pool
- Pre-caching sampled colors

## Debugging

Enable debug output to see detailed K-means clustering information:

```qml
ImageColorSampler {
    enableDebug: true  // Enables detailed logging
    n_clusters: 5      // Extract 5 colors for analysis
    // ... other properties
}
```

Debug output shows:
- Number of pixels processed
- All cluster centroids (RGB values)
- Weight (frequency) of each cluster as percentage
- Selected dominant color and its weight
- Any errors encountered

Example output:
```
[ImageColorSampler] Applying K-means with 5 clusters on 1024 pixels
[ImageColorSampler] K-means centroids found:
[ImageColorSampler]   Cluster 0: #FF6B6B (weight: 35.20%)
[ImageColorSampler]   Cluster 1: #4ECDC4 (weight: 28.10%)
[ImageColorSampler]   Cluster 2: #45B7D1 (weight: 18.75%)
[ImageColorSampler]   Cluster 3: #FFA07A (weight: 12.50%)
[ImageColorSampler]   Cluster 4: #98D8C8 (weight: 5.45%)
[ImageColorSampler] Selected dominant color: #FF6B6B (weight: 35.20%)
```

## Customization

### Adjusting Cluster Count

More clusters = More detailed color analysis:
```qml
ImageColorSampler {
    n_clusters: 3   // Fewer, more general colors
}

ImageColorSampler {
    n_clusters: 10  // More detailed color palette
}
```

### Combining Multiple Dominant Colors

You can modify the code to return multiple colors from the clustering:
```python
# In ImageColorSampler._extract_dominant_color():
# Return top 3 colors instead of just the most frequent one
top_3_indices = np.argsort(weights)[-3:]
```

## Future Enhancements

Potential improvements:
- Asynchronous image processing for responsive UI
- Color space analysis (LAB, HSL) for perceptual uniformity
- Multi-color palette extraction (not just dominant)
- Caching of sampled colors by image path
- Weighted clustering (center pixels more important)
- Custom color space selection

---

## Debug Output

Enable debug mode to see what colors are being sampled:

```bash
poetry run python src/videopanel_qt/main.py --debug
```

Or enable at runtime:
```qml
Theme.colorSampler.enableDebug = true
```

### Console Output Examples

**Orange album art (all samples agree):**
```
Sample 0 RGB: 255 150 80 Alpha: 255  Quantized to: #FF9966
Sample 1 RGB: 245 140 75 Alpha: 255  Quantized to: #FF9966
...
Total samples: 5  Color counts: {"#FF9966":5}
Extracted dominant color from image: #FF9966
```

**Mixed colors (most common wins):**
```
Sample 0 RGB: 200 100 80 Alpha: 255  Quantized to: #FF6666
Sample 1 RGB: 150 180 90 Alpha: 255  Quantized to: #CCCC66
Sample 2 RGB: 180 120 90 Alpha: 255  Quantized to: #FF9966
Sample 3 RGB: 195 110 85 Alpha: 255  Quantized to: #FF6666
Sample 4 RGB: 185 115 88 Alpha: 255  Quantized to: #FF9966
Total samples: 5  Color counts: {"#FF6666":2,"#CCCC66":1,"#FF9966":2}
Extracted dominant color from image: #FF6666
```

**Dark/unsaturated image (fallback):**
```
Sample 0 RGB: 25 25 25 Alpha: 255    Skipped (transparent or too dark)
Sample 1 RGB: 120 125 130 Alpha: 255 Skipped (low saturation)
...
Total samples: 0  Color counts: {}
Using fallback color: #FF6B6B
```

### Interpreting Output

- **Sample N RGB / Quantized to**: pixel value mapped to nearest color family
- **Skipped**: pixel ignored (too dark, transparent, or low saturation)
- **Total samples**: valid samples counted
- **Color counts**: votes per color family
- **Extracted / Using fallback**: final selected color

If colors don't match the image, check that the RGB values in the console match expectations. Unexpected values suggest the canvas isn't rendering correctly — try increasing `sampleSize`.
