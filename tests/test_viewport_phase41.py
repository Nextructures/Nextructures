"""
tests/test_viewport_phase41.py

Comprehensive Test Suite for Phase 41 Detailing & Viewport Parity:
1. Offshore Heavy Lift Modular Trunnion & Pad-Eye (Tekla Macro S92 / DNV-ST-N001 / ISO 19901-6 / Alt+Shift+U)
2. Topside Modular Process Skid Base Frame & Saddles (Tekla Component 1091 / API RP 2A / AISC 360 / Alt+Shift+K)
3. Offshore Cantilever Drilling Mast & Substructure (Tekla Macro S83 / API Spec 4F / IADC / Alt+Shift+M)
4. Marine Walk-to-Work (W2W) Telescopic Gangway & Pedestal (Tekla Component 1083 / DNV-ST-0358 / EN 13852 / Alt+Shift+W)
"""

import os
import pytest
from PySide6.QtCore import Qt, QPointF
from PySide6.QtGui import QKeyEvent, QAction
from PySide6.QtWidgets import QApplication

from core.connection_solver import TeklaComponentType
from core.offshore_lifting_trunnion_engine import (
    OffshoreLiftingTrunnionParameters, OffshoreLiftingTrunnionDesignReport,
    OffshoreLiftingTrunnionEngine, LiftPointType
)
from gui.dialogs.offshore_lifting_trunnion_dialog import (
    OffshoreLiftingTrunnionDialog, OffshoreLiftingTrunnionPreviewWidget
)

from core.topside_process_skid_engine import (
    TopsideProcessSkidParameters, TopsideProcessSkidDesignReport,
    TopsideProcessSkidEngine, SkidSupportType
)
from gui.dialogs.topside_process_skid_dialog import (
    TopsideProcessSkidDialog, TopsideProcessSkidPreviewWidget
)

from core.drilling_cantilever_mast_engine import (
    DrillingCantileverMastParameters, DrillingCantileverMastDesignReport,
    DrillingCantileverMastEngine, DrillingMastType
)
from gui.dialogs.drilling_cantilever_mast_dialog import (
    DrillingCantileverMastDialog, DrillingCantileverMastPreviewWidget
)

