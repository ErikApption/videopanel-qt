#!/usr/bin/env python3
"""
Example demonstrating how to use the PlaylistManager in the VideoPanel Qt application.
"""

import asyncio
import logging
import sys
from pathlib import Path
from datetime import datetime

# Add the src directory to the path for imports
sys.path.insert(0, str(Path(__file__).parent / "src"))

from videopanel_qt.playlist_manager import PlaylistManager, VideoItem, HomeAssistantService
from videopanel_qt.config_models_pydantic import ConfigLoader


def setup_logging():
    """Set up logging configuration."""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler('playlist_manager.log')
        ]
    )


async def main():
    """Main function demonstrating PlaylistManager usage."""
    setup_logging()
    logger = logging.getLogger(__name__)
    
    print("VideoPanel Qt - PlaylistManager Example")
    print("=" * 50)
    
    try:
        # Load application configuration
        config_loader = ConfigLoader()
        app_settings, layout_config = config_loader.load_all()
        
        print(f"✅ Configuration loaded successfully")
        print(f"   Home Assistant: {app_settings.home_assistant.instance}")
        
        # Create configuration dictionary for PlaylistManager
        playlist_config = {
            "Playlist": "playlist.json"  # This file was created above
        }
        
        # Initialize Home Assistant service
        home_assistant_service = HomeAssistantService()
        
        # Initialize PlaylistManager
        playlist_manager = PlaylistManager(
            configuration=playlist_config,
            home_assistant_service=home_assistant_service,
            base_directory="."
        )
        
        # Set up callback for when playlists change
        def on_new_playlist(items: list[VideoItem]) -> None:
            """Callback when a new playlist becomes active."""
            print(f"\n🎵 New playlist activated with {len(items)} items:")
            for i, item in enumerate(items, 1):
                print(f"   {i}. {item.get_title()}")
                if item.is_file():
                    file_path = Path(item.local_path or item.video_uri)
                    exists = "✅" if file_path.exists() else "❌"
                    print(f"      File: {file_path} {exists}")
                else:
                    print(f"      URL: {item.video_uri}")
        
        playlist_manager.on_new_playlist(on_new_playlist)
        
        # Initialize the playlist manager
        print("\n📁 Initializing PlaylistManager...")
        await playlist_manager.initialize()
        print("✅ PlaylistManager initialized successfully!")
        
        # Display current playlist information
        print(f"\n📊 Playlist Information:")
        print(f"   Playlist file: {playlist_manager.get_playlist_path()}")
        
        if playlist_manager.playlist_schedule_prop:
            template_count = len(playlist_manager.playlist_schedule_prop.template)
            schedule_count = len(playlist_manager.playlist_schedule_prop.schedule)
            print(f"   Template playlists: {template_count}")
            print(f"   Scheduled playlists: {schedule_count}")
            
            # Show template playlists
            print(f"\n📋 Template Playlists:")
            for i, playlist in enumerate(playlist_manager.playlist_schedule_prop.template, 1):
                print(f"   {i}. {playlist.name}")
                print(f"      Start time: {playlist.start_time}")
                if playlist.not_before:
                    print(f"      Not before: {playlist.not_before}")
                if playlist.not_after:
                    print(f"      Not after: {playlist.not_after}")
                print(f"      Video items: {len(playlist.video_items)}")
            
            # Show calculated schedule
            print(f"\n📅 Calculated Schedule:")
            current_time = datetime.now()
            for i, playlist in enumerate(playlist_manager.playlist_schedule_prop.schedule, 1):
                status = "🟢 CURRENT" if playlist == playlist_manager.current_playlist else "⏳"
                start_time = playlist.actual_start_time.strftime("%Y-%m-%d %H:%M:%S") if playlist.actual_start_time else "Unknown"
                print(f"   {i}. {playlist.name} - {start_time} {status}")
        
        # Get current playlist items
        current_items = playlist_manager.get_current_playlist_items()
        if current_items:
            print(f"\n🎬 Current Playlist Items (shuffled):")
            for i in range(len(current_items)):
                title = playlist_manager.get_playlist_item_title(i)
                print(f"   {i}. {title}")
        else:
            print("\n❌ No current playlist items available")
        
        print(f"\n✨ PlaylistManager demo completed successfully!")
        
        # Keep the program running for a bit to see timer behavior
        print(f"\n⏱️  Waiting 10 seconds to demonstrate timer behavior...")
        await asyncio.sleep(10)
        
    except Exception as e:
        logger.error(f"Error in PlaylistManager demo: {e}")
        print(f"❌ Error: {e}")
        return 1
    
    return 0


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
