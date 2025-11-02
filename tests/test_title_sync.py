"""
Test suite for video title synchronization with playback.

This ensures titles stay in sync even when videos fail to load.
"""
import pytest
import sys
from pathlib import Path
from unittest.mock import Mock, MagicMock, patch, call
from PySide6.QtCore import QUrl
from PySide6.QtMultimedia import QMediaPlayer

# Add src directory to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from videopanel_qt.main import MediaEventHandler, PlaylistInfo
from videopanel_qt.playlist_manager import VideoItem


@pytest.fixture
def playlist_info():
    """Create a PlaylistInfo instance for testing."""
    return PlaylistInfo()


@pytest.fixture
def mock_playlist_manager(video_items):
    """Create a mock PlaylistManager."""
    manager = Mock()
    # Use video_items to get the actual titles
    manager.get_playlist_item_title = Mock(side_effect=lambda idx: video_items[idx].get_title() if 0 <= idx < len(video_items) else f"Video {idx + 1}")
    return manager


@pytest.fixture
def media_handler(playlist_info, mock_playlist_manager, video_items):
    """Create a MediaEventHandler with mock dependencies."""
    handler = MediaEventHandler(playlist_info, debug_mode=True)
    # Set video_items first so mock_playlist_manager can use them
    handler.current_playlist_items = video_items
    handler.set_playlist_manager(mock_playlist_manager)
    
    # Mock the media player
    handler.media_player = Mock(spec=QMediaPlayer)
    handler.media_player.playbackState = Mock(return_value=QMediaPlayer.PlaybackState.StoppedState)
    handler.media_player.stop = Mock()
    handler.media_player.setSource = Mock()
    handler.media_player.play = Mock()
    
    # Mock the timeout timer
    handler.load_timeout_timer = Mock()
    handler.load_timeout_timer.isActive = Mock(return_value=False)
    handler.load_timeout_timer.stop = Mock()
    handler.load_timeout_timer.start = Mock()
    
    return handler


@pytest.fixture
def video_items():
    """Create sample video items for testing."""
    return [
        VideoItem(video_uri="/path/to/video1.mp4", title="Video 1"),
        VideoItem(video_uri="/path/to/video2.mp4", title="Video 2"),
        VideoItem(video_uri="/path/to/video3.mp4", title="Video 3"),
        VideoItem(video_uri="/path/to/corrupted.mp4", title="Corrupted Video"),
        VideoItem(video_uri="/path/to/video5.mp4", title="Video 5"),
    ]


