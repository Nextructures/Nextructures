"""
tests/test_viewport_phase30.py

Comprehensive Test Suite for Phase 30 Tekla Structures Detailing & Viewport Parity:
1. Parametric Steel Truss & Open Web Steel Joist (OWSJ) Generator (Macro S78)
2. Concrete Rebar Couplers, Mechanical Splices & End Anchor Heads (Macro 79)
3. Steel Transmission Tower & Telecommunication Mast Lattice Generator (Macro S37)
4. Interactive 3D Model Revision Comparison & Deviation Visualizer (Ctrl+Alt+V)
5. Viewport3D, MainWindow, Ribbon, Context Menus, and Catalog Integration
"""

import os
import sys
import math
import pytest
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt, QPointF, QRectF
from PySide6.QtGui import QKeyEvent, QPainter, QImage

from core.connection_solver import TeklaComponentType
from core.truss_engine import (
    TrussTopology, TrussMemberType, TrussParameters,
    TrussResult, TrussEngine
)
from gui.dialogs.truss_dialog import (
    TrussDialog, TrussPreviewWidget
)
from core.rebar_coupler import (
    CouplerType, SeismicCategory, COUPLER_CATALOG,
    RebarCouplerParameters, RebarCouplerResult, RebarCouplerEngine
)
from gui.dialogs.rebar_coupler_dialog import (
    RebarCouplerDialog, RebarCouplerPreviewWidget
)
from core.lattice_tower import (
    TowerBracingType, TowerMemberRole, LatticeTowerParameters,
    LatticeTowerResult, LatticeTowerEngine
)
from gui.dialogs.lattice_tower_dialog import (
    LatticeTowerDialog, LatticeTowerPreviewWidget
)
from core.revision_comparator import (
    RevisionDiffStatus, RevisionItemDiff, RevisionComparisonResult, RevisionComparator
)
from gui.dialogs.revision_diff_dialog import RevisionDiffDialog
from gui.viewport_3d import Viewport3D
from gui.main_window import MainWindow


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if not app:
        app = QApplication(sys.argv)
    return app


def test_truss_engine_topologies_and_forces():
    """Verifies Component S78 Truss geometry, equilibrium axial forces, camber, and topologies."""
    assert TeklaComponentType.TRUSS_S78 == 78

    # 1. Pratt Truss
    params_pratt = TrussParameters(
        topology=TrussTopology.PRATT,
        span_mm=12000.0,
        depth_mm=1500.0,
        num_panels=6,
        camber_mm=18.0,
        load_uniform_kn_m=12.0
    )
    res_pratt = TrussEngine.generate(params_pratt)
    assert len(res_pratt.nodes) == 14  # (6+1)*2
    assert len(res_pratt.members) > 20
    assert len(res_pratt.gussets) == len(res_pratt.nodes)
    assert res_pratt.reactions_kn[0] == res_pratt.reactions_kn[1]
    assert math.isclose(res_pratt.reactions_kn[0], 12.0 * 12.0 * 0.5, rel_tol=1e-2)

    # Check that bottom chords are in tension (>0) and top chords in compression (<0)
    bot_chords = [m for m in res_pratt.members if m.member_type == TrussMemberType.BOTTOM_CHORD]
    top_chords = [m for m in res_pratt.members if m.member_type == TrussMemberType.TOP_CHORD]
    assert all(m.axial_force_kn >= 0.0 for m in bot_chords)
    assert all(m.axial_force_kn <= 0.0 for m in top_chords)
    assert res_pratt.max_tension_kn > 0.0
    assert res_pratt.max_compression_kn > 0.0
    assert res_pratt.is_safe is True
    assert res_pratt.total_weight_kg > 0.0

    # 2. Bowstring and Warren Topologies
    res_bow = TrussEngine.generate(TrussParameters(topology=TrussTopology.BOWSTRING, span_mm=16000.0, depth_mm=2000.0))
    assert res_bow.topology == TrussTopology.BOWSTRING
    assert len(res_bow.members) > 0

    res_warren = TrussEngine.generate(TrussParameters(topology=TrussTopology.WARREN, span_mm=10000.0, depth_mm=1200.0, num_panels=6))
    assert res_warren.topology == TrussTopology.WARREN
    assert len(res_warren.members) > 0

    # 3. DXF Export
    dxf_str = TrussEngine.export_dxf(res_pratt)
    assert "SECTION" in dxf_str
    assert "LINE" in dxf_str
    assert "EOF" in dxf_str


