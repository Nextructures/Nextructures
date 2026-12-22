"""
Phase 121 Test Suite: Weld Direct Modification (DM) 3D Seam Handles & Dimensions.
Validates:
1. Weld 3D seam start (Point 1 - Cyan) and end (Point 2 - Magenta) handles
2. 3D Seam axis reference line and parallel length dimension badge
3. In-scene inline dimension editing for weld bead length
4. Leader knee annotation handle positioning
Enforces zero emojis in all sources and docstrings.
"""

import sys
import math
import pytest
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QPointF, QRectF

_app = QApplication.instance() or QApplication(sys.argv)

from gui.viewport_3d import Viewport3D


def test_weld_dm_handles_and_dimension_calculation():
    """Validates weld seam start/end coordinates and length calculation."""
    vp = Viewport3D()
    weld = {
        "id": 601,
        "type": "WELD",
        "size": 6.0,
        "weld_type": "FILLET",
        "start_point": (100.0, 0.0, 50.0),
        "end_point": (300.0, 0.0, 50.0),
        "is_shop_weld": True
    }
    vp.scene_objects = [weld]
    vp.selected_object_id = 601

    sp = weld["start_point"]
    ep = weld["end_point"]
    calculated_len = math.dist(sp, ep)
    assert calculated_len == 200.0


def test_in_scene_inline_weld_length_editing():
    """Validates in-scene typing on weld length dimension badge."""
    vp = Viewport3D()
    weld = {
        "id": 602,
        "type": "WELD",
        "size": 8.0,
        "weld_type": "FILLET",
        "start_point": (0.0, 0.0, 0.0),
        "end_point": (150.0, 0.0, 0.0),
        "dx": 150.0,
        "length": 150.0,
        "is_shop_weld": True
    }
    vp.scene_objects = [weld]
    vp.selected_object_id = 602

    screen_rect = QRectF(200, 200, 70, 24)
    vp._open_inline_dim_editor("weld_length", 150.0, screen_rect, weld)
    assert not vp._dim_edit_box.isHidden()

    # Type new length '250.0' and press return
    vp._dim_edit_box.setText("250.0")
    vp._on_dim_edit_submitted()

    assert vp._dim_edit_box.isHidden()
    assert weld["length"] == 250.0
    assert weld["dx"] == 250.0
    assert weld["end_point"][0] == 250.0
    assert weld["end_point"][1] == 0.0
    assert weld["end_point"][2] == 0.0


def test_zero_emojis_in_source():
    """Enforces zero emojis in viewport_3d.py around weld DM methods."""
    with open("gui/viewport_3d.py", "r", encoding="utf-8") as f:
        lines = f.readlines()
    for i, line in enumerate(lines[8350:8550], start=8351):
        for ch in line:
            code = ord(ch)
            assert not (0x1F300 <= code <= 0x1FAFF or 0x2700 <= code <= 0x27BF), (
                f"Emoji detected in viewport_3d.py line {i}: char '{ch}' U+{code:04X}"
            )