from core.telescopic_w2w_gangway_engine import (
    TelescopicW2WGangwayParameters, TelescopicW2WGangwayDesignReport,
    TelescopicW2WGangwayEngine, GangwayMotionType
)
from gui.dialogs.telescopic_w2w_gangway_dialog import (
    TelescopicW2WGangwayDialog, TelescopicW2WGangwayPreviewWidget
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
# 1. OFFSHORE LIFTING TRUNNION & PAD-EYE (MACRO S92 / DNV-ST-N001)
# ==============================================================================

def test_offshore_lifting_trunnion_mechanics(qapp):
    """Verifies Macro S92 Offshore Lifting Trunnion DNV-ST-N001 engineering calculations & scene generation."""
    assert TeklaComponentType.OFFSHORE_LIFTING_TRUNNION_S92 == 92

    params = OffshoreLiftingTrunnionParameters(
        module_weight_tonnes=1200.0,
        num_lift_points=4,
        sling_angle_deg=60.0,
        lift_point_type=LiftPointType.TUBULAR_TRUNNION,
        dynamic_amplification_factor_daf=1.30,
        sling_skew_factor_skf=1.10,
        tilt_factor_tf=1.05,
        consequence_factor_cof=1.30,
        trunnion_outer_dia_mm=711.0,
        trunnion_wall_thk_mm=50.0,
        trunnion_length_mm=650.0,
        sling_bearing_width_mm=220.0,
        keeper_plate_dia_mm=1050.0,
        keeper_plate_thk_mm=35.0,
        num_internal_diaphragms=2,
        padeye_main_plate_thk_mm=80.0,
        padeye_cheek_plate_thk_mm=40.0,
        padeye_pin_hole_dia_mm=185.0,
        steel_grade="S460ML",
        yield_strength_mpa=460.0
    )

    report = OffshoreLiftingTrunnionEngine.calculate_design(params)
    assert isinstance(report, OffshoreLiftingTrunnionDesignReport)
    assert report.static_sling_load_kn > 3000.0
    assert report.total_safety_factor > 1.90
    assert report.factored_design_lift_load_kn > 6000.0
    assert report.trunnion_von_mises_stress_mpa <= report.trunnion_allowable_stress_mpa
    assert report.trunnion_stress_utilization < 1.0
    assert report.sling_bearing_utilization < 1.0
    assert report.tearout_utilization < 1.0
    assert report.adequacy == "ADEQUATE"

    # Scene elements generation
    elements = OffshoreLiftingTrunnionEngine.generate_scene_elements(params)
    assert len(elements) >= 6
    elem_types = {e["type"] for e in elements}
    assert "TRUNNION_WRAPPER_REINFORCEMENT_PLATE" in elem_types
    assert "TRUNNION_TUBULAR_BARREL" in elem_types
    assert "TRUNNION_KEEPER_PLATE" in elem_types
    assert "INTERNAL_RING_DIAPHRAGM" in elem_types
    assert "PADEYE_MAIN_PLATE" in elem_types
    assert "LIFTING_SLING_GROMMET_GHOST" in elem_types


def test_offshore_lifting_trunnion_dialog_and_shortcuts(qapp):
    """Verifies OffshoreLiftingTrunnionDialog interactive UI, canvas paint, and Alt+Shift+U trigger."""
    dlg = OffshoreLiftingTrunnionDialog()
    assert dlg.windowTitle().startswith("Tekla Macro S92")
    assert dlg.preview_widget is not None

    # Paint event simulation
    dlg.preview_widget.resize(600, 350)
    dlg.preview_widget.update()
    dlg.preview_widget.repaint()

    # Test modification and recalculation
    dlg.spn_mass.setValue(1500.0)
    dlg.spn_sling_angle.setValue(55.0)
    dlg._recalculate()
    assert dlg.params.module_weight_tonnes == 1500.0
    assert dlg.params.sling_angle_deg == 55.0
    assert dlg.report.adequacy == "ADEQUATE"

    # Modify / Apply emission test
    emitted = []
    dlg.trunnion_applied.connect(lambda data: emitted.append(data))
    dlg._on_apply()
    assert len(emitted) == 1
    assert emitted[0]["type"] == "OFFSHORE_LIFTING_TRUNNION_S92"

    # Test Viewport3D dialog opener
    vp = Viewport3D()
    opened_dlg = vp.open_offshore_lifting_trunnion_dialog({"module_weight_tonnes": 1400.0, "sling_angle_deg": 65.0})
    assert opened_dlg is not None
    assert getattr(vp, "_last_offshore_lifting_trunnion_dlg", None) is opened_dlg
    assert opened_dlg.params.module_weight_tonnes == 1400.0
    assert opened_dlg.params.sling_angle_deg == 65.0

    # Test Alt+Shift+U keyboard shortcut
    vp._last_offshore_lifting_trunnion_dlg = None
    key_event = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_U, Qt.KeyboardModifier.AltModifier | Qt.KeyboardModifier.ShiftModifier)
    vp.keyPressEvent(key_event)
    assert getattr(vp, "_last_offshore_lifting_trunnion_dlg", None) is not None


# ==============================================================================
# 2. TOPSIDE PROCESS SKID BASE FRAME (COMPONENT 1091 / API RP 2A / AISC 360)
# ==============================================================================

