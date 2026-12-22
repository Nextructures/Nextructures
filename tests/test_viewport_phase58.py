"""
tests/test_viewport_phase58.py

Comprehensive Test Suite for Phase 58:
- Subsea Mid-Water Arch (MWA) Buoyancy Tank Saddle Clamp & Tether Linkage (Component 1045 / Ctrl+Alt+Shift+O)
- Offshore Jacket Cantilever Access Walkway Landing & Intermediate Rest Platform (Macro S34 / Ctrl+Alt+Shift+P)
- Subsea Umbilical Termination Assembly (UTA) Structural Landing Porch & Hang-Off Frame (Component 1043 / Ctrl+Alt+Shift+Q)
- Offshore Wind Turbine Monopile Internal Cable Deck & Access Air-Tight Platform (Macro S49 / Ctrl+Alt+Shift+R)
- Engines, Dialogs, Live 2D Preview Canvases, Viewport Openers, Shortcuts & MainWindow Catalog Integration.
"""

import os
import pytest
from PySide6.QtCore import Qt, QPointF
from PySide6.QtGui import QKeyEvent, QPaintEvent, QRegion
from PySide6.QtWidgets import QApplication

from core.connection_solver import TeklaComponentType
from core.subsea_midwater_arch_buoyancy_engine import (
    SubseaMidwaterArchBuoyancyParameters, SubseaMidwaterArchBuoyancyEngine,
    SubseaMidwaterArchBuoyancyReport, MidwaterArchType
)
from core.offshore_jacket_walkway_landing_engine import (
    OffshoreJacketWalkwayLandingParameters, OffshoreJacketWalkwayLandingEngine,
    OffshoreJacketWalkwayLandingReport, PlatformArrangement
)
from core.subsea_umbilical_termination_assembly_engine import (
    SubseaUmbilicalTerminationAssemblyParameters, SubseaUmbilicalTerminationAssemblyEngine,
    SubseaUmbilicalTerminationAssemblyReport, UTAArrangement
)
from core.offshore_turbine_internal_platform_engine import (
    OffshoreTurbineInternalPlatformParameters, OffshoreTurbineInternalPlatformEngine,
    OffshoreTurbineInternalPlatformReport, InternalPlatformType
)

