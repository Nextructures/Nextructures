"""
tests/test_phase74_load_analysis.py

Comprehensive Automated Test Suite for Phase 74: Structural Load Modeling & Analysis Model Integration.
Verifies:
1. Load cases and serialization
2. Point, Line, Area (1-way/2-way distribution), and Temperature loads
3. ASCE 7 / Eurocode 1 Wind Load Generator
4. ASCE 7 / Eurocode 8 Seismic ELF Generator
5. AISC LRFD, AISC ASD, and Eurocode 0 automated load combinations
6. Analytical wireframe model extraction from physical elements, node merging, and section properties
7. Boundary conditions and member end releases
8. Bentley STAAD.Pro (.std) export format & syntax
9. Autodesk Robot (.str) export format & syntax
10. CSI ETABS (.e2k) export format & syntax
11. Direct static frame solver, AISC 360 / EC3 member utilization ratios, and heat-map color scale
12. Interactive AnalysisLoadsDialog CAD UI workflow and signals
13. MainWindow Ribbon, Quick Launcher, and Ctrl+F8 shortcut wiring
14. Strict Zero-Emoji compliance across all Phase 74 source modules
"""
import sys as _sys
from pathlib import Path as _PathsPath
_openbim_root = _PathsPath(__file__).resolve().parent
while _openbim_root != _openbim_root.parent and not (_openbim_root / 'core' / 'paths.py').exists():
    _openbim_root = _openbim_root.parent
if str(_openbim_root) not in _sys.path:
    _sys.path.insert(0, str(_openbim_root))
from core.paths import ws_path

import os
import re
import tempfile
from pathlib import Path
import pytest

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtWidgets import QApplication

@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


from core.analysis.load_engine import (
    LoadCase,
    LoadCaseType,
    LoadDirection,
    PointLoad,
    LineLoad,
    AreaLoad,
    TemperatureLoad,
    LoadCombination,
    CombinationStandard,
    DistributionType,
    WindLoadGenerator,
    SeismicLoadGenerator,
    LoadManager,
)
from core.analysis.analysis_model import (
    DOF,
    BoundaryCondition,
    MemberRelease,
    AnalyticalNode,
    AnalyticalMember,
    AnalyticalModel,
    compute_section_properties,
)
from core.analysis.fea_exporter import FEAExporter
from core.analysis.analysis_results import (
    MemberInternalForces,
    MemberUtilization,
    AnalysisResults,
)
from gui.dialogs.analysis_loads_dialog import AnalysisLoadsDialog


# -----------------------------------------------------------------------------
# 1. Load Cases & Serialization
# -----------------------------------------------------------------------------
def test_load_cases_and_serialization():
    mgr = LoadManager()
    cases = mgr.list_cases()
    assert len(cases) >= 5
    case_ids = [c.case_id for c in cases]
    assert "DL" in case_ids
    assert "LL" in case_ids
    assert "WL" in case_ids
    assert "EL" in case_ids
    assert "SL" in case_ids

    # Add custom case
    custom = LoadCase("TL1", "Thermal Summer", LoadCaseType.TEMPERATURE, description="Solar radiation")
    mgr.add_case(custom)
    assert mgr.get_case("TL1") is not None

    # Serialization round-trip
    data = mgr.to_dict()
    restored = LoadManager.from_dict(data)
    assert len(restored.list_cases()) == len(mgr.list_cases())
    assert restored.get_case("TL1").name == "Thermal Summer"

    # Remove case
    mgr.remove_case("TL1")
    assert mgr.get_case("TL1") is None


