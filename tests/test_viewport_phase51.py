"""
tests/test_viewport_phase51.py

Comprehensive Test Suite for Phase 51 Detailing & Viewport Parity:
1. Subsea Pipeline In-Line Tee (ILT) & Valve Skid (Tekla Component 1063 / Ctrl+Alt+7)
2. Offshore Workover Rig Cantilever Skid Substructure (Tekla Macro S54 / Ctrl+Alt+8)
3. Marine Floating Breakwater Wave Attenuator Pontoon (Tekla Component 1062 / Ctrl+Alt+9)
4. Offshore Substation Jacket Stabbing Cone & Grout Annulus (Tekla Macro S52 / Ctrl+Alt+0)
"""

import os
import pytest
from PySide6.QtCore import Qt, QPointF
from PySide6.QtGui import QKeyEvent
from PySide6.QtWidgets import QApplication

from core.connection_solver import TeklaComponentType

from core.subsea_inline_tee_skid_engine import (
    SubseaInLineTeeSkidParameters, SubseaInLineTeeSkidReport,
    SubseaInLineTeeSkidEngine, InLineTeePattern
)
from gui.dialogs.subsea_inline_tee_skid_dialog import (
    SubseaInLineTeeSkidDialog, SubseaInLineTeeSkidPreviewWidget
)

from core.offshore_workover_rig_skid_engine import (
    OffshoreWorkoverRigSkidParameters, OffshoreWorkoverRigSkidReport,
    OffshoreWorkoverRigSkidEngine, RigSkidDriveType
)
from gui.dialogs.offshore_workover_rig_skid_dialog import (
    OffshoreWorkoverRigSkidDialog, OffshoreWorkoverRigSkidPreviewWidget
)

from core.floating_breakwater_attenuator_engine import (
    FloatingBreakwaterAttenuatorParameters, FloatingBreakwaterAttenuatorReport,
    FloatingBreakwaterAttenuatorEngine, BreakwaterHullType
)
from gui.dialogs.floating_breakwater_attenuator_dialog import (
    FloatingBreakwaterAttenuatorDialog, FloatingBreakwaterAttenuatorPreviewWidget
)

from core.offshore_substation_stabbing_cone_engine import (
    OffshoreSubstationStabbingConeParameters, OffshoreSubstationStabbingConeReport,
    OffshoreSubstationStabbingConeEngine, StabbingConeArrangement
)
from gui.dialogs.offshore_substation_stabbing_cone_dialog import (
    OffshoreSubstationStabbingConeDialog, OffshoreSubstationStabbingConePreviewWidget
)

from gui.viewport_3d import Viewport3D
from gui.main_window import MainWindow
from gui.components_catalog_dock import ComponentsCatalogDock


@pytest.fixture(scope="module")
def qapp():
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    yield app


# ==============================================================================
# 1. SUBSEA IN-LINE TEE (ILT) SKID ENGINE (1063)
# ==============================================================================

def test_subsea_inline_tee_skid_engine():
    """Verifies Component 1063 Subsea In-Line Tee Skid mechanics and 3D CAD element generation."""
    assert TeklaComponentType.SUBSEA_INLINE_TEE_SKID_1063 == 1063

    params = SubseaInLineTeeSkidParameters(
        tee_pattern=InLineTeePattern.VERTICAL_BRANCH_VALVE,
        skid_length_mm=7200.0,
        skid_width_mm=4500.0,
        skirt_depth_mm=400.0,
        skirt_thk_mm=12.0,
        mainline_od_mm=609.6,
        mainline_wt_mm=25.4,
        branch_od_mm=323.9,
        branch_wt_mm=18.0,
        design_pressure_mpa=25.0,
        valve_actuator_torque_knm=35.0,
        pipeline_thermal_thrust_kn=450.0,
    )

    engine = SubseaInLineTeeSkidEngine(params)
    report = engine.calculate()

    assert isinstance(report, SubseaInLineTeeSkidReport)
    assert report.mainline_hoop_stress_mpa > 0.0
    assert report.mudmat_sliding_resistance_kn > 0.0
    assert report.mudmat_bearing_pressure_kpa > 0.0
    assert report.valve_yoke_stress_mpa > 0.0
    assert report.status == "PASS"
    assert report.overall_utilization <= 1.0

    # 3D CAD Elements Verification (>= 10 solid elements)
    elements = engine.generate_cad_elements((0.0, 0.0, 0.0), params)
    assert len(elements) >= 10
    names = [el.get("name", "") for el in elements]
    assert any("Mudmat" in n for n in names)
    assert any("Mainline Pipe" in n for n in names)
    assert any("Tee" in n or "Split-Sleeve" in n for n in names)
    assert any("Valve" in n or "Actuator" in n for n in names)
    assert any("ROV" in n for n in names)
    assert any("Porch" in n or "Collet" in n for n in names)
    assert any("Crash" in n for n in names)


