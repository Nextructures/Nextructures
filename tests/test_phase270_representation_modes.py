"""
test_phase270_representation_modes.py - Test Suite for True 5-Tier Representation Modes Parity.

Verifies canonical 5-tier representation state machine and shortcut accelerators:
- Parts 5-tier modes (Ctrl+1..5):
    1: Wireframe
    2: Shaded Wireframe
    3: Grayscale / Hidden Lines
    4: Rendered (Solid shaded)
    5: Show Only Selected
- Components & Fasteners 5-tier modes (Shift+1..5):
    1: Wireframe (bolt centerlines, hole cylinders, weld paths, rebar centerlines)
    2: Shaded Wireframe (fast crosshairs, translucent fastener bodies)
    3: Grayscale (solid fastener/weld/rebar geometry in neutral steel tone)
    4: Rendered (full volumetric ISO 4014 / DIN 6914 solid meshes, weld beads, ribbed rebar)
    5: Show Only Selected
- Keyboard shortcut dispatch: Ctrl+1..5 and Shift+1..5.
- End-to-end rendering on Viewport3D across all 5 tiers.

Strict Zero-Emoji Policy Enforced.
"""

import sys
import os
import pytest
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QPainter, QImage, QColor
from PySide6.QtCore import Qt

from gui.viewport.representation_controller import (
    RepresentationController, RepresentationTier
)
from gui.viewport_3d import Viewport3D


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


# -----------------------------------------------------------------------------
# 1. RepresentationTier Enum Tests
# -----------------------------------------------------------------------------

def test_representation_tier_from_string():
    """Validates alias and string resolution for representation tiers."""
    assert RepresentationTier.from_string("1") == RepresentationTier.WIREFRAME
    assert RepresentationTier.from_string("wireframe") == RepresentationTier.WIREFRAME
    assert RepresentationTier.from_string("WIRE") == RepresentationTier.WIREFRAME

    assert RepresentationTier.from_string("2") == RepresentationTier.SHADED
    assert RepresentationTier.from_string("shaded") == RepresentationTier.SHADED
    assert RepresentationTier.from_string("x-ray") == RepresentationTier.SHADED

    assert RepresentationTier.from_string("3") == RepresentationTier.GRAYSCALE
    assert RepresentationTier.from_string("hiddenlines") == RepresentationTier.GRAYSCALE
    assert RepresentationTier.from_string("grayscale") == RepresentationTier.GRAYSCALE

    assert RepresentationTier.from_string("4") == RepresentationTier.RENDERED
    assert RepresentationTier.from_string("rendered") == RepresentationTier.RENDERED
    assert RepresentationTier.from_string("solid") == RepresentationTier.RENDERED

    assert RepresentationTier.from_string("5") == RepresentationTier.SHOW_ONLY_SELECTED
    assert RepresentationTier.from_string("showonlyselected") == RepresentationTier.SHOW_ONLY_SELECTED
    assert RepresentationTier.from_string("only_selected") == RepresentationTier.SHOW_ONLY_SELECTED


# -----------------------------------------------------------------------------
# 2. RepresentationController State Machine Tests
# -----------------------------------------------------------------------------

def test_representation_controller_part_tiers():
    """Validates part tier transitions and render style evaluations."""
    rc = RepresentationController()
    assert rc.get_part_tier() == RepresentationTier.RENDERED
    assert rc.get_part_tier_name() == "Rendered"

    base_fill = QColor("#ef5350")  # Class 2 Red
    base_border = QColor("#c62828")

    # Tier 1: Wireframe
    rc.set_part_tier("Wireframe")
    assert rc.get_part_tier() == RepresentationTier.WIREFRAME
    style1 = rc.get_part_render_style(base_fill, base_border, is_selected=False)
    assert style1["visible"] is True
    assert style1["wire_only"] is True
    assert style1["draw_faces"] is False
    assert style1["opacity"] == 0.0

    # Tier 2: Shaded
    rc.set_part_tier(2)
    assert rc.get_part_tier() == RepresentationTier.SHADED
    style2 = rc.get_part_render_style(base_fill, base_border, is_selected=False)
    assert style2["visible"] is True
    assert style2["wire_only"] is False
    assert style2["draw_faces"] is True
    assert style2["opacity"] == 0.25

    # Tier 3: Grayscale / HiddenLines
    rc.set_part_tier("HiddenLines")
    assert rc.get_part_tier() == RepresentationTier.GRAYSCALE
    style3 = rc.get_part_render_style(base_fill, base_border, is_selected=False)
    assert style3["visible"] is True
    assert style3["fill"] == rc.gray_fill
    assert style3["border"] == rc.gray_border

    # Tier 4: Rendered
    rc.set_part_tier(4)
    assert rc.get_part_tier() == RepresentationTier.RENDERED
    style4 = rc.get_part_render_style(base_fill, base_border, is_selected=False)
    assert style4["visible"] is True
    assert style4["opacity"] == 1.0

    # Tier 5: Show Only Selected
    rc.set_part_tier(5)
    assert rc.get_part_tier() == RepresentationTier.SHOW_ONLY_SELECTED
    style5_unsel = rc.get_part_render_style(base_fill, base_border, is_selected=False)
    assert style5_unsel["visible"] is False
    style5_sel = rc.get_part_render_style(base_fill, base_border, is_selected=True)
    assert style5_sel["visible"] is True