# -----------------------------------------------------------------------------
# 2. Point, Line, Area, and Temperature Loads
# -----------------------------------------------------------------------------
def test_point_line_area_and_temperature_loads():
    mgr = LoadManager()

    # Point load
    pl = PointLoad("PL1", "LL", (3000, 0, 4000), fz=-65.0, member_id="B1")
    mgr.add_point_load(pl)

    # Line load
    ll = LineLoad("LL1", "DL", "B1", (0, 0, 4000), (6000, 0, 4000), -18.5, -18.5)
    mgr.add_line_load(ll)

    # Temperature load
    tl = TemperatureLoad("TL1", "DL", "B1", delta_t_axial=25.0)
    mgr.add_temperature_load(tl)

    m_loads = mgr.get_loads_for_member("B1")
    assert len(m_loads["point_loads"]) == 1
    assert len(m_loads["line_loads"]) == 1
    assert len(m_loads["temperature_loads"]) == 1

    # Area load distribution
    # Panel 6m x 8m = 48m\u00b2 with pressure 5.0 kN/m\u00b2
    panel_poly = [(0, 0, 4000), (6000, 0, 4000), (6000, 8000, 4000), (0, 8000, 4000)]
    al_1way = AreaLoad("AL1", "LL", panel_poly, pressure=-5.0, distribution=DistributionType.ONE_WAY)
    area = al_1way.calculate_area()
    assert 47.0 <= area <= 49.0

    beams = [
        {"id": "beam_1", "start_point": (0, 0, 4000), "end_point": (6000, 0, 4000)},
        {"id": "beam_2", "start_point": (0, 8000, 4000), "end_point": (6000, 8000, 4000)},
    ]
    lines_1way = al_1way.calculate_tributary_line_loads(beams)
    assert len(lines_1way) == 2
    # w = pressure * tributary width
    assert lines_1way[0].w_start < 0

    # 2-way distribution
    al_2way = AreaLoad("AL2", "LL", panel_poly, pressure=-5.0, distribution=DistributionType.TWO_WAY)
    lines_2way = al_2way.calculate_tributary_line_loads(beams)
    assert len(lines_2way) == 2
    assert lines_2way[0].w_start < 0


# -----------------------------------------------------------------------------
# 3. ASCE 7 / Eurocode 1 Wind Load Generator
# -----------------------------------------------------------------------------
def test_wind_load_generator_asce7():
    wg = WindLoadGenerator(
        basic_wind_speed=45.0,
        exposure_category="C",
        building_height=24.0,
        building_width=30.0,
        building_length=45.0,
    )
    # Velocity pressure qz > 0
    qz = wg.calculate_velocity_pressure(24.0)
    assert qz > 0.5  # Typical around 1.0 - 1.5 kN/m\u00b2

    # Wall pressures
    p_dict = wg.calculate_wall_pressures()
    assert p_dict["p_windward_kn_m2"] > 0
    assert p_dict["p_leeward_kn_m2"] < 0
    assert p_dict["total_lateral_pressure"] > p_dict["p_windward_kn_m2"]

    # Generate perimeter loads
    cols = [
        {"id": "c1", "start_point": (0, 0, 0), "end_point": (0, 0, 24000)},
        {"id": "c2", "start_point": (6000, 0, 0), "end_point": (6000, 0, 24000)},
    ]
    w_loads = wg.generate_perimeter_wind_loads("WL", cols, bay_width=6.0)
    assert len(w_loads) == 2
    assert w_loads[0].w_start > 0


# -----------------------------------------------------------------------------
# 4. ASCE 7 / Eurocode 8 Seismic ELF Generator
# -----------------------------------------------------------------------------
def test_seismic_load_generator_asce7_elf():
    sg = SeismicLoadGenerator(
        ss_spectral_accel=1.25,
        s1_spectral_accel=0.50,
        response_modification_r=6.0,
        importance_factor_ie=1.0,
        building_height=20.0,
        total_seismic_weight=10000.0,
    )
    des = sg.calculate_spectral_design_values()
    assert des["SDS"] > 0.5
    assert des["SD1"] > 0.2

    shear = sg.calculate_seismic_base_shear()
    assert shear["period_T"] > 0.2
    assert shear["Cs"] > 0.01
    assert shear["base_shear_V_kN"] > 200.0

    stories = [
        {"level": 1, "height_m": 4.0, "weight_kN": 2500.0},
        {"level": 2, "height_m": 8.0, "weight_kN": 2500.0},
        {"level": 3, "height_m": 12.0, "weight_kN": 2500.0},
        {"level": 4, "height_m": 16.0, "weight_kN": 2500.0},
    ]
    dist = sg.distribute_story_forces(stories)
    assert len(dist) == 4
    # Upper stories receive more force due to vertical acceleration
    assert dist[3]["Fx_kN"] > dist[0]["Fx_kN"]
    total_f = sum(d["Fx_kN"] for d in dist)
    assert abs(total_f - shear["base_shear_V_kN"]) < 5.0


