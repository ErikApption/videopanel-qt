# PlaylistManager Unit Tests

This document describes the comprehensive unit test suite for the PlaylistManager and related classes.

## Test Structure

The test suite is organized into several test classes, each focusing on a specific component:

### Test Classes

1. **TestVideoItem** - Tests for the VideoItem class
2. **TestVideoPlaylist** - Tests for the VideoPlaylist class  
3. **TestHomeAssistantService** - Tests for the HomeAssistantService class
4. **TestPlaylistManager** - Tests for the PlaylistManager class
5. **TestPlaylistSchedule** - Tests for the PlaylistSchedule class
6. **TestAsyncPlaylistManager** - Async integration tests

## Running Tests

### Basic Test Execution

```bash
# Run all tests
poetry run pytest tests/test_playlist_manager.py -v

# Run specific test class
poetry run pytest tests/test_playlist_manager.py::TestVideoItem -v

# Run specific test method
poetry run pytest tests/test_playlist_manager.py::TestVideoItem::test_video_item_creation -v
```

### Using the Test Runner Script

```bash
# Run all tests (verbose by default)
python run_tests.py

# Run specific test pattern
python run_tests.py -t "TestVideoItem::test_creation"

# Run with coverage reporting
python run_tests.py --coverage

# List all available tests
python run_tests.py --list-tests
```

## Test Coverage

### VideoItem Tests (9 tests)

- ✅ `test_video_item_creation` - Basic VideoItem creation
- ✅ `test_get_title_with_title` - Title retrieval when title is provided
- ✅ `test_get_title_without_title_file` - Title extraction from filename
- ✅ `test_get_title_without_title_url` - Title fallback for URLs
- ✅ `test_is_file_local_path` - Local file detection
- ✅ `test_is_file_url` - URL detection (not a file)
- ✅ `test_is_file_file_uri` - file:// URI detection
- ✅ `test_local_path_file_uri` - file:// URI path extraction
- ✅ `test_local_path_local_file` - Local file path extraction
- ✅ `test_local_path_url` - URL (no local path)

### VideoPlaylist Tests (6 tests)

- ✅ `test_video_playlist_creation` - Basic VideoPlaylist creation
- ✅ `test_get_video_uris` - Video URI list retrieval (ensures copy)
- ✅ `test_from_dict_with_objects` - Creation from dict with video objects
- ✅ `test_from_dict_with_strings` - Creation from dict with video strings
- ✅ `test_from_dict_empty_video_items` - Handling empty video items

### HomeAssistantService Tests (1 test)

- ✅ `test_calculate_sunrise_sunset` - Sunrise/sunset calculation

### PlaylistManager Tests (20 tests)

**Initialization & Configuration:**
- ✅ `test_init` - Basic initialization
- ✅ `test_on_new_playlist_callback` - Callback registration
- ✅ `test_initialize_missing_file` - Missing playlist file handling
- ✅ `test_initialize_success` - Successful initialization
- ✅ `test_generate_schedule_from_file_invalid_json` - Invalid JSON handling
- ✅ `test_validate_playlist_items_missing_file` - Missing video file validation

**Playlist Management:**
- ✅ `test_get_current_playlist_items_none` - No current playlist
- ✅ `test_get_current_playlist_items_with_playlist` - With active playlist (shuffled)
- ✅ `test_get_playlist_item_title_no_playlist` - Title retrieval without playlist
- ✅ `test_get_playlist_item_title_invalid_index` - Invalid index handling
- ✅ `test_get_playlist_item_title_valid_index` - Valid title retrieval

**Time Parsing:**
- ✅ `test_parse_hour_none` - None input handling
- ✅ `test_parse_hour_valid_time` - Valid time string parsing
- ✅ `test_parse_hour_invalid_time` - Invalid time string handling

**Scheduling:**
- ✅ `test_calculate_start_times` - Start time calculation
- ✅ `test_make_schedule_evening` - Evening schedule calculation
- ✅ `test_schedule_day_sunrise_sunset` - Sunrise/sunset scheduling
- ✅ `test_schedule_day_regular_time` - Regular time scheduling
- ✅ `test_schedule_day_with_constraints` - NotBefore/NotAfter constraints

**Utilities:**
- ✅ `test_get_playlist_path` - Playlist path retrieval
- ✅ `test_cleanup_timer_on_delete` - Timer cleanup on destruction

### PlaylistSchedule Tests (2 tests)

- ✅ `test_playlist_schedule_creation` - Basic creation
- ✅ `test_playlist_schedule_default` - Default values

### Async Integration Tests (1 test)

- ✅ `test_full_integration` - Complete workflow integration test

## Test Features

### Fixtures Used

- **`temp_dir`** - Creates temporary directories for file tests
- **`sample_playlist_data`** - Sample playlist data structure
- **`playlist_manager`** - Pre-configured PlaylistManager instance
- **`create_test_videos`** - Creates test video files

### Testing Techniques

1. **Mocking** - Uses `unittest.mock` for external dependencies
2. **Time Freezing** - Uses `freezegun` for deterministic time-based tests
3. **Temporary Files** - Uses `tempfile` for isolated file system tests
4. **Async Testing** - Uses `pytest-asyncio` for async functionality
5. **Parametrized Tests** - Tests multiple scenarios efficiently

### Error Scenarios Tested

- Missing playlist files
- Invalid JSON format
- Missing video files
- Invalid time formats
- Invalid sunrise/sunset offsets
- File path resolution issues
- Timer cleanup
- Exception handling

## Test Quality Metrics

- **Total Tests**: 40
- **Pass Rate**: 100%
- **Coverage Areas**:
  - File I/O operations
  - JSON parsing
  - Time calculations
  - Sunrise/sunset logic
  - Playlist scheduling
  - Error handling
  - Async operations
  - Timer management

## Dependencies

The test suite requires these development dependencies:

```toml
[tool.poetry.group.dev.dependencies]
pytest = "^7.4.0"
pytest-asyncio = "^0.21.0"
pytest-mock = "^3.11.1"
freezegun = "^1.2.2"
```

## Running Specific Test Categories

```bash
# Run only basic unit tests (no async)
poetry run pytest tests/test_playlist_manager.py -k "not TestAsyncPlaylistManager" -v

# Run only async tests
poetry run pytest tests/test_playlist_manager.py -k "TestAsyncPlaylistManager" -v

# Run only initialization tests
poetry run pytest tests/test_playlist_manager.py -k "init" -v

# Run only scheduling tests
poetry run pytest tests/test_playlist_manager.py -k "schedule" -v
```

## Continuous Integration

The tests are designed to run in CI environments:

- No external dependencies required
- Uses temporary directories for isolation
- Deterministic time-based testing
- Cross-platform compatibility
- Fast execution (< 1 second typically)

## Test Maintenance

When adding new features to PlaylistManager:

1. Add corresponding test methods
2. Update fixtures if new test data is needed
3. Add integration tests for complex workflows
4. Update this documentation
5. Ensure all edge cases are covered

## Debugging Tests

For debugging failing tests:

```bash
# Run with debug output
poetry run pytest tests/test_playlist_manager.py -v -s --tb=long

# Run specific test with debugging
poetry run pytest tests/test_playlist_manager.py::TestPlaylistManager::test_specific_test -v -s --pdb
```