# ==============================================================================
# 2. OFFSHORE WORKOVER RIG SKID ENGINE (S54)
# ==============================================================================

def test_offshore_workover_rig_skid_engine():
    """Verifies Macro S54 Offshore Workover Rig Cantilever Skid mechanics and 3D CAD element generation."""
    assert TeklaComponentType.OFFSHORE_WORKOVER_RIG_SKID_S54 == 54

    params = OffshoreWorkoverRigSkidParameters(
        skid_drive_type=RigSkidDriveType.HYDRAULIC_PUSH_PULL_CYLINDER,
        cantilever_outreach_mm=14000.0,
        cantilever_width_mm=1200.0,
        cantilever_depth_mm=2400.0,
        cantilever_plate_thk_mm=45.0,
        skid_beam_centers_mm=7500.0,
        gripper_jacking_force_kn=1200.0,
        claw_clamp_down_force_kn=2800.0,
        roller_shoe_dia_mm=650.0,
        storm_locking_pin_dia_mm=180.0,
    )

    engine = OffshoreWorkoverRigSkidEngine(params)
    report = engine.calculate()

    assert isinstance(report, OffshoreWorkoverRigSkidReport)
    assert report.cantilever_bending_moment_knm > 0.0
    assert report.cantilever_shear_force_kn > 0.0
    assert report.gripper_slip_capacity_kn > 0.0
    assert report.roller_contact_stress_mpa > 0.0
    assert report.storm_pin_shear_stress_mpa > 0.0
    assert report.status == "PASS"
    assert report.overall_utilization <= 1.0

    # 3D CAD Elements Verification (>= 10 solid elements)
    elements = engine.generate_cad_elements((0.0, 0.0, 0.0), params)
    assert len(elements) >= 10
    names = [el.get("name", "") for el in elements]
    assert any("Girder" in n for n in names)
    assert any("Spreader" in n for n in names)
    assert any("Gripper" in n for n in names)
    assert any("Claw" in n or "Clamp" in n for n in names)
    assert any("Roller" in n for n in names)
    assert any("Storm" in n or "Locking Pin" in n for n in names)
    assert any("Mast Footing" in n or "Pivot" in n for n in names)


# ==============================================================================
# 3. MARINE FLOATING BREAKWATER ATTENUATOR ENGINE (1062)
# ==============================================================================

def test_floating_breakwater_attenuator_engine():
    """Verifies Component 1062 Floating Breakwater Wave Attenuator mechanics and 3D CAD element generation."""
    assert TeklaComponentType.FLOATING_BREAKWATER_ATTENUATOR_1062 == 1062

    params = FloatingBreakwaterAttenuatorParameters(
        hull_type=BreakwaterHullType.CATAMARAN_TWIN_KEEL,
        module_length_mm=30000.0,
        module_width_mm=8000.0,
        module_height_mm=4000.0,
        wall_thickness_mm=250.0,
        keel_skirt_depth_mm=1200.0,
        freeboard_mm=1500.0,
        tendon_rod_dia_mm=65.0,
        tendon_rod_count=4,
        incident_wave_height_m=3.5,
        incident_wave_period_s=6.2,
    )

    engine = FloatingBreakwaterAttenuatorEngine(params)
    report = engine.calculate()

    assert isinstance(report, FloatingBreakwaterAttenuatorReport)
    assert report.wave_transmission_coeff <= 0.45
    assert report.buoyancy_reserve_factor >= 1.5
    assert report.longitudinal_bending_moment_knm > 0.0
    assert report.tendon_tensile_stress_mpa > 0.0
    assert report.bumper_compression_stress_mpa > 0.0
    assert report.status == "PASS"
    assert report.overall_utilization <= 1.0

    # 3D CAD Elements Verification (>= 10 solid elements)
    elements = engine.generate_cad_elements((0.0, 0.0, 0.0), params)
    assert len(elements) >= 10
    names = [el.get("name", "") for el in elements]
    assert any("Pontoon" in n for n in names)
    assert any("EPS" in n or "Buoyancy" in n for n in names)
    assert any("Bumper" in n for n in names)
    assert any("Tendon" in n or "Coupler" in n for n in names)
    assert any("Hawse" in n or "Mooring" in n for n in names)
    assert any("Keel" in n or "Skirt" in n for n in names)
    assert any("Walkway" in n or "Deck" in n for n in names)