# -----------------------------------------------------------------------------
# 5. Automated Load Combinations (AISC LRFD, ASD, Eurocode 0)
# -----------------------------------------------------------------------------
def test_load_combinations_generators():
    mgr = LoadManager()
    mgr.clear_combinations()
    assert len(mgr.list_combinations()) == 0

    # AISC LRFD (6 combos)
    lrfd = mgr.generate_aisc_lrfd_combinations()
    assert len(lrfd) == 6
    assert any("1.4D" in c.name for c in lrfd)
    assert any("1.2D + 1.6L" in c.name for c in lrfd)

    # AISC ASD (7 combos)
    mgr.clear_combinations()
    asd = mgr.generate_aisc_asd_combinations()
    assert len(asd) == 7
    assert any("1.0D + 1.0L" in c.name for c in asd)

    # Eurocode 0 (6 combos)
    mgr.clear_combinations()
    ec0 = mgr.generate_eurocode_combinations()
    assert len(ec0) == 6
    assert any("1.35D + 1.5L" in c.name for c in ec0)


# -----------------------------------------------------------------------------
# 6. Analytical Model Wireframe Extraction & Section Properties
# -----------------------------------------------------------------------------
def test_analytical_model_wireframe_extraction():
    am = AnalyticalModel("Portal Frame Test")
    elements = [
        {"id": "col_1", "type": "COLUMN", "start_point": (0, 0, 0), "end_point": (0, 0, 4000), "profile": "HEA300", "material": "S355JR"},
        {"id": "beam_1", "type": "BEAM", "start_point": (0, 0, 4000), "end_point": (6000, 0, 4000), "profile": "IPE300", "material": "S355JR"},
        {"id": "col_2", "type": "COLUMN", "start_point": (6000, 0, 0), "end_point": (6000, 0, 4000), "profile": "HEA300", "material": "S355JR"},
    ]
    am.extract_from_physical_elements(elements, snap_tolerance_mm=10.0, auto_supports=True)

    summary = am.get_summary()
    assert summary["total_nodes"] == 4
    assert summary["total_members"] == 3
    assert summary["total_supports"] == 2
    assert summary["columns"] == 2
    assert summary["beams"] == 1

    # Verify section properties calculation
    props = compute_section_properties("HEA300", "S355JR")
    assert props.area_mm2 > 10000.0
    assert props.iy_mm4 > 1e8
    assert props.fy_mpa == 355.0

    # Serialization
    m_dict = am.to_dict()
    restored = AnalyticalModel.from_dict(m_dict)
    assert len(restored.nodes) == 4
    assert len(restored.members) == 3


# -----------------------------------------------------------------------------
# 7. Boundary Conditions & Member End Releases
# -----------------------------------------------------------------------------
def test_member_releases_and_boundary_conditions():
    # Boundary Conditions
    fixed = BoundaryCondition.fixed()
    assert fixed.dx and fixed.dy and fixed.dz and fixed.rx and fixed.ry and fixed.rz

    pinned = BoundaryCondition.pinned()
    assert pinned.dx and pinned.dy and pinned.dz
    assert not pinned.rx and not pinned.ry and not pinned.rz

    roller = BoundaryCondition.roller(free_axis="X")
    assert not roller.dx and roller.dy and roller.dz

    spring = BoundaryCondition.spring(k_dz=50000.0)
    assert spring.dz and spring.k_dz == 50000.0

    # Member Releases
    m_fixed = MemberRelease.fixed()
    assert not m_fixed.start_ry and not m_fixed.end_ry

    m_pinned = MemberRelease.pinned()
    assert m_pinned.start_ry and m_pinned.start_rz and m_pinned.end_ry and m_pinned.end_rz

    m_truss = MemberRelease.truss_axial_only()
    assert m_truss.start_rx and m_truss.end_rx


# -----------------------------------------------------------------------------
# 8. Bentley STAAD.Pro (.std) Exporter
# -----------------------------------------------------------------------------
def test_staad_pro_export_syntax():
    am = AnalyticalModel()
    am.extract_from_physical_elements([
        {"id": "c1", "type": "COLUMN", "start_point": (0, 0, 0), "end_point": (0, 0, 4000), "profile": "HEA300"},
        {"id": "b1", "type": "BEAM", "start_point": (0, 0, 4000), "end_point": (6000, 0, 4000), "profile": "IPE300"},
    ])
    lm = LoadManager()
    lm.generate_aisc_lrfd_combinations()
    lm.add_line_load(LineLoad("LL1", "DL", "b1", (0, 0, 4000), (6000, 0, 4000), -20.0, -20.0))

    with tempfile.NamedTemporaryFile(suffix=".std", delete=False) as tmp:
        tmp_path = tmp.name

    try:
        content = FEAExporter.export_staad(am, lm, filepath=tmp_path)
        assert "STAAD SPACE" in content
        assert "SET Z UP" in content
        assert "JOINT COORDINATES" in content
        assert "MEMBER INCIDENCES" in content
        assert "MEMBER PROPERTY" in content
        assert "SUPPORTS" in content
        assert "FIXED" in content
        assert "LOAD 1" in content
        assert "LOAD COMB 101" in content
        assert "PERFORM ANALYSIS" in content
        assert "FINISH" in content

        # Check file was written
        assert os.path.exists(tmp_path)
        assert len(open(tmp_path, "r", encoding="utf-8").read()) > 500
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)


