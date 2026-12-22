"""
test_sprint26_tekla_gap_interaction.py

Unit tests for Tekla Structures 2022-grade Gap handling across OpenBIM / NexTructures:
1. 3D Minimum Distance & Clearance Calculation (Inquire Minimum Distance) in core/clash_detection.py
2. Parametric Connection Clearance Gaps & Beam Cutbacks in core/connection_solver.py
3. Structural Analysis Model Joint Gap Solver in core/fea_solver.py
4. Floating Mini Toolbar and Viewport 3D Multi-Selection Gap Interaction
"""

import math
import sys
import pytest
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt, QPointF

# Ensure single QApplication
app = QApplication.instance() or QApplication(sys.argv)

from core.clash_detection import calculate_element_gap
from core.connection_solver import (
    TeklaConnectionSolver,
    TeklaComponentType,
    IntersectionType
)
from core.fea_solver import FEASolver3D, RigidLink3D
from gui.floating_mini_toolbar import FloatingMiniToolbar
from gui.viewport_3d import Viewport3D


# =============================================================================
# 1. 3D Minimum Distance & Gap Measurement Tests
# =============================================================================

def test_calculate_element_gap_parallel():
    """Verify clear gap between two parallel members."""
    elem1 = {"id": 1, "cx": 0.0, "cy": 0.0, "cz": 0.0, "dx": 200.0, "dy": 200.0, "dz": 3000.0}
    elem2 = {"id": 2, "cx": 250.0, "cy": 0.0, "cz": 0.0, "dx": 200.0, "dy": 200.0, "dz": 3000.0}

    res = calculate_element_gap(elem1, elem2)
    assert res["is_clashing"] is False
    assert abs(res["gap_distance"] - 50.0) < 0.1
    assert abs(res["dx"] - 50.0) < 0.1
    assert res["dy"] == 0.0
    assert res["dz"] == 0.0
    assert res["point_a"][0] == 100.0
    assert res["point_b"][0] == 150.0


def test_calculate_element_gap_clash():
    """Verify detection of solid penetration / clashing members."""
    elem1 = {"id": 1, "cx": 0.0, "cy": 0.0, "cz": 0.0, "dx": 300.0, "dy": 300.0, "dz": 3000.0}
    elem2 = {"id": 2, "cx": 250.0, "cy": 0.0, "cz": 0.0, "dx": 300.0, "dy": 300.0, "dz": 3000.0}

    res = calculate_element_gap(elem1, elem2)
    assert res["is_clashing"] is True
    assert res["gap_distance"] == 0.0
    assert res["penetration"] > 0.0


# =============================================================================
# 2. Connection Solver Parametric Clearance Gap Tests
# =============================================================================

def test_shear_tab_146_clearance_gap_cutback():
    """Verify Shear Tab 146 trims secondary beam by clearance_gap."""
    solver = TeklaConnectionSolver()
    col = solver.normalize_member({
        "id": 1, "type": "COLUMN", "profile": "HEA300",
        "start_point": (0, 0, 0), "end_point": (0, 0, 4000),
        "cx": 0, "cy": 0, "cz": 2000, "dx": 300, "dy": 300, "dz": 4000
    })
    beam = solver.normalize_member({
        "id": 2, "type": "BEAM", "profile": "IPE300",
        "start_point": (0, 0, 4000), "end_point": (6000, 0, 4000),
        "cx": 3000, "cy": 0, "cz": 4000, "dx": 6000, "dy": 150, "dz": 300
    })

    conn = solver.generate_shear_tab_146(
        primary_member=col,
        secondary_beam=beam,
        connection_point=(150.0, 0.0, 4000.0),
        clearance_gap=10.0
    )

    assert conn.component_number == TeklaComponentType.SHEAR_TAB_146
    assert conn.clearance_gap == 10.0
    assert conn.fitted_secondary_endpoint is not None
    assert abs(conn.fitted_secondary_endpoint[0] - 160.0) < 0.1
    assert abs(conn.cutback_length - 160.0) < 0.1
    assert conn.attributes["clearance_gap"] == 10.0


def test_clip_angle_141_clearance_gap_cutback():
    """Verify Clip Angle 141 applies clearance_gap."""
    solver = TeklaConnectionSolver()
    col = solver.normalize_member({
        "id": 1, "type": "COLUMN", "profile": "W12X40",
        "start_point": (0, 0, 0), "end_point": (0, 0, 4000),
        "cx": 0, "cy": 0, "cz": 2000, "dx": 300, "dy": 300, "dz": 4000
    })
    beam = solver.normalize_member({
        "id": 2, "type": "BEAM", "profile": "W14X30",
        "start_point": (150, 0, 4000), "end_point": (6000, 0, 4000),
        "cx": 3075, "cy": 0, "cz": 4000, "dx": 5850, "dy": 170, "dz": 350
    })

    conn = solver.generate_clip_angle_141(
        primary_member=col,
        secondary_beam=beam,
        connection_point=(150.0, 0.0, 4000.0),
        clearance_gap=12.0
    )

    assert conn.component_number == TeklaComponentType.CLIP_ANGLE_141
    assert conn.clearance_gap == 12.0
    assert abs(conn.fitted_secondary_endpoint[0] - 162.0) < 0.1


