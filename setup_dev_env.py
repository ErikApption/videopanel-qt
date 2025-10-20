#!/usr/bin/env python3
"""
Development environment setup script.
Adds src/videopanel_qt to Python path for development and testing.
"""

import sys
import os
from pathlib import Path

# Get the project root directory
project_root = Path(__file__).parent
src_path = project_root / "src"

# Add src directory to Python path if not already present
if str(src_path) not in sys.path:
    sys.path.insert(0, str(src_path))

# Set PYTHONPATH environment variable for subprocesses
current_pythonpath = os.environ.get('PYTHONPATH', '')
if str(src_path) not in current_pythonpath:
    if current_pythonpath:
        os.environ['PYTHONPATH'] = f"{src_path}:{current_pythonpath}"
    else:
        os.environ['PYTHONPATH'] = str(src_path)

print(f"Added {src_path} to Python path")
print(f"PYTHONPATH: {os.environ.get('PYTHONPATH', 'Not set')}")