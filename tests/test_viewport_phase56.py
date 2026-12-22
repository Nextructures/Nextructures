"""
tests/test_viewport_phase56.py

Comprehensive Test Suite for Phase 56:
- Subsea Mudmat Deployment Lifting Bridle Triplate Rigging Node (Component 1050 / Ctrl+Alt+Shift+G)
- Offshore Monopile Internal J-Tube Centralizer Clamp & Elastomeric Guide (Macro S41 / Ctrl+Alt+Shift+H)
- Subsea Pipeline Pig Catcher Trap Basket & Perforated Strainer Barrel (Component 1049 / Ctrl+Alt+Shift+I)
- Offshore Jacket Mudmat Corner Fold-Down Flap & Hinged Deployment Strut (Macro S50 / Ctrl+Alt+Shift+J)
- Engines, Dialogs, Live 2D Preview Canvases, Viewport Openers, Shortcuts & MainWindow Catalog Integration.
"""

import os
import pytest
from PySide6.QtCore import Qt, QPointF
from PySide6.QtGui import QKeyEvent, QPaintEvent, QRegion
from PySide6.QtWidgets import QApplication

from core.subsea_mudmat_triplate_engine import (
    SubseaMudmatTriplateParameters, SubseaMudmatTriplateEngine,
    SubseaMudmatTriplateReport, TriplateArrangement
)
from core.offshore_monopile_jtube_centralizer_engine import (
    OffshoreMonopileJTubeCentralizerParameters, OffshoreMonopileJTubeCentralizerEngine,
    OffshoreMonopileJTubeCentralizerReport, CentralizerArrangement
)
from core.subsea_pipeline_pig_catcher_engine import (
    SubseaPipelinePigCatcherParameters, SubseaPipelinePigCatcherEngine,
    SubseaPipelinePigCatcherReport, PigCatcherArrangement
)
from core.offshore_jacket_mudmat_flap_engine import (
    OffshoreJacketMudmatFlapParameters, OffshoreJacketMudmatFlapEngine,
    OffshoreJacketMudmatFlapReport, MudmatFlapArrangement
)

from gui.dialogs.subsea_mudmat_triplate_dialog import (
    SubseaMudmatTriplateDialog, SubseaMudmatTriplatePreviewWidget
)
from gui.dialogs.offshore_monopile_jtube_centralizer_dialog import (
    OffshoreMonopileJTubeCentralizerDialog, OffshoreMonopileJTubeCentralizerPreviewWidget
)
from gui.dialogs.subsea_pipeline_pig_catcher_dialog import (
    SubseaPipelinePigCatcherDialog, SubseaPipelinePigCatcherPreviewWidget
)
from gui.dialogs.offshore_jacket_mudmat_flap_dialog import (
    OffshoreJacketMudmatFlapDialog, OffshoreJacketMudmatFlapPreviewWidget
)

from gui.viewport_3d import Viewport3D
from gui.main_window import MainWindow
from gui.components_catalog_dock import ComponentsCatalogDock


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


# ==============================================================================
# 1. Core Engineering Engines Tests
# ==============================================================================

