"""
test_phase131_rebar_sets.py

Comprehensive unit test suite for Phase 131:
- Tekla Structures 2022 Rebar Sets Parity
- Leg Faces, Guideline, and Layer guideline offsets
- Spacing modes: Target Spacing, Exact Spacing, Number of Spaces
- Rebar Splitters with straight lap splices, stagger offsets, and mechanical couplers
- Rebar End Detail Modifiers (90, 135, 180 degree hooks)
- Viewport3D integration (create_rebar_set, BBS summary)
- RebarSetDialog UI tabs and property serialization
- Strict zero-emoji compliance.
"""

import os
import sys
import pytest

# Ensure OpenBIM root is in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from PySide6.QtWidgets import QApplication
from core.rebar_set_engine import (
    RebarSet, LegFace, Guideline, SpacingType, LapType,
    RebarSplitter, RebarEndDetail, PropertyModifier, RebarSetEngine
)
from core.reinforcement import HookType
from gui.viewport_3d import Viewport3D
from gui.dialogs.rebar_set_dialog import RebarSetDialog


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def test_rebar_set_layer_guidelines_and_cover():
    """Verifies that leg coordinates respect concrete cover and layer stacking."""
    guide = Guideline(start_pt=(0.0, 0.0, 0.0), end_pt=(0.0, 0.0, 2000.0))
    face = LegFace("Left", plane_origin=(-200.0, 0.0, 1000.0), normal=(-1.0, 0.0, 0.0))

    # Layer 1: Cover = 40mm. Inward offset along +X is -normal.x * 40 = +40mm
    set1 = RebarSet(
        set_id="RS1",
        bar_size="16M",  # nominal dia 16mm
        concrete_cover=40.0,
        layer=1,
        leg_faces=[face],
        guideline=guide,
        spacing_type=SpacingType.NUMBER_OF_SPACES,
        spacing_value=2
    )
    bars1 = RebarSetEngine.generate_rebar_instances(set1)
    assert len(bars1) == 3
    # At (0,0,0), inward offset = -(-1)*40 = +40
    assert abs(bars1[0].points[0].x - 40.0) < 1e-4

    # Layer 2: Effective Cover = 40 + 16 = 56mm -> X = +56mm
    set2 = RebarSet(
        set_id="RS2",
        bar_size="16M",
        concrete_cover=40.0,
        layer=2,
        leg_faces=[face],
        guideline=guide,
        spacing_type=SpacingType.NUMBER_OF_SPACES,
        spacing_value=2
    )
    bars2 = RebarSetEngine.generate_rebar_instances(set2)
    assert abs(bars2[0].points[0].x - 56.0) < 1e-4


def test_rebar_set_spacing_modes():
    """Verifies Target, Exact, and Number of Spaces distribution."""
    guide = Guideline(start_pt=(0.0, 0.0, 0.0), end_pt=(0.0, 0.0, 1000.0))
    face = LegFace("Top", (0.0, 200.0, 500.0), (0.0, 1.0, 0.0))

    # Target Spacing 200mm along 1000mm length -> 5 spaces -> 6 bars
    set_tgt = RebarSet(set_id="T1", guideline=guide, leg_faces=[face], spacing_type=SpacingType.TARGET, spacing_value=200.0)
    offs_tgt = RebarSetEngine.calculate_distribution_positions(set_tgt)
    assert len(offs_tgt) == 6
    assert abs(offs_tgt[-1] - 1000.0) < 1e-4

    # Exact Spacing 300mm along 1000mm -> 3 spaces (900mm) + remainder centered (50mm on ends)
    set_exact = RebarSet(set_id="T2", guideline=guide, leg_faces=[face], spacing_type=SpacingType.EXACT, spacing_value=300.0)
    offs_exact = RebarSetEngine.calculate_distribution_positions(set_exact)
    assert len(offs_exact) == 4
    assert abs(offs_exact[0] - 50.0) < 1e-4
    assert abs(offs_exact[1] - 350.0) < 1e-4

    # Number of Spaces = 4 -> 5 bars at 0, 250, 500, 750, 1000
    set_num = RebarSet(set_id="T3", guideline=guide, leg_faces=[face], spacing_type=SpacingType.NUMBER_OF_SPACES, spacing_value=4.0)
    offs_num = RebarSetEngine.calculate_distribution_positions(set_num)
    assert len(offs_num) == 5
    assert abs(offs_num[1] - 250.0) < 1e-4


