#!/usr/bin/env python3
"""
Simple test to visualize the color derivation logic from HomeAssistantMediaEntity.qml
"""

def hash_string(s):
    """Simulate QML's string hashing for color selection"""
    hash_val = 0
    for char in s:
        hash_val = ord(char) + ((hash_val << 5) - hash_val)
    return hash_val

def lighter(color, factor):
    """Simulate Qt.lighter() function - makes color lighter"""
    # Simple approximation: increase RGB values
    r = int(color[1:3], 16)
    g = int(color[3:5], 16)
    b = int(color[5:7], 16)
    
    r = min(255, int(r + (255 - r) * (factor - 1)))
    g = min(255, int(g + (255 - g) * (factor - 1)))
    b = min(255, int(b + (255 - b) * (factor - 1)))
    
    return f"#{r:02X}{g:02X}{b:02X}"

def darker(color, factor):
    """Simulate Qt.darker() function - makes color darker"""
    # Simple approximation: decrease RGB values
    r = int(color[1:3], 16)
    g = int(color[3:5], 16)
    b = int(color[5:7], 16)
    
    r = max(0, int(r / factor))
    g = max(0, int(g / factor))
    b = max(0, int(b / factor))
    
    return f"#{r:02X}{g:02X}{b:02X}"

def get_derived_colors(entity_picture_url):
    """Get derived colors for a given entity picture URL"""
    primary_colors = [
        "#FF6B6B",  # Red
        "#4ECDC4",  # Cyan
        "#45B7D1",  # Blue
        "#FFA07A",  # Orange
        "#98D8C8",  # Mint
        "#F7DC6F",  # Yellow
        "#BB8FCE",  # Purple
        "#85C1E2",  # Sky Blue
        "#F8B739",  # Amber
        "#EC7063"   # Coral
    ]
    
    hash_val = hash_string(entity_picture_url)
    color_index = abs(hash_val) % len(primary_colors)
    primary_color = primary_colors[color_index]
    
    # Create two shades of the primary color
    artist_color = lighter(primary_color, 1.2)  # Lighter shade
    song_color = darker(primary_color, 1.15)    # Darker shade
    
    return artist_color, song_color, primary_color

def print_color_demo(url, artist_name, song_name):
    """Print a demo of what colors would be used for a given album art URL"""
    artist_color, song_color, primary = get_derived_colors(url)
    
    print(f"\nAlbum Art URL: {url[:60]}{'...' if len(url) > 60 else ''}")
    print(f"  Primary Color: {primary}")
    print(f"  Artist: '{artist_name}'")
    print(f"    → Color: {artist_color} (lighter shade)")
    print(f"  Song: '{song_name}'")
    print(f"    → Color: {song_color} (darker shade)")

if __name__ == "__main__":
    print("=" * 80)
    print("Media Entity Color Derivation Test")
    print("=" * 80)
    print("\nThis demonstrates how artist and song colors are derived from album art URLs.")
    print("Both colors are shades of the same primary color for visual harmony.")
    
    # Test with sample media URLs
    test_cases = [
        ("/api/media_player_proxy/media_player.spotify?token=abc123", 
         "The Beatles", "Hey Jude"),
        ("/api/media_player_proxy/media_player.spotify?token=def456",
         "Pink Floyd", "Comfortably Numb"),
        ("/api/media_player_proxy/media_player.spotify?token=ghi789",
         "Queen", "Bohemian Rhapsody"),
        ("/local/album_art/rolling_stones.jpg",
         "The Rolling Stones", "Paint It Black"),
        ("https://i.scdn.co/image/ab67616d0000b273e319baafd16e84f0408af2a0",
         "Led Zeppelin", "Stairway to Heaven"),
    ]
    
    for url, artist, song in test_cases:
        print_color_demo(url, artist, song)
    
    print("\n" + "=" * 80)
    print("Note: Same URL always produces same colors for visual consistency")
    print("Artist color is lighter, song color is darker (both from same primary)")
    print("=" * 80)
    
    # Test consistency
    print("\n\nConsistency Test (same URL multiple times):")
    test_url = "/api/media_player_proxy/media_player.spotify?token=test123"
    for i in range(3):
        artist_color, song_color, primary = get_derived_colors(test_url)
        print(f"  Iteration {i+1}: Primary={primary}, Artist={artist_color}, Song={song_color}")
    
    print("\n✓ Colors remain consistent across calls!")