def test_subsea_mudmat_triplate_engine():
    """Verifies Subsea Mudmat Triplate Node engine mechanics, allowables, and CAD generation."""
    params = SubseaMudmatTriplateParameters(
        triplate_height_mm=1400.0,
        triplate_base_width_mm=1600.0,
        main_plate_thk_mm=80.0,
        cheek_doubler_thk_mm=30.0,
        rigging_wll_kn=4500.0,
        pin_edge_distance_top_mm=340.0
    )
    engine = SubseaMudmatTriplateEngine(params)
    report = engine.calculate()

    assert isinstance(report, SubseaMudmatTriplateReport)
    assert report.factored_crane_hook_load_kn > 4500.0
    assert report.lower_sling_tension_kn > 0.0
    assert report.status == "PASS"
    assert 0.0 < report.overall_utilization <= 1.0
    assert report.governing_mode in [
        "Top Pin Bearing", "Top Pin Tearout", "Lower Pin Bearing",
        "Lower Pin Tearout", "Plate Net Tension", "Cheek Weld Shear"
    ]

    cad_elems = engine.generate_cad_elements()
    assert len(cad_elems) >= 11
    names = [e["name"] for e in cad_elems]
    assert any("Main Delta Triangular Plate" in n for n in names)
    assert any("Top Crane Shackle Pinhole" in n for n in names)
    assert any("Top Cheek Doubler Plate" in n for n in names)
    assert any("Lower Left Bridle Pinhole" in n for n in names)
    assert any("Lower Right Bridle Pinhole" in n for n in names)
    assert any("Zinc Anodes" in n for n in names)


def test_offshore_monopile_jtube_centralizer_engine():
    """Verifies Offshore Monopile J-Tube Centralizer Clamp engine mechanics and CAD elements."""
    params = OffshoreMonopileJTubeCentralizerParameters(
        jtube_outer_dia_mm=610.0,
        standoff_arm_length_mm=1200.0,
        bolt_preload_kn=480.0,
        hydrodynamic_transverse_drag_kn=180.0
    )
    engine = OffshoreMonopileJTubeCentralizerEngine(params)
    report = engine.calculate()

    assert isinstance(report, OffshoreMonopileJTubeCentralizerReport)
    assert report.total_clamping_normal_force_kn > 0.0
    assert report.frictional_axial_holding_capacity_kn > report.total_clamping_normal_force_kn * 0.2
    assert report.status == "PASS"
    assert 0.0 < report.overall_utilization <= 1.0

    cad_elems = engine.generate_cad_elements()
    assert len(cad_elems) >= 11
    names = [e["name"] for e in cad_elems]
    assert any("Upper Semicircular Clamp" in n for n in names)
    assert any("Lower Semicircular Clamp" in n for n in names)
    assert any("Chloroprene Elastomer" in n for n in names)
    assert any("Radial Standoff Box Strut" in n for n in names)
    assert any("Stud Bolt Array" in n for n in names)


def test_subsea_pipeline_pig_catcher_engine():
    """Verifies Subsea Pipeline Pig Catcher Trap Basket engine calculations and CAD elements."""
    params = SubseaPipelinePigCatcherParameters(
        strainer_basket_od_mm=550.0,
        strainer_basket_length_mm=2400.0,
        pig_mass_kg=450.0,
        pig_arrival_velocity_m_s=3.5,
        design_internal_pressure_mpa=20.0
    )
    engine = SubseaPipelinePigCatcherEngine(params)
    report = engine.calculate()

    assert isinstance(report, SubseaPipelinePigCatcherReport)
    assert report.pig_impact_kinetic_energy_joules > 0.0
    assert report.cushion_deceleration_force_kn > 0.0
    assert report.status == "PASS"
    assert 0.0 < report.overall_utilization <= 1.0

    cad_elems = engine.generate_cad_elements()
    assert len(cad_elems) >= 11
    names = [e["name"] for e in cad_elems]
    assert any("Outer Pressure Housing" in n for n in names)
    assert any("Tie-In Bolted Flanged Hub" in n for n in names)
    assert any("Perforated Strainer Basket" in n for n in names)
    assert any("Impact Buffer Stop" in n for n in names)
    assert any("Polyurethane Shock" in n for n in names)
    assert any("Bypass Kicker" in n for n in names)


