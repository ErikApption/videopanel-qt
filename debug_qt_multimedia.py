def debug_qt_multimedia():
    # Check what backend Qt is actually using
    from PySide6.QtCore import QLibraryInfo
    qt_plugin_path = QLibraryInfo.path(QLibraryInfo.LibraryPath.PluginsPath)
    print(f"Qt plugins path: {qt_plugin_path}")
    
    # List multimedia plugins
    import glob
    multimedia_plugins = glob.glob(f"{qt_plugin_path}/multimedia/*.so")
    print("Multimedia plugins:", multimedia_plugins)

debug_qt_multimedia()
