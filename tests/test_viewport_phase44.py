"""
tests/test_viewport_phase44.py

Comprehensive Test Suite for Phase 44 Detailing & Viewport Parity:
1. Offshore Jacket Launch Leg Runners & Barge Rocker Skidways (Tekla Macro S68 / DNV-ST-N001 / Alt+Shift+Q)
2. Subsea Pipeline Crossing Bridge Sleeper & Separation Mattress (Tekla Component 1073 / DNV-ST-F101 / Alt+Shift+Z)
3. Offshore Mooring Chain Fairlead & Swivel Sheave Foundation (Tekla Component 1074 / API RP 2SK / Alt+Shift+1)
4. Tension Leg Platform (TLP) Tendon Porch & Top Tie-Off Connector (Tekla Component 1075 / API RP 2T / Alt+Shift+2)
"""

import os
import pytest
from PySide6.QtCore import Qt, QPointF
from PySide6.QtGui import QKeyEvent, QAction
from PySide6.QtWidgets import QApplication

from core.connection_solver import TeklaComponentType

from core.offshore_launch_runner_engine import (
    OffshoreLaunchRunnerParameters, OffshoreLaunchRunnerDesignReport,
    OffshoreLaunchRunnerEngine, RunnerSectionType, ShoeCushionMaterial
)
from gui.dialogs.offshore_launch_runner_dialog import (
    OffshoreLaunchRunnerDialog, OffshoreLaunchRunnerPreviewWidget
)

from core.subsea_crossing_sleeper_engine import (
    SubseaCrossingSleeperParameters, SubseaCrossingSleeperDesignReport,
    SubseaCrossingSleeperEngine, SleeperMaterialType, SeparationCushionType
)
from gui.dialogs.subsea_crossing_sleeper_dialog import (
    SubseaCrossingSleeperDialog, SubseaCrossingSleeperPreviewWidget
)

from core.mooring_chain_fairlead_engine import (
    MooringChainFairleadParameters, MooringChainFairleadDesignReport,
    MooringChainFairleadEngine, FairleadWheelType, HullMountType
)
from gui.dialogs.mooring_chain_fairlead_dialog import (
    MooringChainFairleadDialog, MooringChainFairleadPreviewWidget
)