def test_truss_dialog_and_preview(qapp):
    """Tests TrussDialog controls, 2D preview canvas rendering, and applied signal."""
    params = TrussParameters(topology=TrussTopology.PRATT, span_mm=12000.0, depth_mm=1500.0)
    dlg = TrussDialog(params=params)
    assert dlg.result is not None
    assert dlg.result.span_mm == 12000.0

    # Paint preview widget into offscreen image
    img = QImage(620, 260, QImage.Format.Format_ARGB32)
    painter = QPainter(img)
    dlg.preview_canvas.paintEvent(None)
    painter.end()

    # Change parameters
    dlg.spin_span.setValue(14000.0)
    dlg.spin_depth.setValue(1800.0)
    dlg.combo_topo.setCurrentText(TrussTopology.WARREN_WITH_VERTICALS.value)

    applied_results = []
    dlg.truss_applied.connect(lambda res: applied_results.append(res))
    dlg._on_apply()

    assert len(applied_results) == 1
    assert applied_results[0].span_mm == 14000.0
    assert applied_results[0].depth_mm == 1800.0
    assert applied_results[0].topology == TrussTopology.WARREN_WITH_VERTICALS


def test_rebar_coupler_engine_and_capacities():
    """Verifies Component 79 Rebar Coupler geometry, ISO 15835-1 / ACI 318 Type 2 capacity, and slip."""
    assert TeklaComponentType.REBAR_COUPLER_79 == 79

    # Standard Parallel Threaded Coupler (25M)
    params = RebarCouplerParameters(
        coupler_type=CouplerType.PARALLEL_THREADED,
        bar_size_primary="25M",
        rebar_grade="B500B",
        yield_strength_mpa=500.0,
        seismic_category=SeismicCategory.TYPE_2,
        design_tension_kn=220.0
    )
    res = RebarCouplerEngine.calculate(params)

    assert res.bar_size == "25M"
    assert res.outer_diameter_mm == 40.0
    assert res.sleeve_length_mm == 75.0
    assert res.engagement_length_mm == 34.0
    assert res.yield_force_kn > 200.0
    assert res.required_capacity_kn == round(res.yield_force_kn * 1.60, 1)  # Type 2: 1.60 * Fy
    assert res.sleeve_tensile_capacity_kn > res.required_capacity_kn
    assert res.thread_shear_capacity_kn > 0.0
    assert res.slip_under_service_load_mm <= 0.10  # ISO 15835 slip limit
    assert res.is_safe is True
    assert res.bbs_data["iso_15835_compliant"] is True

    # End Anchor Head test
    res_head = RebarCouplerEngine.calculate(RebarCouplerParameters(
        coupler_type=CouplerType.END_ANCHOR_HEAD,
        bar_size_primary="32M",
        concrete_fck=40.0
    ))
    assert res_head.coupler_type == CouplerType.END_ANCHOR_HEAD
    assert res_head.governing_capacity_kn > 0.0

    # Auto Rebar Splitting
    splits = RebarCouplerEngine.split_continuous_rebar(total_length_mm=26000.0, stock_length_mm=12000.0, stagger_offset_mm=650.0)
    assert len(splits) == 3
    assert any(s["has_coupler"] for s in splits)
    assert splits[0]["length_mm"] == 12000.0 - 650.0


