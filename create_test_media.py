#!/usr/bin/env python3
"""
Test script to demonstrate improved error handling for invalid video files.

This script creates some test files to simulate invalid media and shows
how the improved error handling works.
"""

import os
import tempfile
from pathlib import Path


def create_test_files():
    """Create test files to simulate different invalid video scenarios."""
    test_dir = Path("test_media")
    test_dir.mkdir(exist_ok=True)
    
    # Create an empty file (0 bytes)
    empty_file = test_dir / "empty.mp4"
    empty_file.touch()
    print(f"Created empty file: {empty_file}")
    
    # Create a small text file with .mp4 extension (invalid format)
    invalid_file = test_dir / "fake.mp4"
    with open(invalid_file, 'w') as f:
        f.write("This is not a video file, just text!")
    print(f"Created fake video file: {invalid_file}")
    
    # Create a corrupted header file
    corrupted_file = test_dir / "corrupted.mp4"
    with open(corrupted_file, 'wb') as f:
        f.write(b'\x00\x00\x00\x20ftyp' + b'\x00' * 100)  # Fake MP4 header
    print(f"Created corrupted video file: {corrupted_file}")
    
    print(f"\nTest files created in: {test_dir.absolute()}")
    print("\nTo test the improved error handling:")
    print("1. Run the video panel application")
    print("2. Try loading these test files")
    print("3. Observe that:")
    print("   - Qt multimedia errors are suppressed")
    print("   - The application gracefully skips invalid files")
    print("   - Timeout handling prevents hanging on problematic files")
    print("   - Clear error messages are logged instead of verbose Qt output")


if __name__ == "__main__":
    create_test_files()