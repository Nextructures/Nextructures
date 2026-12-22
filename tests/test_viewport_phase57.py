"""
tests/test_viewport_phase57.py

Comprehensive Test Suite for Phase 57:
- Subsea Mudmat Deployment Swivel Yoke & Articulated Bridle Hinge (Component 1048 / Ctrl+Alt+Shift+K)
- Offshore Wind Monopile Anode Cage & Bracelet Grounding Boss (Macro S38 / Ctrl+Alt+Shift+L)
- Subsea Pipeline Dual-Flange Swivel Misalignment Ring & Tie-In Ball Joint (Component 1046 / Ctrl+Alt+Shift+M)
- Offshore Topsides Module Seafastening Stanchion & Tubular Diagonal Grillage Tie (Macro S36 / Ctrl+Alt+Shift+N)
- Engines, Dialogs, Live 2D Preview Canvases, Viewport Openers, Shortcuts & MainWindow Catalog Integration.
"""

import os
import pytest
from PySide6.QtCore import Qt, QPointF
from PySide6.QtGui import QKeyEvent, QPaintEvent, QRegion
from PySide6.QtWidgets import QApplication

from core.connection_solver import TeklaComponentType
from core.subsea_mudmat_swivel_yoke_engine import (
    SubseaMudmatSwivelYokeParameters, SubseaMudmatSwivelYokeEngine,
    SubseaMudmatSwivelYokeReport, YokeArticulationType
)
from core.offshore_monopile_anode_cage_engine import (
    OffshoreMonopileAnodeCageParameters, OffshoreMonopileAnodeCageEngine,
    OffshoreMonopileAnodeCageReport, MonopileAnodeCageType
)
from core.subsea_pipeline_swivel_ring_engine import (
    SubseaPipelineSwivelRingParameters, SubseaPipelineSwivelRingEngine,
    SubseaPipelineSwivelRingReport, SwivelRingJointType
)
from core.offshore_topsides_seafastening_stanchion_engine import (
    OffshoreTopsidesSeafasteningStanchionParameters, OffshoreTopsidesSeafasteningStanchionEngine,
    OffshoreTopsidesSeafasteningStanchionReport, SeafasteningBraceConfig
)

