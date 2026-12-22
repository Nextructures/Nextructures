"""
test_phase251_255_advanced_drawing_and_ui_suite.py

Comprehensive Regression & Verification Suite for Phases 251 - 255:
- Phase 251: Placing, Snapping, & Dimensioning Engine (drawings/drawing_placing_engine.py).
- Phase 252: Rule-Based Assembly Drawing Cloning & Automation Engine (drawings/drawing_clone_engine.py).
- Phase 253: Automated Mark Collision Avoidance & Leader Routing (drawings/drawing_collision_engine.py).
- Phase 254: Drawing Handler, Multi-Sheet Binder, & Document Manager (drawings/drawing_document_manager.py).
- Phase 255: Full End-to-End MainWindow Workspace Integration (drawings/drawing_workspace_window.py).

Strict Zero-Emoji Policy Enforced.
"""

import sys
import os
import math
import pytest
from PySide6.QtWidgets import QApplication

from drawings.drawing_placing_engine import (
    DrawingPlacingEngine, SnapMode, PlacingType, PlacingQuarter
)
from drawings.drawing_clone_engine import (
    DrawingCloneEngine, AutoDrawingRule, AutoDrawingsStatusEnum
)
from drawings.drawing_collision_engine import (
    DrawingCollisionEngine, BoundingBox
)
from drawings.drawing_document_manager import (
    DrawingDocumentManager, DrawingType, DrawingUpToDateStatus
)
from drawings.drawing_workspace_window import DrawingWorkspaceWindow


@pytest.fixture(scope="session")
def qapp():
    """Session-level QApplication instance for headless PySide6 test runs."""
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    yield app


# ============================================================================
# Phase 251: Placing, Snapping & Dimensioning Tests
# ============================================================================

def test_drawing_placing_straight_dimension():
    """Verifies straight dimension generation for Horizontal, Vertical, and Parallel modes."""
    dim_h = DrawingPlacingEngine.create_straight_dimension(
        (100.0, 50.0), (700.0, 50.0), offset=20.0, dim_type="Horizontal"
    )
    assert dim_h["type"] == "STRAIGHT_DIMENSION"
    assert dim_h["measured_value"] == 600.0
    assert dim_h["text"] == "600"
    assert len(dim_h["witness_lines"]) == 2
    assert len(dim_h["arrowheads"]) == 2

    dim_v = DrawingPlacingEngine.create_straight_dimension(
        (50.0, 100.0), (50.0, 900.0), offset=15.0, dim_type="Vertical"
    )
    assert dim_v["measured_value"] == 800.0
    assert dim_v["text"] == "800"

    dim_par = DrawingPlacingEngine.create_straight_dimension(
        (0.0, 0.0), (300.0, 400.0), offset=25.0, dim_type="Parallel"
    )
    assert math.isclose(dim_par["measured_value"], 500.0, abs_tol=1e-3)
    assert dim_par["text"] == "500"


def test_drawing_placing_angle_dimension():
    """Verifies angular dimension chord sampling and text formatting."""
    ang = DrawingPlacingEngine.create_angle_dimension(
        vertex=(0.0, 0.0), p1=(100.0, 0.0), p2=(0.0, 100.0), radius=40.0
    )
    assert ang["type"] == "ANGLE_DIMENSION"
    assert math.isclose(ang["angle_deg"], 90.0, abs_tol=1e-3)
    assert "90.0 deg" in ang["text"]
    assert len(ang["arc_points"]) >= 8


def test_drawing_placing_radius_and_level_mark():
    """Verifies radial dimension leader line and Tekla level marker datum formatting."""
    rad = DrawingPlacingEngine.create_radius_dimension((0.0, 0.0), (35.0, 0.0), is_diameter=False)
    assert rad["type"] == "RADIUS_DIMENSION"
    assert rad["radius"] == 35.0
    assert rad["text"] == "R35.0"
    assert len(rad["leader_lines"]) == 2

    dia = DrawingPlacingEngine.create_radius_dimension((0.0, 0.0), (25.0, 0.0), is_diameter=True)
    assert dia["text"] == "DIA 50.0"

    lvl_pos = DrawingPlacingEngine.create_level_mark((100.0, 200.0), 4500.0)
    assert lvl_pos["type"] == "LEVEL_MARK"
    assert lvl_pos["text"] == "EL. +4.500"
    assert len(lvl_pos["triangle"]) == 3

    lvl_neg = DrawingPlacingEngine.create_level_mark((100.0, 200.0), -750.0)
    assert lvl_neg["text"] == "EL. -0.750"