# ==============================================================================
# 4. OFFSHORE SUBSTATION STABBING CONE ENGINE (S52)
# ==============================================================================

def test_offshore_substation_stabbing_cone_engine():
    """Verifies Macro S52 Offshore Substation Stabbing Cone mechanics and 3D CAD element generation."""
    assert TeklaComponentType.OFFSHORE_SUBSTATION_STABBING_CONE_S52 == 52

    params = OffshoreSubstationStabbingConeParameters(
        arrangement=StabbingConeArrangement.INVERTED_MALE_PIN_JACKET,
        cone_top_od_mm=2200.0,
        cone_bottom_od_mm=2800.0,
        cone_height_mm=2500.0,
        cone_wall_thk_mm=60.0,
        stabbing_pin_dia_mm=900.0,
        stabbing_pin_length_mm=2200.0,
        socket_barrel_od_mm=2400.0,
        grout_annulus_thk_mm=65.0,
        grout_fck_mpa=130.0,
        grout_length_mm=3200.0,
        leveling_jack_capacity_kn=8000.0,
    )

    engine = OffshoreSubstationStabbingConeEngine(params)
    report = engine.calculate()

    assert isinstance(report, OffshoreSubstationStabbingConeReport)
    assert report.cone_von_mises_stress_mpa > 0.0
    assert report.stabbing_pin_bending_stress_mpa > 0.0
    assert report.grout_bond_shear_stress_mpa > 0.0
    assert report.shear_key_bearing_stress_mpa > 0.0
    assert report.status == "PASS"
    assert report.overall_utilization <= 1.0

    # 3D CAD Elements Verification (>= 10 solid elements)
    elements = engine.generate_cad_elements((0.0, 0.0, 0.0), params)
    assert len(elements) >= 10
    names = [el.get("name", "") for el in elements]
    assert any("Cone" in n for n in names)
    assert any("Stabbing" in n or "Guide Pin" in n for n in names)
    assert any("Shock Ring" in n or "Pad" in n or "Shock" in n for n in names)
    assert any("Grout" in n for n in names)
    assert any("Shear Key" in n for n in names)
    assert any("Barrel" in n or "Socket" in n for n in names)
    assert any("Diaphragm" in n for n in names)


# ==============================================================================
# 5. SUBSEA IN-LINE TEE SKID DIALOG
# ==============================================================================

def test_subsea_inline_tee_skid_dialog(qapp):
    """Verifies SubseaInLineTeeSkidDialog tabs, inputs, preview rendering and signals."""
    dlg = SubseaInLineTeeSkidDialog()
    assert dlg.tabs.count() >= 3

    # Preview canvas
    preview = dlg.preview_widget
    assert isinstance(preview, SubseaInLineTeeSkidPreviewWidget)
    preview.repaint()

    # Signals
    emitted = []
    dlg.inline_tee_applied.connect(lambda p: emitted.append("inline_tee_applied"))
    dlg.ilt_applied.connect(lambda p: emitted.append("ilt_applied"))
    dlg.applied.connect(lambda p: emitted.append("applied"))
    dlg.create_elements_requested.connect(lambda p: emitted.append("create_elements_requested"))

    dlg._apply()
    assert "inline_tee_applied" in emitted
    assert "ilt_applied" in emitted
    assert "applied" in emitted

    dlg._create_3d()
    assert "create_elements_requested" in emitted
    dlg.close()


# ==============================================================================
# 6. OFFSHORE WORKOVER RIG SKID DIALOG
# ==============================================================================

def test_offshore_workover_rig_skid_dialog(qapp):
    """Verifies OffshoreWorkoverRigSkidDialog tabs, inputs, preview rendering and signals."""
    dlg = OffshoreWorkoverRigSkidDialog()
    assert dlg.tabs.count() >= 3

    # Preview canvas
    preview = dlg.preview_widget
    assert isinstance(preview, OffshoreWorkoverRigSkidPreviewWidget)
    preview.repaint()

    # Signals
    emitted = []
    dlg.rig_skid_applied.connect(lambda p: emitted.append("rig_skid_applied"))
    dlg.applied.connect(lambda p: emitted.append("applied"))
    dlg.create_elements_requested.connect(lambda p: emitted.append("create_elements_requested"))

    dlg._apply()
    assert "rig_skid_applied" in emitted
    assert "applied" in emitted

    dlg._create_3d()
    assert "create_elements_requested" in emitted
    dlg.close()


# ==============================================================================
# 7. FLOATING BREAKWATER ATTENUATOR DIALOG
# ==============================================================================

