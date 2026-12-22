"""
tests/test_viewport_phase60.py

Comprehensive Test Suite for Phase 60:
- Subsea Flexible Jumper Vertebrae Bend Restrictor Spine (Component 1038 / Ctrl+Alt+Shift+W)
- Offshore Wind Monopile External Work Platform & J-Tube Collar (Macro S30 / Ctrl+Alt+Shift+X)
- Subsea Pipeline Pre-Commissioning Hydrotest Cap Skid (Component 1037 / Ctrl+Alt+Shift+Y)
- Offshore Topsides Helideck Access Stair Tower & Landing (Macro S31 / Ctrl+Alt+Shift+Z)
- Engines, Dialogs, Live 2D Preview Canvases, Viewport Openers, Shortcuts & MainWindow Catalog Integration.
"""

import os
import pytest
from PySide6.QtCore import Qt, QPointF
from PySide6.QtGui import QKeyEvent, QPaintEvent, QRegion
from PySide6.QtWidgets import QApplication

from core.connection_solver import TeklaComponentType
from core.subsea_vertebrae_bend_restrictor_engine import (
    SubseaVertebraeBendRestrictorParameters, SubseaVertebraeBendRestrictorEngine,
    SubseaVertebraeBendRestrictorReport, VertebraeMaterialGrade
)
from core.offshore_monopile_external_platform_engine import (
    OffshoreMonopileExternalPlatformParameters, OffshoreMonopileExternalPlatformEngine,
    OffshoreMonopileExternalPlatformReport, MonopileClampType
)
from core.subsea_pipeline_hydrotest_cap_skid_engine import (
    SubseaPipelineHydrotestCapSkidParameters, SubseaPipelineHydrotestCapSkidEngine,
    SubseaPipelineHydrotestCapSkidReport, HydrotestCapType
)
from core.offshore_helideck_stair_tower_engine import (
    OffshoreHelideckStairTowerParameters, OffshoreHelideckStairTowerEngine,
    OffshoreHelideckStairTowerReport, StairTowerLayout
)