def test_rebar_coupler_dialog_and_preview(qapp):
    """Tests RebarCouplerDialog controls, 2D longitudinal section preview canvas, and applied signal."""
    params = RebarCouplerParameters(bar_size_primary="20M", coupler_type=CouplerType.PARALLEL_THREADED)
    dlg = RebarCouplerDialog(params=params)
    assert dlg.result is not None
    assert dlg.result.bar_size == "20M"

    # Paint preview widget into offscreen image
    img = QImage(580, 240, QImage.Format.Format_ARGB32)
    painter = QPainter(img)
    dlg.preview_canvas.paintEvent(None)
    painter.end()

    # Modify parameters
    dlg.combo_bar.setCurrentText("32M")
    dlg.combo_type.setCurrentText(CouplerType.END_ANCHOR_HEAD.value)

    applied_results = []
    dlg.coupler_applied.connect(lambda res: applied_results.append(res))
    dlg._on_apply()

    assert len(applied_results) == 1
    assert applied_results[0].bar_size == "32M"
    assert applied_results[0].coupler_type == CouplerType.END_ANCHOR_HEAD


def test_lattice_tower_engine_and_solidity():
    """Verifies Component S37 Lattice Tower geometry, solidity ratio, slenderness checks, and wind coeff."""
    assert TeklaComponentType.LATTICE_TOWER_S37 == 37

    params = LatticeTowerParameters(
        bracing_type=TowerBracingType.X_BRACE,
        base_width_mm=4000.0,
        top_width_mm=1200.0,
        total_height_mm=24000.0,
        num_bays=6,
        leg_profile="L 150x150x12",
        horizontal_profile="L 80x80x8",
        diagonal_profile="L 70x70x6"
    )
    res = LatticeTowerEngine.generate(params)

    assert len(res.nodes) == (6 + 1) * 4  # 28 nodes
    assert len(res.members) > 50
    assert res.gross_area_m2 > 0.0
    assert 0.05 < res.solidity_ratio < 0.40  # Typical lattice tower solidity
    assert res.wind_force_coeff_cf > 0.0
    assert res.max_slenderness_leg <= 150.0  # ASCE 10 leg limit
    assert res.max_slenderness_diagonal <= 200.0  # ASCE 10 diagonal limit
    assert res.is_slenderness_compliant is True
    assert res.total_weight_kg > 1000.0
    assert len(res.scene_elements) == len(res.members)


def test_lattice_tower_dialog_and_preview(qapp):
    """Tests LatticeTowerDialog controls, dual 2D/3D preview canvas rendering, and applied signal."""
    params = LatticeTowerParameters(total_height_mm=18000.0, num_bays=4)
    dlg = LatticeTowerDialog(params=params)
    assert dlg.result is not None
    assert dlg.result.num_bays == 4

    # Paint preview widget into offscreen image
    img = QImage(540, 320, QImage.Format.Format_ARGB32)
    painter = QPainter(img)
    dlg.preview_canvas.paintEvent(None)
    painter.end()

    # Change parameters
    dlg.spin_height.setValue(30000.0)
    dlg.spin_bays.setValue(5)
    dlg.combo_bracing.setCurrentText(TowerBracingType.WARREN.value)

    applied_results = []
    dlg.tower_applied.connect(lambda res: applied_results.append(res))
    dlg._on_apply()

    assert len(applied_results) == 1
    assert applied_results[0].total_height_mm == 30000.0
    assert applied_results[0].num_bays == 5
    assert applied_results[0].bracing_type == TowerBracingType.WARREN