def test_topside_process_skid_mechanics(qapp):
    """Verifies Component 1091 Topside Process Skid Base Frame API RP 2A & AISC 360 calculations."""
    assert TeklaComponentType.TOPSIDE_PROCESS_SKID_1091 == 1091

    params = TopsideProcessSkidParameters(
        skid_length_m=12.0,
        skid_width_m=4.5,
        skid_height_m=3.2,
        support_type=SkidSupportType.FOUR_POINT_GIMBAL,
        support_span_x_m=8.5,
        main_girder_depth_mm=762.0,
        main_girder_flange_w_mm=267.0,
        main_girder_flange_thk_mm=22.0,
        main_girder_web_thk_mm=14.5,
        num_cross_transoms=5,
        equipment_operating_mass_tonnes=55.0,
        equipment_hydrotest_mass_tonnes=80.0,
        equipment_cog_height_m=1.8,
        vessel_outer_diameter_mm=1800.0,
        vessel_length_mm=7500.0,
        heave_accel_az_g=0.35,
        transverse_accel_ay_g=0.30,
        longitudinal_accel_ax_g=0.20,
        deck_deflection_hog_mm=25.0,
        yield_strength_mpa=355.0
    )

    report = TopsideProcessSkidEngine.calculate_design(params)
    assert isinstance(report, TopsideProcessSkidDesignReport)
    assert report.total_operating_mass_tonnes > 55.0
    assert report.factored_dynamic_vertical_load_kn > 700.0
    assert report.factored_dynamic_lateral_force_kn > 180.0
    assert report.max_bending_moment_vertical_knm > 400.0
    assert report.girder_biaxial_interaction_ratio <= 1.00
    assert report.midspan_deflection_hydrotest_mm <= report.allowable_deflection_mm
    assert report.bearing_utilization < 1.0
    assert report.adequacy == "ADEQUATE"

    # Scene elements generation
    elements = TopsideProcessSkidEngine.generate_scene_elements(params)
    assert len(elements) >= 12
    elem_types = {e["type"] for e in elements}
    assert "SKID_LONGITUDINAL_GIRDER" in elem_types
    assert "SKID_TRANSVERSE_TRANSOM" in elem_types
    assert "SKID_GIMBAL_SUPPORT_BEARING" in elem_types
    assert "PROCESS_VESSEL_SADDLE" in elem_types
    assert "PROCESS_VESSEL_CYLINDER" in elem_types


def test_topside_process_skid_dialog_and_shortcuts(qapp):
    """Verifies TopsideProcessSkidDialog interactive UI, canvas paint, and Alt+Shift+K trigger."""
    dlg = TopsideProcessSkidDialog()
    assert dlg.windowTitle().startswith("Tekla Component 1091")
    assert dlg.preview_widget is not None

    # Paint event simulation
    dlg.preview_widget.resize(600, 350)
    dlg.preview_widget.update()
    dlg.preview_widget.repaint()

    # Test modification and recalculation
    dlg.spn_length.setValue(14.0)
    dlg.spn_op_mass.setValue(65.0)
    dlg._recalculate()
    assert dlg.params.skid_length_m == 14.0
    assert dlg.params.equipment_operating_mass_tonnes == 65.0
    assert dlg.report.adequacy == "ADEQUATE"

    # Modify / Apply emission test
    emitted = []
    dlg.skid_applied.connect(lambda data: emitted.append(data))
    dlg._on_apply()
    assert len(emitted) == 1
    assert emitted[0]["type"] == "TOPSIDE_PROCESS_SKID_1091"

    # Test Viewport3D dialog opener
    vp = Viewport3D()
    opened_dlg = vp.open_topside_process_skid_dialog({"skid_length_m": 15.0, "equipment_operating_mass_tonnes": 70.0})
    assert opened_dlg is not None
    assert getattr(vp, "_last_topside_process_skid_dlg", None) is opened_dlg
    assert opened_dlg.params.skid_length_m == 15.0
    assert opened_dlg.params.equipment_operating_mass_tonnes == 70.0

    # Test Alt+Shift+K keyboard shortcut
    vp._last_topside_process_skid_dlg = None
    key_event = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_K, Qt.KeyboardModifier.AltModifier | Qt.KeyboardModifier.ShiftModifier)
    vp.keyPressEvent(key_event)
    assert getattr(vp, "_last_topside_process_skid_dlg", None) is not None


# ==============================================================================
# 3. DRILLING CANTILEVER MAST & SUBSTRUCTURE (MACRO S83 / API SPEC 4F)
# ==============================================================================