from gui.dialogs.subsea_vertebrae_bend_restrictor_dialog import (
    SubseaVertebraeBendRestrictorDialog, SubseaVertebraeBendRestrictorPreviewWidget
)
from gui.dialogs.offshore_monopile_external_platform_dialog import (
    OffshoreMonopileExternalPlatformDialog, OffshoreMonopileExternalPlatformPreviewWidget
)
from gui.dialogs.subsea_pipeline_hydrotest_cap_skid_dialog import (
    SubseaPipelineHydrotestCapSkidDialog, SubseaPipelineHydrotestCapSkidPreviewWidget
)
from gui.dialogs.offshore_helideck_stair_tower_dialog import (
    OffshoreHelideckStairTowerDialog, OffshoreHelideckStairTowerPreviewWidget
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

def test_enum_registration_phase60():
    """Verifies TeklaComponentType registration for all Phase 60 components."""
    assert TeklaComponentType.SUBSEA_VERTEBRAE_BEND_RESTRICTOR_1038 == 1038
    assert TeklaComponentType.OFFSHORE_MONOPILE_EXTERNAL_PLATFORM_S30 == 30
    assert TeklaComponentType.SUBSEA_PIPELINE_HYDROTEST_CAP_SKID_1037 == 1037
    assert TeklaComponentType.OFFSHORE_HELIDECK_STAIR_TOWER_S31 == 31


# ==============================================================================
# 2. Core Engineering Engines Tests
# ==============================================================================

def test_subsea_vertebrae_bend_restrictor_engine_mechanics_and_solids():
    """Verifies Subsea Vertebrae Bend Restrictor engine mechanics and CAD solids generation."""
    params = SubseaVertebraeBendRestrictorParameters(
        flexible_pipe_od_mm=219.1,
        vertebra_count=12,
        vertebra_pitch_mm=220.0,
        lock_up_angle_deg=2.8,
        min_bend_radius_design_m=4.0,
        design_bending_moment_knm=125.0
    )
    engine = SubseaVertebraeBendRestrictorEngine(params)
    report = engine.calculate()

    assert isinstance(report, SubseaVertebraeBendRestrictorReport)
    assert report.locked_bend_radius_m > 0.0
    assert report.locked_bend_radius_m >= params.min_bend_radius_design_m
    assert report.mbr_utilization <= 1.0
    assert report.vertebra_bending_stress_mpa > 0.0
    assert report.vertebra_bending_utilization <= 1.0
    assert report.ball_socket_contact_stress_mpa > 0.0
    assert report.ball_socket_contact_utilization <= 1.0
    assert report.collar_friction_grip_kn > 0.0
    assert report.collar_grip_utilization <= 1.0
    assert report.status == "PASS"
    assert 0.0 < report.overall_utilization <= 1.0
    assert report.governing_mode in [
        "Minimum Bend Radius (MBR) Lock-Up",
        "Vertebra Shell Bending Stress",
        "Ball-and-Socket Spherical Contact Stress",
        "Reaction Collar Clamping Bolt Tension"
    ]

    # Verify 3D solids generation
    solids = engine.generate_3d_solids()
    assert len(solids) >= 12
    descs = [s.get("description", "") + " " + s.get("name", "") for s in solids]
    assert any("Collar" in d or "clamp" in d or "Shell" in d for d in descs)
    assert any("Vertebra" in d or "vertebra" in d or "Hub" in d for d in descs)
    assert any("Pipe" in d or "Jumper" in d or "Flexible" in d for d in descs)
    assert any("Anode" in d or "anode" in d for d in descs)

    # Verify CAD elements alias
    cad_elements = engine.generate_cad_elements()
    assert len(cad_elements) == len(solids)


def test_offshore_monopile_external_platform_engine_mechanics_and_solids():
    """Verifies Offshore Monopile External Work Platform engine mechanics and CAD solids generation."""
    params = OffshoreMonopileExternalPlatformParameters(
        monopile_od_mm=7500.0,
        platform_width_mm=2200.0,
        collar_height_mm=1200.0,
        collar_thk_mm=45.0,
        radial_outrigger_count=8,
        outrigger_profile="HE 240 B",
        clamp_bolt_dia_mm=48.0,
        clamp_bolt_count=24
    )
    engine = OffshoreMonopileExternalPlatformEngine(params)
    report = engine.calculate()

    assert isinstance(report, OffshoreMonopileExternalPlatformReport)
    assert report.collar_friction_capacity_kn > 0.0
    assert report.friction_slip_utilization <= 1.0
    assert report.cantilever_bending_stress_mpa > 0.0
    assert report.cantilever_bending_utilization <= 1.0
    assert report.grating_deflection_mm > 0.0
    assert report.grating_deflection_utilization <= 1.0
    assert report.status == "PASS"
    assert 0.0 < report.overall_utilization <= 1.0
    assert report.governing_mode in [
        "Friction Clamp Vertical Slip",
        "Clamping Stud Pre-Tensioning",
        "Cantilever Outrigger Girder Bending",
        "Perimeter Fascia Chord Bending",
        "Grating Live Load Deflection",
        "J-Tube Guide Wave Slamming"
    ]

    # Verify 3D solids generation
    solids = engine.generate_3d_solids()
    assert len(solids) >= 12
    descs = [s.get("description", "") + " " + s.get("name", "") for s in solids]
    assert any("Monopile" in d or "monopile" in d for d in descs)
    assert any("Collar" in d or "collar" in d or "Clamp" in d for d in descs)
    assert any("Outrigger" in d or "outrigger" in d or "Beam" in d for d in descs)
    assert any("Grating" in d or "grating" in d or "Deck" in d for d in descs)
    assert any("J-Tube" in d or "jtube" in d or "Sleeve" in d for d in descs)
    assert any("Handrail" in d or "handrail" in d or "Post" in d for d in descs)
    assert any("Anode" in d or "anode" in d for d in descs)

    # Verify CAD elements alias
    cad_elements = engine.generate_cad_elements()
    assert len(cad_elements) == len(solids)


def test_subsea_pipeline_hydrotest_cap_skid_engine_mechanics_and_solids():
    """Verifies Subsea Pipeline Hydrotest Cap Skid engine mechanics and CAD solids generation."""
    params = SubseaPipelineHydrotestCapSkidParameters(
        pipeline_nominal_size_inch=16.0,
        pipeline_od_mm=406.4,
        pipeline_wall_thk_mm=25.4,
        hydrotest_pressure_mpa=35.0,
        collet_finger_count=16,
        collet_finger_width_mm=60.0
    )
    engine = SubseaPipelineHydrotestCapSkidEngine(params)
    report = engine.calculate()

    assert isinstance(report, SubseaPipelineHydrotestCapSkidReport)
    assert report.end_thrust_force_kn > 0.0
    assert report.collet_finger_shear_stress_mpa > 0.0
    assert report.collet_finger_utilization <= 1.0
    assert report.cap_hoop_stress_mpa > 0.0
    assert report.cap_hoop_utilization <= 1.0
    assert report.frame_snag_bending_stress_mpa > 0.0
    assert report.frame_snag_utilization <= 1.0
    assert report.padeye_bearing_stress_mpa > 0.0
    assert report.padeye_bearing_utilization <= 1.0
    assert report.status == "PASS"
    assert 0.0 < report.overall_utilization <= 1.0
    assert report.governing_mode in [
        "Collet Finger Shear Engagement",
        "Hydrotest Cap Barrel Hoop Stress",
        "Pipe Stub Test Pressure Hoop Stress",
        "Roll-Cage ROV Snag Bending",
        "Lifting Padeye Pin Bearing"
    ]

    # Verify 3D solids generation
    solids = engine.generate_3d_solids()
    assert len(solids) >= 12
    descs = [(s.get("description", "") + " " + s.get("name", "")).lower() for s in solids]
    assert any("cap" in d or "forged" in d for d in descs)
    assert any("sleeve" in d for d in descs)
    assert any("collet" in d or "finger" in d for d in descs)
    assert any("stub" in d or "pipe" in d for d in descs)
    assert any("skid" in d or "chassis" in d or "frame" in d for d in descs)
    assert any("padeye" in d for d in descs)
    assert any("manifold" in d or "hot-stab" in d or "valve" in d for d in descs)
    assert any("anode" in d for d in descs)

    # Verify CAD elements alias
    cad_elements = engine.generate_cad_elements()
    assert len(cad_elements) == len(solids)


def test_offshore_helideck_stair_tower_engine_mechanics_and_solids():
    """Verifies Offshore Helideck Access Stair Tower engine mechanics and CAD solids generation."""
    params = OffshoreHelideckStairTowerParameters(
        tower_total_height_mm=9000.0,
        tower_length_mm=2400.0,
        column_leg_od_mm=219.1,
        column_leg_thk_mm=12.5,
        stair_width_mm=1000.0,
        stair_incline_deg=38.0,
        landing_count=3,
        landing_length_mm=1500.0
    )
    engine = OffshoreHelideckStairTowerEngine(params)
    report = engine.calculate()

    assert isinstance(report, OffshoreHelideckStairTowerReport)
    assert report.max_leg_compression_kn > 0.0
    assert report.column_leg_utilization <= 1.0
    assert report.stringer_bending_stress_mpa > 0.0
    assert report.stringer_bending_utilization <= 1.0
    assert report.landing_cantilever_stress_mpa > 0.0
    assert report.landing_cantilever_utilization <= 1.0
    assert report.base_anchor_shear_stress_mpa > 0.0
    assert report.base_anchor_utilization <= 1.0
    assert report.status == "PASS"
    assert 0.0 < report.overall_utilization <= 1.0
    assert report.governing_mode in [
        "Column Leg Compression & Buckling",
        "Stair Flight Stringer Channel Bending",
        "Landing Cantilever Support Flexure",
        "Base Shoe Mounting Bracket Shear"
    ]

    # Verify 3D solids generation
    solids = engine.generate_3d_solids()
    assert len(solids) >= 12
    descs = [s.get("description", "") + " " + s.get("name", "") for s in solids]
    assert any("Column" in d or "column" in d or "Leg" in d for d in descs)
    assert any("Ledger" in d or "ledger" in d or "Tie" in d for d in descs)
    assert any("Landing" in d or "landing" in d or "Beam" in d for d in descs)
    assert any("Stringer" in d or "stringer" in d or "Stair" in d for d in descs)
    assert any("Tread" in d or "tread" in d or "Grating" in d for d in descs)
    assert any("Handrail" in d or "handrail" in d or "Post" in d for d in descs)
    assert any("Base" in d or "base" in d or "Shoe" in d for d in descs)

    # Verify CAD elements alias
    cad_elements = engine.generate_cad_elements()
    assert len(cad_elements) == len(solids)


# ==============================================================================
# 3. Interactive Dialogs & 2D Live Preview Canvases Tests
# ==============================================================================

def test_subsea_vertebrae_bend_restrictor_dialog_and_preview(qapp):
    """Verifies Subsea Vertebrae Bend Restrictor parameter dialog and live 2D preview widget."""
    os.environ["PYTEST_CURRENT_TEST"] = "1"
    dlg = SubseaVertebraeBendRestrictorDialog()
    assert "1038" in dlg.windowTitle() or "Vertebrae" in dlg.windowTitle()
    assert isinstance(dlg.preview, SubseaVertebraeBendRestrictorPreviewWidget)

    # Trigger parameter updates
    dlg.spin_pipe_od.setValue(273.0)
    dlg.spin_vertebra_count.setValue(14)
    dlg._on_param_changed()

    assert dlg.params.flexible_pipe_od_mm == 273.0
    assert dlg.params.vertebra_count == 14
    assert "PASS" in dlg.lbl_status.text() or "UTIL" in dlg.lbl_status.text()

    # Trigger paintEvent on canvas
    event = QPaintEvent(QRegion(0, 0, 400, 300))
    dlg.preview.paintEvent(event)
    dlg.close()


def test_offshore_monopile_external_platform_dialog_and_preview(qapp):
    """Verifies Offshore Monopile External Work Platform parameter dialog and live 2D preview widget."""
    os.environ["PYTEST_CURRENT_TEST"] = "1"
    dlg = OffshoreMonopileExternalPlatformDialog()
    assert "S30" in dlg.windowTitle() or "Monopile" in dlg.windowTitle()
    assert isinstance(dlg.preview, OffshoreMonopileExternalPlatformPreviewWidget)

    # Trigger parameter updates
    dlg.spin_mono_od.setValue(8000.0)
    dlg.spin_outriggers.setValue(10)
    dlg._on_param_changed()

    assert dlg.params.monopile_od_mm == 8000.0
    assert dlg.params.radial_outrigger_count == 10
    assert "PASS" in dlg.lbl_status.text() or "UTIL" in dlg.lbl_status.text()

    # Trigger paintEvent on canvas
    event = QPaintEvent(QRegion(0, 0, 400, 300))
    dlg.preview.paintEvent(event)
    dlg.close()


def test_subsea_pipeline_hydrotest_cap_skid_dialog_and_preview(qapp):
    """Verifies Subsea Pipeline Hydrotest Cap Skid parameter dialog and live 2D preview widget."""
    os.environ["PYTEST_CURRENT_TEST"] = "1"
    dlg = SubseaPipelineHydrotestCapSkidDialog()
    assert "1037" in dlg.windowTitle() or "Hydrotest" in dlg.windowTitle()
    assert isinstance(dlg.preview, SubseaPipelineHydrotestCapSkidPreviewWidget)

    # Trigger parameter updates
    dlg.spin_pipe_od.setValue(457.0)
    dlg.spin_pressure.setValue(40.0)
    dlg._on_param_changed()

    assert dlg.params.pipeline_od_mm == 457.0
    assert dlg.params.hydrotest_pressure_mpa == 40.0
    assert "PASS" in dlg.lbl_status.text() or "UTIL" in dlg.lbl_status.text()

    # Trigger paintEvent on canvas
    event = QPaintEvent(QRegion(0, 0, 400, 300))
    dlg.preview.paintEvent(event)
    dlg.close()


def test_offshore_helideck_stair_tower_dialog_and_preview(qapp):
    """Verifies Offshore Helideck Access Stair Tower parameter dialog and live 2D preview widget."""
    os.environ["PYTEST_CURRENT_TEST"] = "1"
    dlg = OffshoreHelideckStairTowerDialog()
    assert "S31" in dlg.windowTitle() or "Helideck" in dlg.windowTitle()
    assert isinstance(dlg.preview, OffshoreHelideckStairTowerPreviewWidget)

    # Trigger parameter updates
    dlg.spin_height.setValue(10500.0)
    dlg.spin_landings.setValue(4)
    dlg._on_param_changed()

    assert dlg.params.tower_total_height_mm == 10500.0
    assert dlg.params.landing_count == 4
    assert "PASS" in dlg.lbl_status.text() or "UTIL" in dlg.lbl_status.text()

    # Trigger paintEvent on canvas
    event = QPaintEvent(QRegion(0, 0, 400, 300))
    dlg.preview.paintEvent(event)
    dlg.close()


# ==============================================================================
# 4. Viewport3D, MainWindow & Catalog Dock Integration Tests
# ==============================================================================

def test_viewport_and_main_window_phase60_integration(qapp):
    """Verifies Viewport3D openers, shortcuts, context menus, and MainWindow catalog dispatchers."""
    os.environ["PYTEST_CURRENT_TEST"] = "1"
    viewport = Viewport3D()

    # 1. Opener calls
    dlg1 = viewport.open_subsea_vertebrae_bend_restrictor_dialog({"flexible_pipe_od_mm": 273.0})
    assert isinstance(dlg1, SubseaVertebraeBendRestrictorDialog)
    assert dlg1.params.flexible_pipe_od_mm == 273.0
    dlg1.close()

    dlg2 = viewport.open_offshore_monopile_external_platform_dialog({"monopile_od_mm": 8000.0})
    assert isinstance(dlg2, OffshoreMonopileExternalPlatformDialog)
    assert dlg2.params.monopile_od_mm == 8000.0
    dlg2.close()

    dlg3 = viewport.open_subsea_pipeline_hydrotest_cap_skid_dialog({"pipeline_od_mm": 508.0})
    assert isinstance(dlg3, SubseaPipelineHydrotestCapSkidDialog)
    assert dlg3.params.pipeline_od_mm == 508.0
    dlg3.close()

    dlg4 = viewport.open_offshore_helideck_stair_tower_dialog({"tower_total_height_mm": 12000.0})
    assert isinstance(dlg4, OffshoreHelideckStairTowerDialog)
    assert dlg4.params.tower_total_height_mm == 12000.0
    dlg4.close()

    # 2. Keyboard shortcut simulation (Ctrl+Alt+Shift + W/X/Y/Z)
    modifiers = Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier | Qt.KeyboardModifier.ShiftModifier

    # Key_W -> Vertebrae Bend Restrictor 1038
    key_event_w = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_W, modifiers)
    viewport.keyPressEvent(key_event_w)
    assert hasattr(viewport, "_last_subsea_vertebrae_bend_restrictor_dlg")
    assert isinstance(viewport._last_subsea_vertebrae_bend_restrictor_dlg, SubseaVertebraeBendRestrictorDialog)

    # Key_X -> Monopile External Work Platform S30
    key_event_x = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_X, modifiers)
    viewport.keyPressEvent(key_event_x)
    assert hasattr(viewport, "_last_offshore_monopile_external_platform_dlg")
    assert isinstance(viewport._last_offshore_monopile_external_platform_dlg, OffshoreMonopileExternalPlatformDialog)

    # Key_Y -> Subsea Hydrotest Cap Skid 1037
    key_event_y = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_Y, modifiers)
    viewport.keyPressEvent(key_event_y)
    assert hasattr(viewport, "_last_subsea_pipeline_hydrotest_cap_skid_dlg")
    assert isinstance(viewport._last_subsea_pipeline_hydrotest_cap_skid_dlg, SubseaPipelineHydrotestCapSkidDialog)

    # Key_Z -> Helideck Access Stair Tower S31
    key_event_z = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_Z, modifiers)
    viewport.keyPressEvent(key_event_z)
    assert hasattr(viewport, "_last_offshore_helideck_stair_tower_dlg")
    assert isinstance(viewport._last_offshore_helideck_stair_tower_dlg, OffshoreHelideckStairTowerDialog)

    # 3. Context Menu Verification
    menu = viewport.show_context_menu(QPointF(100, 100), exec_menu=False)
    actions = [a.text() for a in menu.actions()]
    assert any("1038" in a and "Bend Restrictor" in a for a in actions)
    assert any("S30" in a and "External Work Platform" in a for a in actions)
    assert any("1037" in a and "Hydrotest Cap" in a for a in actions)
    assert any("S31" in a and "Stair Tower" in a for a in actions)

    # 4. MainWindow Integration & Macro Dispatch
    win = MainWindow()

    # Macro 1038
    win._on_catalog_component_selected("1038")
    assert hasattr(win.viewport, "_last_subsea_vertebrae_bend_restrictor_dlg")

    # Macro S30
    win._on_catalog_component_selected("S30")
    assert hasattr(win.viewport, "_last_offshore_monopile_external_platform_dlg")

    # Macro 1037
    win._on_catalog_component_selected("1037")
    assert hasattr(win.viewport, "_last_subsea_pipeline_hydrotest_cap_skid_dlg")

    # Macro S31
    win._on_catalog_component_selected("S31")
    assert hasattr(win.viewport, "_last_offshore_helideck_stair_tower_dlg")

    # Fallback keyword search
    win._on_catalog_component_selected({"name": "Subsea flexible jumper vertebrae bend restrictor spine (1038)", "category": "Steel-Specialized"})
    assert hasattr(win.viewport, "_last_subsea_vertebrae_bend_restrictor_dlg")

    win._on_catalog_component_selected({"name": "Offshore wind monopile external work platform & J-tube collar (S30)", "category": "Steel-Specialized"})
    assert hasattr(win.viewport, "_last_offshore_monopile_external_platform_dlg")

    win._on_catalog_component_selected({"name": "Subsea pipeline pre-commissioning hydrotest cap skid (1037)", "category": "Steel-Specialized"})
    assert hasattr(win.viewport, "_last_subsea_pipeline_hydrotest_cap_skid_dlg")

    win._on_catalog_component_selected({"name": "Offshore topsides helideck access stair tower & landing (S31)", "category": "Steel-Specialized"})
    assert hasattr(win.viewport, "_last_offshore_helideck_stair_tower_dlg")

    # 5. Catalog Dock item presence
    catalog = ComponentsCatalogDock(win)
    items_text = []
    def _collect(item):
        items_text.append(item.text(0))
        for i in range(item.childCount()):
            _collect(item.child(i))
    for i in range(catalog.tree.topLevelItemCount()):
        _collect(catalog.tree.topLevelItem(i))

    assert any("1038" in t for t in items_text)
    assert any("S30" in t for t in items_text)
    assert any("1037" in t for t in items_text)
    assert any("S31" in t for t in items_text)

    viewport.close()
    win.close()