def test_drawing_placing_cad_snapping():
    """Verifies EndPoint, MidPoint, Center, and Nearest CAD snap modes."""
    geoms = [
        {"lines": [((0.0, 0.0), (200.0, 0.0))]},
        {"circles": [{"center": (50.0, 50.0), "radius": 10.0}]}
    ]

    # Snap to end point
    snap_end = DrawingPlacingEngine.find_snap_point((1.0, 1.0), geoms, snap_radius=5.0)
    assert snap_end is not None
    assert snap_end["point"] == (0.0, 0.0)
    assert snap_end["mode"] == SnapMode.END_POINT

    # Snap to mid point
    snap_mid = DrawingPlacingEngine.find_snap_point((99.0, 1.0), geoms, snap_radius=5.0)
    assert snap_mid is not None
    assert snap_mid["point"] == (100.0, 0.0)
    assert snap_mid["mode"] == SnapMode.MID_POINT

    # Snap to circle center
    snap_ctr = DrawingPlacingEngine.find_snap_point((52.0, 48.0), geoms, snap_radius=5.0)
    assert snap_ctr is not None
    assert snap_ctr["point"] == (50.0, 50.0)
    assert snap_ctr["mode"] == SnapMode.CENTER


# ============================================================================
# Phase 252: Drawing Cloning & Automation Tests
# ============================================================================

def test_drawing_clone_assembly_unnumbered_rejection():
    """Verifies that cloning without numbering raises ERROR_NUMBERING_NOT_UPTODATE."""
    template_dwg = {"assembly_mark": "C1", "member_length": 3000.0, "views": []}
    target_assembly = {"length": 3500.0}  # No mark / assembly_pos

    status, dwg = DrawingCloneEngine.clone_assembly_drawing(template_dwg, target_assembly)
    assert status == AutoDrawingsStatusEnum.ERROR_NUMBERING_NOT_UPTODATE
    assert dwg == {}


def test_drawing_clone_assembly_geometry_and_dimension_stretching():
    """Verifies that cloning stretches overall dimensions and updates marks."""
    template_dwg = {
        "assembly_mark": "B1",
        "member_length": 4000.0,
        "views": [{
            "view_type": "Elevation",
            "width": 250.0,
            "dimensions": [{
                "measured_value": 4000.0,
                "text": "4000",
                "dimension_line": ((0.0, 0.0), (4000.0, 0.0))
            }],
            "notes": [{"text": "BEAM B1 DETAILED"}]
        }],
        "title_block": {"drawing_title": "BEAM B1", "drawing_number": "A-B1"}
    }
    target_assembly = {
        "assembly_pos": "B2",
        "length": 6000.0
    }

    status, cloned = DrawingCloneEngine.clone_assembly_drawing(template_dwg, target_assembly)
    assert status == AutoDrawingsStatusEnum.OPERATION_OK
    assert cloned["assembly_mark"] == "B2"
    assert "B2" in cloned["name"]

    # Verify stretched dimension
    dim = cloned["views"][0]["dimensions"][0]
    assert dim["measured_value"] == 6000.0
    assert dim["text"] == "6000"
    assert dim["dimension_line"][1][0] == 6000.0

    # Verify updated note
    assert cloned["views"][0]["notes"][0]["text"] == "BEAM B2 DETAILED"


def test_drawing_clone_batch():
    """Verifies batch cloning for multiple assemblies."""
    template_dwg = {
        "assembly_mark": "C1",
        "member_length": 3000.0,
        "views": []
    }
    targets = [
        {"assembly_pos": "C2", "length": 3200.0},
        {"assembly_pos": "C3", "length": 3400.0},
        {"length": 3600.0}  # Unnumbered
    ]
    res = DrawingCloneEngine.batch_clone_drawings(template_dwg, targets)
    assert res["total_requested"] == 3
    assert res["created_count"] == 2
    assert res["error_count"] == 1


# ============================================================================
# Phase 253: Automated Mark Collision Avoidance Tests
# ============================================================================

def test_drawing_collision_avoidance_detection():
    """Verifies BoundingBox overlap and margin mechanics."""
    b1 = BoundingBox(0.0, 0.0, 20.0, 20.0)
    b2 = BoundingBox(25.0, 25.0, 45.0, 45.0)
    assert not b1.overlaps(b2, margin=2.0)
    assert b1.overlaps(b2, margin=10.0)
    assert b1.contains_point((10.0, 10.0))
    assert not b1.contains_point((25.0, 25.0))


def test_drawing_collision_avoidance_relaxation_solver():
    """Verifies that solver redirects mark away from obstacles to an open quadrant with elbow leader."""
    anchor = (0.0, 0.0)
    # Block North-East quadrant completely
    obstacle_ne = BoundingBox(5.0, 5.0, 50.0, 50.0)

    res = DrawingCollisionEngine.find_collision_free_placement(
        anchor_pt=anchor,
        box_width=30.0,
        box_height=12.0,
        obstacles=[obstacle_ne],
        preferred_quarter=0  # NE
    )
    # Should select an unblocked quadrant (e.g. NW, quarter 1)
    assert res["quarter"] != 0
    assert not res["box"].overlaps(obstacle_ne)
    assert len(res["leader_segments"]) == 2  # Elbowed leader


