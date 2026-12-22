"""
tests/test_viewport_phase59.py

Comprehensive Test Suite for Phase 59:
- Subsea Pipeline Tie-In Rigid Spool / Jumper Saddle Clamp & Cradle Support (Component 1041 / Ctrl+Alt+Shift+S)
- Offshore Wind Jacket TP Internal Monorail Crane Girder & Hoist (Macro S33 / Ctrl+Alt+Shift+T)
- Subsea Pipeline Isolation Valve Skid & Protection Roll-Cage (Component 1039 / Ctrl+Alt+Shift+U)
- Offshore Topsides Modular Flare Stack Rest Platform & Ladder Cage (Macro S32 / Ctrl+Alt+Shift+V)
- Engines, Dialogs, Live 2D Preview Canvases, Viewport Openers, Shortcuts & MainWindow Catalog Integration.
"""

import os
import pytest
from PySide6.QtCore import Qt, QPointF
from PySide6.QtGui import QKeyEvent, QPaintEvent, QRegion
from PySide6.QtWidgets import QApplication

from core.connection_solver import TeklaComponentType
from core.subsea_pipeline_spool_cradle_engine import (
    SubseaPipelineSpoolCradleParameters, SubseaPipelineSpoolCradleEngine,
    SubseaPipelineSpoolCradleReport, SpoolCradleType
)
from core.offshore_tp_monorail_crane_engine import (
    OffshoreTpMonorailCraneParameters, OffshoreTpMonorailCraneEngine,
    OffshoreTpMonorailCraneReport, TpMonorailArrangement
)
from core.subsea_pipeline_valve_skid_engine import (
    SubseaPipelineValveSkidParameters, SubseaPipelineValveSkidEngine,
    SubseaPipelineValveSkidReport, SubseaValveType
)
from core.offshore_flare_rest_platform_engine import (
    OffshoreFlareRestPlatformParameters, OffshoreFlareRestPlatformEngine,
    OffshoreFlareRestPlatformReport, FlarePlatformShape
)

