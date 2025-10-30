import QtQuick

/**
 * ImageColorSampler - Extracts dominant color from an image
 * 
 * This component samples pixels from an image and determines the dominant color family.
 * It can be used to derive color schemes from album art, photos, or other images.
 * 
 * Usage:
 *   ImageColorSampler {
 *       id: sampler
 *       imageSource: "path/to/image.jpg"
 *       onColorExtracted: function(color) {
 *           console.log("Dominant color:", color)
 *       }
 *   }
 */
Canvas {
    id: root
    
    // Public properties
    property string imageSource: ""
    property int sampleSize: 32  // Canvas size for sampling (32x32 gives good performance)
    property bool enableDebug: false
    
    // Output signal - emitted when color extraction is complete
    signal colorExtracted(string primaryColor)
    
    // Internal properties
    property bool imageLoaded: false
    
    width: sampleSize
    height: sampleSize
    visible: false
    
    // Start extraction when image source changes
    onImageSourceChanged: {
        if (imageSource !== "") {
            imageLoaded = false;
            requestPaint();
        }
    }
    
    onPaint: {
        if (!imageSource || imageSource === "") {
            return;
        }
        
        var ctx = getContext("2d");
        if (!ctx) {
            console.warn("[ImageColorSampler] Failed to get 2D context");
            return;
        }
        
        // Clear canvas
        ctx.clearRect(0, 0, width, height);
        
        // Load and draw the image
        if (isImageLoaded(imageSource)) {
            if (enableDebug) {
                console.log("[ImageColorSampler] Drawing image to canvas:", imageSource);
            }
            ctx.drawImage(imageSource, 0, 0, width, height);
            
            // Extract colors after drawing
            var color = extractDominantColor(ctx);
            colorExtracted(color);
        } else {
            if (enableDebug) {
                console.log("[ImageColorSampler] Loading image:", imageSource);
            }
            loadImage(imageSource);
        }
    }
    
    // Handle when canvas loads the image
    onImageLoaded: {
        imageLoaded = true;
        requestPaint();
    }
    
    /**
     * Extract dominant color from the canvas context
     */
    function extractDominantColor(ctx) {
        // Sample multiple points from the image to find dominant color
        var samplePoints = [
            {x: width * 0.25, y: height * 0.25},  // Top-left quadrant
            {x: width * 0.75, y: height * 0.25},  // Top-right quadrant
            {x: width * 0.5, y: height * 0.5},    // Center
            {x: width * 0.25, y: height * 0.75},  // Bottom-left quadrant
            {x: width * 0.75, y: height * 0.75}   // Bottom-right quadrant
        ];
        
        var colorCounts = {};
        var totalSamples = 0;
        
        // Sample pixels at each point
        for (var i = 0; i < samplePoints.length; i++) {
            var x = Math.floor(samplePoints[i].x);
            var y = Math.floor(samplePoints[i].y);
            var imageData = ctx.getImageData(x, y, 1, 1);
            var data = imageData.data;
            
            var r = data[0];
            var g = data[1];
            var b = data[2];
            var a = data[3];
            
            if (enableDebug) {
                console.log("[ImageColorSampler] Sample", i, "RGB:", r, g, b, "Alpha:", a);
            }
            
            // Skip fully transparent or very dark pixels (likely backgrounds)
            if (a < 50 || (r < 30 && g < 30 && b < 30)) {
                if (enableDebug) {
                    console.log("[ImageColorSampler]   Skipped (transparent or too dark)");
                }
                continue;
            }
            
            // Quantize to nearest major color family for grouping
            var colorKey = quantizeColor(r, g, b);
            if (colorKey) {
                if (enableDebug) {
                    console.log("[ImageColorSampler]   Quantized to:", colorKey);
                }
                colorCounts[colorKey] = (colorCounts[colorKey] || 0) + 1;
                totalSamples++;
            } else {
                if (enableDebug) {
                    console.log("[ImageColorSampler]   Skipped (low saturation)");
                }
            }
        }
        
        if (enableDebug) {
            console.log("[ImageColorSampler] Total samples:", totalSamples, "Color counts:", JSON.stringify(colorCounts));
        }
        
        // Find the most common color
        var dominantColor = null;
        var maxCount = 0;
        for (var key in colorCounts) {
            if (colorCounts[key] > maxCount) {
                maxCount = colorCounts[key];
                dominantColor = key;
            }
        }
        
        // If we found a dominant color, use it; otherwise fall back to hash-based selection
        var primaryColor;
        if (dominantColor && totalSamples > 0) {
            primaryColor = dominantColor;
            if (enableDebug) {
                console.log("[ImageColorSampler] Extracted dominant color from image:", primaryColor);
            }
        } else {
            // Fallback to hash-based selection
            primaryColor = getFallbackColor(imageSource);
            if (enableDebug) {
                console.log("[ImageColorSampler] Using fallback color:", primaryColor);
            }
        }
        
        return primaryColor;
    }
    
    /**
     * Quantize RGB values to nearest color family
     */
    function quantizeColor(r, g, b) {
        // Calculate which channel is dominant
        var max = Math.max(r, g, b);
        var min = Math.min(r, g, b);
        var diff = max - min;
        
        // If it's grayscale or very low saturation, skip it
        if (diff < 20) {
            return null;
        }
        
        // Determine the hue category and return appropriate color
        if (r >= g && r >= b) {
            // Red-ish family (red is dominant or equal highest)
            if (g > b + 20) {
                return "#FF9966"; // Orange (red + green)
            } else if (b > g + 20) {
                return "#FF6699"; // Magenta (red + blue)
            } else {
                return "#FF6666"; // Red
            }
        } else if (g >= r && g >= b) {
            // Green-ish family (green is dominant)
            if (r > b + 20) {
                return "#CCCC66"; // Yellow-green
            } else if (b > r + 20) {
                return "#66CCAA"; // Cyan-green (teal)
            } else {
                return "#66CC66"; // Green
            }
        } else if (b >= r && b >= g) {
            // Blue-ish family (blue is dominant)
            if (r > g + 20) {
                return "#9966FF"; // Purple (blue + red)
            } else if (g > r + 20) {
                return "#66AACC"; // Cyan (blue + green)
            } else {
                return "#6699FF"; // Blue
            }
        }
        
        // Should not reach here, but fallback
        return "#999999";
    }
    
    /**
     * Get a fallback color based on string hash (for consistency)
     */
    function getFallbackColor(source) {
        var primaryColors = [
            "#FF6B6B", // Red
            "#4ECDC4", // Cyan
            "#45B7D1", // Blue
            "#FFA07A", // Orange
            "#98D8C8", // Mint
            "#F7DC6F", // Yellow
            "#BB8FCE", // Purple
            "#85C1E2", // Sky Blue
            "#F8B739", // Amber
            "#EC7063"  // Coral
        ];
        
        var hash = 0;
        for (var i = 0; i < source.length; i++) {
            hash = source.charCodeAt(i) + ((hash << 5) - hash);
        }
        
        return primaryColors[Math.abs(hash) % primaryColors.length];
    }
}