def test_drilling_cantilever_mast_mechanics(qapp):
    """Verifies Macro S83 Offshore Cantilever Drilling Mast API Spec 4F engineering calculations."""
    assert TeklaComponentType.DRILLING_CANTILEVER_MAST_S83 == 83

    params = DrillingCantileverMastParameters(
        cantilever_reach_m=15.0,
        cantilever_total_length_m=28.0,
        cantilever_beam_spacing_m=14.0,
        cantilever_rear_span_m=13.0,
        box_girder_depth_mm=3800.0,
        box_girder_flange_w_mm=1600.0,
        box_girder_flange_thk_mm=60.0,
        box_girder_web_thk_mm=30.0,
        drill_floor_width_m=10.5,
        drill_floor_length_m=12.0,
        drill_floor_elevation_m=9.0,
        mast_height_m=45.0,
        mast_base_spread_m=9.0,
        mast_top_spread_m=2.5,
        rated_hook_load_tonnes=450.0,
        setback_capacity_tonnes=225.0,
        substructure_tare_tonnes=320.0,
        operating_wind_speed_ms=45.0,
        steel_grade="S460ML",
        yield_strength_mpa=460.0
    )

    report = DrillingCantileverMastEngine.calculate_design(params)
    assert isinstance(report, DrillingCantileverMastDesignReport)
    assert report.total_operating_payload_kn > 9000.0
    assert report.overturning_moment_at_edge_knm > 100000.0
    assert report.rear_hold_down_claw_uplift_kn > 10000.0
    assert report.girder_bending_stress_mpa <= report.girder_allowable_bending_mpa
    assert report.girder_flexure_utilization < 1.0
    assert report.girder_shear_utilization < 1.0
    assert report.tip_deflection_mm <= report.allowable_deflection_mm
    assert report.adequacy == "ADEQUATE"

    # Scene elements generation
    elements = DrillingCantileverMastEngine.generate_scene_elements(params)
    assert len(elements) >= 15
    elem_types = {e["type"] for e in elements}
    assert "CANTILEVER_BOX_GIRDER" in elem_types
    assert "CANTILEVER_HOLD_DOWN_CLAW" in elem_types
    assert "DRILL_FLOOR_DECK_PLATE" in elem_types
    assert "MAST_CORNER_LEG" in elem_types
    assert "CROWN_BLOCK_PLATFORM" in elem_types


def test_drilling_cantilever_mast_dialog_and_shortcuts(qapp):
    """Verifies DrillingCantileverMastDialog interactive UI, canvas paint, and Alt+Shift+M trigger."""
    dlg = DrillingCantileverMastDialog()
    assert dlg.windowTitle().startswith("Tekla Macro S83")
    assert dlg.preview_widget is not None

    # Paint event simulation
    dlg.preview_widget.resize(600, 350)
    dlg.preview_widget.update()
    dlg.preview_widget.repaint()

    # Test modification and recalculation
    dlg.spn_reach.setValue(16.0)
    dlg.spn_hook.setValue(500.0)
    dlg._recalculate()
    assert dlg.params.cantilever_reach_m == 16.0
    assert dlg.params.rated_hook_load_tonnes == 500.0
    assert dlg.report.adequacy == "ADEQUATE"

    # Modify / Apply emission test
    emitted = []
    dlg.mast_applied.connect(lambda data: emitted.append(data))
    dlg._on_apply()
    assert len(emitted) == 1
    assert emitted[0]["type"] == "DRILLING_CANTILEVER_MAST_S83"

    # Test Viewport3D dialog opener
    vp = Viewport3D()
    opened_dlg = vp.open_drilling_cantilever_mast_dialog({"cantilever_reach_m": 14.0, "rated_hook_load_tonnes": 400.0})
    assert opened_dlg is not None
    assert getattr(vp, "_last_drilling_cantilever_mast_dlg", None) is opened_dlg
    assert opened_dlg.params.cantilever_reach_m == 14.0
    assert opened_dlg.params.rated_hook_load_tonnes == 400.0

    # Test Alt+Shift+M keyboard shortcut
    vp._last_drilling_cantilever_mast_dlg = None
    key_event = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_M, Qt.KeyboardModifier.AltModifier | Qt.KeyboardModifier.ShiftModifier)
    vp.keyPressEvent(key_event)
    assert getattr(vp, "_last_drilling_cantilever_mast_dlg", None) is not None


# ==============================================================================
# 4. WALK-TO-WORK TELESCOPIC GANGWAY (COMPONENT 1083 / DNV-ST-0358)
# ==============================================================================

