"""
tests/test_viewport_phase61.py

Comprehensive Test Suite for Phase 61:
- Subsea Pipeline Direct Electrical Heating (DEH) Piggyback Cable Guide Clamp (Component 1036 / Ctrl+Alt+F1)
- Offshore Wind TP Boat Landing Shock Cell Fender Buffer (Macro S29 / Ctrl+Alt+F2)
- Subsea Mudmat Retractable Mud Skirt & Geotechnical Relief Port (Component 1035 / Ctrl+Alt+F3)
- Offshore Topsides Heavy Davit Crane Pedestal Foundation (Macro S28 / Ctrl+Alt+F4)
- Engines, Dialogs, Live 2D Preview Canvases, Viewport Openers, Shortcuts & MainWindow Catalog Integration.
"""

import os
import pytest
from PySide6.QtCore import Qt, QPointF
from PySide6.QtGui import QKeyEvent, QPaintEvent, QRegion
from PySide6.QtWidgets import QApplication

from core.connection_solver import TeklaComponentType
from core.subsea_deh_piggyback_clamp_engine import (
    SubseaDehPiggybackClampParameters, SubseaDehPiggybackClampEngine,
    SubseaDehPiggybackClampReport, ClampFastenerMaterial
)
from core.offshore_tp_boat_landing_fender_engine import (
    OffshoreTpBoatLandingFenderParameters, OffshoreTpBoatLandingFenderEngine,
    OffshoreTpBoatLandingFenderReport, ShockCellType
)
from core.subsea_mudmat_retractable_skirt_engine import (
    SubseaMudmatRetractableSkirtParameters, SubseaMudmatRetractableSkirtEngine,
    SubseaMudmatRetractableSkirtReport, MudmatSkirtArrangement
)
from core.offshore_davit_crane_pedestal_engine import (
    OffshoreDavitCranePedestalParameters, OffshoreDavitCranePedestalEngine,
    OffshoreDavitCranePedestalReport, CraneMountingStyle
)