from gui.dialogs.subsea_pipeline_spool_cradle_dialog import (
    SubseaPipelineSpoolCradleDialog, SubseaPipelineSpoolCradlePreviewWidget
)
from gui.dialogs.offshore_tp_monorail_crane_dialog import (
    OffshoreTpMonorailCraneDialog, OffshoreTpMonorailCranePreviewWidget
)
from gui.dialogs.subsea_pipeline_valve_skid_dialog import (
    SubseaPipelineValveSkidDialog, SubseaPipelineValveSkidPreviewWidget
)
from gui.dialogs.offshore_flare_rest_platform_dialog import (
    OffshoreFlareRestPlatformDialog, OffshoreFlareRestPlatformPreviewWidget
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

def test_enum_registration_phase59():
    """Verifies TeklaComponentType registration for all Phase 59 components."""
    assert TeklaComponentType.SUBSEA_PIPELINE_SPOOL_CRADLE_1041 == 1041
    assert TeklaComponentType.OFFSHORE_TP_MONORAIL_CRANE_S33 == 33
    assert TeklaComponentType.SUBSEA_PIPELINE_VALVE_SKID_1039 == 1039
    assert TeklaComponentType.OFFSHORE_FLARE_REST_PLATFORM_S32 == 32


# ==============================================================================
# 2. Core Engineering Engines Tests
# ==============================================================================

def test_subsea_pipeline_spool_cradle_engine_mechanics_and_solids():
    """Verifies Subsea Pipeline Spool Cradle engine mechanics and CAD solids generation."""
    params = SubseaPipelineSpoolCradleParameters(
        pipe_od_mm=323.9,
        pipe_wall_thk_mm=21.4,
        cradle_length_mm=1400.0,
        cradle_width_mm=650.0,
        base_plate_length_mm=1600.0,
        base_plate_width_mm=1200.0,
        base_plate_thk_mm=40.0,
        jack_screw_dia_mm=90.0,
        thermal_expansion_stroke_mm=120.0
    )
    engine = SubseaPipelineSpoolCradleEngine(params)
    report = engine.calculate()

    assert isinstance(report, SubseaPipelineSpoolCradleReport)
    assert report.pu_contact_stress_mpa > 0.0
    assert report.pu_contact_utilization <= 1.0
    assert report.jack_screw_stress_mpa > 0.0
    assert report.jack_screw_utilization <= 1.0
    assert report.soil_bearing_pressure_kpa > 0.0
    assert report.soil_bearing_utilization <= 1.0
    assert report.ptfe_sliding_utilization <= 1.0
    assert report.guide_prong_utilization <= 1.0
    assert report.clamp_bolt_utilization <= 1.0
    assert report.status == "PASS"
    assert 0.0 < report.overall_utilization <= 1.0
    assert report.governing_mode in [
        "Soil Bearing Pressure", "Polyurethane Saddle Contact Stress",
        "Leveling Jack Stanchion Stress", "ROV Guide Prong Bending",
        "Retaining Clamp Bolt Tension"
    ]

    # Verify 3D solids generation
    solids = engine.generate_3d_solids()
    assert len(solids) >= 12
    descs = [s.get("description", "") + " " + s.get("name", "") for s in solids]
    assert any("Mudmat" in d or "baseplate" in d for d in descs)
    assert any("jack" in d or "Jack" in d for d in descs)
    assert any("saddle" in d or "cradle" in d or "Saddle" in d for d in descs)
    assert any("strap" in d or "Strap" in d or "clamp" in d for d in descs)
    assert any("guide" in d or "Guide" in d or "horn" in d or "prong" in d for d in descs)
    assert any("anode" in d or "Anode" in d for d in descs)

    # Verify CAD elements alias
    cad_elements = engine.generate_cad_elements()
    assert len(cad_elements) == len(solids)


def test_offshore_tp_monorail_crane_engine_mechanics_and_solids():
    """Verifies Offshore TP Monorail Crane engine mechanics and CAD solids generation."""
    params = OffshoreTpMonorailCraneParameters(
        tp_internal_dia_mm=6500.0,
        monorail_radius_mm=2950.0,
        runway_profile="HE 300 B",
        hoist_rated_load_tonnes=5.0,
        outrigger_bracket_count=8,
        outrigger_projection_mm=300.0
    )
    engine = OffshoreTpMonorailCraneEngine(params)
    report = engine.calculate()

    assert isinstance(report, OffshoreTpMonorailCraneReport)
    assert report.total_factored_hoist_load_kn > 0.0
    assert report.runway_bending_stress_mpa > 0.0
    assert report.runway_bending_utilization <= 1.0
    assert report.local_flange_bending_stress_mpa > 0.0
    assert report.local_flange_bending_utilization <= 1.0
    assert report.hanger_rod_tension_kn > 0.0
    assert report.hanger_rod_stress_mpa > 0.0
    assert report.hanger_rod_utilization <= 1.0
    assert report.outrigger_bending_stress_mpa > 0.0
    assert report.outrigger_bending_utilization <= 1.0
    assert report.status == "PASS"
    assert 0.0 < report.overall_utilization <= 1.0
    assert report.governing_mode in [
        "Bottom Flange Wheel Bending", "Runway Girder Bending", "Hanger Rod Tension",
        "Outrigger Bending", "Buffer Impact"
    ]

    # Verify 3D solids generation
    solids = engine.generate_3d_solids()
    assert len(solids) >= 12
    descs = [s.get("description", "") + " " + s.get("name", "") for s in solids]
    assert any("runway" in d or "monorail" in d for d in descs)
    assert any("outrigger" in d or "bracket" in d for d in descs)
    assert any("hanger" in d or "rod" in d for d in descs)
    assert any("trolley" in d or "hoist" in d for d in descs)
    assert any("hook" in d for d in descs)
    assert any("buffer" in d for d in descs)


def test_subsea_pipeline_valve_skid_engine_mechanics_and_solids():
    """Verifies Subsea Pipeline Valve Skid engine mechanics and CAD solids generation."""
    params = SubseaPipelineValveSkidParameters(
        nominal_pipe_size_inch=16.0,
        pipeline_od_mm=406.4,
        design_pressure_mpa=25.0,
        chassis_length_mm=2400.0,
        chassis_width_mm=1800.0,
        chassis_height_mm=1700.0,
        rov_snag_load_kn=50.0
    )
    engine = SubseaPipelineValveSkidEngine(params)
    report = engine.calculate()

    assert isinstance(report, SubseaPipelineValveSkidReport)
    assert report.valve_hoop_stress_mpa > 0.0
    assert report.valve_hoop_utilization <= 1.0
    assert report.cage_snag_stress_mpa > 0.0
    assert report.cage_snag_utilization <= 1.0
    assert report.chassis_lift_stress_mpa > 0.0
    assert report.chassis_lift_utilization <= 1.0
    assert report.padeye_bearing_stress_mpa > 0.0
    assert report.padeye_bearing_utilization <= 1.0
    assert report.status == "PASS"
    assert 0.0 < report.overall_utilization <= 1.0
    assert report.governing_mode in [
        "Cage Snag Bending", "Valve Body Hoop Stress", "Chassis Lift Bending",
        "ROV Stem Torsion", "Padeye Bearing", "Actuator Bracket Shear"
    ]

    # Verify 3D solids generation
    solids = engine.generate_3d_solids()
    assert len(solids) >= 12
    descs = [s.get("description", "") + " " + s.get("name", "") for s in solids]
    assert any("skid" in d or "runner" in d for d in descs)
    assert any("corner" in d or "post" in d for d in descs)
    assert any("roof" in d or "rim" in d for d in descs)
    assert any("valve" in d or "shell" in d for d in descs)
    assert any("actuator" in d for d in descs)
    assert any("receptacle" in d or "bucket" in d or "rov" in d.lower() for d in descs)
    assert any("padeye" in d or "lifting" in d for d in descs)
    assert any("anode" in d for d in descs)


def test_offshore_flare_rest_platform_engine_mechanics_and_solids():
    """Verifies Offshore Flare Rest Platform engine mechanics and CAD solids generation."""
    params = OffshoreFlareRestPlatformParameters(
        flare_riser_od_mm=1200.0,
        platform_span_mm=3200.0,
        walkway_clear_width_mm=900.0,
        primary_beam_profile="HE 180 A",
        radial_spoke_count=6,
        heat_shield_height_mm=2000.0,
        radiant_heat_flux_kw_m2=6.3
    )
    engine = OffshoreFlareRestPlatformEngine(params)
    report = engine.calculate()

    assert isinstance(report, OffshoreFlareRestPlatformReport)
    assert report.outrigger_bending_stress_mpa > 0.0
    assert report.outrigger_bending_utilization <= 1.0
    assert report.wind_pressure_kpa > 0.0
    assert report.heat_shield_post_stress_mpa > 0.0
    assert report.heat_shield_post_utilization <= 1.0
    assert report.ladder_rung_utilization <= 1.0
    assert report.grating_deflection_mm > 0.0
    assert report.grating_deflection_utilization <= 1.0
    assert report.status == "PASS"
    assert 0.0 < report.overall_utilization <= 1.0
    assert report.governing_mode in [
        "Thermal Slide Stroke", "Ladder Rung Bending", "Heat Shield Post Bending",
        "Radial Cantilever Bending", "Grating Deflection"
    ]

    # Verify 3D solids generation
    solids = engine.generate_3d_solids()
    assert len(solids) >= 12
    descs = [s.get("description", "") + " " + s.get("name", "") for s in solids]
    assert any("collar" in d or "Collar" in d or "riser" in d for d in descs)
    assert any("cantilever" in d or "spoke" in d or "outrigger" in d or "beam" in d for d in descs)
    assert any("chord" in d or "fascia" in d or "perimeter" in d for d in descs)
    assert any("grating" in d or "Grating" in d or "deck" in d for d in descs)
    assert any("shield" in d or "Shield" in d or "heat" in d for d in descs)
    assert any("ladder" in d or "Ladder" in d or "stringer" in d for d in descs)
    assert any("cage" in d or "Cage" in d or "hoop" in d for d in descs)


# ==============================================================================
# 3. Interactive Dialogs & 2D Live Preview Canvases Tests
# ==============================================================================

def test_subsea_pipeline_spool_cradle_dialog_and_preview(qapp):
    """Verifies Subsea Pipeline Spool Cradle parameter dialog and live 2D preview widget."""
    os.environ["PYTEST_CURRENT_TEST"] = "1"
    dlg = SubseaPipelineSpoolCradleDialog()
    assert "1041" in dlg.windowTitle() or "Spool Cradle" in dlg.windowTitle()
    assert isinstance(dlg.preview, SubseaPipelineSpoolCradlePreviewWidget)

    # Trigger parameter updates
    dlg.spin_pipe_od.setValue(406.4)
    dlg.spin_base_len.setValue(1800.0)
    dlg._on_param_changed()

    assert dlg.params.pipe_od_mm == 406.4
    assert dlg.params.base_plate_length_mm == 1800.0
    assert "PASS" in dlg.lbl_status.text() or "UTIL" in dlg.lbl_status.text()

    # Trigger paintEvent on canvas
    event = QPaintEvent(QRegion(0, 0, 400, 300))
    dlg.preview.paintEvent(event)
    dlg.close()


def test_offshore_tp_monorail_crane_dialog_and_preview(qapp):
    """Verifies Offshore TP Monorail Crane parameter dialog and live 2D preview widget."""
    os.environ["PYTEST_CURRENT_TEST"] = "1"
    dlg = OffshoreTpMonorailCraneDialog()
    assert "S33" in dlg.windowTitle() or "Monorail Crane" in dlg.windowTitle()
    assert isinstance(dlg.preview, OffshoreTpMonorailCranePreviewWidget)

    # Trigger parameter updates
    dlg.spin_hoist_wll.setValue(6.0)
    dlg.spin_outriggers.setValue(10)
    dlg._on_param_changed()

    assert dlg.params.hoist_rated_load_tonnes == 6.0
    assert dlg.params.outrigger_bracket_count == 10
    assert "PASS" in dlg.lbl_status.text() or "UTIL" in dlg.lbl_status.text()

    # Trigger paintEvent on canvas
    event = QPaintEvent(QRegion(0, 0, 400, 300))
    dlg.preview.paintEvent(event)
    dlg.close()


def test_subsea_pipeline_valve_skid_dialog_and_preview(qapp):
    """Verifies Subsea Pipeline Valve Skid parameter dialog and live 2D preview widget."""
    os.environ["PYTEST_CURRENT_TEST"] = "1"
    dlg = SubseaPipelineValveSkidDialog()
    assert "1039" in dlg.windowTitle() or "Valve Skid" in dlg.windowTitle()
    assert isinstance(dlg.preview, SubseaPipelineValveSkidPreviewWidget)

    # Trigger parameter updates
    dlg.spin_pipe_od.setValue(457.0)
    dlg.spin_pressure.setValue(30.0)
    dlg._on_param_changed()

    assert dlg.params.pipeline_od_mm == 457.0
    assert dlg.params.design_pressure_mpa == 30.0
    assert "PASS" in dlg.lbl_status.text() or "UTIL" in dlg.lbl_status.text()

    # Trigger paintEvent on canvas
    event = QPaintEvent(QRegion(0, 0, 400, 300))
    dlg.preview.paintEvent(event)
    dlg.close()


def test_offshore_flare_rest_platform_dialog_and_preview(qapp):
    """Verifies Offshore Flare Rest Platform parameter dialog and live 2D preview widget."""
    os.environ["PYTEST_CURRENT_TEST"] = "1"
    dlg = OffshoreFlareRestPlatformDialog()
    assert "S32" in dlg.windowTitle() or "Flare" in dlg.windowTitle()
    assert isinstance(dlg.preview, OffshoreFlareRestPlatformPreviewWidget)

    # Trigger parameter updates
    dlg.spin_platform_span.setValue(3500.0)
    dlg.spin_shield_h.setValue(2200.0)
    dlg._on_param_changed()

    assert dlg.params.platform_span_mm == 3500.0
    assert dlg.params.heat_shield_height_mm == 2200.0
    assert "PASS" in dlg.lbl_status.text() or "UTIL" in dlg.lbl_status.text()

    # Trigger paintEvent on canvas
    event = QPaintEvent(QRegion(0, 0, 400, 300))
    dlg.preview.paintEvent(event)
    dlg.close()


# ==============================================================================
# 4. Viewport3D, MainWindow & Catalog Dock Integration Tests
# ==============================================================================

def test_viewport_and_main_window_phase59_integration(qapp):
    """Verifies Viewport3D openers, shortcuts, context menus, and MainWindow catalog dispatchers."""
    os.environ["PYTEST_CURRENT_TEST"] = "1"
    viewport = Viewport3D()

    # 1. Opener calls
    dlg1 = viewport.open_subsea_pipeline_spool_cradle_dialog({"pipe_od_mm": 355.6})
    assert isinstance(dlg1, SubseaPipelineSpoolCradleDialog)
    assert dlg1.params.pipe_od_mm == 355.6
    dlg1.close()

    dlg2 = viewport.open_offshore_tp_monorail_crane_dialog({"tp_internal_dia_mm": 7000.0})
    assert isinstance(dlg2, OffshoreTpMonorailCraneDialog)
    assert dlg2.params.tp_internal_dia_mm == 7000.0
    dlg2.close()

    dlg3 = viewport.open_subsea_pipeline_valve_skid_dialog({"nominal_pipe_size_inch": 18.0})
    assert isinstance(dlg3, SubseaPipelineValveSkidDialog)
    assert dlg3.params.nominal_pipe_size_inch == 18.0
    dlg3.close()

    dlg4 = viewport.open_offshore_flare_rest_platform_dialog({"flare_riser_od_mm": 1400.0})
    assert isinstance(dlg4, OffshoreFlareRestPlatformDialog)
    assert dlg4.params.flare_riser_od_mm == 1400.0
    dlg4.close()

    # 2. Keyboard shortcut simulation (Ctrl+Alt+Shift + S/T/U/V)
    modifiers = Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier | Qt.KeyboardModifier.ShiftModifier

    # Key_S -> Spool Cradle 1041
    key_event_s = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_S, modifiers)
    viewport.keyPressEvent(key_event_s)
    assert hasattr(viewport, "_last_subsea_pipeline_spool_cradle_dlg")
    assert isinstance(viewport._last_subsea_pipeline_spool_cradle_dlg, SubseaPipelineSpoolCradleDialog)

    # Key_T -> TP Monorail Crane S33
    key_event_t = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_T, modifiers)
    viewport.keyPressEvent(key_event_t)
    assert hasattr(viewport, "_last_offshore_tp_monorail_crane_dlg")
    assert isinstance(viewport._last_offshore_tp_monorail_crane_dlg, OffshoreTpMonorailCraneDialog)

    # Key_U -> Valve Skid 1039
    key_event_u = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_U, modifiers)
    viewport.keyPressEvent(key_event_u)
    assert hasattr(viewport, "_last_subsea_pipeline_valve_skid_dlg")
    assert isinstance(viewport._last_subsea_pipeline_valve_skid_dlg, SubseaPipelineValveSkidDialog)

    # Key_V -> Flare Rest Platform S32
    key_event_v = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_V, modifiers)
    viewport.keyPressEvent(key_event_v)
    assert hasattr(viewport, "_last_offshore_flare_rest_platform_dlg")
    assert isinstance(viewport._last_offshore_flare_rest_platform_dlg, OffshoreFlareRestPlatformDialog)

    # 3. Context Menu Verification
    menu = viewport.show_context_menu(QPointF(100, 100), exec_menu=False)
    actions = [a.text() for a in menu.actions()]
    assert any("1041" in a and "Spool Cradle" in a for a in actions)
    assert any("S33" in a and "Monorail Crane" in a for a in actions)
    assert any("1039" in a and "Valve Skid" in a for a in actions)
    assert any("S32" in a and "Flare Stack Rest Platform" in a for a in actions)

    # 4. MainWindow Integration & Macro Dispatch
    win = MainWindow()

    # Macro 1041
    win._on_catalog_component_selected("1041")
    assert hasattr(win.viewport, "_last_subsea_pipeline_spool_cradle_dlg")

    # Macro S33
    win._on_catalog_component_selected("S33")
    assert hasattr(win.viewport, "_last_offshore_tp_monorail_crane_dlg")

    # Macro 1039
    win._on_catalog_component_selected("1039")
    assert hasattr(win.viewport, "_last_subsea_pipeline_valve_skid_dlg")

    # Macro S32
    win._on_catalog_component_selected("S32")
    assert hasattr(win.viewport, "_last_offshore_flare_rest_platform_dlg")

    # Fallback keyword search
    win._on_catalog_component_selected({"name": "Subsea pipeline tie-in rigid spool & saddle cradle (1041)", "category": "Steel-Specialized"})
    assert hasattr(win.viewport, "_last_subsea_pipeline_spool_cradle_dlg")

    win._on_catalog_component_selected({"name": "Offshore wind jacket TP internal monorail crane girder (S33)", "category": "Steel-Specialized"})
    assert hasattr(win.viewport, "_last_offshore_tp_monorail_crane_dlg")

    win._on_catalog_component_selected({"name": "Subsea pipeline isolation valve skid & protection cage (1039)", "category": "Steel-Specialized"})
    assert hasattr(win.viewport, "_last_subsea_pipeline_valve_skid_dlg")

    win._on_catalog_component_selected({"name": "Offshore topsides modular flare stack rest platform (S32)", "category": "Steel-Specialized"})
    assert hasattr(win.viewport, "_last_offshore_flare_rest_platform_dlg")

    # 5. Catalog Dock item presence
    catalog = ComponentsCatalogDock(win)
    items_text = []
    def _collect(item):
        items_text.append(item.text(0))
        for i in range(item.childCount()):
            _collect(item.child(i))
    for i in range(catalog.tree.topLevelItemCount()):
        _collect(catalog.tree.topLevelItem(i))

    assert any("1041" in t for t in items_text)
    assert any("S33" in t for t in items_text)
    assert any("1039" in t for t in items_text)
    assert any("S32" in t for t in items_text)

    viewport.close()
    win.close()
