"""tests/test_phase155_160_structural_analysis_suite.py
Comprehensive verification suite for Milestone F (Phases 155 - 160):
Structural FEA Analysis & Load Modeling Engine (Tekla.Structures.Analysis.dll Parity).
Strictly adheres to Zero-Emoji Policy.
"""

import pytest
import os
import math
from PySide6.QtWidgets import QApplication

from core.analysis_model_engine import (
    AnalysisModelEngine,
    AnalysisBar,
    AnalysisNode,
    MemberEndRelease,
    analysis_model_engine,
)
from core.load_engine import (
    LoadEngine,
    LoadGroup,
    LoadPoint,
    LoadLine,
    LoadArea,
    load_engine,
)
from core.load_combination_engine import (
    LoadCombinationEngine,
    LoadCombination,
    load_combination_engine,
)
from core.boundary_condition_engine import (
    BoundaryConditionEngine,
    BoundarySupport,
    boundary_condition_engine,
)
from core.fea_solver_engine import (
    FeaSolverEngine,
    MemberAnalysisResult,
    fea_solver_engine,
)
from core.diagram_visualizer_engine import (
    DiagramVisualizerEngine,
    DiagramPolyline,
    diagram_visualizer_engine,
)
from gui.dialogs.analysis_model_dialog import AnalysisModelDialog

@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance()
    if not app:
        app = QApplication([])
    return app

def test_phase155_analysis_model_topology_and_snapping():
    """Verifies Phase 155: analytical node snapping, 1D bar generation, and member releases."""
    model = AnalysisModelEngine("Test Frame")
    
    # Beam 1: (0, 0, 3000) to (6000, 0, 3000)
    b1 = model.add_physical_part(
        physical_id="B1",
        start_pt=(0.0, 0.0, 3000.0),
        end_pt=(6000.0, 0.0, 3000.0),
        profile="HEA200",
        material="S355JR",
        start_release=MemberEndRelease(ry=True, rz=True), # Pinned end
    )
    
    # Column 1 connecting to Beam 1 at (0, 0, 3000): should snap to existing node 1!
    c1 = model.add_physical_part(
        physical_id="C1",
        start_pt=(0.0, 0.0, 0.0),
        end_pt=(5.0, 0.0, 2995.0), # within 25mm tolerance
        profile="HEB200",
        material="S355JR",
        member_type="Column",
    )
    
    assert b1.length == 6000.0
    assert c1.length == pytest.approx(3000.0, rel=1e-2)
    assert b1.start_node_id == c1.end_node_id # snapped together
    assert len(model.nodes) == 3 # (0,0,3000), (6000,0,3000), (0,0,0)
    assert b1.start_release.ry is True
    assert b1.end_release.ry is False

def test_phase156_loads_and_tributary_area_decomposition():
    """Verifies Phase 156: point, line loads, and area pressure tributary decomposition."""
    engine = LoadEngine()
    engine.clear_loads()
    
    # Add point load and line load
    lp = engine.add_point_load("Q_Live", (3000.0, 0.0, 3000.0), force=(0.0, 0.0, -25.0))
    ll = engine.add_line_load("G_Dead", (0.0, 0.0, 3000.0), (6000.0, 0.0, 3000.0), p1=(0.0, 0.0, -8.0))
    
    assert lp.force[2] == -25.0
    assert ll.length == 6000.0
    assert ll.p1[2] == -8.0
    
    # Area load: 6m x 4m floor bay under -4.0 kN/m2
    # Bounded by 4 perimeter beams
    bay = [(0.0, 0.0, 3000.0), (6000.0, 0.0, 3000.0), (6000.0, 4000.0, 3000.0), (0.0, 4000.0, 3000.0)]
    la = engine.add_area_load("Q_Live", polygon=bay, pressure_z=-4.0)
    
    perimeter = [
        ((0.0, 0.0, 3000.0), (6000.0, 0.0, 3000.0)),
        ((6000.0, 0.0, 3000.0), (6000.0, 4000.0, 3000.0)),
        ((6000.0, 4000.0, 3000.0), (0.0, 4000.0, 3000.0)),
        ((0.0, 4000.0, 3000.0), (0.0, 0.0, 3000.0)),
    ]
    
    decomposed = engine.decompose_area_load(la, perimeter)
    assert len(decomposed) == 4
    # Total floor load = 6m * 4m * 4.0 kN/m2 = 96 kN
    total_decomposed_kn = sum(abs(d.p1[2]) * (d.length / 1000.0) for d in decomposed)
    assert pytest.approx(total_decomposed_kn, rel=1e-2) == 96.0

def test_phase157_load_combinations_eurocode_and_asce():
    """Verifies Phase 157: Eurocode EN 1990 ULS/SLS and ASCE 7 combinations."""
    engine = LoadCombinationEngine()
    groups = {
        "G_Dead": LoadGroup(name="G_Dead", group_type="DEAD", gamma_sup=1.35),
        "Q_Live": LoadGroup(name="Q_Live", group_type="LIVE", gamma_sup=1.50, psi_0=0.7),
        "W_Wind": LoadGroup(name="W_Wind", group_type="WIND", gamma_sup=1.50, psi_0=0.6),
    }
    
    ec_combos = engine.generate_eurocode_combinations(groups)
    assert len(ec_combos) >= 4
    
    # Check ULS with Q_Live lead: 1.35 G + 1.50 Q_Live + (1.50 * 0.6 = 0.9) W_Wind
    uls_q = next(c for c in ec_combos if c.name == "ULS_Lead_Q_Live")
    assert uls_q.factors["G_Dead"] == 1.35
    assert uls_q.factors["Q_Live"] == 1.50
    assert uls_q.factors["W_Wind"] == 0.90
    
    # Check ASCE combinations
    asce_combos = engine.generate_asce_lrfd_combinations(groups)
    assert any(c.name == "ASCE_1.4D" for c in asce_combos)
    assert any("1.2D+1.6L" in c.name for c in asce_combos)