def test_telescopic_w2w_gangway_mechanics(qapp):
    """Verifies Component 1083 Walk-to-Work Gangway DNV-ST-0358 engineering calculations."""
    assert TeklaComponentType.TELESCOPIC_W2W_GANGWAY_1083 == 1083

    params = TelescopicW2WGangwayParameters(
        retracted_length_m=20.0,
        extended_length_m=32.0,
        walkway_clear_width_m=1.2,
        boom_depth_m=1.6,
        luffing_angle_deg=12.0,
        motion_type=GangwayMotionType.ACTIVE_3D_COMPENSATED,
        pedestal_outer_dia_mm=2200.0,
        pedestal_wall_thk_mm=35.0,
        pedestal_height_m=4.5,
        slewing_ring_pitch_dia_mm=2000.0,
        cylinder_bore_dia_mm=250.0,
        cylinder_rod_dia_mm=160.0,
        cylinder_lever_arm_m=2.8,
        luffing_pin_dia_mm=130.0,
        pin_yield_strength_mpa=650.0,
        pedestrian_live_load_kpa=2.5,
        transfer_wind_speed_ms=20.0,
        docking_axial_push_kn=35.0,
        heave_compensation_stroke_m=2.5,
        steel_grade="S355J2H",
        yield_strength_mpa=355.0
    )

    report = TelescopicW2WGangwayEngine.calculate_design(params)
    assert isinstance(report, TelescopicW2WGangwayDesignReport)
    assert report.extended_reach_m == 32.0
    assert report.total_boom_tare_mass_tonnes > 15.0
    assert report.total_extended_gravity_load_kn > 250.0
    assert report.pivot_overturning_moment_knm > 3000.0
    assert report.single_cylinder_thrust_kn > 500.0
    assert report.pivot_pin_utilization < 1.0
    assert report.outer_boom_flexure_utilization < 1.0
    assert report.tip_vertical_sag_mm <= report.allowable_tip_sag_mm
    assert report.pedestal_utilization < 1.0
    assert report.adequacy == "ADEQUATE"

    # Scene elements generation
    elements = TelescopicW2WGangwayEngine.generate_scene_elements(params)
    assert len(elements) >= 10
    elem_types = {e["type"] for e in elements}
    assert "PEDESTAL_CYLINDRICAL_COLUMN" in elem_types
    assert "OUTER_FIXED_LATTICE_BOOM" in elem_types
    assert "INNER_TELESCOPIC_SLIDING_BOOM" in elem_types
    assert "GANGWAY_PERSONNEL_DECK" in elem_types
    assert "HYDRAULIC_LUFFING_CYLINDER_BARREL" in elem_types


def test_telescopic_w2w_gangway_dialog_and_shortcuts(qapp):
    """Verifies TelescopicW2WGangwayDialog interactive UI, canvas paint, and Alt+Shift+W trigger."""
    dlg = TelescopicW2WGangwayDialog()
    assert dlg.windowTitle().startswith("Tekla Component 1083")
    assert dlg.preview_widget is not None

    # Paint event simulation
    dlg.preview_widget.resize(600, 350)
    dlg.preview_widget.update()
    dlg.preview_widget.repaint()

    # Test modification and recalculation
    dlg.spn_ext_len.setValue(28.0)
    dlg.spn_luff_ang.setValue(15.0)
    dlg._recalculate()
    assert dlg.params.extended_length_m == 28.0
    assert dlg.params.luffing_angle_deg == 15.0
    assert dlg.report.adequacy == "ADEQUATE"

    # Modify / Apply emission test
    emitted = []
    dlg.gangway_applied.connect(lambda data: emitted.append(data))
    dlg._on_apply()
    assert len(emitted) == 1
    assert emitted[0]["type"] == "TELESCOPIC_W2W_GANGWAY_1083"

    # Test Viewport3D dialog opener
    vp = Viewport3D()
    opened_dlg = vp.open_telescopic_w2w_gangway_dialog({"extended_length_m": 30.0, "luffing_angle_deg": 10.0})
    assert opened_dlg is not None
    assert getattr(vp, "_last_telescopic_w2w_gangway_dlg", None) is opened_dlg
    assert opened_dlg.params.extended_length_m == 30.0
    assert opened_dlg.params.luffing_angle_deg == 10.0

    # Test Alt+Shift+W keyboard shortcut
    vp._last_telescopic_w2w_gangway_dlg = None
    key_event = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_W, Qt.KeyboardModifier.AltModifier | Qt.KeyboardModifier.ShiftModifier)
    vp.keyPressEvent(key_event)
    assert getattr(vp, "_last_telescopic_w2w_gangway_dlg", None) is not None


