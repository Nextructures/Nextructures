"""
tests/test_phase205_210_dimension_rules_suite.py

Verification suite for Milestone O (Phases 205 - 210):
Tekla Structures 2022 Rule-Based Automated Drawing Dimensioning Suite.
Covers overall dimensions, hole chain segments, secondary part locating,
dimension line stacking offsets, revision clouds, and headless UI dialog.
Strictly adheres to Zero-Emoji Policy.
"""

import pytest
import os
from PySide6.QtWidgets import QApplication

from core.rule_based_dimension_engine import (
    RuleBasedDimensionEngine,
    DimensionRuleType,
    DimensionChain2D,
    DimensionPoint2D,
    RevisionCloud2D,
)
from gui.dialogs.dimension_rules_dialog import DimensionRulesDialog


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance()
    if not app:
        app = QApplication([])
    return app


def test_phase205_overall_dimensions_generation():
    """Phase 205: Verifies horizontal and vertical overall dimension chains."""
    engine = RuleBasedDimensionEngine(base_offset=30.0)
    part = {
        "id": 101,
        "start_point": (0.0, 0.0, 0.0),
        "end_point": (6000.0, 0.0, 0.0),
        "height": 300.0,
    }
    chains = engine.create_overall_dimensions(part)
    assert len(chains) == 2

    # Horizontal chain
    c_h = chains[0]
    assert c_h.direction == (1.0, 0.0)
    assert c_h.total_length() == 6000.0
    assert c_h.dimension_texts == ["6000"]
    assert c_h.offset_distance == 30.0

    # Vertical chain
    c_v = chains[1]
    assert c_v.direction == (0.0, 1.0)
    assert c_v.total_length() == 300.0
    assert c_v.dimension_texts == ["300"]


def test_phase206_hole_chain_dimensions_segment_calculation():
    """Phase 206: Verifies chain dimension from datum through all bolt holes to end."""
    engine = RuleBasedDimensionEngine(base_offset=30.0, stack_spacing=20.0)
    part = {
        "id": 102,
        "start_point": (0.0, 0.0, 0.0),
        "end_point": (6000.0, 0.0, 0.0),
    }
    # Holes at 100, 180, 5820, 5900
    chain = engine.create_hole_chain_dimensions(part, [100.0, 180.0, 5820.0, 5900.0])
    assert chain is not None
    assert chain.total_length() == 6000.0
    assert chain.offset_distance == 50.0  # base 30 + stack 20

    segs = chain.calculate_segments()
    # Segments: 0->100 (100), 100->180 (80), 180->5820 (5640), 5820->5900 (80), 5900->6000 (100)
    assert segs == [100.0, 80.0, 5640.0, 80.0, 100.0]
    assert sum(segs) == 6000.0


def test_phase207_secondary_part_location_dimensions():
    """Phase 207: Verifies running dimensions locating secondary connections."""
    engine = RuleBasedDimensionEngine(base_offset=30.0, stack_spacing=20.0)
    part = {
        "id": 103,
        "start_point": (0.0, 0.0, 0.0),
        "end_point": (6000.0, 0.0, 0.0),
    }
    # Secondary attached at midspan 3000
    chain = engine.create_secondary_part_dimensions(part, [3000.0])
    assert chain is not None
    assert chain.total_length() == 3000.0
    assert chain.calculate_segments() == [3000.0]


def test_phase208_dimension_stacking_offsets():
    """Phase 208: Verifies stacked offsets between overall, hole, and secondary chains."""
    engine = RuleBasedDimensionEngine(base_offset=35.0, stack_spacing=25.0)
    part = {"id": 104, "start_point": (0.0, 0.0, 0.0), "end_point": (4000.0, 0.0, 0.0), "height": 250.0}

    c_ov = engine.create_overall_dimensions(part)[0]
    c_hole = engine.create_hole_chain_dimensions(part, [200.0, 3800.0])
    c_sec = engine.create_secondary_part_dimensions(part, [2000.0])

    assert c_ov.offset_distance == 35.0
    assert c_hole.offset_distance == 60.0   # 35 + 25
    assert c_sec.offset_distance == 85.0    # 35 + 50


def test_phase209_revision_cloud_scallop_generation():
    """Phase 209: Verifies continuous scallop arc point generation around modified object."""
    engine = RuleBasedDimensionEngine()
    part = {
        "id": 105,
        "start_point": (0.0, 0.0, 0.0),
        "end_point": (2000.0, 0.0, 0.0),
        "height": 400.0,
    }
    cloud = engine.generate_revision_cloud(part, rev_mark="C")
    assert cloud.revision_mark == "C"
    assert len(cloud.arc_points) >= 12
    # Verify bounds encompass the part
    xs = [p[0] for p in cloud.arc_points]
    ys = [p[1] for p in cloud.arc_points]
    assert min(xs) < 0.0 and max(xs) > 2000.0
    assert min(ys) < 0.0 and max(ys) > 400.0


def test_phase210_dimension_rules_dialog_headless(qapp):
    """Phase 210: Verifies headless DimensionRulesDialog rule execution and table population."""
    dlg = DimensionRulesDialog()
    assert dlg.tabs.count() == 2

    applied_chains = []
    dlg.rules_applied.connect(lambda chs: applied_chains.extend(chs))
    dlg._on_apply_rules()

    assert len(applied_chains) >= 3
    assert dlg.tbl_chains.rowCount() >= 3
    assert dlg.tabs.currentIndex() == 1


def test_zero_emojis_in_source():
    """Enforces zero emojis in Milestone O source files."""
    files_to_check = [
        os.path.join(os.path.dirname(__file__), "..", "core", "rule_based_dimension_engine.py"),
        os.path.join(os.path.dirname(__file__), "..", "gui", "dialogs", "dimension_rules_dialog.py"),
        os.path.abspath(__file__),
    ]
    for file_path in files_to_check:
        with open(file_path, "r", encoding="utf-8") as f:
            for line_no, line in enumerate(f, start=1):
                for ch in line:
                    code = ord(ch)
                    assert not (0x1F300 <= code <= 0x1FAFF or 0x2700 <= code <= 0x27BF), (
                        f"Emoji detected in {os.path.basename(file_path)} line {line_no}: {ch!r} (U+{code:04X})"
                    )
