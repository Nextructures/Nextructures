"""
tests/test_viewport_phase65.py

Comprehensive Test Suite for Phase 65:
- Subsea Mudmat Ballast Tray & Clump Weight Receptacle (Component 1028 / Ctrl+Shift+F5)
- Offshore WTG Nacelle Cast Steel Bedplate & Yaw Bearing Bulkhead (Macro S19 / Ctrl+Shift+F6)
- Subsea Flowline First-End Pull-In Head & Laydown Rigging Sled (Component 1027 / Ctrl+Shift+F7)
- Offshore Jacket Submerged Pump Caisson Guide Funnel & Resilient Centralizer (Macro S18 / Ctrl+Shift+F8)
- Engines, Dialogs, Live 2D Preview Canvases, Viewport Openers, Shortcuts & MainWindow Catalog Integration.
"""

import os
import pytest
from PySide6.QtCore import Qt, QPointF
from PySide6.QtGui import QKeyEvent, QPaintEvent, QRegion
from PySide6.QtWidgets import QApplication

from core.connection_solver import TeklaComponentType
from core.subsea_mudmat_ballast_tray_engine import (
    SubseaMudmatBallastTrayParameters, SubseaMudmatBallastTrayEngine,
    SubseaMudmatBallastTrayReport, BallastMaterialType
)
from core.offshore_turbine_nacelle_bedplate_engine import (
    OffshoreTurbineNacelleBedplateParameters, OffshoreTurbineNacelleBedplateEngine,
    OffshoreTurbineNacelleBedplateReport, BedplateStructuralType
)
from core.subsea_flowline_pull_in_head_engine import (
    SubseaFlowlinePullInHeadParameters, SubseaFlowlinePullInHeadEngine,
    SubseaFlowlinePullInHeadReport, PullInHeadProfileType
)
from core.offshore_jacket_caisson_guide_engine import (
    OffshoreJacketCaissonGuideParameters, OffshoreJacketCaissonGuideEngine,
    OffshoreJacketCaissonGuideReport, CentralizerLinerMaterial
)