def test_floating_breakwater_attenuator_dialog(qapp):
    """Verifies FloatingBreakwaterAttenuatorDialog tabs, inputs, preview rendering and signals."""
    dlg = FloatingBreakwaterAttenuatorDialog()
    assert dlg.tabs.count() >= 3

    # Preview canvas
    preview = dlg.preview_widget
    assert isinstance(preview, FloatingBreakwaterAttenuatorPreviewWidget)
    preview.repaint()

    # Signals
    emitted = []
    dlg.breakwater_applied.connect(lambda p: emitted.append("breakwater_applied"))
    dlg.applied.connect(lambda p: emitted.append("applied"))
    dlg.create_elements_requested.connect(lambda p: emitted.append("create_elements_requested"))

    dlg._apply()
    assert "breakwater_applied" in emitted
    assert "applied" in emitted

    dlg._create_3d()
    assert "create_elements_requested" in emitted
    dlg.close()


# ==============================================================================
# 8. OFFSHORE SUBSTATION STABBING CONE DIALOG
# ==============================================================================

def test_offshore_substation_stabbing_cone_dialog(qapp):
    """Verifies OffshoreSubstationStabbingConeDialog tabs, inputs, preview rendering and signals."""
    dlg = OffshoreSubstationStabbingConeDialog()
    assert dlg.tabs.count() >= 3

    # Preview canvas
    preview = dlg.preview_widget
    assert isinstance(preview, OffshoreSubstationStabbingConePreviewWidget)
    preview.repaint()

    # Signals
    emitted = []
    dlg.stabbing_cone_applied.connect(lambda p: emitted.append("stabbing_cone_applied"))
    dlg.applied.connect(lambda p: emitted.append("applied"))
    dlg.create_elements_requested.connect(lambda p: emitted.append("create_elements_requested"))

    dlg._apply()
    assert "stabbing_cone_applied" in emitted
    assert "applied" in emitted

    dlg._create_3d()
    assert "create_elements_requested" in emitted
    dlg.close()


# ==============================================================================
# 9. VIEWPORT SHORTCUTS & ACTIONS VERIFICATION
# ==============================================================================

def test_viewport_shortcuts_and_actions_phase51(qapp):
    """Verifies keyboard shortcuts (Ctrl+Alt+7, Ctrl+Alt+8, Ctrl+Alt+9, Ctrl+Alt+0) and dialog openers in Viewport3D."""
    viewport = Viewport3D()

    # 1. Dialog Opener Invocations
    dlg1 = viewport.open_subsea_inline_tee_skid_dialog()
    assert isinstance(dlg1, SubseaInLineTeeSkidDialog)
    assert hasattr(viewport, "_last_subsea_inline_tee_skid_dlg")

    dlg2 = viewport.open_offshore_workover_rig_skid_dialog()
    assert isinstance(dlg2, OffshoreWorkoverRigSkidDialog)
    assert hasattr(viewport, "_last_offshore_workover_rig_skid_dlg")

    dlg3 = viewport.open_floating_breakwater_attenuator_dialog()
    assert isinstance(dlg3, FloatingBreakwaterAttenuatorDialog)
    assert hasattr(viewport, "_last_floating_breakwater_attenuator_dlg")

    dlg4 = viewport.open_offshore_substation_stabbing_cone_dialog()
    assert isinstance(dlg4, OffshoreSubstationStabbingConeDialog)
    assert hasattr(viewport, "_last_offshore_substation_stabbing_cone_dlg")

    # 2. KeyPressEvent: Ctrl+Alt+7 (Subsea In-Line Tee Skid 1063)
    viewport._last_subsea_inline_tee_skid_dlg = None
    event1 = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_7, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier)
    viewport.keyPressEvent(event1)
    assert viewport._last_subsea_inline_tee_skid_dlg is not None

    # 3. KeyPressEvent: Ctrl+Alt+8 (Offshore Workover Rig Skid S54)
    viewport._last_offshore_workover_rig_skid_dlg = None
    event2 = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_8, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier)
    viewport.keyPressEvent(event2)
    assert viewport._last_offshore_workover_rig_skid_dlg is not None

    # 4. KeyPressEvent: Ctrl+Alt+9 (Floating Breakwater Attenuator 1062)
    viewport._last_floating_breakwater_attenuator_dlg = None
    event3 = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_9, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier)
    viewport.keyPressEvent(event3)
    assert viewport._last_floating_breakwater_attenuator_dlg is not None

    # 5. KeyPressEvent: Ctrl+Alt+0 (Offshore Substation Stabbing Cone S52)
    viewport._last_offshore_substation_stabbing_cone_dlg = None
    event4 = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_0, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier)
    viewport.keyPressEvent(event4)
    assert viewport._last_offshore_substation_stabbing_cone_dlg is not None

    # 6. Context Menu Actions
    menu = viewport.show_context_menu(QPointF(0, 0), exec_menu=False)
    actions = [a.text() for a in menu.actions() if a.text()]
    assert any("Subsea In-Line Tee Skid" in a and "Ctrl+Alt+7" in a for a in actions)
    assert any("Offshore Workover Rig Skid" in a and "Ctrl+Alt+8" in a for a in actions)
    assert any("Floating Breakwater Attenuator" in a and "Ctrl+Alt+9" in a for a in actions)
    assert any("Offshore Substation Stabbing Cone" in a and "Ctrl+Alt+0" in a for a in actions)


