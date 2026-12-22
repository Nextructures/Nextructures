"""
test_phase90_assembly_dual_color_highlighting.py

Phase 90 Verification Suite:
Tekla Structures Dual-Color Selection Highlighting and HUD Assembly Badge.
Validates:
1. Assembly Mode Main Part highlights in Vivid Orange (#ea580c, solid 2.8, alpha 65).
2. Assembly Mode Secondary Part highlights in Bright Yellow (#eab308, dashed 2.0, alpha 45).
3. Assembly Mode Welds (#00bcd4) and Bolts (#10b981).
4. Single Part Mode highlights in Sky Blue (#0284c7, solid 2.5, alpha 50).
5. Floating Assembly HUD badge renders cleanly with zero emojis.
"""

import os
import sys
import re
import pytest
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QPen, QColor, QPixmap, QPainter
from PySide6.QtCore import Qt

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
OPENBIM_DIR = os.path.abspath(os.path.join(CURRENT_DIR, ".."))
if OPENBIM_DIR not in sys.path:
    sys.path.insert(0, OPENBIM_DIR)

from gui.viewport_3d import Viewport3D


@pytest.fixture(scope="module")
def qapp():
    """Ensure QApplication instance is initialized."""
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def _create_sample_assembly_viewport():
    """Helper to build a Viewport3D instance with an assembly (Main Column + Secondary Base Plate + Weld + Bolt)."""
    vp = Viewport3D()
    vp.scene_objects = [
        {
            "id": 100,
            "type": "COLUMN",
            "name": "STEEL COLUMN W14X82",
            "profile": "W14X82",
            "assembly_mark": "C/100",
            "part_mark": "c/1",
            "is_main_part": True,
            "main_part_id": 100,
            "cx": 0.0, "cy": 0.0, "cz": 0.0,
            "dx": 200.0, "dy": 200.0, "dz": 3000.0,
        },
        {
            "id": 101,
            "type": "BASEPLATE",
            "name": "BASE PLATE PL25*400*400",
            "profile": "PL25*400*400",
            "assembly_mark": "C/100",
            "part_mark": "p/1",
            "is_main_part": False,
            "main_part_id": 100,
            "cx": 0.0, "cy": 0.0, "cz": 0.0,
            "dx": 400.0, "dy": 400.0, "dz": 25.0,
        },
        {
            "id": 102,
            "type": "WELD",
            "name": "SHOP FILLET WELD 8mm",
            "assembly_mark": "C/100",
            "main_part_id": 100,
            "secondary_part_id": 101,
            "size": 8.0,
            "cx": 0.0, "cy": 0.0, "cz": 12.0,
        },
        {
            "id": 103,
            "type": "BOLT_GROUP",
            "name": "ANCHOR BOLTS 4xM24",
            "assembly_mark": "C/100",
            "main_part_id": 100,
            "secondary_part_id": 101,
            "bolt_count": 4,
            "cx": 0.0, "cy": 0.0, "cz": 0.0,
        },
    ]
    return vp


def test_assembly_mode_main_part_orange_highlight(qapp):
    """Verifies that the main part of an assembly renders with vivid orange (#ea580c) outline and fill."""
    vp = _create_sample_assembly_viewport()
    vp.set_selection_mode("ASSEMBLY")
    vp.selected_object_ids = [100, 101, 102, 103]
    vp.selected_object_id = 100

    col = vp.scene_objects[0]
    pen, fill, is_main = vp.get_object_selection_highlight(col)

    assert is_main is True
    assert pen.color().name().lower() == "#ea580c"
    assert pen.widthF() == 2.8
    assert pen.style() == Qt.PenStyle.SolidLine
    assert fill.red() == 234
    assert fill.green() == 88
    assert fill.blue() == 12
    assert fill.alpha() == 65


def test_assembly_mode_secondary_part_yellow_highlight(qapp):
    """Verifies that secondary parts in an assembly render with bright yellow (#eab308) dashed outline and fill."""
    vp = _create_sample_assembly_viewport()
    vp.set_selection_mode("ASSEMBLY")
    vp.selected_object_ids = [100, 101, 102, 103]
    vp.selected_object_id = 100

    plate = vp.scene_objects[1]
    pen, fill, is_main = vp.get_object_selection_highlight(plate)

    assert is_main is False
    assert pen.color().name().lower() == "#eab308"
    assert pen.widthF() == 2.0
    assert pen.style() == Qt.PenStyle.DashLine
    assert fill.red() == 234
    assert fill.green() == 179
    assert fill.blue() == 8
    assert fill.alpha() == 45


def test_assembly_mode_weld_and_bolt_highlights(qapp):
    """Verifies attached welds are highlighted in Cyan (#00bcd4) and bolts in Emerald (#10b981)."""
    vp = _create_sample_assembly_viewport()
    vp.set_selection_mode("ASSEMBLY")
    vp.selected_object_ids = [100, 101, 102, 103]

    weld = vp.scene_objects[2]
    w_pen, w_fill, w_main = vp.get_object_selection_highlight(weld)
    assert w_main is False
    assert w_pen.color().name().lower() == "#00bcd4"

    bolt = vp.scene_objects[3]
    b_pen, b_fill, b_main = vp.get_object_selection_highlight(bolt)
    assert b_main is False
    assert b_pen.color().name().lower() == "#10b981"


def test_part_mode_single_selection_sky_blue_highlight(qapp):
    """Verifies that in single part mode, selected member renders in Sky Blue (#0284c7)."""
    vp = _create_sample_assembly_viewport()
    vp.set_selection_mode("PART")
    vp.selected_object_ids = [100]
    vp.selected_object_id = 100

    col = vp.scene_objects[0]
    pen, fill, is_main = vp.get_object_selection_highlight(col)

    assert pen.color().name().lower() == "#0284c7"
    assert pen.widthF() == 2.5
    assert pen.style() == Qt.PenStyle.SolidLine
    assert fill.red() == 2
    assert fill.green() == 132
    assert fill.blue() == 199
    assert fill.alpha() == 50


def test_assembly_hud_badge_rendering_zero_emojis(qapp):
    """Verifies that floating HUD badge renders without error and text contains strictly zero emojis."""
    vp = _create_sample_assembly_viewport()
    vp.set_selection_mode("ASSEMBLY")
    vp.selected_object_ids = [100, 101, 102, 103]
    vp.selected_object_id = 100

    pix = QPixmap(800, 600)
    pix.fill(Qt.GlobalColor.black)
    painter = QPainter(pix)
    try:
        vp._draw_assembly_hud_badge(painter)
    finally:
        painter.end()

    # Verify no emojis in viewport_3d.py _draw_assembly_hud_badge source
    import inspect
    badge_src = inspect.getsource(vp._draw_assembly_hud_badge)
    emoji_pattern = re.compile(
        r"[\U00010000-\U0010ffff]|[\u2600-\u26ff]|[\u2700-\u27bf]"
    )
    matches = emoji_pattern.findall(badge_src)
    assert len(matches) == 0, f"Found unexpected emojis in HUD badge: {matches}"
