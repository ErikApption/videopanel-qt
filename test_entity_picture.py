#!/usr/bin/env python3
"""Test script to check entity_picture retrieval from Home Assistant"""

import sys
import os
import yaml
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from videopanel_qt.websocket_client import WebSocketClient

def main():
    # Load HA config manually
    config_path = Path("homeassistant.yaml")
    if not config_path.exists():
        print("Error: homeassistant.yaml not found")
        return
    
    with open(config_path, 'r') as f:
        ha_config = yaml.safe_load(f)
    
    ha_section = ha_config.get("HomeAssistant", {})
    instance_url = ha_section.get("Instance", "")
    api_key = ha_section.get("ApiKey", "")
    
    if not instance_url or not api_key:
        print("Error: InstanceURL or APIKey not found in homeassistant.yaml")
        return
    
    # Create WebSocket client
    client = WebSocketClient(
        host=instance_url,
        api_key=api_key
    )
    
    # Fetch states via REST
    print("Fetching states from Home Assistant...")
    try:
        states = client.fetch_states_rest()
        print(f"Found {len(states)} entities\n")
        
        # Look for media_player entities
        for entity_id, data in states.items():
            if entity_id.startswith("media_player."):
                attrs = data.get("attributes", {})
                entity_picture = attrs.get("entity_picture", "")
                
                if entity_picture:
                    print(f"Entity: {entity_id}")
                    print(f"  State: {data.get('state')}")
                    print(f"  entity_picture: {entity_picture}")
                    
                    # Check for media attributes
                    media_title = attrs.get("media_title", "")
                    media_artist = attrs.get("media_artist", "")
                    media_album_name = attrs.get("media_album_name", "")
                    
                    if media_title:
                        print(f"  media_title: {media_title}")
                    if media_artist:
                        print(f"  media_artist: {media_artist}")
                    if media_album_name:
                        print(f"  media_album_name: {media_album_name}")
                    print()
        
        # Specifically check the kitchen MPD player
        kitchen_mpd = states.get("media_player.kitchen_mpd")
        if kitchen_mpd:
            print("\n=== media_player.kitchen_mpd Details ===")
            print(f"State: {kitchen_mpd.get('state')}")
            attrs = kitchen_mpd.get("attributes", {})
            print(f"Attributes: {list(attrs.keys())}")
            print(f"entity_picture: {attrs.get('entity_picture', 'NOT FOUND')}")
            print(f"media_title: {attrs.get('media_title', 'NOT FOUND')}")
        else:
            print("\n=== media_player.kitchen_mpd NOT FOUND ===")
            
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
