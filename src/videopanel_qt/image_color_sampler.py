"""
ImageColorSampler - Python implementation for extracting dominant colors from images.

This module provides functionality to sample pixels from images and determine the 
dominant color using K-means clustering for more sophisticated color extraction.
"""

import logging
from pathlib import Path
from typing import Optional
from io import BytesIO
from urllib.parse import urlparse
from urllib.request import Request, urlopen
from PySide6.QtCore import QObject, Signal, Property, Slot
from PIL import Image as PILImage
import numpy as np
from sklearn.cluster import KMeans

logger = logging.getLogger(__name__)

# Primary color palette for fallback selection
FALLBACK_COLORS = [
    "#FF6B6B",  # Red
    "#4ECDC4",  # Cyan
    "#45B7D1",  # Blue
    "#FFA07A",  # Orange
    "#98D8C8",  # Mint
    "#F7DC6F",  # Yellow
    "#BB8FCE",  # Purple
    "#85C1E2",  # Sky Blue
    "#F8B739",  # Amber
    "#EC7063",  # Coral
]


class ImageColorSampler(QObject):
    """
    Extracts dominant color from an image using K-means clustering.
    
    This component uses scikit-learn's K-means algorithm to identify the most
    representative color in an image. It can be used to derive color schemes 
    from album art, photos, or other images.
    
    Usage:
        sampler = ImageColorSampler()
        sampler.color_extracted.connect(on_color_extracted)
        sampler.image_source = "path/to/image.jpg"
    """

    # Signals
    color_extracted = Signal(str)  # Emitted when color extraction is complete

    def __init__(self, parent: Optional[QObject] = None):
        super().__init__(parent)
        self._image_source = ""
        self._sample_size = 32
        self._enable_debug = False
        self._n_clusters = 5  # Number of clusters for K-means
        self._min_cluster_weight = 0.1  # Minimum weight threshold to consider a cluster dominant
        self._prefer_bright_primary = True  # Prefer brightest dominant color as primary

    @Property(str, notify=color_extracted)
    def image_source(self) -> str:
        """Get the current image source path."""
        return self._image_source

    @image_source.setter
    def image_source(self, value: str) -> None:
        """Set the image source and trigger color extraction."""
        normalized = value or ""
        # Store latest value for refresh() even if it matches the current one
        self._image_source = normalized
        if normalized:
            self._extract_color_from_source(normalized)

    @Property(int)
    def sample_size(self) -> int:
        """Get the canvas sample size."""
        return self._sample_size

    @sample_size.setter
    def sample_size(self, value: int) -> None:
        """Set the canvas sample size."""
        if value != self._sample_size:
            self._sample_size = max(8, value)  # Minimum 8x8

    @Property(bool)
    def enable_debug(self) -> bool:
        """Get debug mode status."""
        return self._enable_debug

    @enable_debug.setter
    def enable_debug(self, value: bool) -> None:
        """Set debug mode."""
        self._enable_debug = value

    @Property(int)
    def n_clusters(self) -> int:
        """Get the number of clusters for K-means."""
        return self._n_clusters

    @n_clusters.setter
    def n_clusters(self, value: int) -> None:
        """Set the number of clusters for K-means."""
        if value != self._n_clusters:
            self._n_clusters = max(1, value)

    @Property(float)
    def min_cluster_weight(self) -> float:
        """Minimum weight threshold to consider a cluster dominant."""
        return self._min_cluster_weight

    @min_cluster_weight.setter
    def min_cluster_weight(self, value: float) -> None:
        if value != self._min_cluster_weight:
            # Clamp between 0 and 1
            self._min_cluster_weight = max(0.0, min(1.0, float(value)))

    @Property(bool)
    def prefer_bright_primary(self) -> bool:
        """Whether to prefer the brightest dominant color as primary."""
        return self._prefer_bright_primary

    @prefer_bright_primary.setter
    def prefer_bright_primary(self, value: bool) -> None:
        self._prefer_bright_primary = bool(value)

    @Slot()
    def refresh(self) -> None:
        """Re-run color extraction for the current image source."""
        if self._image_source:
            self._extract_color_from_source(self._image_source)

    def _extract_color_from_source(self, source: str) -> None:
        """
        Extract dominant color from the given image source.

        Args:
            source: Path or URL to the image file
        """
        try:
            # Convert QUrl if necessary
            if source.startswith("file://"):
                source = source[7:]  # Remove file:// protocol
            
            # Parse URL scheme to handle http/https specially
            parsed = urlparse(source)
            is_http = parsed.scheme in ("http", "https")
            
            # If it's an HTTP/HTTPS URL, fetch bytes and open via PIL
            if is_http:
                try:
                    req = Request(source, headers={
                        "User-Agent": "videopanel-qt/1.0",
                        "Accept": "image/*,*/*;q=0.8",
                    })
                    with urlopen(req, timeout=5) as resp:
                        data = resp.read()
                    pil_image = PILImage.open(BytesIO(data))
                except Exception as e:
                    logger.warning(
                        "[ImageColorSampler] Failed to fetch image over HTTP %s: %s",
                        source,
                        str(e)
                    )
                    color = self._get_fallback_color(source)
                    self.color_extracted.emit(color)
                    return
            else:
                # Handle local files: require absolute path
                if not Path(source).is_absolute():
                    logger.warning(
                        "[ImageColorSampler] Relative path provided: %s. "
                        "Please use absolute paths or file:// URLs.",
                        source
                    )
                    color = self._get_fallback_color(source)
                    self.color_extracted.emit(color)
                    return

                # Try to load image with PIL
                try:
                    pil_image = PILImage.open(source)
                except Exception as e:
                    logger.warning(
                        "[ImageColorSampler] Failed to open image %s: %s",
                        source,
                        str(e)
                    )
                    color = self._get_fallback_color(source)
                    self.color_extracted.emit(color)
                    return

            # Resize for sampling
            pil_image.thumbnail((self._sample_size, self._sample_size), PILImage.Resampling.LANCZOS)

            # Extract dominant color using K-means
            primary_color = self._extract_dominant_color(pil_image)
            self.color_extracted.emit(primary_color)

        except Exception as e:
            logger.error(
                "[ImageColorSampler] Error extracting color from %s: %s",
                source,
                str(e)
            )
            color = self._get_fallback_color(source)
            self.color_extracted.emit(color)

    def _extract_dominant_color(self, pil_image: PILImage.Image) -> str:
        """
        Extract dominant color from a PIL Image using K-means clustering.

        Args:
            pil_image: PIL Image object

        Returns:
            Hex color string of the dominant color
        """
        # Convert to RGB if necessary
        if pil_image.mode != "RGB":
            if pil_image.mode == "RGBA":
                # Blend with white background for transparency
                rgb_image = PILImage.new("RGB", pil_image.size, (255, 255, 255))
                rgb_image.paste(pil_image, mask=pil_image.split()[3] if len(pil_image.split()) > 3 else None)
                pil_image = rgb_image
            else:
                pil_image = pil_image.convert("RGB")

        # Convert image to numpy array
        img_array = np.array(pil_image, dtype=np.uint8)
        
        # Reshape to (num_pixels, 3) for clustering
        pixels = img_array.reshape(-1, 3)

        # Apply K-means clustering to find dominant colors
        try:
            if self._enable_debug:
                logger.debug(
                    "[ImageColorSampler] Applying K-means with %d clusters on %d pixels",
                    self._n_clusters,
                    len(pixels)
                )

            kmeans = KMeans(n_clusters=self._n_clusters, random_state=42, n_init=10)
            kmeans.fit(pixels)
            
            # Get cluster labels and centers
            labels = kmeans.labels_
            centroids = kmeans.cluster_centers_.astype(np.uint8)
            
            # Calculate cluster weights (frequency of each cluster)
            unique, counts = np.unique(labels, return_counts=True)
            weights = counts / len(labels)
            
            if self._enable_debug:
                logger.debug(
                    "[ImageColorSampler] K-means centroids found:"
                )
                for i, (centroid, weight) in enumerate(zip(centroids, weights)):
                    hex_color = self._rgb_to_hex(centroid)
                    logger.debug(
                        "[ImageColorSampler]   Cluster %d: %s (weight: %.2f%%)",
                        i, hex_color, weight * 100
                    )
            
            # Choose the primary color
            if self._prefer_bright_primary:
                # Compute perceived brightness for each centroid
                brightness = np.array([self._perceived_brightness(c) for c in centroids])
                # Consider only clusters above minimum weight; if none, consider all
                candidates = np.where(weights >= self._min_cluster_weight)[0]
                if len(candidates) == 0:
                    candidates = np.arange(len(centroids))
                # Select the candidate with highest brightness
                dominant_idx = candidates[np.argmax(brightness[candidates])]
                reason = "brightest"
            else:
                # Default behavior: pick the most frequent color
                dominant_idx = np.argmax(weights)
                reason = "most frequent"

            dominant_centroid = centroids[dominant_idx]
            dominant_hex = self._rgb_to_hex(dominant_centroid)
            
            if self._enable_debug:
                logger.debug(
                    "[ImageColorSampler] Selected %s color: %s (weight: %.2f%%)",
                    reason,
                    dominant_hex,
                    weights[dominant_idx] * 100
                )
            
            return dominant_hex

        except Exception as e:
            logger.warning(
                "[ImageColorSampler] K-means clustering failed: %s. Using fallback.",
                str(e)
            )
            fallback_color = self._get_fallback_color(self._image_source)
            if self._enable_debug:
                logger.debug("[ImageColorSampler] Using fallback color: %s", fallback_color)
            return fallback_color

    @staticmethod
    def _rgb_to_hex(rgb: np.ndarray) -> str:
        """
        Convert RGB array to hex color string.

        Args:
            rgb: RGB values as numpy array or tuple

        Returns:
            Hex color string (e.g., "#FF6B6B")
        """
        if isinstance(rgb, np.ndarray):
            r, g, b = int(rgb[0]), int(rgb[1]), int(rgb[2])
        else:
            r, g, b = int(rgb[0]), int(rgb[1]), int(rgb[2])
        return f"#{r:02X}{g:02X}{b:02X}"

    @staticmethod
    def _perceived_brightness(rgb: np.ndarray) -> float:
        """Compute perceived brightness using standard coefficients.

        Returns a value in [0, 255].
        """
        if isinstance(rgb, np.ndarray):
            r, g, b = float(rgb[0]), float(rgb[1]), float(rgb[2])
        else:
            r, g, b = float(rgb[0]), float(rgb[1]), float(rgb[2])
        # ITU-R BT.601 luma approximation
        return 0.299 * r + 0.587 * g + 0.114 * b

    @staticmethod
    def _get_fallback_color(source: str) -> str:
        """
        Get a fallback color based on string hash (for consistency).

        Args:
            source: Source string to hash

        Returns:
            Hex color string from the fallback palette
        """
        hash_value = 0
        for char in source:
            hash_value = ord(char) + ((hash_value << 5) - hash_value)

        return FALLBACK_COLORS[abs(hash_value) % len(FALLBACK_COLORS)]