from core.tlp_tendon_porch_engine import (
    TlpTendonPorchParameters, TlpTendonPorchDesignReport,
    TlpTendonPorchEngine, TendonConnectorType, FlexJointType
)
from gui.dialogs.tlp_tendon_porch_dialog import (
    TlpTendonPorchDialog, TlpTendonPorchPreviewWidget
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
# 1. OFFSHORE JACKET LAUNCH RUNNERS & SKIDWAYS (MACRO S68 / DNV-ST-N001)
# ==============================================================================

def test_offshore_launch_runner_mechanics(qapp):
    """Verifies Macro S68 Offshore Launch Runner DNV-ST-N001 / API RP 2A engineering calculations & 3D geometry."""
    assert TeklaComponentType.OFFSHORE_LAUNCH_RUNNER_S68 == 68

    params = OffshoreLaunchRunnerParameters(
        jacket_launch_mass_tonnes=12500.0,
        jacket_leg_outer_dia_mm=2400.0,
        jacket_leg_wall_thk_mm=65.0,
        wrapper_plate_thk_mm=35.0,
        wrapper_arc_angle_deg=180.0,
        runner_type=RunnerSectionType.BOX_GIRDER_RUNNER,
        runner_width_mm=1400.0,
        runner_depth_mm=900.0,
        runner_web_thk_mm=30.0,
        runner_flange_thk_mm=40.0,
        runner_segment_length_m=24.0,
        diaphragm_spacing_m=1.5,
        cushion_material=ShoeCushionMaterial.AZOBE_HARDWOOD_TIMBER,
        cushion_thk_mm=100.0,
        barge_tilt_angle_deg=8.5,
        rocker_beam_length_m=12.0,
        launch_daf=1.20,
        skew_load_factor=1.15,
        longitudinal_accel_g=0.25,
        steel_grade="S355ML / Offshore Structural",
        yield_strength_mpa=355.0
    )

    report = OffshoreLaunchRunnerEngine.calculate_design(params)
    assert isinstance(report, OffshoreLaunchRunnerDesignReport)
    assert report.tilt_off_rocker_reaction_kn > 0.0
    assert report.rocker_contact_pressure_mpa > 0.0
    assert report.cushion_bearing_utilization < 1.0
    assert report.wrapper_shear_utilization < 1.0
    assert report.runner_web_utilization < 1.0
    assert report.shear_key_utilization < 1.0
    assert report.adequacy == "ADEQUATE"

    # Element generation
    elements = OffshoreLaunchRunnerEngine.generate_launch_runner_elements((0.0, 0.0, 0.0), params)
    assert len(elements) >= 12
    names = [el.get("name", "") for el in elements]
    assert any("LAUNCH_LEG" in n for n in names)
    assert any("WRAPPER" in n for n in names)
    assert any("RUNNER" in n for n in names)
    assert any("SHOE" in n or "TIMBER" in n for n in names)
    assert any("ROCKER" in n for n in names)


def test_offshore_launch_runner_dialog_and_shortcuts(qapp):
    """Verifies Launch Runner dialog interaction, preview canvas, and Viewport3D Alt+Shift+Q shortcut."""
    dlg = OffshoreLaunchRunnerDialog()
    assert "Launch Runners" in dlg.windowTitle() and "S68" in dlg.windowTitle()
    assert dlg.preview_widget is not None

    # Paint event simulation
    dlg.preview_widget.resize(600, 350)
    dlg.preview_widget.update()
    dlg.preview_widget.repaint()

    # Parameter modification & recalculation
    dlg.spin_mass.setValue(13500.0)
    dlg.spin_leg_dia.setValue(2500.0)
    dlg.spin_run_w.setValue(1500.0)
    dlg._on_param_change()
    assert dlg.params.jacket_launch_mass_tonnes == 13500.0
    assert dlg.params.jacket_leg_outer_dia_mm == 2500.0
    assert dlg.params.runner_width_mm == 1500.0

    # Apply emission test
    emitted = []
    dlg.applied.connect(lambda data: emitted.append(data))
    dlg._on_apply_clicked()
    assert len(emitted) == 1
    assert emitted[0].jacket_launch_mass_tonnes == 13500.0

    # Viewport3D dialog opener
    vp = Viewport3D()
    opened_dlg = vp.open_offshore_launch_runner_dialog({"jacket_launch_mass_tonnes": 14000.0, "jacket_leg_outer_dia_mm": 2600.0})
    assert opened_dlg is not None
    assert getattr(vp, "_last_offshore_launch_runner_dlg", None) is opened_dlg
    assert opened_dlg.params.jacket_launch_mass_tonnes == 14000.0

    # Alt+Shift+Q shortcut
    vp._last_offshore_launch_runner_dlg = None
    key_event = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_Q, Qt.KeyboardModifier.AltModifier | Qt.KeyboardModifier.ShiftModifier)
    vp.keyPressEvent(key_event)
    assert getattr(vp, "_last_offshore_launch_runner_dlg", None) is not None


# ==============================================================================
# 2. SUBSEA PIPELINE CROSSING SLEEPER (COMPONENT 1073 / DNV-ST-F101)
# ==============================================================================

def test_subsea_crossing_sleeper_mechanics(qapp):
    """Verifies Component 1073 Crossing Sleeper DNV-ST-F101 / ISO 13628 engineering calculations & 3D geometry."""
    assert TeklaComponentType.SUBSEA_CROSSING_SLEEPER_1073 == 1073

    params = SubseaCrossingSleeperParameters(
        sleeper_material=SleeperMaterialType.REINFORCED_CONCRETE,
        cushion_type=SeparationCushionType.POLYURETHANE_SADDLE,
        clear_span_length_m=4.5,
        bridge_total_length_m=12.0,
        bridge_width_m=4.0,
        bridge_height_m=2.4,
        existing_pipe_od_mm=610.0,
        crossing_pipe_od_mm=406.4,
        vertical_separation_clearance_mm=500.0,
        crossing_pipe_vertical_load_kn=380.0,
        mudmat_skirt_depth_mm=350.0,
        seabed_undrained_shear_su_kpa=18.0,
        seabed_allowable_bearing_kpa=65.0,
        cross_current_speed_m_s=1.2,
        dry_mass_tonnes=75.0,
        concrete_fck_mpa=45.0,
        steel_grade="S355ML / Subsea Structural",
        yield_strength_mpa=355.0
    )

    report = SubseaCrossingSleeperEngine.calculate_design(params)
    assert isinstance(report, SubseaCrossingSleeperDesignReport)
    assert report.total_vertical_load_kn > 0.0
    assert report.applied_soil_bearing_kpa > 0.0
    assert report.soil_bearing_utilization < 1.0
    assert report.actual_clearance_gap_mm >= report.min_required_clearance_mm
    assert report.clearance_status in ("ADEQUATE", "COMPLIANT (>= 300 mm)")
    assert report.bridge_flexure_utilization < 1.0
    assert report.sliding_factor_of_safety >= 1.5
    assert report.adequacy == "ADEQUATE"

    # Element generation
    elements = SubseaCrossingSleeperEngine.generate_crossing_sleeper_elements((0.0, 0.0, 0.0), params)
    assert len(elements) >= 10
    names = [el.get("name", "") for el in elements]
    assert any("BRIDGE" in n or "ABUTMENT" in n for n in names)
    assert any("SKIRT" in n or "MATTRESS" in n or "MUDMAT" in n for n in names)
    assert any("SADDLE" in n for n in names)
    assert any("HORN" in n for n in names)
    assert any("PIPE" in n for n in names)


