#!/usr/bin/env python3
"""
Test script to verify D-Bus power management inhibition functionality.
This script will test the ScreenSaverManager's D-Bus capabilities.
"""

import sys
import os
import logging
import time

# Add the src directory to the path so we can import our modules
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from PySide6.QtGui import QGuiApplication
from src.videopanel_qt.main import ScreenSaverManager

def test_dbus_inhibition():
    """Test the D-Bus power management inhibition functionality"""
    
    # Set up logging
    logging.basicConfig(
        level=logging.DEBUG,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    print("Testing D-Bus Power Management Inhibition")
    print("=" * 50)
    
    # Create a minimal Qt application
    app = QGuiApplication(sys.argv)
    
    # Create the screen saver manager
    screen_saver_manager = ScreenSaverManager(app)
    
    print(f"D-Bus available: {screen_saver_manager.dbus_available}")
    
    if not screen_saver_manager.dbus_available:
        print("WARNING: D-Bus is not available. This may be expected in some environments.")
        print("The system will fall back to legacy methods.")
    
    print("\n1. Testing power management inhibition...")
    screen_saver_manager.prevent_screen_saver(True)
    
    if screen_saver_manager.screen_saver_disabled:
        print("✓ Screen saver prevention activated successfully")
        print(f"  Active inhibition cookies: {len(screen_saver_manager.inhibit_cookies)}")
        for service in screen_saver_manager.inhibit_cookies.keys():
            print(f"    - {service}")
    else:
        print("✗ Failed to activate screen saver prevention")
    
    print("\n2. Waiting 5 seconds to test inhibition...")
    time.sleep(5)
    
    print("\n3. Testing power management restoration...")
    screen_saver_manager.prevent_screen_saver(False)
    
    if not screen_saver_manager.screen_saver_disabled:
        print("✓ Screen saver prevention deactivated successfully")
        print(f"  Remaining inhibition cookies: {len(screen_saver_manager.inhibit_cookies)}")
    else:
        print("✗ Failed to deactivate screen saver prevention")
    
    print("\n4. Testing cleanup method...")
    screen_saver_manager.prevent_screen_saver(True)  # Enable again
    screen_saver_manager.cleanup()  # Test cleanup
    
    if not screen_saver_manager.screen_saver_disabled:
        print("✓ Cleanup method works correctly")
    else:
        print("✗ Cleanup method failed")
    
    print("\nTest completed!")
    
    # Don't run the Qt event loop for this test
    return 0

def check_dbus_services():
    """Check which D-Bus services are available for power management"""
    print("\nChecking available D-Bus services...")
    print("=" * 40)
    
    try:
        import dbus
        bus = dbus.SessionBus()
        
        services_to_check = [
            'org.freedesktop.ScreenSaver',
            'org.freedesktop.PowerManagement',
            'org.gnome.SessionManager',
            'org.kde.Solid.PowerManagement'
        ]
        
        for service in services_to_check:
            try:
                bus.get_object(service, '/')
                print(f"✓ {service} - Available")
            except dbus.DBusException:
                print(f"✗ {service} - Not available")
        
        # Check system bus for systemd-logind
        try:
            system_bus = dbus.SystemBus()
            system_bus.get_object('org.freedesktop.login1', '/org/freedesktop/login1')
            print(f"✓ org.freedesktop.login1 (systemd-logind) - Available")
        except dbus.DBusException:
            print(f"✗ org.freedesktop.login1 (systemd-logind) - Not available")
            
    except ImportError:
        print("D-Bus Python library not available")
    except Exception as e:
        print(f"Error checking D-Bus services: {e}")

if __name__ == "__main__":
    check_dbus_services()
    exit_code = test_dbus_inhibition()
    sys.exit(exit_code)