def test_offshore_jacket_mudmat_flap_engine():
    """Verifies Offshore Jacket Mudmat Corner Fold-Down Flap engine calculations and CAD elements."""
    params = OffshoreJacketMudmatFlapParameters(
        main_mat_length_mm=8000.0,
        main_mat_width_mm=6000.0,
        flap_length_mm=3500.0,
        flap_width_mm=6000.0,
        jacket_corner_dead_weight_kn=4200.0
    )
    engine = OffshoreJacketMudmatFlapEngine(params)
    report = engine.calculate()

    assert isinstance(report, OffshoreJacketMudmatFlapReport)
    assert report.total_bearing_area_with_flaps_m2 > report.base_bearing_area_unfolded_m2
    assert report.area_expansion_ratio > 1.2
    assert report.maximum_soil_bearing_pressure_kpa > 0.0
    assert report.status == "PASS"
    assert 0.0 < report.overall_utilization <= 1.0

    cad_elems = engine.generate_cad_elements()
    assert len(cad_elems) >= 11
    names = [e["name"] for e in cad_elems]
    assert any("Main Corner Mudmat Base Plate" in n for n in names)
    assert any("Fold-Down Flap Wing Plate" in n for n in names)
    assert any("Penetration Skirt Blades" in n for n in names)
    assert any("Hinge Knuckle Lugs" in n for n in names)
    assert any("Locking Prop Strut" in n for n in names)
    assert any("ROV Release Trigger Latch" in n for n in names)


# ==============================================================================
# 2. Interactive Dialogs & 2D Live Preview Widgets Tests
# ==============================================================================

def test_subsea_mudmat_triplate_dialog(qapp):
    """Verifies SubseaMudmatTriplateDialog UI inputs, preview repaint, and signal emission."""
    dlg = SubseaMudmatTriplateDialog()
    assert dlg.windowTitle().startswith("Subsea Mudmat")

    # Preview paintEvent smoke test
    preview = dlg.preview
    preview.resize(460, 480)
    paint_evt = QPaintEvent(QRegion(0, 0, 460, 480))
    preview.paintEvent(paint_evt)

    # Change parameter and verify recalculation
    dlg.spin_wll.setValue(5000.0)
    assert dlg.params.rigging_wll_kn == 5000.0
    assert dlg.lbl_status.text().startswith("PASS")

    # Apply signal check
    emitted = []
    dlg.triplate_applied.connect(lambda data: emitted.append(data))
    dlg._on_apply()
    assert len(emitted) == 1
    assert emitted[0]["macro_number"] == 1050
    dlg.close()


def test_offshore_monopile_jtube_centralizer_dialog(qapp):
    """Verifies OffshoreMonopileJTubeCentralizerDialog UI inputs, preview repaint, and signal emission."""
    dlg = OffshoreMonopileJTubeCentralizerDialog()
    assert "Centralizer" in dlg.windowTitle()

    preview = dlg.preview
    preview.resize(460, 480)
    paint_evt = QPaintEvent(QRegion(0, 0, 460, 480))
    preview.paintEvent(paint_evt)

    dlg.spin_jtube_dia.setValue(660.0)
    assert dlg.params.jtube_outer_dia_mm == 660.0
    assert dlg.lbl_status.text().startswith("PASS")

    emitted = []
    dlg.centralizer_applied.connect(lambda data: emitted.append(data))
    dlg._on_apply()
    assert len(emitted) == 1
    assert emitted[0]["macro_number"] == 41
    dlg.close()


def test_subsea_pipeline_pig_catcher_dialog(qapp):
    """Verifies SubseaPipelinePigCatcherDialog UI inputs, preview repaint, and signal emission."""
    dlg = SubseaPipelinePigCatcherDialog()
    assert "Pig Catcher" in dlg.windowTitle()

    preview = dlg.preview
    preview.resize(460, 480)
    paint_evt = QPaintEvent(QRegion(0, 0, 460, 480))
    preview.paintEvent(paint_evt)

    dlg.spin_pig_mass.setValue(550.0)
    assert dlg.params.pig_mass_kg == 550.0
    assert dlg.lbl_status.text().startswith("PASS")

    emitted = []
    dlg.pig_catcher_applied.connect(lambda data: emitted.append(data))
    dlg._on_apply()
    assert len(emitted) == 1
    assert emitted[0]["macro_number"] == 1049
    dlg.close()