def test_revision_comparator_diff_engine():
    """Verifies 3D Model Revision Comparator: ADDED, DELETED, MODIFIED, and displacement vectors."""
    base_elements = [
        {"id": "BEAM_1", "name": "B101", "type": "BEAM", "profile": "HEA 200", "cx": 0.0, "cy": 0.0, "cz": 3000.0, "dx": 6000.0},
        {"id": "BEAM_2", "name": "B102", "type": "BEAM", "profile": "HEA 200", "cx": 6000.0, "cy": 0.0, "cz": 3000.0, "dx": 6000.0},
        {"id": "COL_1",  "name": "C101", "type": "COLUMN", "profile": "HEB 260", "cx": 0.0, "cy": 0.0, "cz": 1500.0, "dz": 3000.0},
    ]

    curr_elements = [
        # BEAM_1 unchanged
        {"id": "BEAM_1", "name": "B101", "type": "BEAM", "profile": "HEA 200", "cx": 0.0, "cy": 0.0, "cz": 3000.0, "dx": 6000.0},
        # BEAM_2 modified (profile changed to HEA 240, moved dz = +25mm)
        {"id": "BEAM_2", "name": "B102", "type": "BEAM", "profile": "HEA 240", "cx": 6000.0, "cy": 0.0, "cz": 3025.0, "dx": 6000.0},
        # COL_1 deleted (absent in curr_elements)
        # BEAM_3 added
        {"id": "BEAM_3", "name": "B103", "type": "BEAM", "profile": "IPE 300", "cx": 12000.0, "cy": 0.0, "cz": 3000.0, "dx": 6000.0},
    ]

    res = RevisionComparator.compare_models(base_elements, curr_elements, tolerance_mm=1.0)

    assert res.num_added == 1
    assert res.num_deleted == 1
    assert res.num_modified == 1
    assert res.num_unchanged == 1
    assert res.max_displacement_mm == 25.0
    assert len(res.bcf_topics) >= 2  # Modified + Deleted topics

    mod_item = next(it for it in res.items if it.status == RevisionDiffStatus.MODIFIED)
    assert mod_item.element_id == "BEAM_2"
    assert mod_item.displacement_mm == 25.0
    assert "HEA 240" in mod_item.deviation_summary


def test_revision_diff_dialog_and_table(qapp):
    """Tests RevisionDiffDialog summary cards, table filtering, and BCF topic export."""
    base_elements = [{"id": "E1", "name": "Elem1", "cx": 0.0, "cy": 0.0, "cz": 0.0}]
    curr_elements = [
        {"id": "E1", "name": "Elem1", "cx": 0.0, "cy": 0.0, "cz": 10.0},
        {"id": "E2", "name": "Elem2", "cx": 100.0, "cy": 0.0, "cz": 0.0}
    ]
    diff_res = RevisionComparator.compare_models(base_elements, curr_elements)
    dlg = RevisionDiffDialog(diff_result=diff_res)

    assert dlg.table.rowCount() == 2
    # Filter to ADDED
    dlg._set_filter("ADDED")
    assert dlg.table.rowCount() == 1
    # Filter to MODIFIED
    dlg._set_filter("MODIFIED")
    assert dlg.table.rowCount() == 1
    dlg.close()