# -----------------------------------------------------------------------------
# 9. Autodesk Robot Structural Analysis (.str) Exporter
# -----------------------------------------------------------------------------
def test_autodesk_robot_export_syntax():
    am = AnalyticalModel()
    am.extract_from_physical_elements([
        {"id": "c1", "type": "COLUMN", "start_point": (0, 0, 0), "end_point": (0, 0, 4000), "profile": "HEA300"},
        {"id": "b1", "type": "BEAM", "start_point": (0, 0, 4000), "end_point": (6000, 0, 4000), "profile": "IPE300"},
    ])
    lm = LoadManager()
    lm.generate_aisc_lrfd_combinations()

    with tempfile.NamedTemporaryFile(suffix=".str", delete=False) as tmp:
        tmp_path = tmp.name

    try:
        content = FEAExporter.export_robot(am, lm, filepath=tmp_path)
        assert "ROBOT97" in content
        assert "NODES" in content
        assert "BARS" in content
        assert "SECTIONS" in content
        assert "SUPPORTS" in content
        assert "CASES" in content
        assert "COMBINATIONS" in content
        assert "END" in content
        assert os.path.exists(tmp_path)
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)


# -----------------------------------------------------------------------------
# 10. CSI ETABS / SAP2000 (.e2k) Exporter
# -----------------------------------------------------------------------------
def test_csi_etabs_export_syntax():
    am = AnalyticalModel()
    am.extract_from_physical_elements([
        {"id": "c1", "type": "COLUMN", "start_point": (0, 0, 0), "end_point": (0, 0, 4000), "profile": "HEA300"},
        {"id": "b1", "type": "BEAM", "start_point": (0, 0, 4000), "end_point": (6000, 0, 4000), "profile": "IPE300"},
    ])
    lm = LoadManager()
    lm.generate_aisc_lrfd_combinations()

    with tempfile.NamedTemporaryFile(suffix=".e2k", delete=False) as tmp:
        tmp_path = tmp.name

    try:
        content = FEAExporter.export_etabs(am, lm, filepath=tmp_path)
        assert "$ PROGRAM ETABS" in content
        assert 'TABLE: "JOINT COORDINATES"' in content
        assert 'TABLE: "CONNECTIVITY - FRAME"' in content
        assert 'TABLE: "FRAME SECTION ASSIGNMENTS"' in content
        assert 'TABLE: "JOINT RESTRAINT ASSIGNMENTS"' in content
        assert 'TABLE: "LOAD PATTERN DEFINITIONS"' in content
        assert 'TABLE: "LOAD COMBINATION DEFINITIONS"' in content
        assert "END TABLE DATA" in content
        assert os.path.exists(tmp_path)
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)


# -----------------------------------------------------------------------------
# 11. Static Frame Solver & Member Utilization Ratios
# -----------------------------------------------------------------------------
def test_built_in_frame_solver_and_utilization_check():
    am = AnalyticalModel()
    elements = [
        {"id": "c1", "type": "COLUMN", "start_point": (0, 0, 0), "end_point": (0, 0, 4000), "profile": "HEA300"},
        {"id": "b1", "type": "BEAM", "start_point": (0, 0, 4000), "end_point": (6000, 0, 4000), "profile": "IPE300"},
        {"id": "c2", "type": "COLUMN", "start_point": (6000, 0, 0), "end_point": (6000, 0, 4000), "profile": "HEA300"},
    ]
    am.extract_from_physical_elements(elements)
    lm = LoadManager()
    lm.generate_aisc_lrfd_combinations()
    lm.add_line_load(LineLoad("LL_b1", "DL", "b1", (0, 0, 4000), (6000, 0, 4000), -25.0, -25.0))

    results = AnalysisResults()
    results.solve_static(am, lm)

    summary = results.get_summary()
    assert summary["total_members_analyzed"] == 3
    assert summary["max_utilization_ratio"] > 0.0
    assert summary["overall_status"] in ("PASS", "FAIL")

    # Check member utilization colors and status
    for mid, util in results.member_utilization.items():
        assert util.max_ur >= 0.0
        assert util.status in ("PASS", "FAIL")
        # RGB color
        rgb = util.color_rgb
        assert len(rgb) == 3
        if util.max_ur <= 0.70:
            assert rgb == (38, 166, 91)   # Green
        elif util.max_ur <= 1.00:
            assert rgb == (243, 156, 18)  # Amber
        else:
            assert rgb == (231, 76, 60)   # Red