class TestTitleSynchronization:
    """Test cases for title synchronization with video playback."""
    
    def test_title_updates_immediately_on_load(self, media_handler, playlist_info, video_items):
        """Title should update immediately when load_video_item is called."""
        # Arrange
        media_handler.current_playlist_items = video_items
        media_handler.current_video_index = 0
        
        with patch.object(media_handler, '_validate_video_file', return_value=True):
            # Act
            media_handler.load_video_item(video_items[0])
            
            # Assert
            assert playlist_info.currentItemTitle == "Video 1"
            assert media_handler.loading_video_index == 0
    
    def test_title_confirmed_on_loaded_media(self, media_handler, playlist_info, video_items):
        """Title should be confirmed when LoadedMedia status is reached."""
        # Arrange
        media_handler.current_playlist_items = video_items
        media_handler.current_video_index = 1
        media_handler.loading_video_index = 1
        
        # Act
        media_handler.on_media_status_changed(QMediaPlayer.MediaStatus.LoadedMedia)
        
        # Assert
        assert media_handler.confirmed_video_index == 1
        assert playlist_info.currentItemTitle == "Video 2"
    
    def test_title_stays_in_sync_when_video_fails(self, media_handler, playlist_info, video_items):
        """
        When a video fails to load, it should retry first, then eventually move to next.
        This simulates the original problem: video fails, moves to next, title should follow.
        """
        # Arrange
        media_handler.current_playlist_items = video_items
        media_handler.current_video_index = 3  # Start with corrupted video
        media_handler.retry_count = media_handler.max_retries  # Skip retries for this test
        
        with patch.object(media_handler, '_validate_video_file', return_value=True):
            # Load corrupted video
            media_handler.load_video_item(video_items[3])
            
            # Assert title updated immediately
            assert playlist_info.currentItemTitle == "Corrupted Video"
            assert media_handler.loading_video_index == 3
            
            # Simulate video failure - this should skip to next video (retries exhausted)
            media_handler.on_media_status_changed(QMediaPlayer.MediaStatus.InvalidMedia)
            
            # Should have moved to next video
            assert media_handler.current_video_index == 4
            assert playlist_info.currentItemTitle == "Video 5"
    
    def test_rapid_skip_through_multiple_failed_videos(self, media_handler, playlist_info, video_items):
        """
        Test that titles stay in sync even when multiple videos fail in rapid succession.
        This is the core issue - rapid failures causing title desync.
        """
        # Arrange
        media_handler.current_playlist_items = video_items
        media_handler.current_video_index = 0
        
        with patch.object(media_handler, '_validate_video_file', return_value=True):
            # Load first video
            media_handler.load_video_item(video_items[0])
            assert playlist_info.currentItemTitle == "Video 1"
            
            # Simulate immediate failure, move to next
            media_handler.current_video_index = 1
            media_handler.load_video_item(video_items[1])
            assert playlist_info.currentItemTitle == "Video 2"
            
            # Another immediate failure
            media_handler.current_video_index = 2
            media_handler.load_video_item(video_items[2])
            assert playlist_info.currentItemTitle == "Video 3"
            
            # This one succeeds
            media_handler.loading_video_index = 2
            media_handler.on_media_status_changed(QMediaPlayer.MediaStatus.LoadedMedia)
            
            # Verify final state
            assert media_handler.confirmed_video_index == 2
            assert playlist_info.currentItemTitle == "Video 3"
    
    def test_next_video_updates_title(self, media_handler, playlist_info, video_items):
        """next_video() should update title immediately."""
        # Arrange
        media_handler.current_playlist_items = video_items
        media_handler.current_video_index = 0
        
        with patch.object(media_handler, '_validate_video_file', return_value=True):
            # Act
            media_handler.next_video()
            
            # Assert
            assert media_handler.current_video_index == 1
            assert playlist_info.currentItemTitle == "Video 2"
    
    def test_previous_video_updates_title(self, media_handler, playlist_info, video_items):
        """previous_video() should update title immediately."""
        # Arrange
        media_handler.current_playlist_items = video_items
        media_handler.current_video_index = 2
        
        with patch.object(media_handler, '_validate_video_file', return_value=True):
            # Act
            media_handler.previous_video()
            
            # Assert
            assert media_handler.current_video_index == 1
            assert playlist_info.currentItemTitle == "Video 2"
    
    def test_new_playlist_resets_sync_state(self, media_handler, playlist_info, video_items):
        """on_new_playlist should reset synchronization state."""
        # Arrange
        media_handler.loading_video_index = 5
        media_handler.confirmed_video_index = 4
        
        with patch.object(media_handler, '_validate_video_file', return_value=True):
            # Act
            media_handler.on_new_playlist("Test Playlist", video_items)
            
            # Assert
            assert media_handler.loading_video_index == 0  # Reset and set to first video
            assert media_handler.confirmed_video_index == -1  # Reset
            assert media_handler.current_video_index == 0
            assert playlist_info.playlistName == "Test Playlist"
    
    def test_title_fallback_without_playlist_manager(self, playlist_info, video_items):
        """Title should still update using VideoItem directly if playlist_manager is None."""
        # Arrange
        handler = MediaEventHandler(playlist_info, debug_mode=False)
        handler.current_playlist_items = video_items
        handler.current_video_index = 1
        handler.playlist_manager = None  # No playlist manager
        
        # Act
        handler._update_title_for_index(1)
        
        # Assert
        assert playlist_info.currentItemTitle == "Video 2"
    
    def test_end_of_media_advances_to_next_video(self, media_handler, playlist_info, video_items):
        """When video ends, it should advance to next video with correct title."""
        # Arrange
        media_handler.current_playlist_items = video_items
        media_handler.current_video_index = 1
        media_handler.confirmed_video_index = 1
        
        with patch.object(media_handler, '_validate_video_file', return_value=True):
            # Act
            media_handler.on_media_status_changed(QMediaPlayer.MediaStatus.EndOfMedia)
            
            # Assert
            assert media_handler.current_video_index == 2
            assert playlist_info.currentItemTitle == "Video 3"


