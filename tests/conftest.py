"""
pytest configuration and fixtures for videopanel-qt tests.
"""
import logging
import pytest
import time


@pytest.fixture(autouse=True)
def configure_logging():
    """Configure logging for all tests."""
    # Set up basic logging configuration
    logging.basicConfig(
        level=logging.DEBUG,
        format='%(asctime)s [%(levelname)8s] %(name)s: %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S',
        force=True  # Override any existing configuration
    )
    # Configure logging to use local time instead of UTC
    logging.Formatter.converter = lambda *args: time.localtime()
    
    # Set specific logger levels
    logging.getLogger('videopanel_qt').setLevel(logging.DEBUG)
    logging.getLogger('videopanel_qt.playlist_manager').setLevel(logging.DEBUG)
    logging.getLogger('videopanel_qt.entity_manager').setLevel(logging.DEBUG)
    
    # Ensure asyncio logs are visible
    logging.getLogger('asyncio').setLevel(logging.INFO)
    
    yield
    
    # Clean up after test
    logging.shutdown()


@pytest.fixture
def caplog_debug(caplog):
    """Set caplog to capture DEBUG level logs."""
    caplog.set_level(logging.DEBUG)
    return caplog