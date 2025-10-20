#!/usr/bin/env python3
"""
Test runner script for the PlaylistManager tests.
"""

import subprocess
import sys
import argparse
from pathlib import Path


def run_tests(test_pattern=None, verbose=False, coverage=False):
    """Run the playlist manager tests."""
    cmd = ["poetry", "run", "pytest"]
    
    if verbose:
        cmd.append("-v")
    
    if coverage:
        cmd.extend(["--cov=src/videopanel_qt", "--cov-report=html", "--cov-report=term"])
    
    if test_pattern:
        cmd.append(f"tests/test_playlist_manager.py::{test_pattern}")
    else:
        cmd.append("tests/test_playlist_manager.py")
    
    cmd.append("tests/test_entity_attribute_parsing.py")
    cmd.append("tests/test_opening_device_class.py")
    print(f"Running: {' '.join(cmd)}")
    result = subprocess.run(cmd, cwd=Path(__file__).parent)
    return result.returncode


def main():
    """Main function."""
    parser = argparse.ArgumentParser(description="Run PlaylistManager tests")
    parser.add_argument(
        "-t", "--test", 
        help="Specific test pattern to run (e.g., TestVideoItem::test_creation)"
    )
    parser.add_argument(
        "-v", "--verbose", 
        action="store_true", 
        help="Run tests in verbose mode"
    )
    parser.add_argument(
        "-c", "--coverage", 
        action="store_true", 
        help="Run tests with coverage reporting"
    )
    parser.add_argument(
        "--list-tests", 
        action="store_true", 
        help="List all available tests"
    )
    
    args = parser.parse_args()
    
    if args.list_tests:
        # List available tests
        cmd = ["poetry", "run", "pytest", "tests/test_playlist_manager.py", "tests/test_entity_attribute_parsing.py", "tests/test_opening_device_class.py", "--collect-only", "-q"]
        subprocess.run(cmd, cwd=Path(__file__).parent)
        return 0
    
    return run_tests(
        test_pattern=args.test,
        verbose=args.verbose or True,  # Default to verbose
        coverage=args.coverage
    )


if __name__ == "__main__":
    sys.exit(main())
