#!/usr/bin/env python3
"""Debug script to test actual layout.yaml loading with sun entity"""

import sys
import logging
from pathlib import Path
from PySide6.QtCore import QTimer, QCoreApplication
from videopanel_qt.entity_manager import EntityManager
from videopanel_qt.config_models_pydantic import LayoutConfig

# Setup logging
logging.basicConfig(level=logging.DEBUG, format='%(levelname)s - %(name)s - %(message)s')

def main():
    app = QCoreApplication(sys.argv)
    
    # Load layout config
    layout_path = Path("layout.yaml")
    if not layout_path.exists():
        print("ERROR: layout.yaml not found")
        return
    
    print(f"\n=== Loading layout from {layout_path} ===")
    layout_config = LayoutConfig.load_from_yaml(layout_path)
    
    # Create entity manager
    em = EntityManager()
    
    # Load entities from layout
    print("\n=== Loading entities from layout config ===")
    em.load_from_layout_config(layout_config)
    
    # List all entities
    print("\n=== All entity groups ===")
    for i, group in enumerate(em._entity_groups):
        print(f"\nGroup {i}:")
        print(f"  Format: {group._format_str}")
        print(f"  Is combined: {group._is_combined}")
        print(f"  Entities:")
        for entity in group.all_entities():
            print(f"    - ID: {entity._entity_id}")
            print(f"      Title: {entity._entity_title}")
            print(f"      Value: {entity._entity_value}")
            
            # Check if this is the sun entity
            if "sun.sun" in entity._entity_id:
                print(f"      ^^^ FOUND SUN ENTITY ^^^")
                base_id, attr_path = em._split_entity_and_attribute(entity._entity_id)
                print(f"      Base ID: {base_id}")
                print(f"      Attr Path: {attr_path}")
    
    # Wait for initial websocket connection and data fetch
    def check_after_fetch():
        print("\n=== After initial fetch (checking sun entity) ===")
        for group in em._entity_groups:
            for entity in group.all_entities():
                if "sun.sun" in entity._entity_id:
                    print(f"Sun entity found:")
                    print(f"  ID: {entity._entity_id}")
                    print(f"  Title: {entity._entity_title}")
                    print(f"  Value: {entity._entity_value}")
                    print(f"  Raw value: {getattr(entity, '_raw_value', 'NOT SET')}")
                    print(f"  Attributes keys: {list(getattr(entity, '_attributes', {}).keys())}")
                    
                    # Check the slot representation
                    slot = em._slot_from_entity(group)
                    print(f"  Slot representation: {slot}")
        
        # Also check bottom left slots
        print("\n=== Bottom Left column slots ===")
        if em._columns_configured and em._bottom_columns[0]:
            print(f"Bottom Left has {len(em._bottom_columns[0])} items")
            for idx, item in enumerate(em._bottom_columns[0]):
                print(f"  Item {idx}: type={item.get('type')}")
                if item.get('type') == 'group':
                    group = item.get('group')
                    if group:
                        for entity in group.all_entities():
                            if "sun.sun" in entity._entity_id:
                                print(f"    Found sun entity in this group!")
                                print(f"    Value: {entity._entity_value}")
        
        app.quit()
    
    # Give websocket time to connect and fetch initial states
    QTimer.singleShot(3000, check_after_fetch)
    
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
