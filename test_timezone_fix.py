#!/usr/bin/env python3
"""
Test script to demonstrate the timezone fix for playlist.yaml datetime parsing.

This script shows that times in playlist.yaml are now correctly interpreted as local times
and properly converted to UTC for internal processing.
"""

import os
import sys
from datetime import datetime, timezone
from pathlib import Path

# Add the src directory to the Python path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from videopanel_qt.playlist_manager import PlaylistManager, HomeAssistantService


def test_timezone_fix():
    """Test that demonstrates the timezone fix."""
    print("Testing timezone fix for playlist.yaml datetime parsing")
    print("=" * 60)
    
    # Get the current working directory 
    base_dir = Path(__file__).parent
    
    # Create a simple test configuration
    config = {"Playlist": "playlist.yaml"}
    
    # Create HomeAssistantService (will use fallback times)
    home_assistant = HomeAssistantService()
    
    # Create PlaylistManager
    manager = PlaylistManager(config, home_assistant, str(base_dir))
    
    # Test the _parse_hour method directly
    test_date = datetime(2025, 10, 20, 0, 0, 0)  # Today's date
    
    print(f"Test input: '14:00' (2:00 PM local time)")
    print(f"System timezone: {datetime.now().astimezone().tzinfo}")
    
    # Parse a local time
    result = manager._parse_hour("14:00", "test", test_date)
    
    if result:
        print(f"Parsed result (UTC): {result}")
        print(f"Parsed result (local): {result.astimezone()}")
        print(f"UTC hour: {result.hour}")
        print(f"Local hour: {result.astimezone().hour}")
        
        # Verify the conversion is correct
        local_dt = result.astimezone()
        if local_dt.hour == 14 and local_dt.minute == 0:
            print("✅ SUCCESS: Local time correctly preserved after UTC conversion")
        else:
            print("❌ FAILURE: Local time not preserved correctly")
    else:
        print("❌ FAILURE: Failed to parse time")
    
    print("\nDemonstration:")
    print("- Input: '14:00' (intended as 2:00 PM local time)")
    print("- Before fix: Would be treated as 14:00 UTC (wrong timezone)")
    print("- After fix: Correctly treated as 14:00 local time, then converted to UTC")


if __name__ == "__main__":
    test_timezone_fix()