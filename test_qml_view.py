#!/usr/bin/env python3
"""Test what QML would see for the sun entity slot"""

import sys
from pathlib import Path
from PySide6.QtCore import QTimer, QCoreApplication
from videopanel_qt.entity_manager import EntityManager
from videopanel_qt.config_models_pydantic import LayoutConfig

def main():
    app = QCoreApplication(sys.argv)
    
    layout_path = Path("layout.yaml")
    layout_config = LayoutConfig.load_from_yaml(layout_path)
    
    em = EntityManager()
    em.load_from_layout_config(layout_config)
    
    def check_slots():
        print("\n=== Checking Bottom Left Slots (what QML sees) ===")
        
        # Get bottom slots like QML does - need to access the internal list
        bottom_slots = em._bottom_slots
        
        print(f"Number of bottom slots: {len(bottom_slots)}")
        print(f"\nSlot 0 (BottomLeft): {bottom_slots[0]}")
        
        if bottom_slots[0]:
            slot = bottom_slots[0]
            print(f"  Type: {slot.get('type')}")
            print(f"  Props: {slot.get('props')}")
            
            if slot.get('type') == 'homeassistant':
                props = slot.get('props', {})
                entity_id = props.get('entityId', '')
                print(f"\n  Entity ID from props: {entity_id}")
                print(f"  Entity Title from props: {props.get('entityTitle')}")
                print(f"  Entity Value from props: {props.get('entityValue')}")
                print(f"  Entity Icon from props: {props.get('entityIcon')}")
                
                # Try to get the entity object like QML does
                entity_obj = em.getEntityObject(entity_id)
                if entity_obj:
                    print(f"\n  Entity object found!")
                    print(f"  entityTitle property: {entity_obj.entityTitle}")
                    print(f"  entityValue property: {entity_obj.entityValue}")
                    print(f"  entityIcon property: {entity_obj.entityIcon}")
                else:
                    print(f"\n  ERROR: Entity object not found!")
        
        app.quit()
    
    # Wait for websocket to fetch data
    QTimer.singleShot(3000, check_slots)
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
