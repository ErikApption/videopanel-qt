#!/usr/bin/env python3
"""
Example script demonstrating how to use the configuration models.
"""

from src.videopanel_qt.config_models import ConfigLoader, AppSettings, LayoutConfig


def main():
    """Main function to demonstrate config loading."""
    # Initialize the config loader
    loader = ConfigLoader()
    
    print("Loading configuration files...")
    
    try:
        # Load app settings
        app_settings = loader.load_app_settings()
        print(f"✅ App settings loaded successfully")
        print(f"   Home Assistant: {app_settings.home_assistant.instance}")
        print(f"   API Key: {'*' * 20} (hidden)")
        
        # Load layout config
        layout_config = loader.load_layout_config()
        print(f"✅ Layout config loaded successfully")
        print(f"   Timer interval: {layout_config.layout_timer_seconds} seconds")
        print(f"   URL rotation entries: {len(layout_config.url_rotation)}")
        
        # Print URL rotation details
        for i, url_item in enumerate(layout_config.url_rotation):
            if url_item.url:
                print(f"   URL {i+1}: {url_item.url[:50]}... ({url_item.duration_seconds}s)")
            else:
                print(f"   URL {i+1}: No URL ({url_item.duration_seconds}s)")
        
        # Print layout positions
        print(f"   Layout positions: {len(layout_config.layouts)}")
        for layout in layout_config.layouts:
            item_count = len(layout.items)
            text_size_info = f" (text size: {layout.text_size})" if layout.text_size else ""
            print(f"     {layout.position}: {item_count} items{text_size_info}")
            
            # Show details of each item
            for j, item in enumerate(layout.items):
                if item.entities:
                    entities_str = ", ".join(item.entities)
                    print(f"       Item {j+1}: Entities [{entities_str}]")
                    if item.format:
                        print(f"                Format: {item.format}")
                elif item.item_provider:
                    print(f"       Item {j+1}: Provider [{item.item_provider}]")
        
        print("\n🎉 All configurations loaded successfully!")
        
    except FileNotFoundError as e:
        print(f"❌ Configuration file not found: {e}")
    except Exception as e:
        print(f"❌ Error loading configuration: {e}")


if __name__ == "__main__":
    main()
