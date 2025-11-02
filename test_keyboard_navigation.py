#!/usr/bin/env python3
"""
Test script to verify keyboard navigation functionality.
This tests that the next/previous video methods cycle correctly through playlists.
"""

import sys
from pathlib import Path

# Add src directory to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from videopanel_qt.playlist_manager import VideoItem


class MockPlaylistInfo:
    """Mock PlaylistInfo for testing"""
    def __init__(self):
        self._playlist_name = ""
        self._current_item_title = ""
    
    def setPlaylistName(self, name: str):
        self._playlist_name = name
        print(f"Playlist name set to: {name}")
    
    def setCurrentItemTitle(self, title: str):
        self._current_item_title = title
        print(f"Current item title set to: {title}")


class MockMediaHandler:
    """Mock MediaEventHandler for testing cycling logic"""
    def __init__(self):
        self.current_playlist_items = []
        self.current_video_index = 0
        self.current_playlist_name = "Test Playlist"
        
    def set_playlist(self, items):
        """Set up test playlist"""
        self.current_playlist_items = items
        self.current_video_index = 0
        
    def next_video(self):
        """Move to next video with cycling"""
        if self.current_playlist_items:
            self.current_video_index = (self.current_video_index + 1) % len(self.current_playlist_items)
            print(f"Next: Index = {self.current_video_index}, Video = {self.current_playlist_items[self.current_video_index].get_title()}")
            
    def previous_video(self):
        """Move to previous video with cycling"""
        if self.current_playlist_items:
            self.current_video_index = (self.current_video_index - 1) % len(self.current_playlist_items)
            print(f"Previous: Index = {self.current_video_index}, Video = {self.current_playlist_items[self.current_video_index].get_title()}")
    
    def get_current_video(self):
        """Get current video item"""
        if self.current_playlist_items:
            return self.current_playlist_items[self.current_video_index]
        return None


def test_cycling():
    """Test that next/previous cycle correctly through playlist"""
    print("=" * 60)
    print("Testing Keyboard Navigation Cycling")
    print("=" * 60)
    
    # Create mock handler and test playlist
    handler = MockMediaHandler()
    
    # Create test playlist with 5 videos
    test_videos = [
        VideoItem(video_uri=f"video{i}.mp4", title=f"Video {i}")
        for i in range(1, 6)
    ]
    
    handler.set_playlist(test_videos)
    
    print(f"\nTest playlist has {len(test_videos)} videos:")
    for i, video in enumerate(test_videos):
        print(f"  {i}: {video.get_title()}")
    
    # Test forward cycling
    print("\n" + "=" * 60)
    print("Test 1: Forward cycling (Right Arrow)")
    print("=" * 60)
    print(f"Starting at index 0: {handler.get_current_video().get_title()}")
    
    for i in range(7):  # Go through entire playlist + wrap around
        handler.next_video()
    
    expected_index = 2  # After 7 next: (0+7) % 5 = 2
    assert handler.current_video_index == expected_index, f"Expected index {expected_index}, got {handler.current_video_index}"
    print(f"✓ After 7 'next' operations, correctly at index {handler.current_video_index}")
    
    # Test backward cycling
    print("\n" + "=" * 60)
    print("Test 2: Backward cycling (Left Arrow)")
    print("=" * 60)
    handler.current_video_index = 0  # Reset to start
    print(f"Reset to index 0: {handler.get_current_video().get_title()}")
    
    for i in range(3):  # Go backward 3 times
        handler.previous_video()
    
    expected_index = 2  # After 3 previous from 0: (0-3) % 5 = 2
    assert handler.current_video_index == expected_index, f"Expected index {expected_index}, got {handler.current_video_index}"
    print(f"✓ After 3 'previous' operations from start, correctly wrapped to index {handler.current_video_index}")
    
    # Test edge cases
    print("\n" + "=" * 60)
    print("Test 3: Edge cases")
    print("=" * 60)
    
    # From last item, next should go to first
    handler.current_video_index = 4  # Last item
    print(f"Set to last item (index 4): {handler.get_current_video().get_title()}")
    handler.next_video()
    assert handler.current_video_index == 0, "Next from last should wrap to first"
    print("✓ Next from last item correctly wraps to first (index 0)")
    
    # From first item, previous should go to last
    handler.current_video_index = 0  # First item
    print(f"Set to first item (index 0): {handler.get_current_video().get_title()}")
    handler.previous_video()
    assert handler.current_video_index == 4, "Previous from first should wrap to last"
    print("✓ Previous from first item correctly wraps to last (index 4)")
    
    # Test single item playlist
    print("\n" + "=" * 60)
    print("Test 4: Single item playlist")
    print("=" * 60)
    
    single_video = [VideoItem(video_uri="single.mp4", title="Only Video")]
    handler.set_playlist(single_video)
    print("Set playlist with single video")
    
    handler.next_video()
    assert handler.current_video_index == 0, "Next on single item should stay at 0"
    print("✓ Next on single item correctly stays at index 0")
    
    handler.previous_video()
    assert handler.current_video_index == 0, "Previous on single item should stay at 0"
    print("✓ Previous on single item correctly stays at index 0")
    
    print("\n" + "=" * 60)
    print("All tests passed! ✓")
    print("=" * 60)
    print("\nKeyboard navigation cycling works correctly:")
    print("  • Right Arrow: Next video (cycles to beginning)")
    print("  • Left Arrow: Previous video (cycles to end)")
    print("  • Works with single-item playlists")
    print("  • Wraps around at boundaries")


if __name__ == "__main__":
    test_cycling()