def test_viewport_phase30_openers_and_shortcuts(qapp):
    """Tests Viewport3D dialog openers, shortcuts (Ctrl+Alt+U/E/L/V), and context menu."""
    viewport = Viewport3D()
    viewport.resize(800, 600)

    # 1. Dialog Openers
    dlg_truss = viewport.open_truss_dialog()
    assert viewport._last_truss_dlg is not None
    dlg_truss.close()

    dlg_coupler = viewport.open_rebar_coupler_dialog()
    assert viewport._last_rebar_coupler_dlg is not None
    dlg_coupler.close()

    dlg_tower = viewport.open_lattice_tower_dialog()
    assert viewport._last_lattice_tower_dlg is not None
    dlg_tower.close()

    # Capture baseline and test revision diff dialog
    viewport.capture_baseline_revision()
    dlg_diff = viewport.open_revision_diff_dialog()
    assert viewport._last_revision_diff_dlg is not None
    dlg_diff.close()

    # 2. KeyPressEvent: Ctrl+Alt+U -> Truss Dialog
    viewport._last_truss_dlg = None
    ev_u = QKeyEvent(
        QKeyEvent.Type.KeyPress, Qt.Key.Key_U,
        Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier
    )
    viewport.keyPressEvent(ev_u)
    assert viewport._last_truss_dlg is not None
    viewport._last_truss_dlg.close()

    # 3. KeyPressEvent: Ctrl+Alt+E -> Rebar Coupler Dialog
    viewport._last_rebar_coupler_dlg = None
    ev_e = QKeyEvent(
        QKeyEvent.Type.KeyPress, Qt.Key.Key_E,
        Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier
    )
    viewport.keyPressEvent(ev_e)
    assert viewport._last_rebar_coupler_dlg is not None
    viewport._last_rebar_coupler_dlg.close()

    # 4. KeyPressEvent: Ctrl+Alt+L -> Lattice Tower Dialog
    viewport._last_lattice_tower_dlg = None
    ev_l = QKeyEvent(
        QKeyEvent.Type.KeyPress, Qt.Key.Key_L,
        Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier
    )
    viewport.keyPressEvent(ev_l)
    assert viewport._last_lattice_tower_dlg is not None
    viewport._last_lattice_tower_dlg.close()

    # 5. KeyPressEvent: Ctrl+Alt+V -> Toggle Revision Diff Mode
    assert viewport.revision_diff_mode is False
    ev_v = QKeyEvent(
        QKeyEvent.Type.KeyPress, Qt.Key.Key_V,
        Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier
    )
    viewport.keyPressEvent(ev_v)
    assert viewport.revision_diff_mode is True
    viewport.keyPressEvent(ev_v)
    assert viewport.revision_diff_mode is False

    # 6. Context Menu verification
    menu = viewport.show_context_menu(global_pos=QPointF(100, 100), exec_menu=False)
    actions = [a.text() for a in menu.actions()]
    assert any("Steel Truss (S78)" in a for a in actions)
    assert any("Rebar Couplers" in a for a in actions)
    assert any("Transmission Tower" in a for a in actions)
    assert any("Revision Diff" in a for a in actions)


def test_main_window_phase30_integration(qapp):
    """Tests MainWindow integration: Component Catalog dispatches and Application Shortcuts."""
    win = MainWindow()
    viewport = win.viewport

    # 1. Catalog Component Selection Dispatching by Macro
    viewport._last_truss_dlg = None
    win._on_catalog_component_selected({"name": "Steel truss (S78)", "macro": "S78"})
    assert viewport._last_truss_dlg is not None
    viewport._last_truss_dlg.close()

    viewport._last_rebar_coupler_dlg = None
    win._on_catalog_component_selected({"name": "Rebar coupler (79)", "macro": "79"})
    assert viewport._last_rebar_coupler_dlg is not None
    viewport._last_rebar_coupler_dlg.close()

    viewport._last_lattice_tower_dlg = None
    win._on_catalog_component_selected({"name": "Lattice tower (S37)", "macro": "S37"})
    assert viewport._last_lattice_tower_dlg is not None
    viewport._last_lattice_tower_dlg.close()

    viewport._last_revision_diff_dlg = None
    win._on_catalog_component_selected({"name": "Model revision diff (Ctrl+Alt+V)", "macro": "diff"})
    assert viewport._last_revision_diff_dlg is not None
    viewport._last_revision_diff_dlg.close()

    # 2. Catalog selection by keywords
    viewport._last_truss_dlg = None
    win._on_catalog_component_selected({"name": "Pratt Roof Truss"})
    assert viewport._last_truss_dlg is not None
    viewport._last_truss_dlg.close()

    viewport._last_rebar_coupler_dlg = None
    win._on_catalog_component_selected({"name": "Mechanical Splice Coupler"})
    assert viewport._last_rebar_coupler_dlg is not None
    viewport._last_rebar_coupler_dlg.close()

    viewport._last_lattice_tower_dlg = None
    win._on_catalog_component_selected({"name": "Telecommunication Lattice Mast"})
    assert viewport._last_lattice_tower_dlg is not None
    viewport._last_lattice_tower_dlg.close()

    # 3. Application Shortcuts Registered in MainWindow
    shortcuts_str = [sc.key().toString() for sc in win._app_shortcuts]
    assert "Ctrl+Alt+U" in shortcuts_str
    assert "Ctrl+Alt+E" in shortcuts_str
    assert "Ctrl+Alt+L" in shortcuts_str
    assert "Ctrl+Alt+V" in shortcuts_str

    win.close()