def test_subsea_crossing_sleeper_dialog_and_shortcuts(qapp):
    """Verifies Crossing Sleeper dialog interaction, preview canvas, and Viewport3D Alt+Shift+Z shortcut."""
    dlg = SubseaCrossingSleeperDialog()
    assert dlg.windowTitle() == "Subsea Pipeline Crossing Bridge Sleeper & Mattress (1073)"
    assert dlg.preview_widget is not None

    # Paint event simulation
    dlg.preview_widget.resize(600, 350)
    dlg.preview_widget.update()
    dlg.preview_widget.repaint()

    # Parameter modification & recalculation
    dlg.spin_span.setValue(5.0)
    dlg.spin_gap.setValue(550.0)
    dlg.spin_load.setValue(420.0)
    dlg._on_param_change()
    assert dlg.params.clear_span_length_m == 5.0
    assert dlg.params.vertical_separation_clearance_mm == 550.0
    assert dlg.params.crossing_pipe_vertical_load_kn == 420.0

    # Apply emission test
    emitted = []
    dlg.applied.connect(lambda data: emitted.append(data))
    dlg._on_apply_clicked()
    assert len(emitted) == 1
    assert emitted[0].clear_span_length_m == 5.0

    # Viewport3D dialog opener
    vp = Viewport3D()
    opened_dlg = vp.open_subsea_crossing_sleeper_dialog({"clear_span_length_m": 5.2, "vertical_separation_clearance_mm": 520.0})
    assert opened_dlg is not None
    assert getattr(vp, "_last_subsea_crossing_sleeper_dlg", None) is opened_dlg
    assert opened_dlg.params.clear_span_length_m == 5.2

    # Alt+Shift+Z shortcut
    vp._last_subsea_crossing_sleeper_dlg = None
    key_event = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_Z, Qt.KeyboardModifier.AltModifier | Qt.KeyboardModifier.ShiftModifier)
    vp.keyPressEvent(key_event)
    assert getattr(vp, "_last_subsea_crossing_sleeper_dlg", None) is not None


# ==============================================================================
# 3. OFFSHORE MOORING CHAIN FAIRLEAD (COMPONENT 1074 / API RP 2SK)
# ==============================================================================