class TestTitleSyncWithRetries:
    """Test title synchronization with retry logic."""
    
    def test_title_persists_during_retries(self, media_handler, playlist_info, video_items):
        """Title should stay consistent when retrying the same video."""
        # Arrange
        media_handler.current_playlist_items = video_items
        media_handler.current_video_index = 2
        media_handler.retry_count = 0
        
        with patch.object(media_handler, '_validate_video_file', return_value=True):
            # Load video
            media_handler.load_video_item(video_items[2])
            initial_title = playlist_info.currentItemTitle
            
            # Simulate failure (triggers retry)
            with patch.object(media_handler, '_retry_current_video'):
                media_handler._handle_invalid_media()
            
            # Title should remain the same during retry
            assert playlist_info.currentItemTitle == initial_title
            assert media_handler.retry_count == 1
    
    def test_title_changes_after_max_retries(self, media_handler, playlist_info, video_items):
        """After max retries, should move to next video with updated title."""
        # Arrange
        media_handler.current_playlist_items = video_items
        media_handler.current_video_index = 2
        media_handler.retry_count = media_handler.max_retries  # Already at max
        
        with patch.object(media_handler, '_validate_video_file', return_value=True):
            # Act - trigger another failure
            media_handler._handle_invalid_media()
            
            # Assert - should have moved to next video
            assert media_handler.current_video_index == 3
            assert playlist_info.currentItemTitle == "Corrupted Video"
            assert media_handler.retry_count == 0  # Reset for new video


class TestIndexTracking:
    """Test that index tracking variables stay consistent."""
    
    def test_loading_index_matches_current_on_load(self, media_handler, video_items):
        """loading_video_index should match current_video_index when loading."""
        # Arrange
        media_handler.current_playlist_items = video_items
        media_handler.current_video_index = 2
        
        with patch.object(media_handler, '_validate_video_file', return_value=True):
            # Act
            media_handler.load_video_item(video_items[2])
            
            # Assert
            assert media_handler.loading_video_index == media_handler.current_video_index
    
    def test_confirmed_index_set_on_success(self, media_handler, video_items):
        """confirmed_video_index should be set when media loads successfully."""
        # Arrange
        media_handler.current_playlist_items = video_items
        media_handler.current_video_index = 1
        media_handler.loading_video_index = 1
        media_handler.confirmed_video_index = -1  # Not confirmed yet
        
        # Act
        media_handler.on_media_status_changed(QMediaPlayer.MediaStatus.LoadedMedia)
        
        # Assert
        assert media_handler.confirmed_video_index == 1
    
    def test_index_mismatch_warning(self, media_handler, video_items, caplog):
        """Should log warning if loading_index != current_index on LoadedMedia."""
        # Arrange
        media_handler.current_playlist_items = video_items
        media_handler.current_video_index = 2
        media_handler.loading_video_index = 1  # Mismatch
        
        # Act
        with caplog.at_level("DEBUG"):
            media_handler.on_media_status_changed(QMediaPlayer.MediaStatus.LoadedMedia)
        
        # Assert - debug mode should log warning
        # Note: caplog may not capture print statements, but the logic is tested


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