def test_end_plate_144_generation():
    """Verify standard Tekla End Plate 144 generation."""
    solver = TeklaConnectionSolver()
    col = solver.normalize_member({
        "id": 1, "type": "COLUMN", "profile": "HEA300",
        "start_point": (0, 0, 0), "end_point": (0, 0, 4000)
    })
    beam = solver.normalize_member({
        "id": 2, "type": "BEAM", "profile": "IPE300",
        "start_point": (150, 0, 4000), "end_point": (6000, 0, 4000)
    })

    conn = solver.generate_end_plate_144(
        primary_member=col,
        secondary_beam=beam,
        connection_point=(150.0, 0.0, 4000.0),
        clearance_gap=10.0
    )

    assert conn.component_number == TeklaComponentType.END_PLATE_144
    assert len(conn.plates) == 1
    assert "PL20" in conn.plates[0]["profile"]
    assert conn.engineering_checks["moment_capacity_knm"] > 0


def test_auto_connect_model_with_cutbacks():
    """Verify auto_connect_model updates secondary beam geometry with clearance gap."""
    solver = TeklaConnectionSolver(tolerance=200.0)
    scene = [
        {"id": 1, "name": "Col C1", "type": "COLUMN", "profile": "HEA300",
         "cx": 0, "cy": 0, "cz": 2000, "dx": 300, "dy": 300, "dz": 4000,
         "start_point": (0, 0, 0), "end_point": (0, 0, 4000)},
        {"id": 2, "name": "Beam B1", "type": "BEAM", "profile": "IPE300",
         "cx": 3000, "cy": 0, "cz": 4000, "dx": 6000, "dy": 150, "dz": 300,
         "start_point": (0, 0, 4000), "end_point": (6000, 0, 4000)}
    ]

    new_plates = solver.auto_connect_model(scene, apply_cutbacks=True)
    assert len(new_plates) >= 1
    beam_obj = next(o for o in scene if o["id"] == 2)
    assert beam_obj["start_point"][0] > 0.0


# =============================================================================
# 3. FEA Gap Connectivity & Rigid Link Solver Tests
# =============================================================================

def test_fea_solver_rigid_links_across_gaps():
    """Verify FEASolver3D generates RigidLink3D across joint gaps within tolerance."""
    solver = FEASolver3D(connectivity_tolerance=50.0)
    scene = [
        {"id": 1, "name": "Column C1", "type": "COLUMN", "profile": "HEA300",
         "cx": 0, "cy": 0, "cz": 2000, "dx": 300, "dy": 300, "dz": 4000},
        {"id": 2, "name": "Beam B1", "type": "BEAM", "profile": "IPE300",
         "cx": 3080, "cy": 0, "cz": 4000, "dx": 5840, "dy": 150, "dz": 300,
         "start_point": (160, 0, 4000), "end_point": (6000, 0, 4000)}
    ]

    results = solver.solve_from_scene_objects(scene)
    assert len(results) == 2
    assert len(solver.rigid_links) >= 1
    rlink = solver.rigid_links[0]
    assert rlink.master_node_id == 1
    assert rlink.slave_node_id == 2
    assert abs(rlink.gap_distance_mm - 10.0) < 0.1
    assert results[1]["axial_kN"] > 250.0
    assert results[2]["shear_kN"] > 0.0


# =============================================================================
# 4. Floating Mini Toolbar & Viewport Multi-Selection Gap Tests
# =============================================================================

def test_floating_mini_toolbar_gap_mode():
    """Verify FloatingMiniToolbar gap controls and signal emissions."""
    toolbar = FloatingMiniToolbar()
    toolbar.show()

    assert toolbar.gap_widget is not None
    assert toolbar.spin_dx is not None

    gap_data = {
        "gap_distance": 15.5,
        "point_a": (100, 0, 0),
        "point_b": (115.5, 0, 0),
        "dx": 15.5, "dy": 0.0, "dz": 0.0,
        "is_clashing": False
    }

    toolbar.set_gap_info(gap_data)
    assert toolbar.gap_widget.isVisible()
    assert "15.5" in toolbar.lbl_gap_dist.text()

    received_gap = []
    toolbar.gap_applied.connect(lambda val: received_gap.append(val))
    toolbar.btn_gap_10.click()
    assert 10.0 in received_gap

    received_dx = []
    toolbar.dx_changed.connect(lambda val: received_dx.append(val))
    toolbar.spin_dx.setValue(25.0)
    assert 25.0 in received_dx


def test_viewport_3d_multi_selection_gap():
    """Verify Viewport3D multi-selection computes gap and displays mini toolbar."""
    vp = Viewport3D()
    vp.resize(800, 600)
    vp.load_sample_scene()
    vp.show()

    vp.selected_object_ids = [1, 2]
    vp._update_mini_toolbar_position()

    assert vp.active_gap_info is not None
    assert "gap_distance" in vp.active_gap_info
    assert vp.mini_toolbar.isVisible()