def test_mooring_chain_fairlead_mechanics(qapp):
    """Verifies Component 1074 Mooring Chain Fairlead API RP 2SK / DNVGL-OS-E301 engineering calculations & 3D geometry."""
    assert TeklaComponentType.MOORING_CHAIN_FAIRLEAD_1074 == 1074

    params = MooringChainFairleadParameters(
        wheel_type=FairleadWheelType.POCKET_WILDCAT_CHAIN,
        mount_type=HullMountType.PONTOON_CORNER_SPONSON,
        chain_nominal_dia_mm=142.0,
        design_breaking_load_mbl_kn=14850.0,
        chain_declination_deg=45.0,
        horizontal_swivel_angle_deg=65.0,
        trunnion_pin_dia_mm=240.0,
        trunnion_pin_yield_mpa=780.0,
        housing_cheek_thk_mm=85.0,
        wildcat_pitch_dia_mm=1200.0,
        sponson_cantilever_m=2.4,
        sponson_width_m=2.8,
        sponson_depth_m=2.2,
        hull_insert_plate_thk_mm=55.0,
        sponson_flange_thk_mm=45.0,
        sponson_web_thk_mm=30.0,
        steel_grade="S355ML / S460ML Offshore",
        yield_strength_mpa=355.0
    )

    report = MooringChainFairleadEngine.calculate_design(params)
    assert isinstance(report, MooringChainFairleadDesignReport)
    assert report.extreme_design_tension_kn > 0.0
    assert report.trunnion_pin_shear_utilization < 1.0
    assert report.cheek_bearing_utilization < 1.0
    assert report.sponson_bending_utilization < 1.0
    assert report.hull_punching_shear_utilization < 1.0
    assert report.adequacy == "ADEQUATE"

    # Element generation
    elements = MooringChainFairleadEngine.generate_fairlead_elements((0.0, 0.0, 0.0), params)
    assert len(elements) >= 10
    names = [el.get("name", "") for el in elements]
    assert any("SPONSON" in n for n in names)
    assert any("HOUSING" in n or "YOKE" in n for n in names)
    assert any("PIN" in n for n in names)
    assert any("WILDCAT" in n or "SHEAVE" in n for n in names)
    assert any("CHAIN" in n for n in names)


def test_mooring_chain_fairlead_dialog_and_shortcuts(qapp):
    """Verifies Mooring Chain Fairlead dialog interaction, preview canvas, and Viewport3D Alt+Shift+1 shortcut."""
    dlg = MooringChainFairleadDialog()
    assert dlg.windowTitle() == "Offshore Mooring Chain Fairlead & Swivel Sheave (1074)"
    assert dlg.preview_widget is not None

    # Paint event simulation
    dlg.preview_widget.resize(600, 350)
    dlg.preview_widget.update()
    dlg.preview_widget.repaint()

    # Parameter modification & recalculation
    dlg.spin_chain_d.setValue(150.0)
    dlg.spin_mbl.setValue(16000.0)
    dlg.spin_cant_l.setValue(2.6)
    dlg._on_param_change()
    assert dlg.params.chain_nominal_dia_mm == 150.0
    assert dlg.params.design_breaking_load_mbl_kn == 16000.0
    assert dlg.params.sponson_cantilever_m == 2.6

    # Apply emission test
    emitted = []
    dlg.applied.connect(lambda data: emitted.append(data))
    dlg._on_apply_clicked()
    assert len(emitted) == 1
    assert emitted[0].chain_nominal_dia_mm == 150.0

    # Viewport3D dialog opener
    vp = Viewport3D()
    opened_dlg = vp.open_mooring_chain_fairlead_dialog({"chain_nominal_dia_mm": 152.0, "design_breaking_load_mbl_kn": 16500.0})
    assert opened_dlg is not None
    assert getattr(vp, "_last_mooring_chain_fairlead_dlg", None) is opened_dlg
    assert opened_dlg.params.chain_nominal_dia_mm == 152.0

    # Alt+Shift+1 shortcut
    vp._last_mooring_chain_fairlead_dlg = None
    key_event = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_1, Qt.KeyboardModifier.AltModifier | Qt.KeyboardModifier.ShiftModifier)
    vp.keyPressEvent(key_event)
    assert getattr(vp, "_last_mooring_chain_fairlead_dlg", None) is not None


# ==============================================================================
# 4. TLP TENDON PORCH & CONNECTOR (COMPONENT 1075 / API RP 2T)
# ==============================================================================

