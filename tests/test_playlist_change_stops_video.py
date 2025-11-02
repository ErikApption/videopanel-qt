"""
Test that video is stopped when playlist changes.
"""

import pytest
from unittest.mock import Mock, MagicMock, patch
from src.videopanel_qt.main import MediaEventHandler, PlaylistInfo
from src.videopanel_qt.playlist_manager import VideoItem


class TestPlaylistChangeStopsVideo:
    """Test suite for verifying video stop on playlist change."""

    def test_video_stops_on_playlist_change(self):
        """Test that the current video is stopped when playlist changes."""
        # Create a PlaylistInfo object
        playlist_info = PlaylistInfo()
        
        # Create MediaEventHandler with debug mode enabled
        handler = MediaEventHandler(playlist_info, debug_mode=True)
        
        # Mock the media player
        mock_media_player = Mock()
        handler.media_player = mock_media_player
        
        # Mock the playlist manager
        mock_playlist_manager = Mock()
        mock_playlist_manager.get_playlist_item_title.return_value = "Test Video"
        handler.set_playlist_manager(mock_playlist_manager)
        
        # Create test playlist items (use URLs to avoid file validation)
        test_items = [
            VideoItem(video_uri="http://example.com/video1.mp4", title="Video 1"),
            VideoItem(video_uri="http://example.com/video2.mp4", title="Video 2"),
        ]
        
        # Call on_new_playlist which should stop the current video
        handler.on_new_playlist("Test Playlist", test_items)
        
        # Verify that stop() was called on the media player
        # Note: stop() is called twice - once in on_new_playlist() and once in load_video_item()
        # This is intentional for robust state cleanup
        assert mock_media_player.stop.call_count >= 1, "stop() should be called at least once"
        
    def test_video_stops_before_loading_new_video(self):
        """Test that video is stopped before the new video is loaded."""
        playlist_info = PlaylistInfo()
        handler = MediaEventHandler(playlist_info, debug_mode=False)
        
        # Mock the media player and track call order
        mock_media_player = Mock()
        call_order = []
        
        def track_stop():
            call_order.append('stop')
        
        def track_set_source(source):
            call_order.append('setSource')
        
        mock_media_player.stop.side_effect = track_stop
        mock_media_player.setSource.side_effect = track_set_source
        
        handler.media_player = mock_media_player
        
        # Mock playlist manager
        mock_playlist_manager = Mock()
        mock_playlist_manager.get_playlist_item_title.return_value = "Video Title"
        handler.set_playlist_manager(mock_playlist_manager)
        
        # Create test playlist (use URL to avoid file validation)
        test_items = [VideoItem(video_uri="http://example.com/video.mp4", title="New Video")]
        
        # Trigger playlist change
        handler.on_new_playlist("New Playlist", test_items)
        
        # Verify stop was called before any setSource
        # Expected order: stop (on_new_playlist), stop (load_video_item), setSource (clear), setSource (load)
        assert len(call_order) >= 2, "Should have at least 2 calls"
        assert call_order[0] == 'stop', "First call should be stop()"
        assert 'stop' in call_order[:2], "stop() should be called early in the sequence"
        
    def test_playlist_change_without_media_player(self):
        """Test that playlist change works even if media player is not set."""
        playlist_info = PlaylistInfo()
        handler = MediaEventHandler(playlist_info, debug_mode=False)
        
        # Don't set media_player (it's None)
        mock_playlist_manager = Mock()
        mock_playlist_manager.get_playlist_item_title.return_value = "Test"
        handler.set_playlist_manager(mock_playlist_manager)
        
        test_items = [VideoItem(video_uri="http://example.com/video.mp4", title="Video")]
        
        # This should not raise an exception
        handler.on_new_playlist("Test Playlist", test_items)
        
        # Verify the handler state is updated correctly
        assert handler.current_playlist_name == "Test Playlist"
        assert handler.current_video_index == 0
        assert len(handler.current_playlist_items) == 1
        
    def test_empty_playlist_still_stops_video(self):
        """Test that video is stopped even when switching to an empty playlist."""
        playlist_info = PlaylistInfo()
        handler = MediaEventHandler(playlist_info, debug_mode=False)
        
        mock_media_player = Mock()
        handler.media_player = mock_media_player
        
        mock_playlist_manager = Mock()
        handler.set_playlist_manager(mock_playlist_manager)
        
        # Switch to empty playlist
        handler.on_new_playlist("Empty Playlist", [])
        
        # Verify stop was still called
        mock_media_player.stop.assert_called_once()
        
        # Verify no video was loaded (setSource should not be called)
        mock_media_player.setSource.assert_not_called()