from gui.dialogs.subsea_mudmat_ballast_tray_dialog import (
    SubseaMudmatBallastTrayDialog, SubseaMudmatBallastTrayPreviewWidget
)
from gui.dialogs.offshore_turbine_nacelle_bedplate_dialog import (
    OffshoreTurbineNacelleBedplateDialog, OffshoreTurbineNacelleBedplatePreviewWidget
)
from gui.dialogs.subsea_flowline_pull_in_head_dialog import (
    SubseaFlowlinePullInHeadDialog, SubseaFlowlinePullInHeadPreviewWidget
)
from gui.dialogs.offshore_jacket_caisson_guide_dialog import (
    OffshoreJacketCaissonGuideDialog, OffshoreJacketCaissonGuidePreviewWidget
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

def test_enum_registration_phase65():
    """Verifies TeklaComponentType registration for all Phase 65 components."""
    assert TeklaComponentType.SUBSEA_MUDMAT_BALLAST_TRAY_1028 == 1028
    assert TeklaComponentType.OFFSHORE_TURBINE_NACELLE_BEDPLATE_S19 == 19
    assert TeklaComponentType.SUBSEA_FLOWLINE_PULL_IN_HEAD_1027 == 1027
    assert TeklaComponentType.OFFSHORE_JACKET_CAISSON_GUIDE_S18 == 18


# ==============================================================================
# 2. Core Engineering Engines Tests
# ==============================================================================

def test_subsea_mudmat_ballast_tray_engine_mechanics_and_solids():
    """Verifies Subsea Mudmat Ballast Tray engine mechanics and CAD solids generation."""
    params = SubseaMudmatBallastTrayParameters(
        mudmat_length_mm=7500.0,
        mudmat_width_mm=4500.0,
        tray_depth_mm=650.0,
        tray_pocket_count_x=2,
        tray_pocket_count_y=2,
        clump_mass_per_pocket_tonnes=12.5,
        perimeter_beam_profile="HE 320 B",
        floor_plate_thk_mm=25.0,
        drainage_perforation_ratio=0.15,
        seabed_sliding_friction_coeff=0.35,
        seabed_undrained_shear_su_kpa=45.0,
        horizontal_piping_thrust_kn=380.0,
        wave_current_seabed_drag_kn=140.0,
        ballast_type=BallastMaterialType.HEMATITE_CONCRETE,
    )
    engine = SubseaMudmatBallastTrayEngine(params)
    report = engine.calculate()

    assert isinstance(report, SubseaMudmatBallastTrayReport)
    assert report.total_ballast_mass_tonnes == 50.0
    assert report.total_submerged_weight_kn > 0.0
    assert report.geotechnical_sliding_capacity_kn > 0.0
    assert report.applied_horizontal_shear_kn == 520.0
    assert report.sliding_utilization <= 1.0
    assert report.mudmat_bearing_pressure_kpa > 0.0
    assert report.bearing_utilization <= 1.0
    assert report.tray_floor_bending_stress_mpa > 0.0
    assert report.tray_floor_utilization <= 1.0
    assert report.overall_utilization <= 1.0
    assert report.status == "PASS"
    assert report.governing_mode != ""

    solids = engine.generate_3d_solids()
    assert len(solids) >= 12
    assert engine.generate_cad_elements() == solids

    solid_names = " ".join(s.get("name", "") for s in solids).lower()
    assert "perimeter beam" in solid_names
    assert "floor plate" in solid_names
    assert "cruciform" in solid_names
    assert "clump weight" in solid_names
    assert "guide horns" in solid_names
    assert "padeye" in solid_names
    assert "anode" in solid_names


def test_offshore_turbine_nacelle_bedplate_engine_mechanics_and_solids():
    """Verifies Offshore WTG Nacelle Bedplate engine mechanics and CAD solids generation."""
    params = OffshoreTurbineNacelleBedplateParameters(
        turbine_rating_mw=12.0,
        bedplate_length_mm=14500.0,
        bedplate_width_mm=6200.0,
        bedplate_height_mm=2800.0,
        yaw_bearing_outer_dia_mm=4800.0,
        yaw_bolt_circle_dia_mm=4500.0,
        yaw_bolt_count=120,
        main_bearing_boss_dia_mm=2400.0,
        shaft_centerline_height_mm=2200.0,
        rotor_thrust_force_kn=2200.0,
        rotor_tilt_moment_knm=32000.0,
        yaw_motor_count=8,
        structural_type=BedplateStructuralType.HYBRID_CAST_FABRICATED,
    )
    engine = OffshoreTurbineNacelleBedplateEngine(params)
    report = engine.calculate()

    assert isinstance(report, OffshoreTurbineNacelleBedplateReport)
    assert report.rotor_thrust_shear_mpa > 0.0
    assert report.pedestal_tilt_bending_stress_mpa > 0.0
    assert report.pedestal_bending_utilization <= 1.0
    assert report.yaw_bolt_max_tension_kn > 0.0
    assert report.yaw_bolt_utilization <= 1.0
    assert report.bedplate_girder_bending_stress_mpa > 0.0
    assert report.girder_bending_utilization <= 1.0
    assert report.yaw_bulkhead_torsion_shear_mpa > 0.0
    assert report.overall_utilization <= 1.0
    assert report.status == "PASS"
    assert report.governing_mode != ""

    solids = engine.generate_3d_solids()
    assert len(solids) >= 12
    assert engine.generate_cad_elements() == solids

    solid_names = " ".join(s.get("name", "") for s in solids).lower()
    assert "main bearing" in solid_names
    assert "yaw bearing" in solid_names
    assert "box girder" in solid_names
    assert "torque box" in solid_names
    assert "cantilever" in solid_names
    assert "yaw motor" in solid_names
    assert "trunnion" in solid_names


def test_subsea_flowline_pull_in_head_engine_mechanics_and_solids():
    """Verifies Subsea Flowline Pull-In Head engine mechanics and CAD solids generation."""
    params = SubseaFlowlinePullInHeadParameters(
        carrier_pipe_od_mm=406.4,
        carrier_pipe_thk_mm=25.4,
        head_length_mm=3800.0,
        pull_in_wire_tension_kn=1850.0,
        pin_hole_dia_mm=140.0,
        pin_boss_od_mm=320.0,
        cheek_thk_mm=80.0,
        laydown_trunnion_dia_mm=220.0,
        shroud_od_mm=680.0,
        design_pressure_mpa=25.0,
        head_type=PullInHeadProfileType.FORGED_BULLNOSE_SOCKET,
    )
    engine = SubseaFlowlinePullInHeadEngine(params)
    report = engine.calculate()

    assert isinstance(report, SubseaFlowlinePullInHeadReport)
    assert report.pin_double_shear_stress_mpa > 0.0
    assert report.pin_shear_utilization <= 1.0
    assert report.cheek_bearing_stress_mpa > 0.0
    assert report.cheek_bearing_utilization <= 1.0
    assert report.cheek_net_tension_stress_mpa > 0.0
    assert report.cheek_tension_utilization <= 1.0
    assert report.hydrotest_hoop_stress_mpa > 0.0
    assert report.hydrotest_hoop_utilization <= 1.0
    assert report.overall_utilization <= 1.0
    assert report.status == "PASS"
    assert report.governing_mode != ""

    solids = engine.generate_3d_solids()
    assert len(solids) >= 12
    assert engine.generate_cad_elements() == solids

    solid_names = " ".join(s.get("name", "") for s in solids).lower()
    assert "flowline pipe" in solid_names
    assert "welding neck" in solid_names
    assert "bullnose" in solid_names
    assert "pin hole socket" in solid_names
    assert "cheek plate" in solid_names
    assert "shroud barrel" in solid_names
    assert "trunnion" in solid_names
    assert "skid rail" in solid_names
    assert "anode" in solid_names


def test_offshore_jacket_caisson_guide_engine_mechanics_and_solids():
    """Verifies Offshore Jacket Caisson Guide engine mechanics and solids generation."""
    params = OffshoreJacketCaissonGuideParameters(
        jacket_chord_od_mm=1200.0,
        jacket_chord_thk_mm=35.0,
        caisson_od_mm=762.0,
        guide_barrel_id_mm=900.0,
        funnel_top_dia_mm=1350.0,
        funnel_height_mm=600.0,
        guide_barrel_height_mm=1100.0,
        bracket_standoff_mm=1250.0,
        bracket_plate_thk_mm=30.0,
        bracket_depth_mm=950.0,
        centralizer_pad_thk_mm=45.0,
        centralizer_pad_count=6,
        extreme_wave_slam_force_kn=280.0,
        viv_cross_flow_fatigue_kn=65.0,
        liner_material=CentralizerLinerMaterial.POLYURETHANE_HIGH_DUROMETER,
    )
    engine = OffshoreJacketCaissonGuideEngine(params)
    report = engine.calculate()

    assert isinstance(report, OffshoreJacketCaissonGuideReport)
    assert report.bracket_root_bending_stress_mpa > 0.0
    assert report.bracket_bending_utilization <= 1.0
    assert report.bracket_web_shear_stress_mpa > 0.0
    assert report.bracket_shear_utilization <= 1.0
    assert report.centralizer_pad_bearing_stress_mpa > 0.0
    assert report.centralizer_pad_utilization <= 1.0
    assert report.chord_punching_shear_mpa > 0.0
    assert report.chord_punching_utilization <= 1.0
    assert report.overall_utilization <= 1.0
    assert report.status == "PASS"
    assert report.governing_mode != ""

    solids = engine.generate_3d_solids()
    assert len(solids) >= 12
    assert engine.generate_cad_elements() == solids

    solid_names = " ".join(s.get("name", "") for s in solids).lower()
    assert "chord segment" in solid_names
    assert "doubler plate" in solid_names
    assert "cantilever" in solid_names
    assert "guide barrel" in solid_names
    assert "stabbing entry funnel" in solid_names
    assert "caisson pipe" in solid_names
    assert "centralizer liner pads" in solid_names
    assert "anode" in solid_names


# ==============================================================================
# 3. Interactive Dialogs & Real-Time QPainter Canvases
# ==============================================================================

def test_subsea_mudmat_ballast_tray_dialog_and_preview(qapp):
    """Verifies Subsea Mudmat Ballast Tray Dialog and Live 2D Canvas rendering."""
    dlg = SubseaMudmatBallastTrayDialog()
    assert isinstance(dlg.preview, SubseaMudmatBallastTrayPreviewWidget)

    # Modify parameters
    dlg.spin_mudmat_len.setValue(8000.0)
    dlg.spin_mudmat_width.setValue(5000.0)
    dlg._on_values_changed()

    assert dlg.params.mudmat_length_mm == 8000.0
    assert dlg.params.mudmat_width_mm == 5000.0
    assert dlg.report.status == "PASS"
    assert dlg.report.overall_utilization <= 1.0

    # Trigger paintEvent on canvas
    event = QPaintEvent(QRegion(0, 0, 440, 420))
    dlg.preview.paintEvent(event)

    # Test apply emission
    received = []
    dlg.ballast_tray_applied.connect(lambda d: received.append(d))
    dlg._on_apply_clicked()
    assert len(received) == 1
    assert received[0].status == "PASS"

    dlg.close()


def test_offshore_turbine_nacelle_bedplate_dialog_and_preview(qapp):
    """Verifies Offshore WTG Nacelle Bedplate Dialog and Live 2D Canvas rendering."""
    dlg = OffshoreTurbineNacelleBedplateDialog()
    assert isinstance(dlg.preview, OffshoreTurbineNacelleBedplatePreviewWidget)

    # Modify parameters
    dlg.spin_rating_mw.setValue(15.0)
    dlg.spin_bed_len.setValue(15500.0)
    dlg._on_values_changed()

    assert dlg.params.turbine_rating_mw == 15.0
    assert dlg.params.bedplate_length_mm == 15500.0
    assert dlg.report.status == "PASS"
    assert dlg.report.overall_utilization <= 1.0

    # Trigger paintEvent on canvas
    event = QPaintEvent(QRegion(0, 0, 440, 420))
    dlg.preview.paintEvent(event)

    # Test apply emission
    received = []
    dlg.bedplate_applied.connect(lambda d: received.append(d))
    dlg._on_apply_clicked()
    assert len(received) == 1
    assert received[0].status == "PASS"

    dlg.close()


def test_subsea_flowline_pull_in_head_dialog_and_preview(qapp):
    """Verifies Subsea Flowline Pull-In Head Dialog and Live 2D Canvas rendering."""
    dlg = SubseaFlowlinePullInHeadDialog()
    assert isinstance(dlg.preview, SubseaFlowlinePullInHeadPreviewWidget)

    # Modify parameters
    dlg.spin_pipe_od.setValue(457.2)
    dlg.spin_tension.setValue(2000.0)
    dlg._on_values_changed()

    assert dlg.params.carrier_pipe_od_mm == 457.2
    assert dlg.params.pull_in_wire_tension_kn == 2000.0
    assert dlg.report.status == "PASS"
    assert dlg.report.overall_utilization <= 1.0

    # Trigger paintEvent on canvas
    event = QPaintEvent(QRegion(0, 0, 440, 420))
    dlg.preview.paintEvent(event)

    # Test apply emission
    received = []
    dlg.pull_head_applied.connect(lambda d: received.append(d))
    dlg._on_apply_clicked()
    assert len(received) == 1
    assert received[0].status == "PASS"

    dlg.close()


def test_offshore_jacket_caisson_guide_dialog_and_preview(qapp):
    """Verifies Offshore Jacket Caisson Guide Dialog and Live 2D Canvas rendering."""
    dlg = OffshoreJacketCaissonGuideDialog()
    assert isinstance(dlg.preview, OffshoreJacketCaissonGuidePreviewWidget)

    # Modify parameters
    dlg.spin_chord_od.setValue(1300.0)
    dlg.spin_caisson_od.setValue(812.8)
    dlg._on_values_changed()

    assert dlg.params.jacket_chord_od_mm == 1300.0
    assert dlg.params.caisson_od_mm == 812.8
    assert dlg.report.status == "PASS"
    assert dlg.report.overall_utilization <= 1.0

    # Trigger paintEvent on canvas
    event = QPaintEvent(QRegion(0, 0, 440, 420))
    dlg.preview.paintEvent(event)

    # Test apply emission
    received = []
    dlg.caisson_guide_applied.connect(lambda d: received.append(d))
    dlg._on_apply_clicked()
    assert len(received) == 1
    assert received[0].status == "PASS"

    dlg.close()


# ==============================================================================
# 4. Viewport3D, MainWindow & Catalog Dock Integration Tests
# ==============================================================================

def test_viewport_and_main_window_phase65_integration(qapp):
    """Verifies Viewport3D openers, shortcuts, context menus, and MainWindow catalog dispatchers."""
    os.environ["PYTEST_CURRENT_TEST"] = "1"
    viewport = Viewport3D()

    # 1. Opener calls
    dlg1 = viewport.open_subsea_mudmat_ballast_tray_dialog({"mudmat_length_mm": 7500.0})
    assert isinstance(dlg1, SubseaMudmatBallastTrayDialog)
    assert dlg1.params.mudmat_length_mm == 7500.0
    dlg1.close()

    dlg2 = viewport.open_offshore_turbine_nacelle_bedplate_dialog({"bedplate_length_mm": 14500.0})
    assert isinstance(dlg2, OffshoreTurbineNacelleBedplateDialog)
    assert dlg2.params.bedplate_length_mm == 14500.0
    dlg2.close()

    dlg3 = viewport.open_subsea_flowline_pull_in_head_dialog({"carrier_pipe_od_mm": 406.4})
    assert isinstance(dlg3, SubseaFlowlinePullInHeadDialog)
    assert dlg3.params.carrier_pipe_od_mm == 406.4
    dlg3.close()

    dlg4 = viewport.open_offshore_jacket_caisson_guide_dialog({"jacket_chord_od_mm": 1200.0})
    assert isinstance(dlg4, OffshoreJacketCaissonGuideDialog)
    assert dlg4.params.jacket_chord_od_mm == 1200.0
    dlg4.close()

    # 2. Keyboard shortcut simulation (Ctrl+Shift + F5/F6/F7/F8)
    modifiers = Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier

    # Key_F5 -> Subsea Mudmat Ballast Tray 1028
    key_event_f5 = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_F5, modifiers)
    viewport.keyPressEvent(key_event_f5)
    assert hasattr(viewport, "_last_subsea_mudmat_ballast_tray_dlg")
    assert isinstance(viewport._last_subsea_mudmat_ballast_tray_dlg, SubseaMudmatBallastTrayDialog)

    # Key_F6 -> Offshore WTG Nacelle Bedplate S19
    key_event_f6 = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_F6, modifiers)
    viewport.keyPressEvent(key_event_f6)
    assert hasattr(viewport, "_last_offshore_turbine_nacelle_bedplate_dlg")
    assert isinstance(viewport._last_offshore_turbine_nacelle_bedplate_dlg, OffshoreTurbineNacelleBedplateDialog)

    # Key_F7 -> Subsea Flowline Pull-In Head 1027
    key_event_f7 = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_F7, modifiers)
    viewport.keyPressEvent(key_event_f7)
    assert hasattr(viewport, "_last_subsea_flowline_pull_in_head_dlg")
    assert isinstance(viewport._last_subsea_flowline_pull_in_head_dlg, SubseaFlowlinePullInHeadDialog)

    # Key_F8 -> Offshore Jacket Caisson Guide S18
    key_event_f8 = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_F8, modifiers)
    viewport.keyPressEvent(key_event_f8)
    assert hasattr(viewport, "_last_offshore_jacket_caisson_guide_dlg")
    assert isinstance(viewport._last_offshore_jacket_caisson_guide_dlg, OffshoreJacketCaissonGuideDialog)

    # 3. Context Menu Verification
    menu = viewport.show_context_menu(QPointF(100, 100), exec_menu=False)
    actions = [a.text() for a in menu.actions()]
    assert any("1028" in a and "Ballast Tray" in a for a in actions)
    assert any("S19" in a and "Bedplate" in a for a in actions)
    assert any("1027" in a and "Pull-In Head" in a for a in actions)
    assert any("S18" in a and "Caisson Guide" in a for a in actions)

    # 4. MainWindow Integration & Macro Dispatch
    win = MainWindow()

    # Macro 1028
    win._on_catalog_component_selected("1028")
    assert hasattr(win.viewport, "_last_subsea_mudmat_ballast_tray_dlg")

    # Macro S19
    win._on_catalog_component_selected("S19")
    assert hasattr(win.viewport, "_last_offshore_turbine_nacelle_bedplate_dlg")

    # Macro 1027
    win._on_catalog_component_selected("1027")
    assert hasattr(win.viewport, "_last_subsea_flowline_pull_in_head_dlg")

    # Macro S18
    win._on_catalog_component_selected("S18")
    assert hasattr(win.viewport, "_last_offshore_jacket_caisson_guide_dlg")

    # Fallback keyword search
    win._on_catalog_component_selected({"name": "Subsea mudmat ballast tray & clump weight receptacle (1028)", "category": "Steel-Specialized"})
    assert hasattr(win.viewport, "_last_subsea_mudmat_ballast_tray_dlg")

    win._on_catalog_component_selected({"name": "Offshore WTG nacelle cast steel bedplate & yaw bearing bulkhead (S19)", "category": "Steel-Specialized"})
    assert hasattr(win.viewport, "_last_offshore_turbine_nacelle_bedplate_dlg")

    win._on_catalog_component_selected({"name": "Subsea flowline first-end pull-in head & laydown rigging sled (1027)", "category": "Steel-Specialized"})
    assert hasattr(win.viewport, "_last_subsea_flowline_pull_in_head_dlg")

    win._on_catalog_component_selected({"name": "Offshore jacket submerged pump caisson guide funnel & resilient centralizer (S18)", "category": "Steel-Specialized"})
    assert hasattr(win.viewport, "_last_offshore_jacket_caisson_guide_dlg")

    # 5. Catalog Dock item presence
    catalog = ComponentsCatalogDock(win)
    items_text = []
    def _collect(item):
        items_text.append(item.text(0))
        for i in range(item.childCount()):
            _collect(item.child(i))
    for i in range(catalog.tree.topLevelItemCount()):
        _collect(catalog.tree.topLevelItem(i))

    assert any("1028" in t for t in items_text)
    assert any("S19" in t for t in items_text)
    assert any("1027" in t for t in items_text)
    assert any("S18" in t for t in items_text)

    viewport.close()
    win.close()
