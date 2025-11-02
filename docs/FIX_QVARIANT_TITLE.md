# Fix for QVariant Title Display Issue

## Problem

When combined entities were displayed, the title showed "QVariant" instead of the actual title text.

## Root Cause

In the `EntityGroupData` class, the `entityTitle()` and `entityValue()` methods were accessing Qt Property descriptors directly:

```python
# INCORRECT - returns Property descriptor object
return self._entity_list[0].entityTitle
return entity.entityTitle
```

When Python code accesses a `@Property` decorated attribute, it gets the Property descriptor object itself, not the underlying value. This caused the title to display as "QVariant" (the Property object type) instead of the actual string value.

## Solution

Changed the methods to access the private attributes directly, which hold the actual string values:

```python
# CORRECT - returns actual string value
return str(self._entity_list[0]._entity_title)
return str(entity._entity_title)
```

## Files Modified

### `src/videopanel_qt/entity_manager.py`

**EntityGroupData.entityTitle()** (lines 162-177):
- Changed `self._entity_list[0].entityTitle` to `str(self._entity_list[0]._entity_title)`
- Changed `entity.entityTitle` to `str(entity._entity_title)`

**EntityGroupData.entityValue()** (lines 179-191):
- Changed `entity.entityValue` to `str(entity._entity_value)`

## Testing

Created integration tests in `tests/test_combined_entities_integration.py` that specifically verify:
1. Slot props return actual strings, not "QVariant"
2. Single entity slots work correctly
3. Title overrides display properly
4. Combined entity values format correctly

All 86 tests pass, including:
- 6 combined entities unit tests
- 3 combined entities integration tests
- 77 existing tests (no regressions)

## Technical Notes

### Qt Property Descriptor Behavior

Qt's `@Property` decorator creates a descriptor object that:
- In QML: Automatically resolves to the underlying value
- In Python: Returns the descriptor itself unless accessed via getter/setter

### Best Practice

When accessing Qt Properties from Python code within the same class or between related objects:
- **Use private attributes** (`_entity_title`) for internal Python code
- **Use Property accessors** (`entityTitle`) only for QML bindings and external API

### Why This Matters

Combined entities call `group.entityTitle()` from `_slot_from_entity()`, which then accesses entity properties. This Python-to-Python communication requires direct attribute access to get actual values, not Property descriptors.

## Verification

Run the application with combined entities configured:

```yaml
- Entities: ["sensor.temperature", "sensor.humidity"]
  Format: "{0:.1f}°C / {1}%"
```

**Before fix:** Title shows "QVariant"  
**After fix:** Title shows actual entity name (e.g., "Temperature")