from gui.dialogs.subsea_midwater_arch_buoyancy_dialog import (
    SubseaMidwaterArchBuoyancyDialog, SubseaMidwaterArchBuoyancyPreviewWidget
)
from gui.dialogs.offshore_jacket_walkway_landing_dialog import (
    OffshoreJacketWalkwayLandingDialog, OffshoreJacketWalkwayLandingPreviewWidget
)
from gui.dialogs.subsea_umbilical_termination_assembly_dialog import (
    SubseaUmbilicalTerminationAssemblyDialog, SubseaUmbilicalTerminationAssemblyPreviewWidget
)
from gui.dialogs.offshore_turbine_internal_platform_dialog import (
    OffshoreTurbineInternalPlatformDialog, OffshoreTurbineInternalPlatformPreviewWidget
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

def test_enum_registration_phase58():
    """Verifies TeklaComponentType registration for all Phase 58 components."""
    assert TeklaComponentType.SUBSEA_MIDWATER_ARCH_BUOYANCY_1045 == 1045
    assert TeklaComponentType.OFFSHORE_JACKET_WALKWAY_LANDING_S34 == 34
    assert TeklaComponentType.SUBSEA_UMBILICAL_TERMINATION_ASSEMBLY_1043 == 1043
    assert TeklaComponentType.OFFSHORE_TURBINE_INTERNAL_PLATFORM_S49 == 49


# ==============================================================================
# 2. Core Engineering Engines Tests
# ==============================================================================

def test_subsea_midwater_arch_buoyancy_engine_mechanics_and_solids():
    """Verifies Subsea Mid-Water Arch Buoyancy Tank engine mechanics and CAD solids generation."""
    params = SubseaMidwaterArchBuoyancyParameters(
        arch_barrel_dia_mm=1800.0,
        arch_barrel_length_mm=3600.0,
        barrel_wall_thk_mm=25.0,
        riser_gutter_count=4,
        tether_tension_kn=1650.0,
        tether_pin_dia_mm=140.0,
        water_depth_m=350.0
    )
    engine = SubseaMidwaterArchBuoyancyEngine(params)
    report = engine.calculate()

    assert isinstance(report, SubseaMidwaterArchBuoyancyReport)
    assert report.external_pressure_mpa > 3.0
    assert report.critical_collapse_pressure_mpa > report.external_pressure_mpa
    assert report.status == "PASS"
    assert 0.0 < report.overall_utilization <= 1.0
    assert report.governing_mode in [
        "Hydrostatic Shell Collapse", "Tether Pin Shear", "Tether Pin Bending",
        "Tether Lug Bearing", "Riser Gutter Bending"
    ]

    solids = engine.generate_3d_solids()
    assert len(solids) >= 12
    assert any("Barrel Shell" in s["name"] for s in solids)
    assert any("Bulkhead" in s["name"] for s in solids)
    assert any("Riser Support Gutter" in s["name"] for s in solids)
    assert any("Tether Pivot Hinge Pin" in s["name"] for s in solids)
    assert any("Zinc" in s["name"] for s in solids)


def test_offshore_jacket_walkway_landing_engine_mechanics_and_solids():
    """Verifies Offshore Jacket Walkway Landing engine mechanics and CAD solids generation."""
    params = OffshoreJacketWalkwayLandingParameters(
        jacket_leg_dia_mm=1500.0,
        platform_length_mm=3000.0,
        platform_width_mm=1600.0,
        outrigger_profile="HE 200 A",
        knee_brace_od_mm=139.7,
        knee_brace_thk_mm=8.0,
        knee_brace_angle_deg=45.0,
        live_load_kpa=5.0
    )
    engine = OffshoreJacketWalkwayLandingEngine(params)
    report = engine.calculate()

    assert isinstance(report, OffshoreJacketWalkwayLandingReport)
    assert report.factored_vertical_load_kn > 30.0
    assert report.knee_brace_axial_force_kn > 0.0
    assert report.status == "PASS"
    assert 0.0 < report.overall_utilization <= 1.0
    assert report.governing_mode in [
        "Knee Brace Buckling", "Outrigger Bending", "Leg Doubler Punching Shear",
        "Handrail Stanchion Bending", "Grating Deflection"
    ]

    solids = engine.generate_3d_solids()
    assert len(solids) >= 12
    assert any("Outrigger Beam" in s["name"] for s in solids)
    assert any("Knee Brace" in s["name"] for s in solids)
    assert any("Doubler Pad" in s["name"] for s in solids)
    assert any("Bar Grating Deck" in s["name"] for s in solids)
    assert any("Kick-Plate" in s["name"] for s in solids)


def test_subsea_umbilical_termination_assembly_engine_mechanics_and_solids():
    """Verifies Subsea Umbilical UTA Frame engine mechanics and CAD solids generation."""
    params = SubseaUmbilicalTerminationAssemblyParameters(
        umbilical_od_mm=185.0,
        frame_length_mm=2400.0,
        frame_width_mm=1400.0,
        frame_height_mm=1600.0,
        frame_tube_size_mm=150.0,
        hang_off_flange_dia_mm=520.0,
        armor_wire_tension_kn=680.0,
        bend_stiffener_interface_dia_mm=460.0,
        clamp_bolt_count=10
    )
    engine = SubseaUmbilicalTerminationAssemblyEngine(params)
    report = engine.calculate()

    assert isinstance(report, SubseaUmbilicalTerminationAssemblyReport)
    assert report.clamp_friction_capacity_kn > report.clamp_friction_utilization * report.clamp_friction_capacity_kn * 0.5
    assert report.bridge_girder_moment_knm > 100.0
    assert report.status == "PASS"
    assert 0.0 < report.overall_utilization <= 1.0
    assert report.governing_mode in [
        "Clamp Friction Grip", "Transverse Bridge Bending", "Corner Column Buckling",
        "Bend Stiffener Receptacle Shear", "ROV Funnel Impact", "Lifting Padeye Bearing"
    ]

    solids = engine.generate_3d_solids()
    assert len(solids) >= 12
    assert any("base_skid" in s["name"] for s in solids)
    assert any("corner_column" in s["name"] for s in solids)
    assert any("transverse_bridge_girder" in s["name"] for s in solids)
    assert any("armor_hangoff_collar" in s["name"] for s in solids)
    assert any("bend_stiffener_receptacle" in s["name"] for s in solids)
    assert any("rov_hotstab_panel" in s["name"] for s in solids)
    assert any("rov_guide_funnel" in s["name"] for s in solids)


def test_offshore_turbine_internal_platform_engine_mechanics_and_solids():
    """Verifies Offshore Turbine Internal Platform engine mechanics and CAD solids generation."""
    params = OffshoreTurbineInternalPlatformParameters(
        monopile_internal_dia_mm=7200.0,
        ring_girder_depth_mm=450.0,
        ring_girder_thk_mm=35.0,
        spoke_beam_count=8,
        spoke_beam_profile="HE 300 B",
        membrane_plate_thk_mm=12.0,
        cable_hangoff_aperture_count=3,
        cable_aperture_dia_mm=355.0,
        winch_pull_load_kn=350.0,
        internal_pressure_differential_kpa=15.0
    )
    engine = OffshoreTurbineInternalPlatformEngine(params)
    report = engine.calculate()

    assert isinstance(report, OffshoreTurbineInternalPlatformReport)
    assert report.spoke_bending_moment_knm > 150.0
    assert report.spoke_bending_stress_mpa < report.allowable_spoke_bending_mpa
    assert report.status == "PASS"
    assert 0.0 < report.overall_utilization <= 1.0
    assert report.governing_mode in [
        "Radial Spoke Bending", "Radial Spoke Web Shear", "Membrane Plate Pressure Bending",
        "Ring Girder Weld Shear", "Winch Skid Web Crippling", "Access Hatch Coaming Bending"
    ]

    solids = engine.generate_3d_solids()
    assert len(solids) >= 12
    assert any("perimeter_ring_girder_flange" in s["name"] for s in solids)
    assert any("central_hub_drum_node" in s["name"] for s in solids)
    assert any("radial_spoke_girder" in s["name"] for s in solids)
    assert any("airtight_membrane_deck_plate" in s["name"] for s in solids)
    assert any("cable_conduit_sleeve" in s["name"] for s in solids)
    assert any("winch_skid" in s["name"] for s in solids)
    assert any("airtight_hatch" in s["name"] for s in solids)


# ==============================================================================
# 3. Interactive CAD Dialogs & 2D Preview Canvases Tests
# ==============================================================================

def test_subsea_midwater_arch_buoyancy_dialog_and_preview(qapp):
    """Verifies SubseaMidwaterArchBuoyancyDialog inputs, recalculation, and QPainter preview."""
    dlg = SubseaMidwaterArchBuoyancyDialog()
    assert "Subsea Mid-Water Arch" in dlg.windowTitle()
    assert dlg.spin_barrel_dia.value() == 1800.0
    assert dlg.spin_tether_tension.value() == 1650.0

    # Modify parameters
    dlg.spin_tether_tension.setValue(1800.0)
    assert dlg.params.tether_tension_kn == 1800.0
    assert "Util" in dlg.lbl_status.text()

    # Paint event simulation
    dlg.preview.resize(500, 500)
    dlg.preview.repaint()
    event = QPaintEvent(QRegion(dlg.preview.rect()))
    dlg.preview.paintEvent(event)
    dlg.close()


def test_offshore_jacket_walkway_landing_dialog_and_preview(qapp):
    """Verifies OffshoreJacketWalkwayLandingDialog inputs, recalculation, and QPainter preview."""
    dlg = OffshoreJacketWalkwayLandingDialog()
    assert "Offshore Jacket Walkway Landing" in dlg.windowTitle()
    assert dlg.spin_leg_dia.value() == 1500.0
    assert dlg.spin_plat_wid.value() == 1600.0

    # Modify parameters
    dlg.spin_plat_wid.setValue(1800.0)
    assert dlg.params.platform_width_mm == 1800.0
    assert "Util" in dlg.lbl_status.text()

    # Paint event simulation
    dlg.preview.resize(500, 500)
    dlg.preview.repaint()
    event = QPaintEvent(QRegion(dlg.preview.rect()))
    dlg.preview.paintEvent(event)
    dlg.close()


def test_subsea_umbilical_termination_assembly_dialog_and_preview(qapp):
    """Verifies SubseaUmbilicalTerminationAssemblyDialog inputs, recalculation, and QPainter preview."""
    dlg = SubseaUmbilicalTerminationAssemblyDialog()
    assert "Subsea Umbilical UTA Frame" in dlg.windowTitle()
    assert dlg.spin_umbilical_od.value() == 185.0
    assert dlg.spin_tension.value() == 680.0

    # Modify parameters
    dlg.spin_tension.setValue(720.0)
    assert dlg.params.armor_wire_tension_kn == 720.0
    assert "Util" in dlg.lbl_status.text()

    # Paint event simulation
    dlg.preview.resize(500, 500)
    dlg.preview.repaint()
    event = QPaintEvent(QRegion(dlg.preview.rect()))
    dlg.preview.paintEvent(event)
    dlg.close()


def test_offshore_turbine_internal_platform_dialog_and_preview(qapp):
    """Verifies OffshoreTurbineInternalPlatformDialog inputs, recalculation, and QPainter preview."""
    dlg = OffshoreTurbineInternalPlatformDialog()
    assert "Offshore Turbine Internal Platform" in dlg.windowTitle()
    assert dlg.spin_monopile_dia.value() == 7200.0
    assert dlg.spin_winch_pull.value() == 350.0

    # Modify parameters
    dlg.spin_winch_pull.setValue(380.0)
    assert dlg.params.winch_pull_load_kn == 380.0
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

def test_viewport_and_main_window_phase58_integration(qapp):
    """Verifies Viewport3D openers, shortcuts, context menus, and MainWindow catalog dispatchers."""
    os.environ["PYTEST_CURRENT_TEST"] = "1"
    viewport = Viewport3D()

    # 1. Opener calls
    dlg1 = viewport.open_subsea_midwater_arch_buoyancy_dialog({"arch_barrel_dia_mm": 2000.0})
    assert isinstance(dlg1, SubseaMidwaterArchBuoyancyDialog)
    assert dlg1.params.arch_barrel_dia_mm == 2000.0
    dlg1.close()

    dlg2 = viewport.open_offshore_jacket_walkway_landing_dialog({"platform_width_mm": 1700.0})
    assert isinstance(dlg2, OffshoreJacketWalkwayLandingDialog)
    assert dlg2.params.platform_width_mm == 1700.0
    dlg2.close()

    dlg3 = viewport.open_subsea_umbilical_termination_assembly_dialog({"umbilical_od_mm": 200.0})
    assert isinstance(dlg3, SubseaUmbilicalTerminationAssemblyDialog)
    assert dlg3.params.umbilical_od_mm == 200.0
    dlg3.close()

    dlg4 = viewport.open_offshore_turbine_internal_platform_dialog({"monopile_internal_dia_mm": 8000.0})
    assert isinstance(dlg4, OffshoreTurbineInternalPlatformDialog)
    assert dlg4.params.monopile_internal_dia_mm == 8000.0
    dlg4.close()

    # 2. Keyboard shortcut simulation (Ctrl+Alt+Shift + O/P/Q/R)
    modifiers = Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier | Qt.KeyboardModifier.ShiftModifier

    # Key_O -> MWA Buoyancy 1045
    key_event_o = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_O, modifiers)
    viewport.keyPressEvent(key_event_o)
    assert hasattr(viewport, "_last_subsea_midwater_arch_buoyancy_dlg")
    assert isinstance(viewport._last_subsea_midwater_arch_buoyancy_dlg, SubseaMidwaterArchBuoyancyDialog)

    # Key_P -> Walkway Landing S34
    key_event_p = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_P, modifiers)
    viewport.keyPressEvent(key_event_p)
    assert hasattr(viewport, "_last_offshore_jacket_walkway_landing_dlg")
    assert isinstance(viewport._last_offshore_jacket_walkway_landing_dlg, OffshoreJacketWalkwayLandingDialog)

    # Key_Q -> Umbilical UTA 1043
    key_event_q = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_Q, modifiers)
    viewport.keyPressEvent(key_event_q)
    assert hasattr(viewport, "_last_subsea_umbilical_termination_assembly_dlg")
    assert isinstance(viewport._last_subsea_umbilical_termination_assembly_dlg, SubseaUmbilicalTerminationAssemblyDialog)

    # Key_R -> Turbine Platform S49
    key_event_r = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_R, modifiers)
    viewport.keyPressEvent(key_event_r)
    assert hasattr(viewport, "_last_offshore_turbine_internal_platform_dlg")
    assert isinstance(viewport._last_offshore_turbine_internal_platform_dlg, OffshoreTurbineInternalPlatformDialog)

    # 3. Context Menu Verification
    menu = viewport.show_context_menu(QPointF(100, 100), exec_menu=False)
    actions = [a.text() for a in menu.actions()]
    assert any("1045" in a and "Mid-Water Arch" in a for a in actions)
    assert any("S34" in a and "Walkway Landing" in a for a in actions)
    assert any("1043" in a and "Umbilical Termination Assembly" in a for a in actions)
    assert any("S49" in a and "Internal Cable Deck" in a for a in actions)

    # 4. MainWindow Integration & Macro Dispatch
    win = MainWindow()

    # Macro 1045
    win._on_catalog_component_selected("1045")
    assert hasattr(win.viewport, "_last_subsea_midwater_arch_buoyancy_dlg")

    # Macro S34
    win._on_catalog_component_selected("S34")
    assert hasattr(win.viewport, "_last_offshore_jacket_walkway_landing_dlg")

    # Macro 1043
    win._on_catalog_component_selected("1043")
    assert hasattr(win.viewport, "_last_subsea_umbilical_termination_assembly_dlg")

    # Macro S49
    win._on_catalog_component_selected("S49")
    assert hasattr(win.viewport, "_last_offshore_turbine_internal_platform_dlg")

    # Fallback keyword search
    win._on_catalog_component_selected({"name": "Subsea mid-water arch buoyancy tank & saddle clamp (1045)", "category": "Steel-Specialized"})
    assert hasattr(win.viewport, "_last_subsea_midwater_arch_buoyancy_dlg")

    win._on_catalog_component_selected({"name": "Offshore jacket access walkway landing platform (S34)", "category": "Steel-Specialized"})
    assert hasattr(win.viewport, "_last_offshore_jacket_walkway_landing_dlg")

    win._on_catalog_component_selected({"name": "Subsea umbilical termination assembly (UTA) frame (1043)", "category": "Steel-Specialized"})
    assert hasattr(win.viewport, "_last_subsea_umbilical_termination_assembly_dlg")

    win._on_catalog_component_selected({"name": "Offshore turbine monopile internal cable deck platform (S49)", "category": "Steel-Specialized"})
    assert hasattr(win.viewport, "_last_offshore_turbine_internal_platform_dlg")

    # 5. Catalog Dock item presence
    catalog = ComponentsCatalogDock(win)
    items_text = []
    def _collect(item):
        items_text.append(item.text(0))
        for i in range(item.childCount()):
            _collect(item.child(i))
    for i in range(catalog.tree.topLevelItemCount()):
        _collect(catalog.tree.topLevelItem(i))

    assert any("1045" in t for t in items_text)
    assert any("S34" in t for t in items_text)
    assert any("1043" in t for t in items_text)
    assert any("S49" in t for t in items_text)

    viewport.close()
    win.close()