from gui.dialogs.subsea_deh_piggyback_clamp_dialog import (
    SubseaDehPiggybackClampDialog, SubseaDehPiggybackClampPreviewWidget
)
from gui.dialogs.offshore_tp_boat_landing_fender_dialog import (
    OffshoreTpBoatLandingFenderDialog, OffshoreTpBoatLandingFenderPreviewWidget
)
from gui.dialogs.subsea_mudmat_retractable_skirt_dialog import (
    SubseaMudmatRetractableSkirtDialog, SubseaMudmatRetractableSkirtPreviewWidget
)
from gui.dialogs.offshore_davit_crane_pedestal_dialog import (
    OffshoreDavitCranePedestalDialog, OffshoreDavitCranePedestalPreviewWidget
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

def test_enum_registration_phase61():
    """Verifies TeklaComponentType registration for all Phase 61 components."""
    assert TeklaComponentType.SUBSEA_DEH_PIGGYBACK_CLAMP_1036 == 1036
    assert TeklaComponentType.OFFSHORE_TP_BOAT_LANDING_FENDER_S29 == 29
    assert TeklaComponentType.SUBSEA_MUDMAT_RETRACTABLE_SKIRT_1035 == 1035
    assert TeklaComponentType.OFFSHORE_DAVIT_CRANE_PEDESTAL_S28 == 28


# ==============================================================================
# 2. Core Engineering Engines Tests
# ==============================================================================

def test_subsea_deh_piggyback_clamp_engine_mechanics_and_solids():
    """Verifies Subsea DEH Piggyback Clamp engine mechanics and CAD solids generation."""
    params = SubseaDehPiggybackClampParameters(
        pipe_od_mm=323.9,
        pipe_wall_thk_mm=21.4,
        deh_cable_od_mm=110.0,
        aux_umbilical_od_mm=65.0,
        clamp_axial_width_mm=320.0,
        bolt_count=4,
        bolt_dia_mm=24.0,
        bolt_pretension_kn=65.0,
        fastener_material=ClampFastenerMaterial.SUPER_DUPLEX_S32750
    )
    engine = SubseaDehPiggybackClampEngine(params)
    report = engine.calculate()

    assert isinstance(report, SubseaDehPiggybackClampReport)
    assert report.total_clamping_force_kn > 0.0
    assert report.axial_slip_resistance_kn > 0.0
    assert report.axial_slip_utilization <= 1.0
    assert report.bolt_tensile_stress_mpa > 0.0
    assert report.bolt_tensile_utilization <= 1.0
    assert report.pu_contact_pressure_mpa > 0.0
    assert report.pu_contact_utilization <= 1.0
    assert report.overall_utilization <= 1.0
    assert report.status == "PASS"

    solids = engine.generate_3d_solids()
    assert len(solids) >= 12
    assert engine.generate_cad_elements() == solids
    descs = [s.get("description", "") + " " + s.get("name", "") for s in solids]
    assert any("pu_clamp" in d.lower() or "polyurethane" in d.lower() or "shell" in d.lower() for d in descs)
    assert any("deh" in d.lower() or "cable" in d.lower() for d in descs)
    assert any("stud" in d.lower() or "bolt" in d.lower() for d in descs)
    assert any("anode" in d.lower() for d in descs)


def test_offshore_tp_boat_landing_fender_engine_mechanics_and_solids():
    """Verifies Offshore TP Boat Landing Fender engine mechanics and CAD solids generation."""
    params = OffshoreTpBoatLandingFenderParameters(
        tp_outer_dia_mm=6500.0,
        fender_cell_dia_mm=600.0,
        fender_cell_height_mm=450.0,
        bumper_tube_od_mm=355.6,
        ctv_displacement_tonnes=120.0,
        ctv_berthing_velocity_mps=0.55,
        cell_type=ShockCellType.CYLINDRICAL_SHEAR
    )
    engine = OffshoreTpBoatLandingFenderEngine(params)
    report = engine.calculate()

    assert isinstance(report, OffshoreTpBoatLandingFenderReport)
    assert report.berthing_kinetic_energy_kj > 0.0
    assert report.rated_energy_absorption_kj > 0.0
    assert report.energy_absorption_utilization <= 1.0
    assert report.maximum_reaction_force_kn > 0.0
    assert report.reaction_force_utilization <= 1.0
    assert report.shear_deflection_mm > 0.0
    assert report.deflection_utilization <= 1.0
    assert report.bolt_shear_stress_mpa > 0.0
    assert report.bolt_shear_utilization <= 1.0
    assert report.bracket_bending_stress_mpa > 0.0
    assert report.bracket_bending_utilization <= 1.0
    assert report.overall_utilization <= 1.0
    assert report.status == "PASS"

    solids = engine.generate_3d_solids()
    assert len(solids) >= 12
    assert engine.generate_cad_elements() == solids
    descs = [s.get("description", "") + " " + s.get("name", "") for s in solids]
    assert any("shock_cell" in d.lower() or "rubber" in d.lower() or "elastomer" in d.lower() for d in descs)
    assert any("bumper" in d.lower() or "tubular" in d.lower() for d in descs)
    assert any("rubbing" in d.lower() or "uhmw" in d.lower() for d in descs)
    assert any("chain" in d.lower() or "arrestor" in d.lower() for d in descs)


def test_subsea_mudmat_retractable_skirt_engine_mechanics_and_solids():
    """Verifies Subsea Mudmat Retractable Skirt engine mechanics and CAD solids generation."""
    params = SubseaMudmatRetractableSkirtParameters(
        mudmat_length_mm=3600.0,
        mudmat_width_mm=3000.0,
        skirt_depth_mm=1200.0,
        soil_undrained_shear_su_kpa=24.0,
        ballast_submerged_weight_kn=650.0,
        compartment_arrangement=MudmatSkirtArrangement.CRUCIFORM_4_CELL
    )
    engine = SubseaMudmatRetractableSkirtEngine(params)
    report = engine.calculate()

    assert isinstance(report, SubseaMudmatRetractableSkirtReport)
    assert report.total_skirt_tip_area_m2 > 0.0
    assert report.total_skirt_side_area_m2 > 0.0
    assert report.skirt_tip_resistance_kn > 0.0
    assert report.skirt_side_friction_kn > 0.0
    assert report.total_penetration_resistance_kn > 0.0
    assert report.penetration_utilization <= 1.0
    assert report.vent_water_flow_rate_m3_s > 0.0
    assert report.vent_pressure_utilization <= 1.0
    assert report.top_plate_bending_stress_mpa > 0.0
    assert report.plate_bending_utilization <= 1.0
    assert report.overall_utilization <= 1.0
    assert report.status == "PASS"

    solids = engine.generate_3d_solids()
    assert len(solids) >= 12
    assert engine.generate_cad_elements() == solids
    descs = [s.get("description", "") + " " + s.get("name", "") for s in solids]
    assert any("deck_plate" in d.lower() or "baseplate" in d.lower() or "mudmat" in d.lower() for d in descs)
    assert any("skirt" in d.lower() or "perimeter" in d.lower() for d in descs)
    assert any("bulkhead" in d.lower() or "divider" in d.lower() for d in descs)
    assert any("vent" in d.lower() or "nozzle" in d.lower() for d in descs)


def test_offshore_davit_crane_pedestal_engine_mechanics_and_solids():
    """Verifies Offshore Davit Crane Pedestal engine mechanics and CAD solids generation."""
    params = OffshoreDavitCranePedestalParameters(
        pedestal_od_mm=1219.0,
        pedestal_wall_thk_mm=25.0,
        pedestal_height_mm=3500.0,
        crane_swl_tonnes=10.0,
        crane_max_radius_m=15.0,
        dynamic_factor_da=1.60,
        mounting_style=CraneMountingStyle.PEDESTAL_COLUMN_CYLINDRICAL
    )
    engine = OffshoreDavitCranePedestalEngine(params)
    report = engine.calculate()

    assert isinstance(report, OffshoreDavitCranePedestalReport)
    assert report.factored_hoist_load_kn > 0.0
    assert report.overturning_moment_knm > 0.0
    assert report.max_slewing_bolt_tension_kn > 0.0
    assert report.bolt_tensile_stress_mpa > 0.0
    assert report.bolt_tensile_utilization <= 1.0
    assert report.pedestal_bending_stress_mpa > 0.0
    assert report.pedestal_stress_utilization <= 1.0
    assert report.deck_gusset_shear_stress_mpa > 0.0
    assert report.deck_gusset_utilization <= 1.0
    assert report.overall_utilization <= 1.0
    assert report.status == "PASS"

    solids = engine.generate_3d_solids()
    assert len(solids) >= 12
    assert engine.generate_cad_elements() == solids
    descs = [s.get("description", "") + " " + s.get("name", "") for s in solids]
    assert any("pedestal" in d.lower() or "column" in d.lower() for d in descs)
    assert any("slewing" in d.lower() or "flange" in d.lower() for d in descs)
    assert any("gusset" in d.lower() for d in descs)
    assert any("ladder" in d.lower() or "cage" in d.lower() for d in descs)


# ==============================================================================
# 3. Interactive Dialogs & Live 2D Preview Canvases Tests
# ==============================================================================

def test_subsea_deh_piggyback_clamp_dialog_and_preview(qapp):
    """Verifies Subsea DEH Piggyback Clamp Dialog and Live 2D Canvas rendering."""
    dlg = SubseaDehPiggybackClampDialog()
    assert isinstance(dlg.preview, SubseaDehPiggybackClampPreviewWidget)

    # Modify parameters
    dlg.spin_pipe_od.setValue(406.4)
    dlg.spin_deh_od.setValue(125.0)
    dlg._on_param_changed()

    assert dlg.params.pipe_od_mm == 406.4
    assert dlg.params.deh_cable_od_mm == 125.0
    assert "PASS" in dlg.lbl_status.text() or "UTIL" in dlg.lbl_status.text()

    # Trigger paintEvent on canvas
    event = QPaintEvent(QRegion(0, 0, 400, 300))
    dlg.preview.paintEvent(event)
    dlg.close()


def test_offshore_tp_boat_landing_fender_dialog_and_preview(qapp):
    """Verifies Offshore TP Boat Landing Fender Dialog and Live 2D Canvas rendering."""
    dlg = OffshoreTpBoatLandingFenderDialog()
    assert isinstance(dlg.preview, OffshoreTpBoatLandingFenderPreviewWidget)

    # Modify parameters
    dlg.spin_cell_dia.setValue(750.0)
    dlg.spin_ctv_disp.setValue(150.0)
    dlg._on_param_changed()

    assert dlg.params.fender_cell_dia_mm == 750.0
    assert dlg.params.ctv_displacement_tonnes == 150.0
    assert "PASS" in dlg.lbl_status.text() or "UTIL" in dlg.lbl_status.text()

    # Trigger paintEvent on canvas
    event = QPaintEvent(QRegion(0, 0, 400, 300))
    dlg.preview.paintEvent(event)
    dlg.close()


def test_subsea_mudmat_retractable_skirt_dialog_and_preview(qapp):
    """Verifies Subsea Mudmat Retractable Skirt Dialog and Live 2D Canvas rendering."""
    dlg = SubseaMudmatRetractableSkirtDialog()
    assert isinstance(dlg.preview, SubseaMudmatRetractableSkirtPreviewWidget)

    # Modify parameters
    dlg.spin_len.setValue(4200.0)
    dlg.spin_wid.setValue(3500.0)
    dlg._on_param_changed()

    assert dlg.params.mudmat_length_mm == 4200.0
    assert dlg.params.mudmat_width_mm == 3500.0
    assert "PASS" in dlg.lbl_status.text() or "UTIL" in dlg.lbl_status.text()

    # Trigger paintEvent on canvas
    event = QPaintEvent(QRegion(0, 0, 400, 300))
    dlg.preview.paintEvent(event)
    dlg.close()


def test_offshore_davit_crane_pedestal_dialog_and_preview(qapp):
    """Verifies Offshore Davit Crane Pedestal Dialog and Live 2D Canvas rendering."""
    dlg = OffshoreDavitCranePedestalDialog()
    assert isinstance(dlg.preview, OffshoreDavitCranePedestalPreviewWidget)

    # Modify parameters
    dlg.spin_ped_od.setValue(1400.0)
    dlg.spin_swl.setValue(12.5)
    dlg._on_param_changed()

    assert dlg.params.pedestal_od_mm == 1400.0
    assert dlg.params.crane_swl_tonnes == 12.5
    assert "PASS" in dlg.lbl_status.text() or "UTIL" in dlg.lbl_status.text()

    # Trigger paintEvent on canvas
    event = QPaintEvent(QRegion(0, 0, 400, 300))
    dlg.preview.paintEvent(event)
    dlg.close()


# ==============================================================================
# 4. Viewport3D, MainWindow & Catalog Dock Integration Tests
# ==============================================================================

def test_viewport_and_main_window_phase61_integration(qapp):
    """Verifies Viewport3D openers, shortcuts, context menus, and MainWindow catalog dispatchers."""
    os.environ["PYTEST_CURRENT_TEST"] = "1"
    viewport = Viewport3D()

    # 1. Opener calls
    dlg1 = viewport.open_subsea_deh_piggyback_clamp_dialog({"pipe_od_mm": 406.4})
    assert isinstance(dlg1, SubseaDehPiggybackClampDialog)
    assert dlg1.params.pipe_od_mm == 406.4
    dlg1.close()

    dlg2 = viewport.open_offshore_tp_boat_landing_fender_dialog({"fender_cell_dia_mm": 700.0})
    assert isinstance(dlg2, OffshoreTpBoatLandingFenderDialog)
    assert dlg2.params.fender_cell_dia_mm == 700.0
    dlg2.close()

    dlg3 = viewport.open_subsea_mudmat_retractable_skirt_dialog({"mudmat_length_mm": 4000.0})
    assert isinstance(dlg3, SubseaMudmatRetractableSkirtDialog)
    assert dlg3.params.mudmat_length_mm == 4000.0
    dlg3.close()

    dlg4 = viewport.open_offshore_davit_crane_pedestal_dialog({"pedestal_od_mm": 1300.0})
    assert isinstance(dlg4, OffshoreDavitCranePedestalDialog)
    assert dlg4.params.pedestal_od_mm == 1300.0
    dlg4.close()

    # 2. Keyboard shortcut simulation (Ctrl+Alt + F1/F2/F3/F4)
    modifiers = Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier

    # Key_F1 -> Subsea DEH Piggyback Clamp 1036
    key_event_f1 = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_F1, modifiers)
    viewport.keyPressEvent(key_event_f1)
    assert hasattr(viewport, "_last_subsea_deh_piggyback_clamp_dlg")
    assert isinstance(viewport._last_subsea_deh_piggyback_clamp_dlg, SubseaDehPiggybackClampDialog)

    # Key_F2 -> Offshore TP Boat Landing Fender S29
    key_event_f2 = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_F2, modifiers)
    viewport.keyPressEvent(key_event_f2)
    assert hasattr(viewport, "_last_offshore_tp_boat_landing_fender_dlg")
    assert isinstance(viewport._last_offshore_tp_boat_landing_fender_dlg, OffshoreTpBoatLandingFenderDialog)

    # Key_F3 -> Subsea Mudmat Retractable Skirt 1035
    key_event_f3 = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_F3, modifiers)
    viewport.keyPressEvent(key_event_f3)
    assert hasattr(viewport, "_last_subsea_mudmat_retractable_skirt_dlg")
    assert isinstance(viewport._last_subsea_mudmat_retractable_skirt_dlg, SubseaMudmatRetractableSkirtDialog)

    # Key_F4 -> Offshore Davit Crane Pedestal S28
    key_event_f4 = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_F4, modifiers)
    viewport.keyPressEvent(key_event_f4)
    assert hasattr(viewport, "_last_offshore_davit_crane_pedestal_dlg")
    assert isinstance(viewport._last_offshore_davit_crane_pedestal_dlg, OffshoreDavitCranePedestalDialog)

    # 3. Context Menu Verification
    menu = viewport.show_context_menu(QPointF(100, 100), exec_menu=False)
    actions = [a.text() for a in menu.actions()]
    assert any("1036" in a and "DEH" in a for a in actions)
    assert any("S29" in a and "Boat Landing" in a for a in actions)
    assert any("1035" in a and "Mud Skirt" in a for a in actions)
    assert any("S28" in a and "Davit Crane" in a for a in actions)

    # 4. MainWindow Integration & Macro Dispatch
    win = MainWindow()

    # Macro 1036
    win._on_catalog_component_selected("1036")
    assert hasattr(win.viewport, "_last_subsea_deh_piggyback_clamp_dlg")

    # Macro S29
    win._on_catalog_component_selected("S29")
    assert hasattr(win.viewport, "_last_offshore_tp_boat_landing_fender_dlg")

    # Macro 1035
    win._on_catalog_component_selected("1035")
    assert hasattr(win.viewport, "_last_subsea_mudmat_retractable_skirt_dlg")

    # Macro S28
    win._on_catalog_component_selected("S28")
    assert hasattr(win.viewport, "_last_offshore_davit_crane_pedestal_dlg")

    # Fallback keyword search
    win._on_catalog_component_selected({"name": "Subsea pipeline DEH piggyback cable guide clamp (1036)", "category": "Steel-Specialized"})
    assert hasattr(win.viewport, "_last_subsea_deh_piggyback_clamp_dlg")

    win._on_catalog_component_selected({"name": "Offshore wind TP boat landing shock cell fender buffer (S29)", "category": "Steel-Specialized"})
    assert hasattr(win.viewport, "_last_offshore_tp_boat_landing_fender_dlg")

    win._on_catalog_component_selected({"name": "Subsea mudmat retractable mud skirt & relief port (1035)", "category": "Steel-Specialized"})
    assert hasattr(win.viewport, "_last_subsea_mudmat_retractable_skirt_dlg")

    win._on_catalog_component_selected({"name": "Offshore topsides heavy davit crane pedestal foundation (S28)", "category": "Steel-Specialized"})
    assert hasattr(win.viewport, "_last_offshore_davit_crane_pedestal_dlg")

    # 5. Catalog Dock item presence
    catalog = ComponentsCatalogDock(win)
    items_text = []
    def _collect(item):
        items_text.append(item.text(0))
        for i in range(item.childCount()):
            _collect(item.child(i))
    for i in range(catalog.tree.topLevelItemCount()):
        _collect(catalog.tree.topLevelItem(i))

    assert any("1036" in t for t in items_text)
    assert any("S29" in t for t in items_text)
    assert any("1035" in t for t in items_text)
    assert any("S28" in t for t in items_text)

    viewport.close()
    win.close()