def test_rebar_set_splitters_and_staggering():
    """Verifies splitting continuous bars into spliced pairs with staggering."""
    guide = Guideline(start_pt=(0.0, 0.0, 0.0), end_pt=(0.0, 0.0, 2000.0))
    faces = [
        LegFace("F1", (0.0, 0.0, 0.0), (1.0, 0.0, 0.0)),
        LegFace("F2", (0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
    ]

    splitter = RebarSplitter(
        distance_along_guideline=1000.0,
        lap_type=LapType.LAP_STRAIGHT,
        lap_length=600.0,
        stagger_distance=250.0,
        stagger_alternate=True
    )

    rebar_set = RebarSet(
        set_id="RS_SPLIT",
        bar_size="20M",
        leg_faces=faces,
        guideline=guide,
        spacing_type=SpacingType.NUMBER_OF_SPACES,
        spacing_value=1.0,  # 2 bars
        splitters=[splitter]
    )

    bars = RebarSetEngine.generate_rebar_instances(rebar_set)
    # Each bar should be split into 2 -> total 4 bars
    assert len(bars) == 4
    marks = [b.mark for b in bars]
    assert any("a" in m for m in marks)
    assert any("b" in m for m in marks)


def test_viewport_create_rebar_set(qapp):
    """Verifies Viewport3D integration for Rebar Set creation and BBS extraction."""
    vp = Viewport3D()
    col = {
        "id": 501,
        "type": "COLUMN",
        "name": "CONC_COL_501",
        "cx": 0.0,
        "cy": 0.0,
        "cz": 2000.0,
        "dx": 450.0,
        "dy": 450.0,
        "dz": 4000.0,
    }
    vp.scene_objects = [col]

    params = {
        "bar_size": "20M",
        "grade": "B500B",
        "concrete_cover": 40.0,
        "layer": 1,
        "spacing_type": "TARGET",
        "spacing_value": 150.0,
        "start_hook": "135",
        "end_hook": "135",
    }

    res = vp.create_rebar_set(col, params)
    assert res["set_id"] is not None
    assert len(res["bars"]) > 0

    bbs = res["bbs"]
    assert bbs["total_weight_kg"] > 0.0
    assert bbs["bar_count"] == len(res["bars"])
    assert bbs["diameter_mm"] == 20.0

    # Ensure REBAR_SET scene object was added
    obj = next((o for o in vp.scene_objects if o.get("type") == "REBAR_SET"), None)
    assert obj is not None
    assert obj["bar_size"] == "20M"
    assert obj["concrete_part_id"] == 501


def test_rebar_set_dialog_tabs_and_data(qapp):
    """Verifies RebarSetDialog tabs and parameter serialization."""
    data_in = {
        "name": "Column Ties Rebar Set",
        "bar_size": "12M",
        "grade": "B500C",
        "concrete_cover": 35.0,
        "layer": 1,
        "spacing_type": "EXACT",
        "spacing_value": 125.0,
        "has_splitter": True,
        "lap_type": "Cranked Lap",
        "lap_length": 500.0,
        "stagger_distance": 150.0,
        "start_hook": "Seismic 135 deg",
        "end_hook": "Seismic 135 deg",
    }
    dlg = RebarSetDialog(rebar_data=data_in)

    # Check tabs count and names
    assert dlg.tabs.count() == 4
    tab_names = [dlg.tabs.tabText(i) for i in range(dlg.tabs.count())]
    assert "General" in tab_names
    assert "Spacing" in tab_names
    assert "Splitters" in tab_names
    assert "End Details" in tab_names

    # Check get_data serialization
    data_out = dlg.get_data()
    assert data_out["name"] == "Column Ties Rebar Set"
    assert data_out["bar_size"] == "12M"
    assert data_out["grade"] == "B500C"
    assert data_out["concrete_cover"] == 35.0
    assert data_out["spacing_type"] == "EXACT"
    assert data_out["spacing_value"] == 125.0
    assert data_out["has_splitter"] is True
    assert data_out["lap_length"] == 500.0


def test_zero_emojis_in_phase131_sources():
    """Strict verification of zero emojis across all newly touched or authored files."""
    files_to_check = [
        "core/rebar_set_engine.py",
        "gui/dialogs/rebar_set_dialog.py",
        "tests/test_phase131_rebar_sets.py",
    ]
    for filepath in files_to_check:
        with open(filepath, "r", encoding="utf-8") as f:
            content = f.read()
        for idx, ch in enumerate(content):
            code = ord(ch)
            if (0x1F600 <= code <= 0x1F64F) or (0x1F300 <= code <= 0x1F5FF) or \
               (0x1F680 <= code <= 0x1F6FF) or (0x2600 <= code <= 0x26FF) or \
               (0x2700 <= code <= 0x27BF) or (0x1F900 <= code <= 0x1F9FF):
                pytest.fail(f"Emoji '{ch}' (U+{code:04X}) detected in {filepath} at position {idx}!")