from gui.dialogs.subsea_mudmat_swivel_yoke_dialog import (
    SubseaMudmatSwivelYokeDialog, SubseaMudmatSwivelYokePreviewWidget
)
from gui.dialogs.offshore_monopile_anode_cage_dialog import (
    OffshoreMonopileAnodeCageDialog, OffshoreMonopileAnodeCagePreviewWidget
)
from gui.dialogs.subsea_pipeline_swivel_ring_dialog import (
    SubseaPipelineSwivelRingDialog, SubseaPipelineSwivelRingPreviewWidget
)
from gui.dialogs.offshore_topsides_seafastening_stanchion_dialog import (
    OffshoreTopsidesSeafasteningStanchionDialog, OffshoreTopsidesSeafasteningStanchionPreviewWidget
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
# 1. Enum Registration Test
# ==============================================================================

def test_enum_registration_phase57():
    """Verifies TeklaComponentType registration for all Phase 57 components."""
    assert TeklaComponentType.SUBSEA_MUDMAT_SWIVEL_YOKE_1048 == 1048
    assert TeklaComponentType.OFFSHORE_MONOPILE_ANODE_CAGE_S38 == 38
    assert TeklaComponentType.SUBSEA_PIPELINE_SWIVEL_RING_1046 == 1046
    assert TeklaComponentType.OFFSHORE_TOPSIDES_SEAFASTENING_STANCHION_S36 == 36


# ==============================================================================
# 2. Core Engineering Engines Tests
# ==============================================================================

def test_subsea_mudmat_swivel_yoke_engine_mechanics_and_solids():
    """Verifies Subsea Mudmat Swivel Yoke engine mechanics and CAD solids generation."""
    params = SubseaMudmatSwivelYokeParameters(
        yoke_width_mm=700.0,
        yoke_height_mm=950.0,
        flange_thk_mm=60.0,
        pin_dia_mm=150.0,
        boss_outer_dia_mm=270.0,
        base_plate_length_mm=1000.0,
        base_plate_width_mm=800.0,
        base_plate_thk_mm=80.0,
        sling_tension_kn=1400.0
    )
    engine = SubseaMudmatSwivelYokeEngine(params)
    report = engine.calculate()

    assert isinstance(report, SubseaMudmatSwivelYokeReport)
    assert report.factored_design_load_kn > 1400.0
    assert report.status == "PASS"
    assert 0.0 < report.overall_utilization <= 1.0
    assert report.governing_mode in [
        "Pin Shear", "Pin Bending", "Boss Bearing",
        "Cheek Net Tension", "Cheek Tearout", "Base Plate Bending"
    ]

    solids = engine.generate_cad_elements()
    assert len(solids) >= 11
    names = [s["name"] for s in solids]
    assert any("Base Mounting Pad Plate" in n for n in names)
    assert any("Yoke Left Cheek Plate" in n for n in names)
    assert any("Yoke Right Cheek Plate" in n for n in names)
    assert any("Pin Boss Collar" in n for n in names)
    assert any("Main Forged Alloy Hinge Pin" in n for n in names)
    assert any("Bridle Swivel Head" in n for n in names)
    assert any("Bronze Thrust Washer" in n for n in names)
    assert any("Sacrificial Zinc Anodes" in n for n in names)


def test_offshore_monopile_anode_cage_engine_mechanics_and_solids():
    """Verifies Offshore Monopile Anode Cage engine mechanics and CAD solids generation."""
    params = OffshoreMonopileAnodeCageParameters(
        monopile_dia_mm=7500.0,
        cage_radius_mm=4000.0,
        cage_height_mm=2600.0,
        cage_arc_deg=90.0,
        anode_count=6,
        anode_mass_kg=280.0,
        wave_current_drag_kn=180.0
    )
    engine = OffshoreMonopileAnodeCageEngine(params)
    report = engine.calculate()

    assert isinstance(report, OffshoreMonopileAnodeCageReport)
    assert report.total_anode_mass_kg == 1680.0
    assert report.available_protective_current_a > report.required_protective_current_a
    assert report.status == "PASS"
    assert 0.0 < report.overall_utilization <= 1.0
    assert "PASS" in report.grounding_boss_check

    solids = engine.generate_cad_elements()
    assert len(solids) >= 11
    names = [s["name"] for s in solids]
    assert any("Upper Curved Ring Chord" in n for n in names)
    assert any("Lower Curved Ring Chord" in n for n in names)
    assert any("Vertical" in n for n in names)
    assert any("Diagonal Truss Brace" in n for n in names)
    assert any("Sacrificial Anode Ingot" in n for n in names)
    assert any("Standoff Hull Clamping Bracket" in n for n in names)
    assert any("Grounding Boss" in n for n in names)


def test_subsea_pipeline_swivel_ring_engine_mechanics_and_solids():
    """Verifies Subsea Pipeline Swivel Ring engine mechanics and CAD solids generation."""
    params = SubseaPipelineSwivelRingParameters(
        pipe_od_mm=406.4,
        pipe_wall_thk_mm=25.4,
        design_pressure_mpa=25.0,
        swivel_ring_od_mm=780.0,
        bolt_count=16,
        external_bending_knm=320.0
    )
    engine = SubseaPipelineSwivelRingEngine(params)
    report = engine.calculate()

    assert isinstance(report, SubseaPipelineSwivelRingReport)
    assert report.pipe_hoop_stress_mpa > 0.0
    assert report.total_bolt_load_kn > 0.0
    assert report.status == "PASS"
    assert 0.0 < report.overall_utilization <= 1.0
    assert "PASS" in report.misalignment_seal_status

    solids = engine.generate_cad_elements()
    assert len(solids) >= 11
    names = [s["name"] for s in solids]
    assert any("Inner Welded Hub Neck Body" in n for n in names)
    assert any("Spherical Swivel Seat Collar" in n for n in names)
    assert any("Outer Rotating Swivel Flange Ring" in n for n in names)
    assert any("Mating Companion Welding Neck Flange" in n for n in names)
    assert any("Split Retaining Collar Ring" in n for n in names)
    assert any("BX-158 Metal Seal Ring" in n for n in names)
    assert any("Bolt Cluster" in n for n in names)
    assert any("Guide Pin Stub" in n for n in names)


def test_offshore_topsides_seafastening_stanchion_engine_mechanics_and_solids():
    """Verifies Topsides Seafastening Stanchion engine mechanics and CAD solids generation."""
    params = OffshoreTopsidesSeafasteningStanchionParameters(
        stanchion_height_mm=1800.0,
        deck_base_length_mm=800.0,
        deck_base_width_mm=600.0,
        deck_base_thk_mm=50.0,
        transport_shear_load_kn=950.0,
        transport_down_load_kn=1500.0
    )
    engine = OffshoreTopsidesSeafasteningStanchionEngine(params)
    report = engine.calculate()

    assert isinstance(report, OffshoreTopsidesSeafasteningStanchionReport)
    assert report.diagonal_strut_force_kn > 1000.0
    assert report.stanchion_axial_force_kn > 2000.0
    assert report.status == "PASS"
    assert 0.0 < report.overall_utilization <= 1.0
    assert "PASS" in report.cut_release_scallop_status

    solids = engine.generate_cad_elements()
    assert len(solids) >= 11
    names = [s["name"] for s in solids]
    assert any("Main Stanchion Column Body" in n for n in names)
    assert any("Barge Deck Attachment Heavy Baseplate" in n for n in names)
    assert any("Base Stiffener Gusset Plate" in n for n in names)
    assert any("Diagonal Tubular Kicker Strut" in n for n in names)
    assert any("Kicker Deck Foot Gusset Shoe" in n for n in names)
    assert any("Top Module Shear Stopper Shoe Plate" in n for n in names)
    assert any("Adjustable Leveling Shim Pack Plate" in n for n in names)


# ==============================================================================
# 3. Interactive CAD Dialogs & 2D Preview Canvases Tests
# ==============================================================================

def test_subsea_mudmat_swivel_yoke_dialog_and_preview(qapp):
    """Verifies SubseaMudmatSwivelYokeDialog inputs, recalculation, and QPainter preview."""
    dlg = SubseaMudmatSwivelYokeDialog()
    assert dlg.windowTitle() == "Subsea Mudmat Deployment Swivel Yoke (Component 1048)"
    assert dlg.spin_width.value() == 700.0
    assert dlg.spin_pin_dia.value() == 150.0

    # Modify parameters
    dlg.spin_tension.setValue(1800.0)
    assert dlg.params.sling_tension_kn == 1800.0
    assert "Util" in dlg.lbl_status.text()

    # Paint event simulation
    dlg.preview.resize(500, 500)
    dlg.preview.repaint()
    event = QPaintEvent(QRegion(dlg.preview.rect()))
    dlg.preview.paintEvent(event)
    dlg.close()


def test_offshore_monopile_anode_cage_dialog_and_preview(qapp):
    """Verifies OffshoreMonopileAnodeCageDialog inputs, recalculation, and QPainter preview."""
    dlg = OffshoreMonopileAnodeCageDialog()
    assert dlg.windowTitle() == "Offshore Wind Monopile Anode Cage (Macro S38)"
    assert dlg.spin_mono_dia.value() == 7500.0
    assert dlg.spin_anode_count.value() == 6

    # Modify parameters
    dlg.spin_drag.setValue(220.0)
    assert dlg.params.wave_current_drag_kn == 220.0
    assert "Util" in dlg.lbl_status.text()

    # Paint event simulation
    dlg.preview.resize(500, 500)
    dlg.preview.repaint()
    event = QPaintEvent(QRegion(dlg.preview.rect()))
    dlg.preview.paintEvent(event)
    dlg.close()


def test_subsea_pipeline_swivel_ring_dialog_and_preview(qapp):
    """Verifies SubseaPipelineSwivelRingDialog inputs, recalculation, and QPainter preview."""
    dlg = SubseaPipelineSwivelRingDialog()
    assert dlg.windowTitle() == "Subsea Pipeline Swivel Ring (Component 1046)"
    assert dlg.spin_pipe_od.value() == 406.4
    assert dlg.spin_press.value() == 25.0

    # Modify parameters
    dlg.spin_press.setValue(28.0)
    assert dlg.params.design_pressure_mpa == 28.0
    assert "Util" in dlg.lbl_status.text()

    # Paint event simulation
    dlg.preview.resize(500, 500)
    dlg.preview.repaint()
    event = QPaintEvent(QRegion(dlg.preview.rect()))
    dlg.preview.paintEvent(event)
    dlg.close()


def test_offshore_topsides_seafastening_stanchion_dialog_and_preview(qapp):
    """Verifies OffshoreTopsidesSeafasteningStanchionDialog inputs, recalculation, and QPainter preview."""
    dlg = OffshoreTopsidesSeafasteningStanchionDialog()
    assert dlg.windowTitle() == "Offshore Topsides Seafastening Stanchion (Macro S36)"
    assert dlg.spin_col_height.value() == 1800.0
    assert dlg.spin_shear_load.value() == 950.0

    # Modify parameters
    dlg.spin_shear_load.setValue(1100.0)
    assert dlg.params.transport_shear_load_kn == 1100.0
    assert "Util" in dlg.lbl_status.text()

    # Paint event simulation
    dlg.preview.resize(500, 500)
    dlg.preview.repaint()
    event = QPaintEvent(QRegion(dlg.preview.rect()))
    dlg.preview.paintEvent(event)
    dlg.close()


# ==============================================================================
# 4. Viewport3D, MainWindow & Catalog Dock Integration Tests
# ==============================================================================

def test_viewport_and_main_window_phase57_integration(qapp):
    """Verifies Viewport3D openers, shortcuts, context menus, and MainWindow catalog dispatchers."""
    os.environ["PYTEST_CURRENT_TEST"] = "1"
    viewport = Viewport3D()

    # 1. Opener calls
    dlg1 = viewport.open_subsea_mudmat_swivel_yoke_dialog({"sling_tension_kn": 1500.0})
    assert isinstance(dlg1, SubseaMudmatSwivelYokeDialog)
    assert dlg1.params.sling_tension_kn == 1500.0
    dlg1.close()

    dlg2 = viewport.open_offshore_monopile_anode_cage_dialog({"monopile_dia_mm": 8000.0})
    assert isinstance(dlg2, OffshoreMonopileAnodeCageDialog)
    assert dlg2.params.monopile_dia_mm == 8000.0
    dlg2.close()

    dlg3 = viewport.open_subsea_pipeline_swivel_ring_dialog({"pipe_od_mm": 457.0})
    assert isinstance(dlg3, SubseaPipelineSwivelRingDialog)
    assert dlg3.params.pipe_od_mm == 457.0
    dlg3.close()

    dlg4 = viewport.open_offshore_topsides_seafastening_stanchion_dialog({"stanchion_height_mm": 2000.0})
    assert isinstance(dlg4, OffshoreTopsidesSeafasteningStanchionDialog)
    assert dlg4.params.stanchion_height_mm == 2000.0
    dlg4.close()

    # 2. Keyboard shortcut simulation (Ctrl+Alt+Shift + K/L/M/N)
    modifiers = Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier | Qt.KeyboardModifier.ShiftModifier

    # Key_K -> Swivel Yoke 1048
    key_event_k = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_K, modifiers)
    viewport.keyPressEvent(key_event_k)
    assert hasattr(viewport, "_last_subsea_mudmat_swivel_yoke_dlg")
    assert isinstance(viewport._last_subsea_mudmat_swivel_yoke_dlg, SubseaMudmatSwivelYokeDialog)

    # Key_L -> Anode Cage S38
    key_event_l = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_L, modifiers)
    viewport.keyPressEvent(key_event_l)
    assert hasattr(viewport, "_last_offshore_monopile_anode_cage_dlg")
    assert isinstance(viewport._last_offshore_monopile_anode_cage_dlg, OffshoreMonopileAnodeCageDialog)

    # Key_M -> Swivel Ring 1046
    key_event_m = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_M, modifiers)
    viewport.keyPressEvent(key_event_m)
    assert hasattr(viewport, "_last_subsea_pipeline_swivel_ring_dlg")
    assert isinstance(viewport._last_subsea_pipeline_swivel_ring_dlg, SubseaPipelineSwivelRingDialog)

    # Key_N -> Seafastening Stanchion S36
    key_event_n = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_N, modifiers)
    viewport.keyPressEvent(key_event_n)
    assert hasattr(viewport, "_last_offshore_topsides_seafastening_stanchion_dlg")
    assert isinstance(viewport._last_offshore_topsides_seafastening_stanchion_dlg, OffshoreTopsidesSeafasteningStanchionDialog)

    # 3. Context Menu Verification
    menu = viewport.show_context_menu(QPointF(100, 100), exec_menu=False)
    actions = [a.text() for a in menu.actions()]
    assert any("1048" in a and "Swivel Yoke" in a for a in actions)
    assert any("S38" in a and "Anode Cage" in a for a in actions)
    assert any("1046" in a and "Swivel Misalignment Ring" in a for a in actions)
    assert any("S36" in a and "Seafastening Stanchion" in a for a in actions)

    # 4. MainWindow Integration & Macro Dispatch
    win = MainWindow()

    # Macro 1048
    win._on_catalog_component_selected("1048")
    assert hasattr(win.viewport, "_last_subsea_mudmat_swivel_yoke_dlg")

    # Macro S38
    win._on_catalog_component_selected("S38")
    assert hasattr(win.viewport, "_last_offshore_monopile_anode_cage_dlg")

    # Macro 1046
    win._on_catalog_component_selected("1046")
    assert hasattr(win.viewport, "_last_subsea_pipeline_swivel_ring_dlg")

    # Macro S36
    win._on_catalog_component_selected("S36")
    assert hasattr(win.viewport, "_last_offshore_topsides_seafastening_stanchion_dlg")

    # Fallback keyword search
    win._on_catalog_component_selected({"name": "Subsea mudmat deployment swivel yoke & bridle hinge (1048)", "category": "Steel-Specialized"})
    assert hasattr(win.viewport, "_last_subsea_mudmat_swivel_yoke_dlg")

    win._on_catalog_component_selected({"name": "Offshore monopile anode cage & grounding boss (S38)", "category": "Steel-Specialized"})
    assert hasattr(win.viewport, "_last_offshore_monopile_anode_cage_dlg")

    win._on_catalog_component_selected({"name": "Subsea pipeline swivel misalignment ring & ball joint (1046)", "category": "Steel-Specialized"})
    assert hasattr(win.viewport, "_last_subsea_pipeline_swivel_ring_dlg")

    win._on_catalog_component_selected({"name": "Offshore topsides seafastening stanchion & grillage tie (S36)", "category": "Steel-Specialized"})
    assert hasattr(win.viewport, "_last_offshore_topsides_seafastening_stanchion_dlg")

    # 5. Catalog Dock item presence
    catalog = ComponentsCatalogDock(win)
    items_text = []
    def _collect(item):
        items_text.append(item.text(0))
        for i in range(item.childCount()):
            _collect(item.child(i))
    for i in range(catalog.tree.topLevelItemCount()):
        _collect(catalog.tree.topLevelItem(i))

    assert any("1048" in t for t in items_text)
    assert any("S38" in t for t in items_text)
    assert any("1046" in t for t in items_text)
    assert any("S36" in t for t in items_text)

    viewport.close()
    win.close()
