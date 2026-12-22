"""
tests/test_viewport_phase63.py

Comprehensive Test Suite for Phase 63:
- Subsea Pipeline Intrusive Pig Signaller Branch Nozzle & DBB Valve (Component 1032 / Ctrl+Alt+F9)
- Offshore WTIV Deck Turbine Blade Rack & Modular Stacking Grillage (Macro S25 / Ctrl+Alt+F10)
- Subsea ROV Dual-Port Hot-Stab Hydraulic Interface Manifold Panel (Component 1031 / Ctrl+Alt+F11)
- Offshore Monopile Internal Suspended Ladder Track & Rest Flap (Macro S24 / Ctrl+Alt+F12)
- Engines, Dialogs, Live 2D Preview Canvases, Viewport Openers, Shortcuts & MainWindow Catalog Integration.
"""

import os
import pytest
from PySide6.QtCore import Qt, QPointF
from PySide6.QtGui import QKeyEvent, QPaintEvent, QRegion
from PySide6.QtWidgets import QApplication

from core.connection_solver import TeklaComponentType
from core.subsea_pig_signaller_flange_engine import (
    SubseaPigSignallerFlangeParameters, SubseaPigSignallerFlangeEngine,
    SubseaPigSignallerFlangeReport, PigSignallerIndicatorType
)
from core.offshore_turbine_blade_rack_engine import (
    OffshoreTurbineBladeRackParameters, OffshoreTurbineBladeRackEngine,
    OffshoreTurbineBladeRackReport, BladeClampType
)
from core.subsea_hot_stab_manifold_panel_engine import (
    SubseaHotStabManifoldPanelParameters, SubseaHotStabManifoldPanelEngine,
    SubseaHotStabManifoldPanelReport, HotStabReceptacleType
)
from core.offshore_monopile_internal_ladder_rest_engine import (
    OffshoreMonopileInternalLadderRestParameters, OffshoreMonopileInternalLadderRestEngine,
    OffshoreMonopileInternalLadderRestReport, FallArrestSystemType
)

