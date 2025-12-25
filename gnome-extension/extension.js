/* extension.js
 *
 * VideoPanel Window Activator Extension
 * Allows VideoPanel to properly activate its window on Wayland
 * Compatible with GNOME Shell 45+
 */

import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import Meta from 'gi://Meta';
import Shell from 'gi://Shell';

export default class VideoPanelActivatorExtension {
    enable() {
        console.log('VideoPanel Activator: Extension enabled');
        
        this._dbusImpl = null;
        this._dbusId = null;
        
        // Define DBus interface
        const VideoPanelActivatorIface = `
        <node>
            <interface name="org.gnome.Shell.Extensions.VideoPanelActivator">
                <method name="ActivateWindow">
                    <arg type="s" direction="in" name="title"/>
                    <arg type="b" direction="out" name="success"/>
                </method>
            </interface>
        </node>`;

        this._dbusImpl = Gio.DBusExportedObject.wrapJSObject(VideoPanelActivatorIface, {
            ActivateWindow: this._activateWindowByTitle.bind(this)
        });

        try {
            this._dbusImpl.export(Gio.DBus.session, '/org/gnome/Shell/Extensions/VideoPanelActivator');
            console.log('VideoPanel Activator: DBus object exported');
        } catch (e) {
            console.error('VideoPanel Activator: Failed to export DBus object:', e);
            return;
        }

        this._dbusId = Gio.DBus.session.own_name(
            'org.gnome.Shell.Extensions.VideoPanelActivator',
            Gio.BusNameOwnerFlags.REPLACE,
            () => {
                console.log('VideoPanel Activator: DBus name acquired');
            },
            () => {
                console.error('VideoPanel Activator: Failed to acquire DBus name');
            }
        );
    }

    disable() {
        console.log('VideoPanel Activator: Extension disabled');
        
        if (this._dbusImpl) {
            this._dbusImpl.unexport();
            this._dbusImpl = null;
        }
        
        if (this._dbusId) {
            Gio.DBus.session.unown_name(this._dbusId);
            this._dbusId = null;
        }
    }

    _activateWindowByTitle(title) {
        console.log(`VideoPanel Activator: Searching for window with title: "${title}"`);
        
        try {
            const display = global.display;
            const workspace = global.workspace_manager.get_active_workspace();
            
            // Get all windows
            let windows = display.get_tab_list(Meta.TabList.NORMAL_ALL, workspace);
            
            // Also check windows on all workspaces
            if (windows.length === 0) {
                windows = display.get_tab_list(Meta.TabList.NORMAL_ALL, null);
            }
            
            console.log(`VideoPanel Activator: Found ${windows.length} windows to search`);
            
            for (let window of windows) {
                const windowTitle = window.get_title();
                console.log(`VideoPanel Activator: Checking window: "${windowTitle}"`);
                
                if (windowTitle && windowTitle === title) {
                    console.log(`VideoPanel Activator: Found matching window, activating...`);
                    
                    // Activate the window
                    const timestamp = global.get_current_time();
                    
                    // Move to current workspace if needed
                    const currentWorkspace = global.workspace_manager.get_active_workspace();
                    if (window.get_workspace() !== currentWorkspace) {
                        window.change_workspace(currentWorkspace);
                    }
                    
                    // Unminimize if minimized
                    if (window.minimized) {
                        window.unminimize();
                    }
                    
                    // Activate
                    window.activate(timestamp);
                    window.raise();
                    window.focus(timestamp);
                    
                    console.log(`VideoPanel Activator: Window activated successfully`);
                    return true;
                }
            }
            
            console.log(`VideoPanel Activator: Window "${title}" not found`);
            return false;
            
        } catch (e) {
            console.error(`VideoPanel Activator: Error activating window:`, e);
            return false;
        }
    }
}