def test_tlp_tendon_porch_mechanics(qapp):
    """Verifies Component 1075 TLP Tendon Porch API RP 2T / DNVGL-RP-0043 engineering calculations & 3D geometry."""
    assert TeklaComponentType.TLP_TENDON_PORCH_1075 == 1075

    params = TlpTendonPorchParameters(
        connector_type=TendonConnectorType.SPLIT_COLLET_LOCKDOWN,
        flex_joint_type=FlexJointType.SPHERICAL_ELASTOMERIC_FLEX,
        tendon_pipe_outer_dia_mm=812.8,
        tendon_pipe_wall_thk_mm=38.1,
        water_depth_m=1200.0,
        extreme_maximum_tension_kn=24500.0,
        minimum_pretension_kn=8500.0,
        flex_joint_rotation_angle_deg=3.5,
        porch_cantilever_m=2.6,
        porch_shelf_width_m=2.8,
        porch_shelf_thk_mm=80.0,
        num_radial_gusset_webs=4,
        radial_gusset_thk_mm=50.0,
        entry_slot_width_mm=950.0,
        flex_bearing_seat_dia_mm=1400.0,
        column_shell_dia_m=18.0,
        column_shell_thk_mm=35.0,
        column_wrapper_thk_mm=40.0,
        steel_grade="S460ML / High-Strength Offshore",
        yield_strength_mpa=460.0
    )

    report = TlpTendonPorchEngine.calculate_design(params)
    assert isinstance(report, TlpTendonPorchDesignReport)
    assert report.extreme_tension_kn > 0.0
    assert report.seat_bearing_utilization < 1.0
    assert report.shelf_bending_utilization < 1.0
    assert report.radial_gusset_shear_utilization < 1.0
    assert report.column_punching_utilization < 1.0
    assert report.flex_joint_strain_utilization < 1.0
    assert report.adequacy == "ADEQUATE"

    # Element generation
    elements = TlpTendonPorchEngine.generate_tendon_porch_elements((0.0, 0.0, 0.0), params)
    assert len(elements) >= 10
    names = [el.get("name", "") for el in elements]
    assert any("SHELF" in n for n in names)
    assert any("GUSSET" in n for n in names)
    assert any("WRAPPER" in n for n in names)
    assert any("FLEX_JOINT" in n or "HOUSING" in n or "COLLET" in n for n in names)
    assert any("TENDON" in n for n in names)


def test_tlp_tendon_porch_dialog_and_shortcuts(qapp):
    """Verifies TLP Tendon Porch dialog interaction, preview canvas, and Viewport3D Alt+Shift+2 shortcut."""
    dlg = TlpTendonPorchDialog()
    assert dlg.windowTitle() == "TLP Tendon Porch & Top Tie-Off Connector (1075)"
    assert dlg.preview_widget is not None

    # Paint event simulation
    dlg.preview_widget.resize(600, 350)
    dlg.preview_widget.update()
    dlg.preview_widget.repaint()

    # Parameter modification & recalculation
    dlg.spin_pipe_od.setValue(850.0)
    dlg.spin_tension.setValue(25000.0)
    dlg.spin_cant.setValue(2.8)
    dlg._on_param_change()
    assert dlg.params.tendon_pipe_outer_dia_mm == 850.0
    assert dlg.params.extreme_maximum_tension_kn == 25000.0
    assert dlg.params.porch_cantilever_m == 2.8

    # Apply emission test
    emitted = []
    dlg.applied.connect(lambda data: emitted.append(data))
    dlg._on_apply_clicked()
    assert len(emitted) == 1
    assert emitted[0].tendon_pipe_outer_dia_mm == 850.0

    # Viewport3D dialog opener
    vp = Viewport3D()
    opened_dlg = vp.open_tlp_tendon_porch_dialog({"tendon_pipe_outer_dia_mm": 860.0, "extreme_maximum_tension_kn": 26000.0})
    assert opened_dlg is not None
    assert getattr(vp, "_last_tlp_tendon_porch_dlg", None) is opened_dlg
    assert opened_dlg.params.tendon_pipe_outer_dia_mm == 860.0

    # Alt+Shift+2 shortcut
    vp._last_tlp_tendon_porch_dlg = None
    key_event = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_2, Qt.KeyboardModifier.AltModifier | Qt.KeyboardModifier.ShiftModifier)
    vp.keyPressEvent(key_event)
    assert getattr(vp, "_last_tlp_tendon_porch_dlg", None) is not None


# ==============================================================================
# 5. CONTEXT MENU & SHORTCUT INTEGRATION (PHASE 44)
# ==============================================================================