from gui.dialogs.subsea_pig_signaller_flange_dialog import (
    SubseaPigSignallerFlangeDialog, SubseaPigSignallerFlangePreviewWidget
)
from gui.dialogs.offshore_turbine_blade_rack_dialog import (
    OffshoreTurbineBladeRackDialog, OffshoreTurbineBladeRackPreviewWidget
)
from gui.dialogs.subsea_hot_stab_manifold_panel_dialog import (
    SubseaHotStabManifoldPanelDialog, SubseaHotStabManifoldPanelPreviewWidget
)
from gui.dialogs.offshore_monopile_internal_ladder_rest_dialog import (
    OffshoreMonopileInternalLadderRestDialog, OffshoreMonopileInternalLadderRestPreviewWidget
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

def test_enum_registration_phase63():
    """Verifies TeklaComponentType registration for all Phase 63 components."""
    assert TeklaComponentType.SUBSEA_PIG_SIGNALLER_FLANGE_1032 == 1032
    assert TeklaComponentType.OFFSHORE_TURBINE_BLADE_RACK_S25 == 25
    assert TeklaComponentType.SUBSEA_HOT_STAB_MANIFOLD_PANEL_1031 == 1031
    assert TeklaComponentType.OFFSHORE_MONOPILE_INTERNAL_LADDER_REST_S24 == 24


# ==============================================================================
# 2. Core Engineering Engines Tests
# ==============================================================================

def test_subsea_pig_signaller_flange_engine_mechanics_and_solids():
    """Verifies Subsea Pig Signaller Flange engine mechanics and CAD solids generation."""
    params = SubseaPigSignallerFlangeParameters(
        pipe_od_mm=508.0,
        pipe_wall_thk_mm=28.6,
        branch_bore_dia_mm=50.8,
        flange_rating_class="ANSI 1500# RTJ",
        design_pressure_mpa=25.0,
        paddle_intrusion_depth_mm=45.0,
        pig_velocity_mps=3.5,
        flange_bolt_count=8,
        cage_width_mm=450.0,
        indicator_type=PigSignallerIndicatorType.ROV_MECHANICAL_FLAG
    )
    engine = SubseaPigSignallerFlangeEngine(params)
    report = engine.calculate()

    assert isinstance(report, SubseaPigSignallerFlangeReport)
    assert report.branch_hoop_stress_mpa > 0.0
    assert report.branch_stress_utilization <= 1.0
    assert report.flange_bolt_tensile_stress_mpa > 0.0
    assert report.bolt_tensile_utilization <= 1.0
    assert report.pig_impact_bending_moment_nm > 0.0
    assert report.paddle_stem_shear_stress_mpa > 0.0
    assert report.paddle_stem_utilization <= 1.0
    assert report.cage_snag_load_resistance_kn > 0.0
    assert report.cage_snag_utilization <= 1.0
    assert report.overall_utilization <= 1.0
    assert report.status == "PASS"
    assert report.governing_mode != ""

    solids = engine.generate_3d_solids()
    assert len(solids) >= 12
    assert engine.generate_cad_elements() == solids

    solid_descs = " ".join(s.get("description", "") + " " + s.get("name", "") for s in solids).lower()
    assert "pipe" in solid_descs
    assert "branch" in solid_descs or "weldolet" in solid_descs
    assert "valve" in solid_descs
    assert "flange" in solid_descs
    assert "housing" in solid_descs or "cap" in solid_descs
    assert "flag" in solid_descs or "indicator" in solid_descs
    assert "paddle" in solid_descs
    assert "cage" in solid_descs
    assert "anode" in solid_descs


def test_offshore_turbine_blade_rack_engine_mechanics_and_solids():
    """Verifies Offshore WTIV Turbine Blade Rack engine mechanics and CAD solids generation."""
    params = OffshoreTurbineBladeRackParameters(
        blade_count=3,
        blade_root_dia_mm=4200.0,
        blade_mass_tonnes=58.0,
        tier_vertical_spacing_mm=3800.0,
        rack_width_mm=6200.0,
        tower_height_mm=12500.0,
        main_column_profile="HE 300 B",
        tier_beam_profile="HE 260 B",
        deck_grillage_profile="HE 400 B",
        clamp_type=BladeClampType.HYDRAULIC_LOCK_PIN
    )
    engine = OffshoreTurbineBladeRackEngine(params)
    report = engine.calculate()

    assert isinstance(report, OffshoreTurbineBladeRackReport)
    assert report.total_blades_payload_kn > 0.0
    assert report.dynamic_lateral_shear_kn > 0.0
    assert report.overturning_moment_knm > 0.0
    assert report.shelf_beam_bending_stress_mpa > 0.0
    assert report.shelf_beam_utilization <= 1.0
    assert report.tower_column_axial_stress_mpa > 0.0
    assert report.tower_column_utilization <= 1.0
    assert report.clamp_pin_shear_stress_mpa > 0.0
    assert report.clamp_pin_utilization <= 1.0
    assert report.deck_weld_shear_stress_mpa > 0.0
    assert report.deck_weld_utilization <= 1.0
    assert report.overall_utilization <= 1.0
    assert report.status == "PASS"

    solids = engine.generate_3d_solids()
    assert len(solids) >= 12
    assert engine.generate_cad_elements() == solids

    solid_descs = " ".join(s.get("description", "") + " " + s.get("name", "") for s in solids).lower()
    assert "grillage" in solid_descs
    assert "column" in solid_descs
    assert "shelf" in solid_descs or "tier" in solid_descs
    assert "clamp" in solid_descs or "collar" in solid_descs
    assert "blade" in solid_descs
    assert "brace" in solid_descs


def test_subsea_hot_stab_manifold_panel_engine_mechanics_and_solids():
    """Verifies Subsea ROV Hot-Stab Manifold Panel engine mechanics and CAD solids generation."""
    params = SubseaHotStabManifoldPanelParameters(
        panel_height_mm=800.0,
        panel_width_mm=650.0,
        panel_plate_thk_mm=12.0,
        receptacle_type=HotStabReceptacleType.API_17D_TYPE_4_DUAL_PORT,
        receptacle_bore_dia_mm=38.1,
        design_pressure_mpa=34.5,
        grab_bar_dia_mm=38.1,
        rov_push_force_kn=5.0,
        rov_manipulator_torque_knm=3.0,
        valve_count=2,
        anode_mass_kg=6.0
    )
    engine = SubseaHotStabManifoldPanelEngine(params)
    report = engine.calculate()

    assert isinstance(report, SubseaHotStabManifoldPanelReport)
    assert report.receptacle_hoop_stress_mpa > 0.0
    assert report.receptacle_stress_utilization <= 1.0
    assert report.grab_bar_bending_stress_mpa > 0.0
    assert report.grab_bar_utilization <= 1.0
    assert report.panel_plate_bending_stress_mpa > 0.0
    assert report.panel_plate_utilization <= 1.0
    assert report.overall_utilization <= 1.0
    assert report.status == "PASS"

    solids = engine.generate_3d_solids()
    assert len(solids) >= 12
    assert engine.generate_cad_elements() == solids

    solid_descs = " ".join(s.get("description", "") + " " + s.get("name", "") for s in solids).lower()
    assert "plate" in solid_descs
    assert "marker" in solid_descs or "face" in solid_descs
    assert "receptacle" in solid_descs
    assert "funnel" in solid_descs
    assert "valve" in solid_descs
    assert "grab" in solid_descs or "rail" in solid_descs
    assert "manifold" in solid_descs or "block" in solid_descs
    assert "anode" in solid_descs


def test_offshore_monopile_internal_ladder_rest_engine_mechanics_and_solids():
    """Verifies Offshore Monopile Internal Ladder Rest engine mechanics and CAD solids generation."""
    params = OffshoreMonopileInternalLadderRestParameters(
        monopile_inner_dia_mm=7500.0,
        ladder_length_mm=6000.0,
        ladder_width_mm=500.0,
        rung_spacing_mm=280.0,
        rest_platform_pitch_mm=6000.0,
        standoff_bracket_spacing_mm=1500.0,
        rest_flap_width_mm=600.0,
        rest_flap_depth_mm=500.0,
        fall_arrest_type=FallArrestSystemType.RIGID_T_RAIL,
        fall_arrest_dynamic_load_kn=6.0,
        design_climber_mass_kg=150.0,
        climber_count=2,
        stringer_profile="U 80x45x6",
        rung_dia_mm=28.0
    )
    engine = OffshoreMonopileInternalLadderRestEngine(params)
    report = engine.calculate()

    assert isinstance(report, OffshoreMonopileInternalLadderRestReport)
    assert report.climber_static_load_kn > 0.0
    assert report.stringer_bending_stress_mpa > 0.0
    assert report.stringer_stress_utilization <= 1.0
    assert report.fall_arrest_stress_mpa > 0.0
    assert report.fall_arrest_utilization <= 1.0
    assert report.rung_bending_stress_mpa > 0.0
    assert report.rung_bending_utilization <= 1.0
    assert report.standoff_weld_shear_stress_mpa > 0.0
    assert report.standoff_weld_utilization <= 1.0
    assert report.rest_flap_bearing_stress_mpa > 0.0
    assert report.rest_flap_utilization <= 1.0
    assert report.overall_utilization <= 1.0
    assert report.status == "PASS"

    solids = engine.generate_3d_solids()
    assert len(solids) >= 12
    assert engine.generate_cad_elements() == solids

    solid_descs = " ".join(s.get("description", "") + " " + s.get("name", "") for s in solids).lower()
    assert "monopile" in solid_descs or "hull" in solid_descs
    assert "stringer" in solid_descs
    assert "rail" in solid_descs or "arrest" in solid_descs
    assert "rung" in solid_descs
    assert "bracket" in solid_descs or "standoff" in solid_descs
    assert "flap" in solid_descs or "platform" in solid_descs
    assert "hinge" in solid_descs or "pin" in solid_descs
    assert "hoop" in solid_descs or "cage" in solid_descs


# ==============================================================================
# 3. Interactive Dialogs & 2D Live Preview Canvases Tests
# ==============================================================================

def test_subsea_pig_signaller_flange_dialog_and_preview(qapp):
    """Verifies Subsea Pig Signaller Flange Dialog and Live 2D Canvas rendering."""
    dlg = SubseaPigSignallerFlangeDialog()
    assert isinstance(dlg.preview, SubseaPigSignallerFlangePreviewWidget)

    # Modify parameters
    dlg.spin_pipe_od.setValue(610.0)
    dlg.spin_pressure.setValue(30.0)
    dlg._on_param_changed()

    assert dlg.params.pipe_od_mm == 610.0
    assert dlg.params.design_pressure_mpa == 30.0
    assert "PASS" in dlg.lbl_status.text() or "UTIL" in dlg.lbl_status.text()

    # Trigger paintEvent on canvas
    event = QPaintEvent(QRegion(0, 0, 440, 420))
    dlg.preview.paintEvent(event)

    # Test apply emission
    received = []
    dlg.signaller_applied.connect(lambda d: received.append(d))
    dlg._on_apply_clicked()
    assert len(received) == 1
    assert received[0]["params"].pipe_od_mm == 610.0

    dlg.close()


def test_offshore_turbine_blade_rack_dialog_and_preview(qapp):
    """Verifies Offshore WTIV Turbine Blade Rack Dialog and Live 2D Canvas rendering."""
    dlg = OffshoreTurbineBladeRackDialog()
    assert isinstance(dlg.preview, OffshoreTurbineBladeRackPreviewWidget)

    # Modify parameters
    dlg.spin_blade_count.setValue(4)
    dlg.spin_blade_mass.setValue(65.0)
    dlg._on_param_changed()

    assert dlg.params.blade_count == 4
    assert dlg.params.blade_mass_tonnes == 65.0
    assert "PASS" in dlg.lbl_status.text() or "UTIL" in dlg.lbl_status.text()

    # Trigger paintEvent on canvas
    event = QPaintEvent(QRegion(0, 0, 440, 420))
    dlg.preview.paintEvent(event)

    # Test apply emission
    received = []
    dlg.rack_applied.connect(lambda d: received.append(d))
    dlg._on_apply_clicked()
    assert len(received) == 1
    assert received[0]["params"].blade_count == 4

    dlg.close()


def test_subsea_hot_stab_manifold_panel_dialog_and_preview(qapp):
    """Verifies Subsea ROV Hot-Stab Manifold Panel Dialog and Live 2D Canvas rendering."""
    dlg = SubseaHotStabManifoldPanelDialog()
    assert isinstance(dlg.preview, SubseaHotStabManifoldPanelPreviewWidget)

    # Modify parameters
    dlg.spin_panel_w.setValue(750.0)
    dlg.spin_pressure.setValue(40.0)
    dlg._on_param_changed()

    assert dlg.params.panel_width_mm == 750.0
    assert dlg.params.design_pressure_mpa == 40.0
    assert "PASS" in dlg.lbl_status.text() or "UTIL" in dlg.lbl_status.text()

    # Trigger paintEvent on canvas
    event = QPaintEvent(QRegion(0, 0, 440, 420))
    dlg.preview.paintEvent(event)

    # Test apply emission
    received = []
    dlg.hotstab_applied.connect(lambda d: received.append(d))
    dlg._on_apply_clicked()
    assert len(received) == 1
    assert received[0]["params"].panel_width_mm == 750.0

    dlg.close()


def test_offshore_monopile_internal_ladder_rest_dialog_and_preview(qapp):
    """Verifies Offshore Monopile Internal Ladder Rest Dialog and Live 2D Canvas rendering."""
    dlg = OffshoreMonopileInternalLadderRestDialog()
    assert isinstance(dlg.preview, OffshoreMonopileInternalLadderRestPreviewWidget)

    # Modify parameters
    dlg.spin_mono_dia.setValue(8000.0)
    dlg.spin_ladder_len.setValue(7000.0)
    dlg._on_param_changed()

    assert dlg.params.monopile_inner_dia_mm == 8000.0
    assert dlg.params.ladder_length_mm == 7000.0
    assert "PASS" in dlg.lbl_status.text() or "UTIL" in dlg.lbl_status.text()

    # Trigger paintEvent on canvas
    event = QPaintEvent(QRegion(0, 0, 440, 420))
    dlg.preview.paintEvent(event)

    # Test apply emission
    received = []
    dlg.ladder_applied.connect(lambda d: received.append(d))
    dlg._on_apply_clicked()
    assert len(received) == 1
    assert received[0]["params"].monopile_inner_dia_mm == 8000.0

    dlg.close()


# ==============================================================================
# 4. Viewport3D, MainWindow & Catalog Dock Integration Tests
# ==============================================================================

def test_viewport_and_main_window_phase63_integration(qapp):
    """Verifies Viewport3D openers, shortcuts, context menus, and MainWindow catalog dispatchers."""
    os.environ["PYTEST_CURRENT_TEST"] = "1"
    viewport = Viewport3D()

    # 1. Opener calls
    dlg1 = viewport.open_subsea_pig_signaller_flange_dialog({"pipe_od_mm": 508.0})
    assert isinstance(dlg1, SubseaPigSignallerFlangeDialog)
    assert dlg1.params.pipe_od_mm == 508.0
    dlg1.close()

    dlg2 = viewport.open_offshore_turbine_blade_rack_dialog({"blade_count": 3})
    assert isinstance(dlg2, OffshoreTurbineBladeRackDialog)
    assert dlg2.params.blade_count == 3
    dlg2.close()

    dlg3 = viewport.open_subsea_hot_stab_manifold_panel_dialog({"panel_width_mm": 700.0})
    assert isinstance(dlg3, SubseaHotStabManifoldPanelDialog)
    assert dlg3.params.panel_width_mm == 700.0
    dlg3.close()

    dlg4 = viewport.open_offshore_monopile_internal_ladder_rest_dialog({"ladder_length_mm": 6000.0})
    assert isinstance(dlg4, OffshoreMonopileInternalLadderRestDialog)
    assert dlg4.params.ladder_length_mm == 6000.0
    dlg4.close()

    # 2. Keyboard shortcut simulation (Ctrl+Alt + F9/F10/F11/F12)
    modifiers = Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier

    # Key_F9 -> Subsea Pig Signaller Flange 1032
    key_event_f9 = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_F9, modifiers)
    viewport.keyPressEvent(key_event_f9)
    assert hasattr(viewport, "_last_subsea_pig_signaller_flange_dlg")
    assert isinstance(viewport._last_subsea_pig_signaller_flange_dlg, SubseaPigSignallerFlangeDialog)

    # Key_F10 -> Offshore WTIV Turbine Blade Rack S25
    key_event_f10 = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_F10, modifiers)
    viewport.keyPressEvent(key_event_f10)
    assert hasattr(viewport, "_last_offshore_turbine_blade_rack_dlg")
    assert isinstance(viewport._last_offshore_turbine_blade_rack_dlg, OffshoreTurbineBladeRackDialog)

    # Key_F11 -> Subsea ROV Hot-Stab Manifold Panel 1031
    key_event_f11 = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_F11, modifiers)
    viewport.keyPressEvent(key_event_f11)
    assert hasattr(viewport, "_last_subsea_hot_stab_manifold_panel_dlg")
    assert isinstance(viewport._last_subsea_hot_stab_manifold_panel_dlg, SubseaHotStabManifoldPanelDialog)

    # Key_F12 -> Offshore Monopile Internal Ladder Rest S24
    key_event_f12 = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_F12, modifiers)
    viewport.keyPressEvent(key_event_f12)
    assert hasattr(viewport, "_last_offshore_monopile_internal_ladder_rest_dlg")
    assert isinstance(viewport._last_offshore_monopile_internal_ladder_rest_dlg, OffshoreMonopileInternalLadderRestDialog)

    # 3. Context Menu Verification
    menu = viewport.show_context_menu(QPointF(100, 100), exec_menu=False)
    actions = [a.text() for a in menu.actions()]
    assert any("1032" in a and "Pig Signaller" in a for a in actions)
    assert any("S25" in a and "Blade Rack" in a for a in actions)
    assert any("1031" in a and "Hot-Stab" in a for a in actions)
    assert any("S24" in a and "Ladder Track" in a for a in actions)

    # 4. MainWindow Integration & Macro Dispatch
    win = MainWindow()

    # Macro 1032
    win._on_catalog_component_selected("1032")
    assert hasattr(win.viewport, "_last_subsea_pig_signaller_flange_dlg")

    # Macro S25
    win._on_catalog_component_selected("S25")
    assert hasattr(win.viewport, "_last_offshore_turbine_blade_rack_dlg")

    # Macro 1031
    win._on_catalog_component_selected("1031")
    assert hasattr(win.viewport, "_last_subsea_hot_stab_manifold_panel_dlg")

    # Macro S24
    win._on_catalog_component_selected("S24")
    assert hasattr(win.viewport, "_last_offshore_monopile_internal_ladder_rest_dlg")

    # Fallback keyword search
    win._on_catalog_component_selected({"name": "Subsea pipeline intrusive pig signaller branch nozzle & DBB valve (1032)", "category": "Steel-Specialized"})
    assert hasattr(win.viewport, "_last_subsea_pig_signaller_flange_dlg")

    win._on_catalog_component_selected({"name": "Offshore WTIV deck turbine blade rack & modular stacking grillage (S25)", "category": "Steel-Specialized"})
    assert hasattr(win.viewport, "_last_offshore_turbine_blade_rack_dlg")

    win._on_catalog_component_selected({"name": "Subsea ROV dual-port hot-stab hydraulic interface manifold panel (1031)", "category": "Steel-Specialized"})
    assert hasattr(win.viewport, "_last_subsea_hot_stab_manifold_panel_dlg")

    win._on_catalog_component_selected({"name": "Offshore monopile internal suspended ladder track & rest flap (S24)", "category": "Steel-Specialized"})
    assert hasattr(win.viewport, "_last_offshore_monopile_internal_ladder_rest_dlg")

    # 5. Catalog Dock item presence
    catalog = ComponentsCatalogDock(win)
    items_text = []
    def _collect(item):
        items_text.append(item.text(0))
        for i in range(item.childCount()):
            _collect(item.child(i))
    for i in range(catalog.tree.topLevelItemCount()):
        _collect(catalog.tree.topLevelItem(i))

    assert any("1032" in t for t in items_text)
    assert any("S25" in t for t in items_text)
    assert any("1031" in t for t in items_text)
    assert any("S24" in t for t in items_text)

    viewport.close()
    win.close()