def test_representation_controller_component_fidelity():
    """Validates fastener, weld, and rebar fidelity resolution across all 5 tiers."""
    rc = RepresentationController()

    # Tier 1: Wireframe
    rc.set_component_tier(1)
    bolt1 = rc.resolve_bolt_representation(is_selected=False)
    assert bolt1["show_centerline"] is True
    assert bolt1["show_solid_mesh"] is False

    weld1 = rc.resolve_weld_representation(is_selected=False)
    assert weld1["show_path"] is True
    assert weld1["show_mesh"] is False

    rebar1 = rc.resolve_rebar_representation(is_selected=False)
    assert rebar1["fidelity"] == "CENTERLINE"
    assert rebar1["render_solid"] is False

    # Tier 2: Shaded
    rc.set_component_tier(2)
    bolt2 = rc.resolve_bolt_representation(is_selected=False)
    assert bolt2["show_crosshair"] is True
    assert bolt2["show_solid_mesh"] is True
    assert bolt2["alpha"] == 80

    weld2 = rc.resolve_weld_representation(is_selected=False)
    assert weld2["show_scallops"] is True
    assert weld2["alpha"] == 100

    # Tier 3: Grayscale
    rc.set_component_tier(3)
    bolt3 = rc.resolve_bolt_representation(is_selected=False)
    assert bolt3["grayscale"] is True
    assert bolt3["show_solid_mesh"] is True

    weld3 = rc.resolve_weld_representation(is_selected=False)
    assert weld3["grayscale"] is True

    rebar3 = rc.resolve_rebar_representation(is_selected=False)
    assert rebar3["grayscale"] is True

    # Tier 4: Rendered
    rc.set_component_tier(4)
    bolt4 = rc.resolve_bolt_representation(is_selected=False)
    assert bolt4["grayscale"] is False
    assert bolt4["show_solid_mesh"] is True

    # Tier 5: Show Only Selected
    rc.set_component_tier(5)
    bolt5_unsel = rc.resolve_bolt_representation(is_selected=False)
    assert bolt5_unsel["visible"] is False
    bolt5_sel = rc.resolve_bolt_representation(is_selected=True)
    assert bolt5_sel["visible"] is True


def test_keyboard_shortcut_dispatch():
    """Validates dispatch of Ctrl+1..5 (Parts) and Shift+1..5 (Components)."""
    rc = RepresentationController()

    # Ctrl+1 -> Parts Wireframe
    res = rc.handle_shortcut(key_number=1, is_ctrl=True, is_shift=False)
    assert res == ("PARTS", "Wireframe")
    assert rc.get_part_tier() == RepresentationTier.WIREFRAME

    # Ctrl+3 -> Parts HiddenLines
    res = rc.handle_shortcut(key_number=3, is_ctrl=True, is_shift=False)
    assert res == ("PARTS", "HiddenLines")
    assert rc.get_part_tier() == RepresentationTier.GRAYSCALE

    # Shift+2 -> Components Shaded
    res = rc.handle_shortcut(key_number=2, is_ctrl=False, is_shift=True)
    assert res == ("COMPONENTS", "Shaded")
    assert rc.get_component_tier() == RepresentationTier.SHADED

    # Shift+4 -> Components Rendered
    res = rc.handle_shortcut(key_number=4, is_ctrl=False, is_shift=True)
    assert res == ("COMPONENTS", "Rendered")
    assert rc.get_component_tier() == RepresentationTier.RENDERED


# -----------------------------------------------------------------------------
# 3. Viewport3D End-to-End Representation Test
# -----------------------------------------------------------------------------

def test_viewport3d_rendering_all_tiers(qapp):
    """Verifies that Viewport3D renders all 5 tiers of parts and components without exceptions."""
    vp = Viewport3D()
    vp.resize(800, 600)
    img = QImage(800, 600, QImage.Format.Format_ARGB32)
    painter = QPainter(img)

    part_modes = ["Wireframe", "Shaded", "HiddenLines", "Rendered", "ShowOnlySelected"]
    comp_modes = ["Wireframe", "Shaded", "HiddenLines", "Rendered", "ShowOnlySelected"]

    bolt_group = {
        "id": 201,
        "type": "BOLT_GROUP",
        "cx": 1000.0, "cy": 500.0, "cz": 2000.0,
        "bolt_size": 20.0,
        "grip_length": 35.0,
        "positions": [(1000.0, 500.0, 2000.0), (1060.0, 500.0, 2000.0)]
    }

    weld = {
        "id": 202,
        "type": "WELD",
        "start_point": (0.0, 0.0, 2000.0),
        "end_point": (500.0, 0.0, 2000.0),
        "size": 6.0,
        "shop_weld": True
    }

    rebar_cage = {
        "main_bars": [{"points": [(0.0, 0.0, 0.0), (0.0, 0.0, 3000.0)]}],
        "stirrups": [{"points": [(0.0, 0.0, 500.0), (300.0, 0.0, 500.0), (300.0, 300.0, 500.0), (0.0, 0.0, 500.0)]}]
    }

    for p_mode in part_modes:
        vp.set_display_mode(p_mode)
        assert vp.get_display_mode() == p_mode

    for c_mode in comp_modes:
        vp.set_component_display_mode(c_mode)
        assert vp.get_component_display_mode() == c_mode

        # Draw components in active mode
        vp._draw_bolt_group(painter, bolt_group, is_selected=False)
        vp._draw_weld(painter, weld, is_selected=False)
        vp._draw_rebar_cage(painter, rebar_cage, is_selected=False)

    painter.end()


def test_strict_zero_emoji_compliance():
    """Enforces zero emojis in test source."""
    with open(__file__, "r", encoding="utf-8") as f:
        content = f.read()
    for char in content:
        code = ord(char)
        assert not (0x1F300 <= code <= 0x1FAD6 or 0x2600 <= code <= 0x27BF), f"Found emoji U+{code:X}"
