#!/usr/bin/env python3
"""
Test script to verify Theme color extraction from images using ImageColorSampler.
"""

import sys
from pathlib import Path
from PySide6.QtWidgets import QApplication
from PySide6.QtQml import QQmlApplicationEngine, qmlRegisterType
from PySide6.QtCore import QUrl

# Add src directory to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from videopanel_qt.image_color_sampler import ImageColorSampler


def main():
    app = QApplication(sys.argv)
    
    # Register ImageColorSampler with QML
    qmlRegisterType(ImageColorSampler, "ImageColorSampler", 1, 0, "ImageColorSampler")
    
    engine = QQmlApplicationEngine()
    
    # Create a simple QML test file
    test_qml = """
import QtQuick
import QtQuick.Window
import QtQuick.Controls
import ImageColorSampler 1.0
import "src/videopanel_qt/qml/Main" as Main

Window {
    visible: true
    width: 800
    height: 600
    title: "Theme Color Extraction Test"
    
    Column {
        anchors.centerIn: parent
        spacing: 20
        
        Text {
            text: "Theme Color Extraction Test"
            font.pixelSize: 24
            font.bold: true
        }
        
        Row {
            spacing: 10
            
            Button {
                text: "Extract from test image"
                onClicked: {
                    var testImage = "test_media/test_image.jpg"
                    Main.Theme.extractColorsFromImage(testImage)
                }
            }
            
            Button {
                text: "Reset to defaults"
                onClicked: {
                    Main.Theme.resetToDefaultColors()
                }
            }
        }
        
        Rectangle {
            width: 400
            height: 200
            color: "#333"
            border.color: "#666"
            border.width: 2
            radius: 8
            
            Column {
                anchors.centerIn: parent
                spacing: 10
                
                Text {
                    text: "valueDefault: " + Main.Theme.valueDefault
                    color: Main.Theme.valueDefault
                    font.pixelSize: 20
                }
                
                Text {
                    text: "valueSecondary: " + Main.Theme.valueSecondary
                    color: Main.Theme.valueSecondary
                    font.pixelSize: 20
                }
                
                Text {
                    text: "Using extracted: " + Main.Theme._useExtractedColors
                    color: "white"
                    font.pixelSize: 16
                }
            }
        }
        
        Text {
            text: "Instructions: Click 'Extract from test image' to extract colors from an image.\\nMake sure you have a test image in the test_media directory."
            wrapMode: Text.WordWrap
            width: 500
            horizontalAlignment: Text.AlignHCenter
        }
    }
}
"""
    
    # Load QML
    engine.loadData(test_qml.encode('utf-8'))
    
    if not engine.rootObjects():
        print("Failed to load QML")
        return 1
    
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
