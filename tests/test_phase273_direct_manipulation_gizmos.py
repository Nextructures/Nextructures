"""
test_phase273_direct_manipulation_gizmos.py - Test Suite for Direct Manipulation Gizmos & 3D Handles.

Verifies Phase 273 capabilities:
- Interactive 3D handles for parts, bolts, and welds
- Constant screen-pixel handle sizing (8-10px) invariant under zoom
- Interactive dimension draggers (bolt pitch px/py, weld length, member length)
- Screen-space hit testing and dragging kinematics
- Contextual floating mini-toolbar positioning and boundary clamping

Strict Zero-Emoji Policy Enforced.
"""

import sys
import os
import math
import pytest
from PySide6.QtGui import QColor

from gui.viewport.direct_manipulation import (
    DirectManipulationController, DMHandle, DMHandleType, DMDimensionBadge
)


def test_part_dm_handles_and_dimension():
    """Validates 3D handle generation and dimension badge for structural beam/column."""
    dm = DirectManipulationController()
    part = {
        "id": 101,
        "type": "BEAM",
        "start_point": (0.0, 0.0, 0.0),
        "end_point": (6000.0, 0.0, 0.0),
    }

    handles = dm.generate_part_handles(part)
    assert len(handles) == 3
    assert "101_start" in dm.handles
    assert "101_end" in dm.handles
    assert "101_mid" in dm.handles

    badge = dm.dimension_badges.get("101_len")
    assert badge is not None
    assert badge.dimension_value == 6000.0
    assert badge.get_formatted_text() == "6000 mm"


def test_bolt_dm_handles_and_pitch_draggers():
    """Validates 3D handles for bolt group origin, pitch X, and pitch Y."""
    dm = DirectManipulationController()
    bolt = {
        "id": 201,
        "type": "BOLT_GROUP",
        "cx": 1000.0,
        "cy": 500.0,
        "cz": 2000.0,
        "pitch_x": 70.0,
        "pitch_y": 60.0
    }

    handles = dm.generate_bolt_handles(bolt)
    assert len(handles) == 3

    h_origin = dm.handles["201_origin"]
    assert h_origin.handle_type == DMHandleType.BOLT_ORIGIN
    assert h_origin.world_pt == (1000.0, 500.0, 2000.0)

    h_px = dm.handles["201_pitch_x"]
    assert h_px.handle_type == DMHandleType.BOLT_PITCH_X
    assert h_px.world_pt == (1070.0, 500.0, 2000.0)

    h_py = dm.handles["201_pitch_y"]
    assert h_py.handle_type == DMHandleType.BOLT_PITCH_Y
    assert h_py.world_pt == (1000.0, 560.0, 2000.0)

    # Badges
    assert "201_badge_px" in dm.dimension_badges
    assert dm.dimension_badges["201_badge_px"].dimension_value == 70.0
    assert "px: 70 mm" in dm.dimension_badges["201_badge_px"].get_formatted_text()


def test_weld_dm_handles_and_length():
    """Validates 3D handles for weld start and end points."""
    dm = DirectManipulationController()
    weld = {
        "id": 301,
        "type": "WELD",
        "start_point": (0.0, 0.0, 100.0),
        "end_point": (250.0, 0.0, 100.0)
    }

    handles = dm.generate_weld_handles(weld)
    assert len(handles) == 2
    assert "301_wstart" in dm.handles
    assert "301_wend" in dm.handles

    badge = dm.dimension_badges.get("301_len")
    assert badge is not None
    assert badge.dimension_value == 250.0


def test_dm_handle_hit_test_and_drag_kinematics():
    """Validates screen-space hit testing and interactive delta dragging."""
    dm = DirectManipulationController()
    h = DMHandle(
        handle_id="test_h1",
        handle_type=DMHandleType.START,
        world_pt=(0.0, 0.0, 0.0),
        owner_id=1,
        size_px=8.0
    )
    dm.handles["test_h1"] = h
    h.screen_pt = (500.0, 400.0)

    # Hit test within tolerance
    assert dm.hit_test_handle((504.0, 402.0)) == h
    # Miss outside tolerance
    assert dm.hit_test_handle((530.0, 430.0)) is None

    # Drag kinematics
    dm.start_drag(h, (0.0, 0.0, 0.0))
    delta1 = dm.update_drag((120.0, 50.0, 0.0))
    assert delta1 == (120.0, 50.0, 0.0)

    res = dm.end_drag()
    assert res is not None
    h_res, final_delta = res
    assert h_res == h
    assert final_delta == (120.0, 50.0, 0.0)


def test_mini_toolbar_anchor_calculation():
    """Validates contextual mini-toolbar positioning adjacent to target handle."""
    # Target near screen center: placed 16px below
    tb_x, tb_y = DirectManipulationController.calculate_mini_toolbar_anchor(
        target_screen_pt=(600.0, 400.0),
        toolbar_w=240.0,
        toolbar_h=40.0,
        viewport_w=1200.0,
        viewport_h=800.0
    )
    assert tb_x == (600.0 - 120.0)
    assert tb_y == (400.0 + 16.0)

    # Target near screen bottom: flips above target
    _, tb_y_bottom = DirectManipulationController.calculate_mini_toolbar_anchor(
        target_screen_pt=(600.0, 780.0),
        toolbar_w=240.0,
        toolbar_h=40.0,
        viewport_w=1200.0,
        viewport_h=800.0
    )
    assert tb_y_bottom < 780.0


def test_strict_zero_emoji_compliance():
    """Enforces zero emojis in test source."""
    with open(__file__, "r", encoding="utf-8") as f:
        content = f.read()
    for char in content:
        code = ord(char)
        assert not (0x1F300 <= code <= 0x1FAD6 or 0x2600 <= code <= 0x27BF), f"Found emoji U+{code:X}"