def test_phase44_context_menu_actions(qapp):
    """Verifies Viewport3D right-click context menu integration for Phase 44 components."""
    vp = Viewport3D()
    menu = vp.show_context_menu(QPointF(100.0, 100.0), exec_menu=False)
    actions = [a.text() for a in menu.actions() if isinstance(a, QAction)]

    assert any("Jacket Launch Runners & Barge Skidways" in a and "S68" in a and "Alt+Shift+Q" in a for a in actions)
    assert any("Subsea Pipeline Crossing Sleeper" in a and "1073" in a and "Alt+Shift+Z" in a for a in actions)
    assert any("Mooring Chain Fairlead & Swivel Sheave" in a and "1074" in a and "Alt+Shift+1" in a for a in actions)
    assert any("TLP Tendon Porch & Top Connector" in a and "1075" in a and "Alt+Shift+2" in a for a in actions)

    # Trigger each action from menu
    for a in menu.actions():
        txt = a.text()
        if "Jacket Launch Runners & Barge Skidways" in txt:
            a.trigger()
            assert getattr(vp, "_last_offshore_launch_runner_dlg", None) is not None
        elif "Subsea Pipeline Crossing Sleeper" in txt:
            a.trigger()
            assert getattr(vp, "_last_subsea_crossing_sleeper_dlg", None) is not None
        elif "Mooring Chain Fairlead & Swivel Sheave" in txt:
            a.trigger()
            assert getattr(vp, "_last_mooring_chain_fairlead_dlg", None) is not None
        elif "TLP Tendon Porch & Top Connector" in txt:
            a.trigger()
            assert getattr(vp, "_last_tlp_tendon_porch_dlg", None) is not None


def test_phase44_main_window_and_catalog_dock(qapp):
    """Verifies MainWindow menus, ribbon buttons, component activation & catalog dock."""
    main_win = MainWindow()

    # 1. Macro S68 Launch Runner
    main_win._on_catalog_component_selected({"name": "Offshore jacket launch leg runner & barge skidways (S68)", "category": "Steel-Specialized"})
    assert getattr(main_win.viewport, "_last_offshore_launch_runner_dlg", None) is not None

    # 2. Component 1073 Crossing Sleeper
    main_win._on_catalog_component_selected({"name": "Subsea pipeline crossing bridge sleeper & mattress (1073)", "category": "Steel-Specialized"})
    assert getattr(main_win.viewport, "_last_subsea_crossing_sleeper_dlg", None) is not None

    # 3. Component 1074 Mooring Fairlead
    main_win._on_catalog_component_selected({"name": "Offshore mooring chain fairlead & swivel sheave (1074)", "category": "Steel-Specialized"})
    assert getattr(main_win.viewport, "_last_mooring_chain_fairlead_dlg", None) is not None

    # 4. Component 1075 TLP Tendon Porch
    main_win._on_catalog_component_selected({"name": "TLP tendon porch & top tie-off connector (1075)", "category": "Steel-Specialized"})
    assert getattr(main_win.viewport, "_last_tlp_tendon_porch_dlg", None) is not None

    # Macro number direct invocation tests
    main_win.viewport._last_offshore_launch_runner_dlg = None
    main_win._on_catalog_component_selected("68")
    assert getattr(main_win.viewport, "_last_offshore_launch_runner_dlg", None) is not None

    main_win.viewport._last_subsea_crossing_sleeper_dlg = None
    main_win._on_catalog_component_selected("1073")
    assert getattr(main_win.viewport, "_last_subsea_crossing_sleeper_dlg", None) is not None

    main_win.viewport._last_mooring_chain_fairlead_dlg = None
    main_win._on_catalog_component_selected("1074")
    assert getattr(main_win.viewport, "_last_mooring_chain_fairlead_dlg", None) is not None

    main_win.viewport._last_tlp_tendon_porch_dlg = None
    main_win._on_catalog_component_selected("1075")
    assert getattr(main_win.viewport, "_last_tlp_tendon_porch_dlg", None) is not None

    # 5. Components Catalog Dock tree verification
    dock = ComponentsCatalogDock()
    found_s68 = False
    found_1073 = False
    found_1074 = False
    found_1075 = False

    for i in range(dock.tree.topLevelItemCount()):
        top_item = dock.tree.topLevelItem(i)
        for j in range(top_item.childCount()):
            child = top_item.child(j)
            name_txt = child.text(0)
            if "S68" in name_txt or "launch runner" in name_txt.lower():
                found_s68 = True
            if "1073" in name_txt or "crossing" in name_txt.lower():
                found_1073 = True
            if "1074" in name_txt or "fairlead" in name_txt.lower():
                found_1074 = True
            if "1075" in name_txt or "tendon" in name_txt.lower() or "tlp" in name_txt.lower():
                found_1075 = True

    assert found_s68, "S68 Launch Runner not found in catalog dock"
    assert found_1073, "1073 Crossing Sleeper not found in catalog dock"
    assert found_1074, "1074 Mooring Fairlead not found in catalog dock"
    assert found_1075, "1075 TLP Tendon Porch not found in catalog dock"

    main_win.close()
