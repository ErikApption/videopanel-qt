"""
ImageColorSampler - Python implementation for extracting dominant colors from images.

This module provides functionality to sample pixels from images and determine the 
dominant color using K-means clustering for more sophisticated color extraction.
"""

import logging
import threading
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
        self._avoid_near_white = True
        self._near_white_threshold = 235  # RGB channel threshold for treating colors as near-white
        self._use_source_cache = True
        self._max_cache_entries = 256
        self._source_color_cache: dict[str, str] = {}
        self._cache_fallback_results = False
        self._http_timeout_seconds = 15.0
        self._async_extraction = True
        self._worker_lock = threading.Lock()
        self._worker_running = False
        self._pending_request: Optional[tuple[str, bool]] = None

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
            if self._enable_debug:
                logger.debug("[ImageColorSampler] image_source set: %s", normalized)
            self._schedule_extract(normalized, force_refresh=False)
        elif self._enable_debug:
            logger.debug("[ImageColorSampler] image_source cleared")

    @Slot()
    def refresh(self) -> None:
        """Re-run color extraction for the current image source."""
        if self._image_source:
            if self._enable_debug:
                logger.debug("[ImageColorSampler] refresh requested for: %s", self._image_source)
            self._schedule_extract(self._image_source, force_refresh=False)
        elif self._enable_debug:
            logger.debug("[ImageColorSampler] refresh requested with empty source")

    @Slot(str)
    def extract_now(self, source: str) -> None:
        """Explicitly extract color for a source, independent of property bindings."""
        normalized = source or ""
        self._image_source = normalized
        if self._enable_debug:
            logger.debug("[ImageColorSampler] extract_now called: %s", normalized)
        if normalized:
            self._schedule_extract(normalized, force_refresh=False)
        else:
            if self._enable_debug:
                logger.debug("[ImageColorSampler] extract_now ignored empty source")

    @Slot(str)
    def extract_now_force(self, source: str) -> None:
        """Force extraction for a source, bypassing source cache."""
        normalized = source or ""
        self._image_source = normalized
        if self._enable_debug:
            logger.debug("[ImageColorSampler] extract_now_force called: %s", normalized)
        if normalized:
            self._schedule_extract(normalized, force_refresh=True)

    def _schedule_extract(self, source: str, force_refresh: bool) -> None:
        if not source:
            return

        if not self._async_extraction:
            self._extract_color_from_source(source, force_refresh=force_refresh)
            return

        with self._worker_lock:
            # Coalesce rapid updates to the latest request.
            self._pending_request = (source, force_refresh)
            if self._worker_running:
                if self._enable_debug:
                    logger.debug("[ImageColorSampler] Coalesced pending request source=%s", source)
                return
            self._worker_running = True

        if self._enable_debug:
            logger.debug("[ImageColorSampler] Starting background extraction worker")

        thread = threading.Thread(target=self._worker_loop, daemon=True)
        thread.start()

    def _worker_loop(self) -> None:
        while True:
            with self._worker_lock:
                pending = self._pending_request
                self._pending_request = None

            if pending is None:
                with self._worker_lock:
                    self._worker_running = False
                if self._enable_debug:
                    logger.debug("[ImageColorSampler] Background extraction worker idle")
                return

            source, force_refresh = pending
            try:
                self._extract_color_from_source(source, force_refresh=force_refresh)
            except Exception as e:
                logger.error("[ImageColorSampler] Background extraction failed for %s: %s", source, str(e))

    def _cache_key_for_source(self, source: str) -> str:
        """Build a cache key; local files include stat metadata to detect file updates."""
        normalized = source
        if normalized.startswith("file://"):
            normalized = normalized[7:]

        parsed = urlparse(normalized)
        if parsed.scheme in ("http", "https"):
            return f"http:{normalized}"

        path = Path(normalized)
        if path.is_absolute():
            try:
                stat = path.stat()
                return f"file:{normalized}|{stat.st_mtime_ns}|{stat.st_size}"
            except OSError:
                return f"file:{normalized}|missing"

        return f"raw:{normalized}"

    def _trim_cache_if_needed(self) -> None:
        while len(self._source_color_cache) > self._max_cache_entries:
            self._source_color_cache.pop(next(iter(self._source_color_cache)))

    def _emit_color(self, source: str, cache_key: str, color: str, cacheable: bool) -> None:
        if self._use_source_cache and cacheable:
            self._source_color_cache[cache_key] = color
            self._trim_cache_if_needed()
        if self._enable_debug:
            logger.debug(
                "[ImageColorSampler] Emitting color source=%s color=%s cacheable=%s",
                source,
                color,
                cacheable,
            )
        self.color_extracted.emit(color)

    def _extract_color_from_source(self, source: str, force_refresh: bool = False) -> None:
        """
        Extract dominant color from the given image source.

        Args:
            source: Path or URL to the image file
        """
        try:
            if self._enable_debug:
                logger.debug("[ImageColorSampler] Starting extraction for source: %s", source)

            cache_key = self._cache_key_for_source(source)
            if self._use_source_cache and not force_refresh:
                cached_color = self._source_color_cache.get(cache_key)
                if cached_color:
                    if self._enable_debug:
                        logger.debug("[ImageColorSampler] Cache hit for source: %s -> %s", source, cached_color)
                    self.color_extracted.emit(cached_color)
                    return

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
                    with urlopen(req, timeout=self._http_timeout_seconds) as resp:
                        data = resp.read()
                    pil_image = PILImage.open(BytesIO(data))
                    if self._enable_debug:
                        logger.debug(
                            "[ImageColorSampler] HTTP image fetched: %s (%d bytes)",
                            source,
                            len(data),
                        )
                except Exception as e:
                    logger.warning(
                        "[ImageColorSampler] HTTP fetch failed %s: %s",
                        source,
                        str(e),
                    )
                    color = self._get_fallback_color(source)
                    self._emit_color(
                        source,
                        cache_key,
                        color,
                        cacheable=self._cache_fallback_results,
                    )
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
                    self._emit_color(
                        source,
                        cache_key,
                        color,
                        cacheable=self._cache_fallback_results,
                    )
                    return

                # Try to load image with PIL
                try:
                    pil_image = PILImage.open(source)
                    if self._enable_debug:
                        logger.debug("[ImageColorSampler] Local image opened: %s", source)
                except Exception as e:
                    logger.warning(
                        "[ImageColorSampler] Failed to open image %s: %s",
                        source,
                        str(e)
                    )
                    color = self._get_fallback_color(source)
                    self._emit_color(
                        source,
                        cache_key,
                        color,
                        cacheable=self._cache_fallback_results,
                    )
                    return

            # Resize for sampling
            pil_image.thumbnail((self._sample_size, self._sample_size), PILImage.Resampling.LANCZOS)
            if self._enable_debug:
                logger.debug(
                    "[ImageColorSampler] Image prepared mode=%s size=%sx%s sample=%d",
                    pil_image.mode,
                    pil_image.size[0],
                    pil_image.size[1],
                    self._sample_size,
                )

            # Extract dominant color using K-means
            primary_color = self._extract_dominant_color(pil_image)
            if self._enable_debug:
                logger.debug("[ImageColorSampler] Extraction complete source=%s color=%s", source, primary_color)
            self._emit_color(source, cache_key, primary_color, cacheable=True)

        except Exception as e:
            logger.error(
                "[ImageColorSampler] Error extracting color from %s: %s",
                source,
                str(e)
            )
            color = self._get_fallback_color(source)
            self._emit_color(
                source,
                cache_key,
                color,
                cacheable=self._cache_fallback_results,
            )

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

                if self._avoid_near_white:
                    filtered_candidates = np.array(
                        [i for i in candidates if not self._is_near_white(centroids[i])],
                        dtype=int
                    )
                    if len(filtered_candidates) > 0:
                        candidates = filtered_candidates
                    elif self._enable_debug:
                        logger.debug(
                            "[ImageColorSampler] All bright candidates are near-white; allowing nearest fallback"
                        )

                # Select the candidate with highest brightness
                dominant_idx = candidates[np.argmax(brightness[candidates])]
                reason = "brightest"
            else:
                # Default behavior: pick the most frequent color
                ordered = np.argsort(weights)[::-1]
                dominant_idx = ordered[0]
                if self._avoid_near_white:
                    for idx in ordered:
                        if not self._is_near_white(centroids[idx]):
                            dominant_idx = idx
                            break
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

    def _is_near_white(self, rgb: np.ndarray) -> bool:
        """Return True when all RGB channels are above configured near-white threshold."""
        if isinstance(rgb, np.ndarray):
            r, g, b = int(rgb[0]), int(rgb[1]), int(rgb[2])
        else:
            r, g, b = int(rgb[0]), int(rgb[1]), int(rgb[2])
        t = self._near_white_threshold
        return r >= t and g >= t and b >= t
