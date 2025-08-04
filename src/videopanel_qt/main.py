import sys
import os
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine

def main():
    app = QGuiApplication(sys.argv)
    engine = QQmlApplicationEngine()
    
    # Get the QML directory inside the package
    qml_dir = os.path.join(os.path.dirname(__file__), "qml")
    qml_dir = os.path.abspath(qml_dir)
    print(f"QML directory: {qml_dir}")
    engine.addImportPath(qml_dir)
    
    engine.loadFromModule("Main", "Main")
    if not engine.rootObjects():
        sys.exit(-1)
    exit_code = app.exec()
    del engine
    sys.exit(exit_code)

if __name__ == "__main__":
    main()