# ==============================================================================
# 10. MAIN WINDOW RIBBON, DISPATCHER & CATALOG DOCK VERIFICATION
# ==============================================================================

def test_main_window_ribbon_and_catalog_phase51(qapp):
    """Verifies MainWindow Ribbon buttons, macro clean dispatcher, keywords, and ComponentsCatalogDock."""
    main_win = MainWindow()

    # 1. Macro clean dispatcher: "1063"
    main_win.viewport._last_subsea_inline_tee_skid_dlg = None
    main_win._on_catalog_component_selected("1063")
    assert main_win.viewport._last_subsea_inline_tee_skid_dlg is not None

    # 2. Macro clean dispatcher: "54" / "s54"
    main_win.viewport._last_offshore_workover_rig_skid_dlg = None
    main_win._on_catalog_component_selected("s54")
    assert main_win.viewport._last_offshore_workover_rig_skid_dlg is not None

    # 3. Macro clean dispatcher: "1062"
    main_win.viewport._last_floating_breakwater_attenuator_dlg = None
    main_win._on_catalog_component_selected("1062")
    assert main_win.viewport._last_floating_breakwater_attenuator_dlg is not None

    # 4. Macro clean dispatcher: "52" / "s52"
    main_win.viewport._last_offshore_substation_stabbing_cone_dlg = None
    main_win._on_catalog_component_selected("s52")
    assert main_win.viewport._last_offshore_substation_stabbing_cone_dlg is not None

    # 5. Fallback keyword matching
    main_win.viewport._last_subsea_inline_tee_skid_dlg = None
    main_win._on_catalog_component_selected({"name": "Subsea in-line tee (ILT) skid & valve yoke (1063)", "category": "Steel-Specialized"})
    assert main_win.viewport._last_subsea_inline_tee_skid_dlg is not None

    main_win.viewport._last_offshore_workover_rig_skid_dlg = None
    main_win._on_catalog_component_selected({"name": "Offshore workover rig cantilever skid substructure (S54)", "category": "Steel-Specialized"})
    assert main_win.viewport._last_offshore_workover_rig_skid_dlg is not None

    main_win.viewport._last_floating_breakwater_attenuator_dlg = None
    main_win._on_catalog_component_selected({"name": "Marine floating breakwater wave attenuator pontoon (1062)", "category": "Steel-Specialized"})
    assert main_win.viewport._last_floating_breakwater_attenuator_dlg is not None

    main_win.viewport._last_offshore_substation_stabbing_cone_dlg = None
    main_win._on_catalog_component_selected({"name": "Offshore substation jacket stabbing cone & grout annulus (S52)", "category": "Steel-Specialized"})
    assert main_win.viewport._last_offshore_substation_stabbing_cone_dlg is not None

    # 6. Components Catalog Dock Tree Items
    dock = ComponentsCatalogDock()
    found_1063 = False
    found_s54 = False
    found_1062 = False
    found_s52 = False

    for i in range(dock.tree.topLevelItemCount()):
        top_item = dock.tree.topLevelItem(i)
        for j in range(top_item.childCount()):
            child = top_item.child(j)
            name_txt = child.text(0)
            if "1063" in name_txt or "in-line tee" in name_txt.lower():
                found_1063 = True
            if "S54" in name_txt or "workover" in name_txt.lower():
                found_s54 = True
            if "1062" in name_txt or "breakwater" in name_txt.lower():
                found_1062 = True
            if "S52" in name_txt or "stabbing cone" in name_txt.lower():
                found_s52 = True

    assert found_1063, "1063 Subsea In-Line Tee Skid not found in catalog dock"
    assert found_s54, "S54 Offshore Workover Rig Skid not found in catalog dock"
    assert found_1062, "1062 Floating Breakwater Attenuator not found in catalog dock"
    assert found_s52, "S52 Offshore Substation Stabbing Cone not found in catalog dock"

    main_win.close()
