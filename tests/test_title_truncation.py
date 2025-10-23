"""Tests for title truncation functionality."""

import pytest
from PySide6.QtCore import QObject
import sys
from pathlib import Path

# Add src directory to path
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from videopanel_qt.main import truncate_title, PlaylistInfo


class TestTitleTruncation:
    """Test suite for title truncation."""

    def test_truncate_title_short(self):
        """Test that short titles are not truncated."""
        title = "Short Title"
        result = truncate_title(title)
        assert result == title

    def test_truncate_title_exactly_ten_words(self):
        """Test that titles with exactly 10 words are not truncated."""
        title = "One Two Three Four Five Six Seven Eight Nine Ten"
        result = truncate_title(title)
        assert result == title

    def test_truncate_title_eleven_words(self):
        """Test that titles with 11 words are truncated."""
        title = "One Two Three Four Five Six Seven Eight Nine Ten Eleven"
        result = truncate_title(title)
        assert result == "One Two Three Four Five Six Seven Eight Nine Ten..."

    def test_truncate_title_many_words(self):
        """Test that titles with many words are truncated to 10."""
        title = "This is a very long title with many words that should be truncated"
        result = truncate_title(title)
        expected = "This is a very long title with many words that..."
        assert result == expected

    def test_truncate_title_empty(self):
        """Test that empty titles are handled correctly."""
        title = ""
        result = truncate_title(title)
        assert result == ""

    def test_truncate_title_none(self):
        """Test that None values are handled correctly."""
        title = None
        result = truncate_title(title)
        assert result is None

    def test_truncate_title_custom_max_words(self):
        """Test truncation with custom max_words parameter."""
        title = "One Two Three Four Five Six"
        result = truncate_title(title, max_words=3)
        assert result == "One Two Three..."

    def test_playlist_info_truncates_title(self):
        """Test that PlaylistInfo correctly truncates titles."""
        playlist_info = PlaylistInfo()
        
        # Set a long title
        long_title = "This is a very long title with many words that should be truncated"
        playlist_info.setCurrentItemTitle(long_title)
        
        # Verify it was truncated
        expected = "This is a very long title with many words that..."
        assert playlist_info.currentItemTitle == expected

    def test_playlist_info_short_title_not_truncated(self):
        """Test that PlaylistInfo doesn't truncate short titles."""
        playlist_info = PlaylistInfo()
        
        # Set a short title
        short_title = "Short Title"
        playlist_info.setCurrentItemTitle(short_title)
        
        # Verify it was not truncated
        assert playlist_info.currentItemTitle == short_title