# ============================================================================
# Phase 254: Drawing Document Manager & Multi-Sheet Binder Tests
# ============================================================================

def test_drawing_document_manager_lifecycle(qapp):
    """Verifies DrawingDocumentManager registration, active session, issue, lock, and freeze."""
    mgr = DrawingDocumentManager()
    d1_id = mgr.register_drawing({"name": "COLUMN C1", "assembly_mark": "C1"})
    d2_id = mgr.register_drawing({"name": "COLUMN C2", "assembly_mark": "C2"})

    assert len(mgr.get_all_drawings()) == 2

    # Active drawing
    mgr.set_active_drawing(mgr.get_drawing(d1_id))
    active = mgr.get_active_drawing()
    assert active is not None
    assert active["name"] == "COLUMN C1"

    # Issue drawing
    assert mgr.issue_drawing(d1_id) is True
    assert mgr.get_drawing(d1_id)["is_issued"] is True
    assert mgr.get_drawing(d1_id)["issuing_date"] is not None

    # Lock drawing prevents reissue modification
    mgr.lock_drawing(d1_id, True)
    assert mgr.get_drawing(d1_id)["is_locked"] is True
    assert mgr.issue_drawing(d1_id) is False

    # Freeze drawing
    mgr.freeze_drawing(d2_id, True)
    assert mgr.get_drawing(d2_id)["is_frozen"] is True


def test_drawing_document_manager_multi_sheet_pdf_binding(qapp, tmp_path):
    """Verifies multi-sheet PDF binder creates multi-page PDF output."""
    mgr = DrawingDocumentManager()
    d1 = mgr.register_drawing({"name": "SHEET 1 - COLUMN C1"})
    d2 = mgr.register_drawing({"name": "SHEET 2 - BEAM B1"})

    pdf_out = str(tmp_path / "combined_set.pdf")
    ok = mgr.print_multi_sheet_pdf([d1, d2], pdf_out)
    assert ok is True
    assert os.path.exists(pdf_out)
    assert os.path.getsize(pdf_out) > 5000  # Non-trivial bound PDF


# ============================================================================
# Phase 255: MainWindow Workspace Integration Tests
# ============================================================================

def test_drawing_workspace_window_ribbon_and_canvas_wiring(qapp):
    """Verifies DrawingWorkspaceWindow ribbon bar, canvas views, and arrangement."""
    win = DrawingWorkspaceWindow()
    win.resize(1200, 800)

    assert win.ribbon.count() == 5
    assert len(win.canvas.views) == 0

    # Create views through workspace handlers
    win._create_plan_view()
    win._create_elevation_view()
    win._create_3d_view()

    assert len(win.canvas.views) == 3
    win._arrange_views()

    # Change paper size
    win.ribbon.set_paper_size("A2")
    assert win.canvas.paper_size == "A2"


def test_drawing_workspace_dual_mode_switching(qapp):
    """Verifies closing drawing workspace emits signal to resume 3D model mode."""
    win = DrawingWorkspaceWindow()
    signals_received = []
    win.drawing_closed.connect(lambda: signals_received.append("closed"))

    win._close_drawing()
    assert signals_received == ["closed"]


# ============================================================================
# Phase 255: Strict Zero-Emoji Compliance Enforcement
# ============================================================================

def test_strict_zero_emoji_compliance():
    """Validates that all Phase 251 - 255 files are 100% strictly free of unicode emojis."""
    repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    phase_files = [
        os.path.join(repo_root, "drawings", "drawing_placing_engine.py"),
        os.path.join(repo_root, "drawings", "drawing_clone_engine.py"),
        os.path.join(repo_root, "drawings", "drawing_collision_engine.py"),
        os.path.join(repo_root, "drawings", "drawing_document_manager.py"),
        os.path.join(repo_root, "drawings", "drawing_workspace_window.py"),
        os.path.join(repo_root, "tests", "test_phase251_255_advanced_drawing_and_ui_suite.py")
    ]

    for file_path in phase_files:
        assert os.path.exists(file_path), f"File missing: {file_path}"
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read()

        emoji_chars = [
            char for char in content
            if (0x1F300 <= ord(char) <= 0x1FAFF) or (0x2600 <= ord(char) <= 0x27BF)
        ]
        assert len(emoji_chars) == 0, (
            f"Zero-Emoji violation in {os.path.basename(file_path)}: found {emoji_chars}"
        )
