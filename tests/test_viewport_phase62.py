"""
tests/test_viewport_phase62.py

Comprehensive Test Suite for Phase 62:
- Subsea Pipeline Free Span Crossing Bridge Support Skid (Component 1034 / Ctrl+Alt+F5)
- Offshore Wind TP Internal Rest Platform & Trapdoor (Macro S27 / Ctrl+Alt+F6)
- Subsea Umbilical Dynamic CPT Hang-Off Collar (Component 1033 / Ctrl+Alt+F7)
- Offshore Topsides Cellar Deck Drain Caisson Sump (Macro S26 / Ctrl+Alt+F8)
- Engines, Dialogs, Live 2D Preview Canvases, Viewport Openers, Shortcuts & MainWindow Catalog Integration.
"""

import os
import pytest
from PySide6.QtCore import Qt, QPointF
from PySide6.QtGui import QKeyEvent, QPaintEvent, QRegion
from PySide6.QtWidgets import QApplication

from core.connection_solver import TeklaComponentType
from core.subsea_pipeline_crossing_bridge_engine import (
    SubseaPipelineCrossingBridgeParameters, SubseaPipelineCrossingBridgeEngine,
    SubseaPipelineCrossingBridgeReport, WedgeJackMechanism
)
from core.offshore_wind_tp_rest_platform_engine import (
    OffshoreWindTpRestPlatformParameters, OffshoreWindTpRestPlatformEngine,
    OffshoreWindTpRestPlatformReport, TrapdoorHatchType
)
from core.subsea_umbilical_cable_protection_tube_engine import (
    SubseaUmbilicalCableProtectionTubeParameters, SubseaUmbilicalCableProtectionTubeEngine,
    SubseaUmbilicalCableProtectionTubeReport, HangOffCollarStyle
)
from core.offshore_cellar_deck_drain_sump_engine import (
    OffshoreCellarDeckDrainSumpParameters, OffshoreCellarDeckDrainSumpEngine,
    OffshoreCellarDeckDrainSumpReport, SumpDischargeMode
)

