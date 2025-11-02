# Fix: Combined Entities Not Cycling Through Individual Entities

## Problem

When combined entities were loaded from configuration, the entity manager would initially display just the first entity before showing the combined value. This made it appear as if individual entities were being cycled through.

## Root Cause

The `_is_combined` flag was being set to `True` **AFTER** all entities were added to the group:

```python
# PROBLEMATIC ORDER:
for entity_id in entities:
    group.add_entity(entity_id, title, value)  # Entities added first

if len(entities) > 1:
    group._is_combined = True  # Flag set after
```

This meant that:
1. First entity is added → group might emit signals or be displayed
2. Second entity is added → group still not marked as combined
3. Finally, `_is_combined = True` is set
4. During this window, the group behaves like a rotating group, showing only the current entity

## Solution

Set `_is_combined = True` **BEFORE** adding any entities:

```python
# CORRECT ORDER:
if len(entities) > 1:
    group._is_combined = True  # Flag set first
    self.logger.info(f"Group with {len(entities)} entities marked as combined")

for entity_id in entities:
    group.add_entity(entity_id, title, value)  # Entities added after
```

This ensures the group is immediately configured as "combined" mode before any entities are added, preventing any intermediate state where it might display as a rotating group.

## Additional Fixes

Also fixed a Property descriptor access issue in the fallback error handler:

```python
# Before (incorrect):
return " ".join(str(e.entityValue) for e in self._entity_list if e.entityValue)

# After (correct):
return " ".join(str(e._entity_value) for e in self._entity_list if e._entity_value)
```

## Files Modified

### `src/videopanel_qt/entity_manager.py`

1. **Config loading** (`load_from_layout_config` method, ~lines 1020-1045):
   - Moved the `_is_combined` flag setting to BEFORE the entity addition loop
   - Added logging when groups are marked as combined

2. **Error handling** (`_format_combined_value` method, ~line 391):
   - Fixed Property descriptor access in fallback error handler

## Testing

Added two new integration tests in `tests/test_combined_entities_integration.py`:

1. **`test_combined_entities_marked_before_adding`**:
   - Verifies that combined groups are marked BEFORE entities are added
   - Ensures slot props display correctly immediately after config load

2. **`test_combined_entities_display_immediately`**:
   - Tests that combined entities display their combined value immediately
   - Verifies that the entity index stays at 0 (not cycling)
   - Confirms both entity values appear in the combined display

All 88 tests pass, including:
- 6 combined entities unit tests
- 5 combined entities integration tests  
- 77 existing tests (no regressions)

## Behavior

### Before Fix
- Config loads → First entity added → Display shows "Sensor A: 10"
- Second entity added → Still shows "Sensor A: 10"
- `_is_combined` set → Display changes to "10 + 20"

### After Fix
- Config loads → `_is_combined = True` set immediately
- First entity added → Group already knows it's combined
- Second entity added → Display correctly shows "10 + 20" from the start
- No intermediate single-entity display

## Impact

Combined entities now display correctly from the moment they're loaded, with no flicker or cycling through individual entities during initialization. This provides a seamless user experience where the combined value appears immediately when the application starts.
