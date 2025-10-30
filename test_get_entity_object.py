#!/usr/bin/env python3
"""Test if getEntityObject can find the sun entity"""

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
    
    def check_after_fetch():
        print("\n=== Testing getEntityObject ===")
        
        # Try to get the sun entity by ID
        entity_id = "sun.sun.attribute.next_setting"
        entity_obj = em.getEntityObject(entity_id)
        
        print(f"Entity ID: {entity_id}")
        print(f"Entity Object: {entity_obj}")
        
        if entity_obj:
            print(f"  Title: {entity_obj.entityTitle}")
            print(f"  Value: {entity_obj.entityValue}")
            print(f"  Icon: {entity_obj.entityIcon}")
        else:
            print("  ERROR: Entity object is NULL!")
            print("\n  Checking all entity IDs in the manager:")
            for group in em._entity_groups:
                for entity in group.all_entities():
                    print(f"    - {entity._entity_id}")
                    if "sun.sun" in entity._entity_id:
                        print(f"      ^^^ This is the sun entity we're looking for!")
                        print(f"      entityTitle property: {entity.entityTitle}")
                        print(f"      entityValue property: {entity.entityValue}")
        
        app.quit()
    
    QTimer.singleShot(3000, check_after_fetch)
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