def test_offshore_jacket_mudmat_flap_dialog(qapp):
    """Verifies OffshoreJacketMudmatFlapDialog UI inputs, preview repaint, and signal emission."""
    dlg = OffshoreJacketMudmatFlapDialog()
    assert "Mudmat Fold-Down Flap" in dlg.windowTitle()

    preview = dlg.preview
    preview.resize(460, 480)
    paint_evt = QPaintEvent(QRegion(0, 0, 460, 480))
    preview.paintEvent(paint_evt)

    dlg.spin_flap_len.setValue(4000.0)
    assert dlg.params.flap_length_mm == 4000.0
    assert dlg.lbl_status.text().startswith("PASS")

    emitted = []
    dlg.mudmat_flap_applied.connect(lambda data: emitted.append(data))
    dlg._on_apply()
    assert len(emitted) == 1
    assert emitted[0]["macro_number"] == 50
    dlg.close()


# ==============================================================================
# 3. Viewport Openers & Keyboard Shortcuts Tests (Phase 56)
# ==============================================================================

def test_viewport_openers_and_shortcuts_phase56(qapp):
    """Verifies Viewport3D openers and keyPressEvent routing for Ctrl+Alt+Shift+G/H/I/J."""
    vp = Viewport3D()

    # 1. Subsea Mudmat Triplate (1050) - Ctrl+Alt+Shift+G
    vp._last_subsea_mudmat_triplate_dlg = None
    dlg1 = vp.open_subsea_mudmat_triplate_dialog({"rigging_wll_kn": 4800.0})
    assert dlg1 is not None
    assert vp._last_subsea_mudmat_triplate_dlg is not None
    assert dlg1.params.rigging_wll_kn == 4800.0

    vp._last_subsea_mudmat_triplate_dlg = None
    ev_g = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_G, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier | Qt.KeyboardModifier.ShiftModifier)
    vp.keyPressEvent(ev_g)
    assert vp._last_subsea_mudmat_triplate_dlg is not None

    # 2. Monopile J-Tube Centralizer (S41) - Ctrl+Alt+Shift+H
    vp._last_offshore_monopile_jtube_centralizer_dlg = None
    dlg2 = vp.open_offshore_monopile_jtube_centralizer_dialog({"jtube_outer_dia_mm": 610.0})
    assert dlg2 is not None
    assert vp._last_offshore_monopile_jtube_centralizer_dlg is not None
    assert dlg2.params.jtube_outer_dia_mm == 610.0

    vp._last_offshore_monopile_jtube_centralizer_dlg = None
    ev_h = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_H, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier | Qt.KeyboardModifier.ShiftModifier)
    vp.keyPressEvent(ev_h)
    assert vp._last_offshore_monopile_jtube_centralizer_dlg is not None

    # 3. Subsea Pig Catcher (1049) - Ctrl+Alt+Shift+I
    vp._last_subsea_pipeline_pig_catcher_dlg = None
    dlg3 = vp.open_subsea_pipeline_pig_catcher_dialog({"strainer_basket_od_mm": 550.0})
    assert dlg3 is not None
    assert vp._last_subsea_pipeline_pig_catcher_dlg is not None
    assert dlg3.params.strainer_basket_od_mm == 550.0

    vp._last_subsea_pipeline_pig_catcher_dlg = None
    ev_i = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_I, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier | Qt.KeyboardModifier.ShiftModifier)
    vp.keyPressEvent(ev_i)
    assert vp._last_subsea_pipeline_pig_catcher_dlg is not None

    # 4. Offshore Jacket Mudmat Flap (S50) - Ctrl+Alt+Shift+J
    vp._last_offshore_jacket_mudmat_flap_dlg = None
    dlg4 = vp.open_offshore_jacket_mudmat_flap_dialog({"flap_length_mm": 3500.0})
    assert dlg4 is not None
    assert vp._last_offshore_jacket_mudmat_flap_dlg is not None
    assert dlg4.params.flap_length_mm == 3500.0

    vp._last_offshore_jacket_mudmat_flap_dlg = None
    ev_j = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_J, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier | Qt.KeyboardModifier.ShiftModifier)
    vp.keyPressEvent(ev_j)
    assert vp._last_offshore_jacket_mudmat_flap_dlg is not None


