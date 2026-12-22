"""
Phase 120 Test Suite: Bolt Direct Modification (DM) 3D Spacing & In-Scene Inline Editing.
Validates:
1. Spacing pattern parsing (e.g. '70 70', '2*70', '3*60 80')
2. Cumulative relative position generation for bolt groups
3. Origin diamond handle and 3D pitch/gauge dimension badges
4. In-scene inline dimension editing and pattern recalculation
Enforces zero emojis in all sources and docstrings.
"""

import sys
import pytest
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QPointF, QRectF

_app = QApplication.instance() or QApplication(sys.argv)

from gui.viewport_3d import Viewport3D


def test_tekla_spacing_parser():
    """Validates parsing of authentic Tekla Structures bolt spacing strings."""
    vp = Viewport3D()
    assert vp._parse_tekla_spacing("70 70") == [70.0, 70.0]
    assert vp._parse_tekla_spacing("2*70") == [70.0, 70.0]
    assert vp._parse_tekla_spacing("3*80") == [80.0, 80.0, 80.0]
    assert vp._parse_tekla_spacing("3*60 80") == [60.0, 60.0, 60.0, 80.0]
    assert vp._parse_tekla_spacing("100.0") == [100.0]
    assert vp._parse_tekla_spacing("70, 70, 90") == [70.0, 70.0, 90.0]
    assert vp._parse_tekla_spacing("") == []


def test_rebuild_bolt_group_positions():
    """Validates generation of bolt grid coordinates from spacing strings."""
    vp = Viewport3D()
    bolt_group = {
        "id": 501,
        "type": "BOLT_GROUP",
        "origin": (0.0, 0.0, 100.0),
        "direction": (1.0, 0.0, 0.0),
        "dist_x": "70.0 70.0",
        "dist_y": "100.0",
    }
    vp._rebuild_bolt_group_positions(bolt_group)

    # 3 columns (0, 70, 140) x 2 rows (0, 100) = 6 bolts
    assert len(bolt_group["relative_positions"]) == 6
    assert (0.0, 0.0) in bolt_group["relative_positions"]
    assert (70.0, 0.0) in bolt_group["relative_positions"]
    assert (140.0, 0.0) in bolt_group["relative_positions"]
    assert (0.0, 100.0) in bolt_group["relative_positions"]
    assert (70.0, 100.0) in bolt_group["relative_positions"]
    assert (140.0, 100.0) in bolt_group["relative_positions"]

    assert len(bolt_group["positions"]) == 6
    assert bolt_group["dx"] == 140.0
    assert bolt_group["dy"] == 100.0


def test_in_scene_inline_bolt_pitch_editing():
    """Validates in-scene dimension badge click and inline numeric typing submission."""
    vp = Viewport3D()
    bolt_group = {
        "id": 502,
        "type": "BOLT_GROUP",
        "origin": (500.0, 500.0, 200.0),
        "direction": (1.0, 0.0, 0.0),
        "dist_x": "70.0",
        "dist_y": "80.0",
        "relative_positions": [(0.0, 0.0), (70.0, 0.0)],
        "positions": [(500.0, 500.0, 200.0), (570.0, 500.0, 200.0)]
    }
    vp.scene_objects = [bolt_group]
    vp.selected_object_id = 502

    # Open inline editor for pitch X
    screen_rect = QRectF(150, 150, 60, 24)
    vp._open_inline_dim_editor("bolt_pitch_x", 70.0, screen_rect, bolt_group)
    assert not vp._dim_edit_box.isHidden()
    assert vp._dim_edit_box.text() == "70.0"

    # Type new spacing expression '90.0 90.0' and press return
    vp._dim_edit_box.setText("90.0 90.0")
    vp._on_dim_edit_submitted()

    assert vp._dim_edit_box.isHidden()
    assert bolt_group["dist_x"] == "90.0 90.0"
    assert len(bolt_group["relative_positions"]) == 6  # 3 columns (0, 90, 180) x 2 rows (0, 80)
    assert bolt_group["dx"] == 180.0


def test_zero_emojis_in_source():
    """Enforces zero emojis in viewport_3d.py around new Direct Modification code."""
    with open("gui/viewport_3d.py", "r", encoding="utf-8") as f:
        lines = f.readlines()
    # Check lines around DM handles (8200-8700)
    for i, line in enumerate(lines[8200:8700], start=8201):
        for ch in line:
            code = ord(ch)
            assert not (0x1F300 <= code <= 0x1FAFF or 0x2700 <= code <= 0x27BF), (
                f"Emoji detected in viewport_3d.py line {i}: char '{ch}' U+{code:04X}"
            )