from gui.dialogs.subsea_pipeline_crossing_bridge_dialog import (
    SubseaPipelineCrossingBridgeDialog, SubseaPipelineCrossingBridgePreviewWidget
)
from gui.dialogs.offshore_wind_tp_rest_platform_dialog import (
    OffshoreWindTpRestPlatformDialog, OffshoreWindTpRestPlatformPreviewWidget
)
from gui.dialogs.subsea_umbilical_cable_protection_tube_dialog import (
    SubseaUmbilicalCableProtectionTubeDialog, SubseaUmbilicalCableProtectionTubePreviewWidget
)
from gui.dialogs.offshore_cellar_deck_drain_sump_dialog import (
    OffshoreCellarDeckDrainSumpDialog, OffshoreCellarDeckDrainSumpPreviewWidget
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

def test_enum_registration_phase62():
    """Verifies TeklaComponentType registration for all Phase 62 components."""
    assert TeklaComponentType.SUBSEA_PIPELINE_CROSSING_BRIDGE_1034 == 1034
    assert TeklaComponentType.OFFSHORE_WIND_TP_REST_PLATFORM_S27 == 27
    assert TeklaComponentType.SUBSEA_UMBILICAL_CABLE_PROTECTION_TUBE_1033 == 1033
    assert TeklaComponentType.OFFSHORE_CELLAR_DECK_DRAIN_SUMP_S26 == 26


# ==============================================================================
# 2. Core Engineering Engines Tests
# ==============================================================================

def test_subsea_pipeline_crossing_bridge_engine_mechanics_and_solids():
    """Verifies Subsea Pipeline Crossing Bridge engine mechanics and CAD solids generation."""
    params = SubseaPipelineCrossingBridgeParameters(
        pipeline_od_mm=406.4,
        pipeline_wall_thk_mm=25.4,
        crossing_span_clearance_mm=850.0,
        base_length_mm=4000.0,
        base_width_mm=2800.0,
        wedge_jack_type=WedgeJackMechanism.SCREW_DRIVEN_WEDGE
    )
    engine = SubseaPipelineCrossingBridgeEngine(params)
    report = engine.calculate()

    assert isinstance(report, SubseaPipelineCrossingBridgeReport)
    assert report.total_foundation_vertical_load_kn > 0.0
    assert report.seabed_bearing_pressure_kpa > 0.0
    assert report.bearing_utilization <= 1.0
    assert report.bridge_beam_bending_stress_mpa > 0.0
    assert report.beam_bending_utilization <= 1.0
    assert report.jack_contact_stress_mpa > 0.0
    assert report.jack_utilization <= 1.0
    assert report.cradle_contact_pressure_mpa > 0.0
    assert report.cradle_contact_utilization <= 1.0
    assert report.overall_utilization <= 1.0
    assert report.status == "PASS"

    solids = engine.generate_3d_solids()
    assert len(solids) >= 12
    assert engine.generate_cad_elements() == solids
    descs = [s.get("description", "") + " " + s.get("name", "") for s in solids]
    assert any("mudmat" in d.lower() or "baseplate" in d.lower() for d in descs)
    assert any("skirt" in d.lower() for d in descs)
    assert any("stanchion" in d.lower() or "column" in d.lower() for d in descs)
    assert any("bridge" in d.lower() or "beam" in d.lower() for d in descs)
    assert any("jack" in d.lower() or "wedge" in d.lower() for d in descs)
    assert any("cradle" in d.lower() or "pipeline" in d.lower() for d in descs)


def test_offshore_wind_tp_rest_platform_engine_mechanics_and_solids():
    """Verifies Offshore Wind TP Rest Platform engine mechanics and CAD solids generation."""
    params = OffshoreWindTpRestPlatformParameters(
        tp_inner_dia_mm=6500.0,
        platform_level_elev_mm=14500.0,
        primary_beam_count=3,
        trapdoor_type=TrapdoorHatchType.SPRING_COUNTERWEIGHTED
    )
    engine = OffshoreWindTpRestPlatformEngine(params)
    report = engine.calculate()

    assert isinstance(report, OffshoreWindTpRestPlatformReport)
    assert report.total_platform_area_m2 > 0.0
    assert report.primary_beam_bending_stress_mpa > 0.0
    assert report.beam_flexure_utilization <= 1.0
    assert report.grating_max_deflection_mm > 0.0
    assert report.deflection_utilization <= 1.0
    assert report.ring_weld_shear_stress_mpa > 0.0
    assert report.ring_weld_utilization <= 1.0
    assert report.trapdoor_hinge_shear_stress_mpa > 0.0
    assert report.trapdoor_hinge_utilization <= 1.0
    assert report.overall_utilization <= 1.0
    assert report.status == "PASS"

    solids = engine.generate_3d_solids()
    assert len(solids) >= 12
    assert engine.generate_cad_elements() == solids
    descs = [s.get("description", "") + " " + s.get("name", "") for s in solids]
    assert any("tp_hull" in d.lower() or "shell" in d.lower() for d in descs)
    assert any("ring" in d.lower() or "support" in d.lower() for d in descs)
    assert any("primary" in d.lower() or "beam" in d.lower() for d in descs)
    assert any("grating" in d.lower() or "deck" in d.lower() for d in descs)
    assert any("trapdoor" in d.lower() or "hatch" in d.lower() for d in descs)
    assert any("handrail" in d.lower() for d in descs)


def test_subsea_umbilical_cable_protection_tube_engine_mechanics_and_solids():
    """Verifies Subsea Umbilical CPT Hang-Off engine mechanics and CAD solids generation."""
    params = SubseaUmbilicalCableProtectionTubeParameters(
        umbilical_od_mm=140.0,
        cpt_sleeve_od_mm=273.0,
        hangoff_flange_od_mm=580.0,
        bolt_count=8,
        collar_style=HangOffCollarStyle.SPLIT_CONICAL_WEDGE
    )
    engine = SubseaUmbilicalCableProtectionTubeEngine(params)
    report = engine.calculate()

    assert isinstance(report, SubseaUmbilicalCableProtectionTubeReport)
    assert report.total_clamping_normal_force_kn > 0.0
    assert report.axial_slip_resistance_kn > 0.0
    assert report.axial_slip_utilization <= 1.0
    assert report.bolt_tensile_stress_mpa > 0.0
    assert report.bolt_tensile_utilization <= 1.0
    assert report.collar_flange_bending_stress_mpa > 0.0
    assert report.flange_bending_utilization <= 1.0
    assert report.umbilical_radial_crush_pressure_mpa > 0.0
    assert report.crush_pressure_utilization <= 1.0
    assert report.overall_utilization <= 1.0
    assert report.status == "PASS"

    solids = engine.generate_3d_solids()
    assert len(solids) >= 12
    assert engine.generate_cad_elements() == solids
    descs = [s.get("description", "") + " " + s.get("name", "") for s in solids]
    assert any("cpt" in d.lower() or "sleeve" in d.lower() for d in descs)
    assert any("collar" in d.lower() or "flange" in d.lower() for d in descs)
    assert any("wedge" in d.lower() or "barrel" in d.lower() for d in descs)
    assert any("stud" in d.lower() or "bolt" in d.lower() for d in descs)
    assert any("umbilical" in d.lower() for d in descs)
    assert any("anode" in d.lower() for d in descs)


def test_offshore_cellar_deck_drain_sump_engine_mechanics_and_solids():
    """Verifies Offshore Cellar Deck Drain Sump engine mechanics and CAD solids generation."""
    params = OffshoreCellarDeckDrainSumpParameters(
        caisson_od_mm=1400.0,
        caisson_length_mm=4200.0,
        shell_wall_thk_mm=16.0,
        gusset_count=8,
        discharge_mode=SumpDischargeMode.SUBMERGED_CAISSON_PUMP
    )
    engine = OffshoreCellarDeckDrainSumpEngine(params)
    report = engine.calculate()

    assert isinstance(report, OffshoreCellarDeckDrainSumpReport)
    assert report.total_flooded_weight_kn > 0.0
    assert report.caisson_internal_volume_m3 > 0.0
    assert report.shell_hoop_stress_mpa > 0.0
    assert report.shell_pressure_utilization <= 1.0
    assert report.deck_gusset_shear_stress_mpa > 0.0
    assert report.gusset_shear_utilization <= 1.0
    assert report.caisson_bending_stress_mpa > 0.0
    assert report.caisson_bending_utilization <= 1.0
    assert report.overall_utilization <= 1.0
    assert report.status == "PASS"

    solids = engine.generate_3d_solids()
    assert len(solids) >= 12
    assert engine.generate_cad_elements() == solids
    descs = [s.get("description", "") + " " + s.get("name", "") for s in solids]
    assert any("caisson" in d.lower() or "shell" in d.lower() for d in descs)
    assert any("collar" in d.lower() or "doubler" in d.lower() for d in descs)
    assert any("gusset" in d.lower() for d in descs)
    assert any("pump" in d.lower() for d in descs)
    assert any("hatch" in d.lower() or "manway" in d.lower() for d in descs)
    assert any("vent" in d.lower() for d in descs)


# ==============================================================================
# 3. Interactive Dialogs & Live 2D Preview Canvases Tests
# ==============================================================================

def test_subsea_pipeline_crossing_bridge_dialog_and_preview(qapp):
    """Verifies Subsea Pipeline Crossing Bridge Dialog and Live 2D Canvas rendering."""
    dlg = SubseaPipelineCrossingBridgeDialog()
    assert isinstance(dlg.preview, SubseaPipelineCrossingBridgePreviewWidget)

    # Modify parameters
    dlg.spin_pipe_od.setValue(508.0)
    dlg.spin_clearance.setValue(950.0)
    dlg._on_param_changed()

    assert dlg.params.pipeline_od_mm == 508.0
    assert dlg.params.crossing_span_clearance_mm == 950.0
    assert "PASS" in dlg.lbl_status.text() or "UTIL" in dlg.lbl_status.text()

    # Trigger paintEvent on canvas
    event = QPaintEvent(QRegion(0, 0, 400, 300))
    dlg.preview.paintEvent(event)
    dlg.close()


def test_offshore_wind_tp_rest_platform_dialog_and_preview(qapp):
    """Verifies Offshore Wind TP Rest Platform Dialog and Live 2D Canvas rendering."""
    dlg = OffshoreWindTpRestPlatformDialog()
    assert isinstance(dlg.preview, OffshoreWindTpRestPlatformPreviewWidget)

    # Modify parameters
    dlg.spin_dia.setValue(7000.0)
    dlg.spin_beams.setValue(4)
    dlg._on_param_changed()

    assert dlg.params.tp_inner_dia_mm == 7000.0
    assert dlg.params.primary_beam_count == 4
    assert "PASS" in dlg.lbl_status.text() or "UTIL" in dlg.lbl_status.text()

    # Trigger paintEvent on canvas
    event = QPaintEvent(QRegion(0, 0, 400, 300))
    dlg.preview.paintEvent(event)
    dlg.close()


def test_subsea_umbilical_cable_protection_tube_dialog_and_preview(qapp):
    """Verifies Subsea Umbilical CPT Hang-Off Dialog and Live 2D Canvas rendering."""
    dlg = SubseaUmbilicalCableProtectionTubeDialog()
    assert isinstance(dlg.preview, SubseaUmbilicalCableProtectionTubePreviewWidget)

    # Modify parameters
    dlg.spin_umb_od.setValue(160.0)
    dlg.spin_flg_od.setValue(620.0)
    dlg._on_param_changed()

    assert dlg.params.umbilical_od_mm == 160.0
    assert dlg.params.hangoff_flange_od_mm == 620.0
    assert "PASS" in dlg.lbl_status.text() or "UTIL" in dlg.lbl_status.text()

    # Trigger paintEvent on canvas
    event = QPaintEvent(QRegion(0, 0, 400, 300))
    dlg.preview.paintEvent(event)
    dlg.close()


def test_offshore_cellar_deck_drain_sump_dialog_and_preview(qapp):
    """Verifies Offshore Cellar Deck Drain Sump Dialog and Live 2D Canvas rendering."""
    dlg = OffshoreCellarDeckDrainSumpDialog()
    assert isinstance(dlg.preview, OffshoreCellarDeckDrainSumpPreviewWidget)

    # Modify parameters
    dlg.spin_dia.setValue(1600.0)
    dlg.spin_len.setValue(4500.0)
    dlg._on_param_changed()

    assert dlg.params.caisson_od_mm == 1600.0
    assert dlg.params.caisson_length_mm == 4500.0
    assert "PASS" in dlg.lbl_status.text() or "UTIL" in dlg.lbl_status.text()

    # Trigger paintEvent on canvas
    event = QPaintEvent(QRegion(0, 0, 400, 300))
    dlg.preview.paintEvent(event)
    dlg.close()


# ==============================================================================
# 4. Viewport3D, MainWindow & Catalog Dock Integration Tests
# ==============================================================================

def test_viewport_and_main_window_phase62_integration(qapp):
    """Verifies Viewport3D openers, shortcuts, context menus, and MainWindow catalog dispatchers."""
    os.environ["PYTEST_CURRENT_TEST"] = "1"
    viewport = Viewport3D()

    # 1. Opener calls
    dlg1 = viewport.open_subsea_pipeline_crossing_bridge_dialog({"pipeline_od_mm": 508.0})
    assert isinstance(dlg1, SubseaPipelineCrossingBridgeDialog)
    assert dlg1.params.pipeline_od_mm == 508.0
    dlg1.close()

    dlg2 = viewport.open_offshore_wind_tp_rest_platform_dialog({"tp_inner_dia_mm": 7200.0})
    assert isinstance(dlg2, OffshoreWindTpRestPlatformDialog)
    assert dlg2.params.tp_inner_dia_mm == 7200.0
    dlg2.close()

    dlg3 = viewport.open_subsea_umbilical_cable_protection_tube_dialog({"umbilical_od_mm": 150.0})
    assert isinstance(dlg3, SubseaUmbilicalCableProtectionTubeDialog)
    assert dlg3.params.umbilical_od_mm == 150.0
    dlg3.close()

    dlg4 = viewport.open_offshore_cellar_deck_drain_sump_dialog({"caisson_od_mm": 1500.0})
    assert isinstance(dlg4, OffshoreCellarDeckDrainSumpDialog)
    assert dlg4.params.caisson_od_mm == 1500.0
    dlg4.close()

    # 2. Keyboard shortcut simulation (Ctrl+Alt + F5/F6/F7/F8)
    modifiers = Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier

    # Key_F5 -> Subsea Pipeline Crossing Bridge 1034
    key_event_f5 = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_F5, modifiers)
    viewport.keyPressEvent(key_event_f5)
    assert hasattr(viewport, "_last_subsea_pipeline_crossing_bridge_dlg")
    assert isinstance(viewport._last_subsea_pipeline_crossing_bridge_dlg, SubseaPipelineCrossingBridgeDialog)

    # Key_F6 -> Offshore Wind TP Rest Platform S27
    key_event_f6 = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_F6, modifiers)
    viewport.keyPressEvent(key_event_f6)
    assert hasattr(viewport, "_last_offshore_wind_tp_rest_platform_dlg")
    assert isinstance(viewport._last_offshore_wind_tp_rest_platform_dlg, OffshoreWindTpRestPlatformDialog)

    # Key_F7 -> Subsea Umbilical CPT Hang-Off Collar 1033
    key_event_f7 = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_F7, modifiers)
    viewport.keyPressEvent(key_event_f7)
    assert hasattr(viewport, "_last_subsea_umbilical_cable_protection_tube_dlg")
    assert isinstance(viewport._last_subsea_umbilical_cable_protection_tube_dlg, SubseaUmbilicalCableProtectionTubeDialog)

    # Key_F8 -> Offshore Cellar Deck Drain Sump S26
    key_event_f8 = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_F8, modifiers)
    viewport.keyPressEvent(key_event_f8)
    assert hasattr(viewport, "_last_offshore_cellar_deck_drain_sump_dlg")
    assert isinstance(viewport._last_offshore_cellar_deck_drain_sump_dlg, OffshoreCellarDeckDrainSumpDialog)

    # 3. Context Menu Verification
    menu = viewport.show_context_menu(QPointF(100, 100), exec_menu=False)
    actions = [a.text() for a in menu.actions()]
    assert any("1034" in a and "Crossing Bridge" in a for a in actions)
    assert any("S27" in a and "Rest Platform" in a for a in actions)
    assert any("1033" in a and "CPT" in a for a in actions)
    assert any("S26" in a and "Drain" in a for a in actions)

    # 4. MainWindow Integration & Macro Dispatch
    win = MainWindow()

    # Macro 1034
    win._on_catalog_component_selected("1034")
    assert hasattr(win.viewport, "_last_subsea_pipeline_crossing_bridge_dlg")

    # Macro S27
    win._on_catalog_component_selected("S27")
    assert hasattr(win.viewport, "_last_offshore_wind_tp_rest_platform_dlg")

    # Macro 1033
    win._on_catalog_component_selected("1033")
    assert hasattr(win.viewport, "_last_subsea_umbilical_cable_protection_tube_dlg")

    # Macro S26
    win._on_catalog_component_selected("S26")
    assert hasattr(win.viewport, "_last_offshore_cellar_deck_drain_sump_dlg")

    # Fallback keyword search
    win._on_catalog_component_selected({"name": "Subsea pipeline free span crossing bridge support skid (1034)", "category": "Steel-Specialized"})
    assert hasattr(win.viewport, "_last_subsea_pipeline_crossing_bridge_dlg")

    win._on_catalog_component_selected({"name": "Offshore wind TP internal rest platform & trapdoor (S27)", "category": "Steel-Specialized"})
    assert hasattr(win.viewport, "_last_offshore_wind_tp_rest_platform_dlg")

    win._on_catalog_component_selected({"name": "Subsea umbilical dynamic CPT hang-off collar (1033)", "category": "Steel-Specialized"})
    assert hasattr(win.viewport, "_last_subsea_umbilical_cable_protection_tube_dlg")

    win._on_catalog_component_selected({"name": "Offshore topsides cellar deck drain caisson sump (S26)", "category": "Steel-Specialized"})
    assert hasattr(win.viewport, "_last_offshore_cellar_deck_drain_sump_dlg")

    # 5. Catalog Dock item presence
    catalog = ComponentsCatalogDock(win)
    items_text = []
    def _collect(item):
        items_text.append(item.text(0))
        for i in range(item.childCount()):
            _collect(item.child(i))
    for i in range(catalog.tree.topLevelItemCount()):
        _collect(catalog.tree.topLevelItem(i))

    assert any("1034" in t for t in items_text)
    assert any("S27" in t for t in items_text)
    assert any("1033" in t for t in items_text)
    assert any("S26" in t for t in items_text)

    viewport.close()
    win.close()