# ==============================================================================
# 4. MainWindow Ribbon & Components Catalog Integration Tests
# ==============================================================================

def test_main_window_ribbon_and_catalog_phase56(qapp):
    """Verifies MainWindow Ribbon buttons, macro clean dispatcher, keywords, and ComponentsCatalogDock."""
    main_win = MainWindow()

    # 1. Macro clean dispatcher: "1050"
    main_win.viewport._last_subsea_mudmat_triplate_dlg = None
    main_win._on_catalog_component_selected("1050")
    assert main_win.viewport._last_subsea_mudmat_triplate_dlg is not None

    # 2. Macro clean dispatcher: "centralizer" / "s41"
    main_win.viewport._last_offshore_monopile_jtube_centralizer_dlg = None
    main_win._on_catalog_component_selected("s41")
    assert main_win.viewport._last_offshore_monopile_jtube_centralizer_dlg is not None

    # 3. Macro clean dispatcher: "1049"
    main_win.viewport._last_subsea_pipeline_pig_catcher_dlg = None
    main_win._on_catalog_component_selected("1049")
    assert main_win.viewport._last_subsea_pipeline_pig_catcher_dlg is not None

    # 4. Macro clean dispatcher: "mudmat_flap" / "s50"
    main_win.viewport._last_offshore_jacket_mudmat_flap_dlg = None
    main_win._on_catalog_component_selected("s50")
    assert main_win.viewport._last_offshore_jacket_mudmat_flap_dlg is not None

    # 5. Fallback keyword matching
    main_win.viewport._last_subsea_mudmat_triplate_dlg = None
    main_win._on_catalog_component_selected({"name": "Subsea mudmat deployment lifting bridle triplate (1050)", "category": "Steel-Specialized"})
    assert main_win.viewport._last_subsea_mudmat_triplate_dlg is not None

    main_win.viewport._last_offshore_monopile_jtube_centralizer_dlg = None
    main_win._on_catalog_component_selected({"name": "Offshore monopile internal J-tube centralizer clamp (S41)", "category": "Steel-Specialized"})
    assert main_win.viewport._last_offshore_monopile_jtube_centralizer_dlg is not None

    main_win.viewport._last_subsea_pipeline_pig_catcher_dlg = None
    main_win._on_catalog_component_selected({"name": "Subsea pipeline pig catcher trap basket & strainer (1049)", "category": "Steel-Specialized"})
    assert main_win.viewport._last_subsea_pipeline_pig_catcher_dlg is not None

    main_win.viewport._last_offshore_jacket_mudmat_flap_dlg = None
    main_win._on_catalog_component_selected({"name": "Offshore jacket mudmat fold-down flap & strut (S50)", "category": "Steel-Specialized"})
    assert main_win.viewport._last_offshore_jacket_mudmat_flap_dlg is not None

    # 6. Verify items exist in ComponentsCatalogDock
    dock = ComponentsCatalogDock()
    all_texts = []
    def _collect_items(item):
        for i in range(item.childCount()):
            child = item.child(i)
            all_texts.append(child.text(0))
            _collect_items(child)

    root = dock.tree.invisibleRootItem()
    _collect_items(root)

    assert any("1050" in t for t in all_texts)
    assert any("S41" in t for t in all_texts)
    assert any("1049" in t for t in all_texts)
    assert any("S50" in t for t in all_texts)