# ==============================================================================
# 5. INTEGRATION: VIEWPORT CONTEXT MENU, MAIN WINDOW & CATALOG DOCK
# ==============================================================================

def test_phase41_viewport_context_menu(qapp):
    """Verifies all Phase 41 context menu actions in Viewport3D."""
    vp = Viewport3D()
    menu = vp.show_context_menu(QPointF(100.0, 100.0), exec_menu=False)
    actions = [a.text() for a in menu.actions() if isinstance(a, QAction)]

    assert any("Offshore Lifting Trunnion" in a and "S92" in a and "Alt+Shift+U" in a for a in actions)
    assert any("Topside Process Skid" in a and "1091" in a and "Alt+Shift+K" in a for a in actions)
    assert any("Cantilever Drilling Mast" in a and "S83" in a and "Alt+Shift+M" in a for a in actions)
    assert any("Walk-to-Work Telescopic Gangway" in a and "1083" in a and "Alt+Shift+W" in a for a in actions)

    # Trigger each action from menu
    for a in menu.actions():
        txt = a.text()
        if "Offshore Lifting Trunnion" in txt:
            a.trigger()
            assert getattr(vp, "_last_offshore_lifting_trunnion_dlg", None) is not None
        elif "Topside Process Skid" in txt:
            a.trigger()
            assert getattr(vp, "_last_topside_process_skid_dlg", None) is not None
        elif "Cantilever Drilling Mast" in txt:
            a.trigger()
            assert getattr(vp, "_last_drilling_cantilever_mast_dlg", None) is not None
        elif "Walk-to-Work Telescopic Gangway" in txt:
            a.trigger()
            assert getattr(vp, "_last_telescopic_w2w_gangway_dlg", None) is not None


def test_phase41_main_window_and_catalog_dock(qapp):
    """Verifies MainWindow menus, ribbon buttons, component activation & catalog dock."""
    main_win = MainWindow()

    # 1. Macro S92 Lifting Trunnion
    main_win._on_catalog_component_selected({"name": "Offshore modular lifting trunnion & pad-eye (S92)", "category": "Steel-Specialized"})
    assert getattr(main_win.viewport, "_last_offshore_lifting_trunnion_dlg", None) is not None

    # 2. Component 1091 Process Skid
    main_win._on_catalog_component_selected({"name": "Topside modular process skid base frame (1091)", "category": "Steel-Specialized"})
    assert getattr(main_win.viewport, "_last_topside_process_skid_dlg", None) is not None

    # 3. Macro S83 Drilling Mast
    main_win._on_catalog_component_selected({"name": "Offshore cantilever drilling mast & substructure (S83)", "category": "Steel-Specialized"})
    assert getattr(main_win.viewport, "_last_drilling_cantilever_mast_dlg", None) is not None

    # 4. Component 1083 W2W Gangway
    main_win._on_catalog_component_selected({"name": "Marine walk-to-work telescopic gangway (1083)", "category": "Steel-Specialized"})
    assert getattr(main_win.viewport, "_last_telescopic_w2w_gangway_dlg", None) is not None

    # 5. Components Catalog Dock verification
    dock = ComponentsCatalogDock()
    found_s92 = False
    found_1091 = False
    found_s83 = False
    found_1083 = False

    for i in range(dock.tree.topLevelItemCount()):
        top_item = dock.tree.topLevelItem(i)
        for j in range(top_item.childCount()):
            child = top_item.child(j)
            name_txt = child.text(0)
            if "S92" in name_txt or "trunnion" in name_txt.lower():
                found_s92 = True
            if "1091" in name_txt or "skid" in name_txt.lower():
                found_1091 = True
            if "S83" in name_txt or "drilling mast" in name_txt.lower():
                found_s83 = True
            if "1083" in name_txt or "walk-to-work" in name_txt.lower():
                found_1083 = True

    assert found_s92, "S92 Lifting Trunnion not found in catalog dock"
    assert found_1091, "1091 Process Skid not found in catalog dock"
    assert found_s83, "S83 Drilling Mast not found in catalog dock"
    assert found_1083, "1083 W2W Gangway not found in catalog dock"

    main_win.close()
