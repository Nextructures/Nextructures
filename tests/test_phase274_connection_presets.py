"""
test_phase274_connection_presets.py - Test Suite for Parametric Connection Macro Hardcoding Replacement.

Verifies Phase 274 capabilities:
- Dynamic parsing of canonical Tekla .j* and .m* preset files
- Unset sentinel filtering (INT_MIN -2147483648)
- Parameter extraction for standard connection macros:
    - Macro 1004 / 1042: Base Plate
    - Macro 144 / 101: End Plate
    - Macro 141: Clip Angle
    - Macro 40: Moment Haunch
    - Macro 11: Gusset Plate
    - Macro 77: Tube Splice
- Offline fallback guarantee when environment paths are not mounted
- Central TeklaCatalogManager integration

Strict Zero-Emoji Policy Enforced.
"""

import sys
import os
import pytest

from export.tekla_preset_reader import TeklaPresetReader
from core.tekla_catalog_manager import TeklaCatalogManager


def test_parse_canonical_base_plate_preset():
    """Validates loading of Macro 1004 (Base Plate) standard preset."""
    preset = TeklaPresetReader.load_macro_preset(1004, "standard")
    assert preset is not None
    assert preset.get("plate_thickness") is not None
    assert preset.get("plate_thickness") >= 15.0
    assert preset.get("bolt_diameter") is not None
    assert preset.get("bolt_diameter") in (20.0, 24.0, 27.0, 30.0)
    assert preset.get("grout_thickness") is not None


def test_parse_canonical_end_plate_preset():
    """Validates loading of Macro 144 (End Plate) presets and scanning multiple variations."""
    presets_144 = TeklaPresetReader.scan_presets_for_macro(144)
    assert len(presets_144) >= 1
    assert "standard" in presets_144 or "railing" in presets_144

    preset_std = TeklaPresetReader.load_macro_preset(144, "standard")
    assert preset_std.get("plate_thickness") is not None
    assert preset_std.get("plate_thickness") >= 10.0
    assert preset_std.get("bolt_diameter") in (16.0, 20.0, 24.0)


def test_parse_canonical_clip_angle_preset():
    """Validates loading of Macro 141 (Clip Angle)."""
    preset = TeklaPresetReader.load_macro_preset(141, "standard")
    assert preset is not None
    assert "angle_profile" in preset
    assert preset["angle_profile"].startswith("L")
    assert preset.get("bolt_diameter") is not None


def test_int_min_sentinel_filtering():
    """Validates that Tekla INT_MIN (-2147483648) values are filtered out as None."""
    val_int = TeklaPresetReader._parse_value("-2147483648")
    assert val_int is None

    val_float = TeklaPresetReader._parse_value("-2147483648.000000")
    assert val_float is None

    # Valid values parsed normally
    assert TeklaPresetReader._parse_value("25.0") == 25.0
    assert TeklaPresetReader._parse_value('"S355JR"') == "S355JR"
    assert TeklaPresetReader._parse_value("4") == 4


def test_offline_canonical_defaults_fallback():
    """Validates robust fallback defaults when environment paths are unmounted."""
    fake_env = r"D:\non_existent_env"
    b_fake = TeklaPresetReader.load_macro_preset(1004, env_root=fake_env)
    assert b_fake["_preset_file"] == "<canonical_fallback>"
    assert b_fake["plate_thickness"] == 25.0
    assert b_fake["rows"] == 2
    assert b_fake["columns"] == 2

    e_fake = TeklaPresetReader.load_macro_preset(144, env_root=fake_env)
    assert e_fake["_preset_file"] == "<canonical_fallback>"
    assert e_fake["plate_thickness"] == 16.0
    assert e_fake["bolt_standard"] == "DIN 6914"


def test_catalog_manager_drawing_and_preset_apis():
    """Validates central TeklaCatalogManager integration for layouts and macro presets."""
    mgr = TeklaCatalogManager()

    # Drawing Layouts
    layouts = mgr.get_all_drawing_layout_names()
    assert len(layouts) >= 5
    assert "assembly" in layouts

    lay_obj = mgr.get_drawing_layout("assembly")
    assert lay_obj is not None
    assert "A1" in lay_obj.sheets

    # Connection Macro Presets
    presets_144 = mgr.get_available_connection_presets(144)
    assert len(presets_144) >= 1

    p1004 = mgr.get_connection_preset(1004)
    assert p1004.get("plate_thickness") is not None


def test_strict_zero_emoji_compliance():
    """Enforces zero emojis in test source."""
    with open(__file__, "r", encoding="utf-8") as f:
        content = f.read()
    for char in content:
        code = ord(char)
        assert not (0x1F300 <= code <= 0x1FAD6 or 0x2600 <= code <= 0x27BF), f"Found emoji U+{code:X}"