# -----------------------------------------------------------------------------
# 12. Interactive AnalysisLoadsDialog CAD UI Workflow
# -----------------------------------------------------------------------------
def test_analysis_loads_dialog_ui_workflow(qapp):
    elements = [
        {"id": "c1", "type": "COLUMN", "start_point": (0, 0, 0), "end_point": (0, 0, 4000), "profile": "HEA300"},
        {"id": "b1", "type": "BEAM", "start_point": (0, 0, 4000), "end_point": (6000, 0, 4000), "profile": "IPE300"},
    ]
    dlg = AnalysisLoadsDialog(scene_elements=elements)
    assert dlg.tab_widget.count() == 4

    # Tab 1: Loads
    dlg._on_add_case_clicked()
    assert dlg.table_cases.rowCount() >= 6
    dlg._on_add_line_load_clicked()
    assert dlg.table_loads.rowCount() >= 1

    # Tab 2: Combinations
    dlg._on_gen_lrfd_clicked()
    assert dlg.table_combos.rowCount() == 6
    dlg._on_gen_asd_clicked()
    assert dlg.table_combos.rowCount() == 7

    # Tab 3: Model wireframe
    dlg._on_regen_model_clicked()
    assert dlg.table_nodes.rowCount() >= 2
    assert dlg.table_members.rowCount() >= 2

    # Tab 4: Solver & Results
    signals_received = []
    dlg.analysis_completed.connect(lambda res: signals_received.append("solved"))
    dlg.heat_map_toggled.connect(lambda en, res: signals_received.append(f"heatmap_{en}"))

    dlg._on_solve_clicked()
    assert "solved" in signals_received
    assert dlg.table_results.rowCount() >= 2
    assert "Analyzed:" in dlg.results_banner.text()

    dlg.chk_heatmap.setChecked(True)
    assert "heatmap_True" in signals_received


# -----------------------------------------------------------------------------
# 13. MainWindow Integration & Shortcut Wiring
# -----------------------------------------------------------------------------
def test_main_window_analysis_integration(qapp):
    from gui.main_window import MainWindow
    mw = MainWindow()

    # Check ribbon tab exists
    ribbon_tab_names = [mw.ribbon_tabs.tabText(i) for i in range(mw.ribbon_tabs.count())]
    assert "ANALYSIS & DESIGN" in ribbon_tab_names

    # Check shortcut Ctrl+F8 is registered
    registered_shortcuts = [s.key().toString() for s in getattr(mw, "_app_shortcuts", [])]
    assert "Ctrl+F8" in registered_shortcuts

    # Check method exists and callable
    assert hasattr(mw, "_open_analysis_loads_dialog")
    assert callable(mw._open_analysis_loads_dialog)


# -----------------------------------------------------------------------------
# 14. Strict Zero-Emoji Compliance
# -----------------------------------------------------------------------------
def test_zero_emoji_compliance_phase74():
    """Verify 0 emojis in all Phase 74 modules."""
    phase74_files = [
        "core/analysis/load_engine.py",
        "core/analysis/analysis_model.py",
        "core/analysis/fea_exporter.py",
        "core/analysis/analysis_results.py",
        "core/analysis/__init__.py",
        "gui/dialogs/analysis_loads_dialog.py",
    ]

    emoji_pattern = re.compile(
        "[\U00010000-\U0010ffff"
        "\u2600-\u27bf"
        "\u2300-\u23ff"
        "\u2b50\u2b55\u200d\ufe0f]"
    )

    base_dir = Path(str(ws_path(r"OpenBIM")))
    for rel_path in phase74_files:
        full_path = base_dir / rel_path
        assert full_path.exists(), f"File {rel_path} does not exist"
        content = full_path.read_text(encoding="utf-8")
        matches = emoji_pattern.findall(content)
        assert len(matches) == 0, f"Found emoji(s) {matches} in {rel_path}"
