import json
import yaml
import tempfile
import shutil
from pathlib import Path
from datetime import datetime
from freezegun import freeze_time

from videopanel_qt.playlist_manager import PlaylistManager, HomeAssistantService


@freeze_time("2025-08-08 08:00:00")
def test_detailed_daily_schedule_lines_basic(tmp_path: Path):
    """
    Verify that the detailed daily schedule lines include playlist headers and
    per-item filename and extracted title.
    """
    # Create test video files
    (tmp_path / "morning1.mp4").touch()
    (tmp_path / "morning2.mp4").touch()
    (tmp_path / "afternoon.mp4").touch()

    # Create a YAML playlist file
    playlist_data = [
        {
            "Name": "Morning",
            "StartTime": "09:00",
            "Videos": [
                {"VideoUri": "morning1.mp4", "Title": "Morning Video 1"},
                {"VideoUri": "morning2.mp4", "Title": "Morning Video 2"},
            ],
        },
        {
            "Name": "Afternoon",
            "StartTime": "14:00",
            "Videos": [
                {"VideoUri": "afternoon.mp4", "Title": "Afternoon Video"},
            ],
        },
    ]
    playlist_file = tmp_path / "playlist.yaml"
    playlist_file.write_text(yaml.dump(playlist_data))

    # Initialize PlaylistManager
    config = {"Playlist": str(playlist_file.name)}
    manager = PlaylistManager(config, HomeAssistantService(), str(tmp_path))
    # Use the async initializer
    import asyncio
    asyncio.run(manager.initialize())

    # Generate detailed lines for today
    lines = manager.get_detailed_daily_schedule_lines()

    # Should contain headers for both playlists (ignore exact time, assert name and item count)
    assert any(" - Morning (2 items)" in line for line in lines)
    assert any(" - Afternoon (1 items)" in line for line in lines)

    # Should list each file with its title
    assert any("morning1.mp4 — Morning Video 1" in line for line in lines)
    assert any("morning2.mp4 — Morning Video 2" in line for line in lines)
    assert any("afternoon.mp4 — Afternoon Video" in line for line in lines)