def test_phase158_boundary_conditions_and_6dof_supports():
    """Verifies Phase 158: fixed, pinned, roller, and 6-DOF elastic spring boundary conditions."""
    bc = BoundaryConditionEngine()
    bc.clear()
    
    s_fix = bc.set_fixed_support(1)
    s_pin = bc.set_pinned_support(2)
    s_roller = bc.set_roller_support(3, free_axis="X")
    s_spring = bc.set_spring_support(4, k_uz=50000.0, k_ry=25000.0)
    
    assert (s_fix.ux, s_fix.uy, s_fix.uz, s_fix.rx, s_fix.ry, s_fix.rz) == (True, True, True, True, True, True)
    assert (s_pin.ux, s_pin.uy, s_pin.uz, s_pin.rx, s_pin.ry, s_pin.rz) == (True, True, True, False, False, False)
    assert s_roller.ux is False and s_roller.uz is True # free to slide in X
    assert s_spring.k_uz == 50000.0
    assert s_spring.k_ry == 25000.0

def test_phase159_direct_fea_solver_equilibrium_and_internal_forces():
    """Verifies Phase 159: FEA equilibrium, analytical M = qL^2/8 and V = qL/2."""
    model = AnalysisModelEngine("Simple Beam")
    model.clear()
    
    # 6m beam HEA200
    b = model.add_physical_part(
        physical_id="B1",
        start_pt=(0.0, 0.0, 0.0),
        end_pt=(6000.0, 0.0, 0.0),
        profile="HEA200",
        area_mm2=5380.0,
        iy_mm4=36900000.0,
    )
    model.nodes[b.start_node_id].is_support = True
    model.nodes[b.end_node_id].is_support = True
    
    loads = LoadEngine()
    loads.clear_loads()
    # 10 kN/m uniform line load
    loads.add_line_load("Q_Live", (0.0, 0.0, 0.0), (6000.0, 0.0, 0.0), p1=(0.0, 0.0, -10.0))
    
    combo = LoadCombination(combo_id=1, name="ULS", combo_type="ULS", factors={"Q_Live": 1.0})
    
    solver = FeaSolverEngine()
    res = solver.solve(model, loads, combo, num_stations=11)
    
    # Applied load = 10 kN/m * 6m = 60 kN
    assert pytest.approx(res["total_vertical_load_kn"], rel=1e-2) == 60.0
    # Two symmetric supports: each reaction Rz = 30 kN
    assert res["reactions"][b.start_node_id][2] == 30.0
    assert res["reactions"][b.end_node_id][2] == 30.0
    
    # Midspan moment = q * L^2 / 8 = 10 * 36 / 8 = 45.0 kNm
    b_res = res["member_results"][b.bar_id]
    assert pytest.approx(b_res.max_moment_my, rel=1e-2) == 45.0
    # End shear = q * L / 2 = 30.0 kN
    assert pytest.approx(b_res.max_shear_vz, rel=1e-2) == 30.0
    assert b_res.max_deflection_mm > 0.0

def test_phase160_diagram_visualizer_and_analysis_dialog_headless(qapp):
    """Verifies Phase 160: 3D diagram polyline vertices generation and dialog headless initialization."""
    vis = DiagramVisualizerEngine(scale_m=2.0, scale_v=1.0)
    
    dummy_res = MemberAnalysisResult(
        bar_id=1,
        physical_id="B1",
        max_moment_my=45.0,
        min_moment_my=0.0,
        max_shear_vz=30.0,
        max_axial_n=0.0,
        max_deflection_mm=5.2,
        stations=[],
    )
    
    m_diag = vis.generate_moment_diagram((0, 0, 0), (6000, 0, 0), dummy_res)
    assert m_diag.diagram_type == "MOMENT_MY"
    assert m_diag.color == "#22c55e"
    assert "Max M" in m_diag.max_value_callout
    
    v_diag = vis.generate_shear_diagram((0, 0, 0), (6000, 0, 0), dummy_res)
    assert v_diag.diagram_type == "SHEAR_VZ"
    assert v_diag.color == "#f97316"
    
    # Dialog headless verification
    combos = [LoadCombination(1, "ULS_Lead", "ULS", {"G": 1.35, "Q": 1.5})]
    dlg = AnalysisModelDialog(results={1: dummy_res}, combinations=combos)
    assert dlg.windowTitle() == "Tekla Structures - Analysis Model Properties"
    assert dlg.tab_widget.count() == 4
    assert dlg.table_combos.rowCount() == 1
    assert dlg.table_results.rowCount() == 1
    assert "45.00" in dlg.table_results.item(0, 1).text()

def test_zero_emojis_in_source():
    """Enforces zero emojis in all Milestone F source and test files."""
    files = [
        "core/analysis_model_engine.py",
        "core/load_engine.py",
        "core/load_combination_engine.py",
        "core/boundary_condition_engine.py",
        "core/fea_solver_engine.py",
        "core/diagram_visualizer_engine.py",
        "gui/dialogs/analysis_model_dialog.py",
        "tests/test_phase155_160_structural_analysis_suite.py",
    ]
    for rel_path in files:
        full_path = os.path.join(os.path.dirname(__file__), "..", rel_path)
        with open(full_path, "r", encoding="utf-8") as f:
            for line_no, line in enumerate(f, start=1):
                for ch in line:
                    code = ord(ch)
                    assert not (0x1F300 <= code <= 0x1FAFF or 0x2700 <= code <= 0x27BF), (
                        f"Emoji detected in {rel_path} line {line_no}: {ch!r} (U+{code:04X})"
                    )
