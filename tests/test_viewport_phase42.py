"""
tests/test_viewport_phase42.py

Comprehensive Test Suite for Phase 42 Detailing & Viewport Parity:
1. Subsea Drilling Mudline Template & Wellhead Guide Base (Tekla Macro S81 / API Spec 17D / Alt+Shift+N)
2. Offshore S-Lay Pipe Laying Articulated Stinger & Roller Supports (Tekla Component 1092 / DNV-ST-F101 / Alt+Shift+I)
3. Deepwater J-Lay Tower Angle & Dynamic Tensioner Girders (Tekla Component 1085 / DNVGL-ST-E273 / Alt+Shift+Y)
4. Subsea Flowline Jumper Spool & Tie-In Goose-Neck Swivel Flanges (Tekla Component 1086 / ASME B31.8 / API RP 1111 / Alt+Shift+O)
"""

import os
import pytest
from PySide6.QtCore import Qt, QPointF
from PySide6.QtGui import QKeyEvent, QAction
from PySide6.QtWidgets import QApplication

from core.connection_solver import TeklaComponentType
from core.offshore_subsea_template_engine import (
    OffshoreSubseaTemplateParameters, OffshoreSubseaTemplateDesignReport,
    OffshoreSubseaTemplateEngine, TemplateSlotLayout
)
from gui.dialogs.offshore_subsea_template_dialog import (
    OffshoreSubseaTemplateDialog, OffshoreSubseaTemplatePreviewWidget
)

from core.slay_pipelay_stinger_engine import (
    SLayPipelayStingerParameters, SLayPipelayStingerDesignReport,
    SLayPipelayStingerEngine, StingerProfileType
)
from gui.dialogs.slay_pipelay_stinger_dialog import (
    SLayPipelayStingerDialog, SLayPipelayStingerPreviewWidget
)

from core.jlay_pipelay_tower_engine import (
    JLayPipelayTowerParameters, JLayPipelayTowerDesignReport,
    JLayPipelayTowerEngine, JLayTowerType
)
from gui.dialogs.jlay_pipelay_tower_dialog import (
    JLayPipelayTowerDialog, JLayPipelayTowerPreviewWidget
)

from core.subsea_flowline_jumper_engine import (
    SubseaFlowlineJumperParameters, SubseaFlowlineJumperDesignReport,
    SubseaFlowlineJumperEngine, JumperConfigurationType
)
from gui.dialogs.subsea_flowline_jumper_dialog import (
    SubseaFlowlineJumperDialog, SubseaFlowlineJumperPreviewWidget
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
# 1. SUBSEA DRILLING MUDLINE TEMPLATE (MACRO S81 / API SPEC 17D)
# ==============================================================================

def test_offshore_subsea_template_mechanics(qapp):
    """Verifies Macro S81 Subsea Drilling Mudline Template API Spec 17D engineering calculations & geometry."""
    assert TeklaComponentType.OFFSHORE_SUBSEA_TEMPLATE_S81 == 81

    params = OffshoreSubseaTemplateParameters(
        slot_layout=TemplateSlotLayout.FOUR_SLOT_2X2,
        slot_spacing_x_m=4.5,
        slot_spacing_y_m=3.5,
        conductor_guide_dia_mm=914.0,
        conductor_guide_thk_mm=30.0,
        conductor_guide_height_m=3.2,
        mudmat_perimeter_overhang_m=1.2,
        mudmat_plate_thk_mm=25.0,
        seabed_soil_bearing_kpa=65.0,
        template_dry_mass_tonnes=120.0,
        water_depth_m=1200.0,
        bop_landing_impact_kn=850.0,
        trawl_board_impact_kn=600.0,
        overtrawlable_angle_deg=45.0,
        leveling_pile_outer_dia_mm=762.0,
        leveling_pile_wall_thk_mm=25.0,
        num_leveling_piles=4,
        steel_grade="S355ML / Subsea Structural",
        yield_strength_mpa=355.0
    )

    report = OffshoreSubseaTemplateEngine.calculate_design(params)
    assert isinstance(report, OffshoreSubseaTemplateDesignReport)
    assert report.num_slots == 4
    assert report.template_footprint_length_m > 6.0
    assert report.template_footprint_width_m > 5.0
    assert report.mudmat_bearing_area_m2 > 30.0
    assert report.seabed_contact_pressure_kpa <= report.allowable_soil_bearing_kpa
    assert report.mudmat_bearing_utilization < 1.0
    assert report.conductor_flexure_utilization < 1.0
    assert report.trawl_deflector_utilization < 1.0
    assert report.pile_utilization < 1.0
    assert report.adequacy == "ADEQUATE"

    # Scene elements generation
    elements = OffshoreSubseaTemplateEngine.generate_scene_elements(params)
    assert len(elements) >= 10
    elem_types = {e["type"] for e in elements}
    assert "MUDMAT_FOUNDATION_PLATE" in elem_types
    assert "CONDUCTOR_GUIDE_FUNNEL" in elem_types
    assert "PGB_GUIDEPOST_COLUMN" in elem_types
    assert "CORNER_LEVELING_PILE_SLEEVE" in elem_types
    assert "OVERTRAWLABLE_SLOPED_DEFLECTOR" in elem_types


def test_offshore_subsea_template_dialog_and_shortcuts(qapp):
    """Verifies OffshoreSubseaTemplateDialog interactive UI, canvas paint, and Alt+Shift+N trigger."""
    dlg = OffshoreSubseaTemplateDialog()
    assert "S81" in dlg.windowTitle()
    assert dlg.preview_widget is not None

    # Paint event simulation
    dlg.preview_widget.resize(600, 350)
    dlg.preview_widget.update()
    dlg.preview_widget.repaint()

    # Modify and recalculate
    dlg.spn_spc_x.setValue(5.0)
    dlg.spn_bearing.setValue(80.0)
    dlg._recalculate()
    assert dlg.params.slot_spacing_x_m == 5.0
    assert dlg.params.seabed_soil_bearing_kpa == 80.0
    assert dlg.report.adequacy == "ADEQUATE"

    # Modify / Apply emission test
    emitted = []
    dlg.template_applied.connect(lambda data: emitted.append(data))
    dlg._on_apply()
    assert len(emitted) == 1
    assert emitted[0]["type"] == "OFFSHORE_SUBSEA_TEMPLATE_S81"

    # Test Viewport3D dialog opener
    vp = Viewport3D()
    opened_dlg = vp.open_offshore_subsea_template_dialog({"slot_spacing_x_m": 4.8, "template_dry_mass_tonnes": 140.0})
    assert opened_dlg is not None
    assert getattr(vp, "_last_offshore_subsea_template_dlg", None) is opened_dlg
    assert opened_dlg.params.slot_spacing_x_m == 4.8
    assert opened_dlg.params.template_dry_mass_tonnes == 140.0

    # Test Alt+Shift+N keyboard shortcut
    vp._last_offshore_subsea_template_dlg = None
    key_event = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_N, Qt.KeyboardModifier.AltModifier | Qt.KeyboardModifier.ShiftModifier)
    vp.keyPressEvent(key_event)
    assert getattr(vp, "_last_offshore_subsea_template_dlg", None) is not None


# ==============================================================================
# 2. OFFSHORE S-LAY PIPELAY STINGER (COMPONENT 1092 / DNV-ST-F101)
# ==============================================================================

def test_slay_pipelay_stinger_mechanics(qapp):
    """Verifies Component 1092 S-Lay Pipelay Articulated Stinger DNV-ST-F101 engineering calculations."""
    assert TeklaComponentType.SLAY_PIPELAY_STINGER_1092 == 1092

    params = SLayPipelayStingerParameters(
        stinger_total_length_m=65.0,
        num_stinger_sections=3,
        stinger_curvature_radius_m=240.0,
        stinger_tip_depth_m=24.0,
        profile_type=StingerProfileType.CIRCULAR_ARC,
        stern_hinge_pin_dia_mm=280.0,
        stern_hinge_pin_yield_mpa=650.0,
        pipeline_outer_dia_mm=762.0,
        pipeline_wall_thk_mm=25.4,
        pipeline_submerged_weight_kn_m=2.8,
        lay_tension_kn=1200.0,
        num_roller_stations=8,
        roller_load_capacity_kn=450.0,
        stinger_dry_weight_tonnes=240.0,
        buoyancy_tank_volume_m3=160.0,
        wave_current_drag_kn=380.0,
        steel_grade="S460ML",
        yield_strength_mpa=460.0
    )

    report = SLayPipelayStingerEngine.calculate_design(params)
    assert isinstance(report, SLayPipelayStingerDesignReport)
    assert report.stinger_arc_length_m == 65.0
    assert report.tip_departure_angle_deg > 10.0
    assert report.overbend_bending_strain_percent <= report.allowable_overbend_strain_percent
    assert report.overbend_strain_utilization < 1.0
    assert report.roller_load_utilization < 1.0
    assert report.stern_hinge_pin_utilization < 1.0
    assert report.stinger_chord_flexure_utilization < 1.0
    assert report.adequacy == "ADEQUATE"

    # Scene elements generation
    elements = SLayPipelayStingerEngine.generate_scene_elements(params)
    assert len(elements) >= 10
    elem_types = {e["type"] for e in elements}
    assert "STINGER_UPPER_CHORD" in elem_types
    assert "STINGER_LOWER_CHORD" in elem_types
    assert "V_ROLLER_SUPPORT_CRADLE" in elem_types
    assert "STINGER_BUOYANCY_TANK" in elem_types
    assert "STINGER_INTER_SECTION_HINGE" in elem_types


def test_slay_pipelay_stinger_dialog_and_shortcuts(qapp):
    """Verifies SLayPipelayStingerDialog interactive UI, canvas paint, and Alt+Shift+I trigger."""
    dlg = SLayPipelayStingerDialog()
    assert "1092" in dlg.windowTitle()
    assert dlg.preview_widget is not None

    # Paint event simulation
    dlg.preview_widget.resize(600, 350)
    dlg.preview_widget.update()
    dlg.preview_widget.repaint()

    # Modify and recalculate
    dlg.spn_length.setValue(70.0)
    dlg.spn_radius.setValue(260.0)
    dlg._recalculate()
    assert dlg.params.stinger_total_length_m == 70.0
    assert dlg.params.stinger_curvature_radius_m == 260.0
    assert dlg.report.adequacy == "ADEQUATE"

    # Modify / Apply emission test
    emitted = []
    dlg.stinger_applied.connect(lambda data: emitted.append(data))
    dlg._on_apply()
    assert len(emitted) == 1
    assert emitted[0]["type"] == "SLAY_PIPELAY_STINGER_1092"

    # Test Viewport3D dialog opener
    vp = Viewport3D()
    opened_dlg = vp.open_slay_pipelay_stinger_dialog({"stinger_total_length_m": 60.0, "stinger_curvature_radius_m": 220.0})
    assert opened_dlg is not None
    assert getattr(vp, "_last_slay_pipelay_stinger_dlg", None) is opened_dlg
    assert opened_dlg.params.stinger_total_length_m == 60.0
    assert opened_dlg.params.stinger_curvature_radius_m == 220.0

    # Test Alt+Shift+I keyboard shortcut
    vp._last_slay_pipelay_stinger_dlg = None
    key_event = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_I, Qt.KeyboardModifier.AltModifier | Qt.KeyboardModifier.ShiftModifier)
    vp.keyPressEvent(key_event)
    assert getattr(vp, "_last_slay_pipelay_stinger_dlg", None) is not None


# ==============================================================================
# 3. DEEPWATER J-LAY TOWER (COMPONENT 1085 / DNVGL-ST-E273)
# ==============================================================================

def test_jlay_pipelay_tower_mechanics(qapp):
    """Verifies Component 1085 Deepwater J-Lay Tower DNVGL-ST-E273 engineering calculations & geometry."""
    assert TeklaComponentType.JLAY_PIPELAY_TOWER_1085 == 1085

    params = JLayPipelayTowerParameters(
        tower_type=JLayTowerType.QUAD_JOINT_TILT,
        tower_height_m=62.0,
        tower_width_m=12.0,
        tower_depth_m=10.0,
        tower_tilt_angle_deg=65.0,
        pipe_stalk_length_m=48.0,
        pipeline_outer_dia_mm=508.0,
        pipeline_wall_thk_mm=31.8,
        max_dynamic_top_tension_kn=8500.0,
        hang_off_table_capacity_kn=12000.0,
        tower_dry_mass_tonnes=650.0,
        num_luffing_cylinders=2,
        luffing_cylinder_thrust_kn=6000.0,
        luffing_moment_arm_m=14.0,
        base_pivot_trunnion_dia_mm=650.0,
        trunnion_yield_strength_mpa=650.0,
        wind_speed_ms=35.0,
        steel_grade="S460ML",
        yield_strength_mpa=460.0
    )

    report = JLayPipelayTowerEngine.calculate_design(params)
    assert isinstance(report, JLayPipelayTowerDesignReport)
    assert report.operating_lay_angle_deg == 65.0
    assert report.total_axial_thrust_along_tower_kn > 10000.0
    assert report.tower_overturning_moment_knm > 40000.0
    assert report.trunnion_utilization < 1.0
    assert report.hang_off_table_utilization < 1.0
    assert report.leg_combined_interaction_ratio < 1.0
    assert report.adequacy == "ADEQUATE"

    # Scene elements generation
    elements = JLayPipelayTowerEngine.generate_scene_elements(params)
    assert len(elements) >= 10
    elem_types = {e["type"] for e in elements}
    assert "TOWER_MAIN_BOX_LEG" in elem_types
    assert "HANG_OFF_TABLE_PLATFORM" in elem_types
    assert "TRAVELING_TENSIONER_MODULE" in elem_types
    assert "LUFFING_CYLINDER_ACTUATOR" in elem_types
    assert "PIPE_STALK_FIRING_LINE" in elem_types


def test_jlay_pipelay_tower_dialog_and_shortcuts(qapp):
    """Verifies JLayPipelayTowerDialog interactive UI, canvas paint, and Alt+Shift+Y trigger."""
    dlg = JLayPipelayTowerDialog()
    assert "1085" in dlg.windowTitle()
    assert dlg.preview_widget is not None

    # Paint event simulation
    dlg.preview_widget.resize(600, 350)
    dlg.preview_widget.update()
    dlg.preview_widget.repaint()

    # Modify and recalculate
    dlg.spn_tilt.setValue(70.0)
    dlg.spn_top_tension.setValue(9000.0)
    dlg._recalculate()
    assert dlg.params.tower_tilt_angle_deg == 70.0
    assert dlg.params.max_dynamic_top_tension_kn == 9000.0
    assert dlg.report.adequacy == "ADEQUATE"

    # Modify / Apply emission test
    emitted = []
    dlg.tower_applied.connect(lambda data: emitted.append(data))
    dlg._on_apply()
    assert len(emitted) == 1
    assert emitted[0]["type"] == "JLAY_PIPELAY_TOWER_1085"

    # Test Viewport3D dialog opener
    vp = Viewport3D()
    opened_dlg = vp.open_jlay_pipelay_tower_dialog({"tower_height_m": 65.0, "tower_tilt_angle_deg": 60.0})
    assert opened_dlg is not None
    assert getattr(vp, "_last_jlay_pipelay_tower_dlg", None) is opened_dlg
    assert opened_dlg.params.tower_height_m == 65.0
    assert opened_dlg.params.tower_tilt_angle_deg == 60.0

    # Test Alt+Shift+Y keyboard shortcut
    vp._last_jlay_pipelay_tower_dlg = None
    key_event = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_Y, Qt.KeyboardModifier.AltModifier | Qt.KeyboardModifier.ShiftModifier)
    vp.keyPressEvent(key_event)
    assert getattr(vp, "_last_jlay_pipelay_tower_dlg", None) is not None


# ==============================================================================
# 4. SUBSEA FLOWLINE JUMPER SPOOL (COMPONENT 1086 / ASME B31.8 / API RP 1111)
# ==============================================================================

def test_subsea_flowline_jumper_mechanics(qapp):
    """Verifies Component 1086 Subsea Flowline Jumper ASME B31.8 & API RP 1111 engineering calculations."""
    assert TeklaComponentType.SUBSEA_FLOWLINE_JUMPER_1086 == 1086

    params = SubseaFlowlineJumperParameters(
        configuration=JumperConfigurationType.M_SHAPE_VERTICAL,
        span_length_m=28.0,
        jumper_height_m=6.5,
        offset_width_m=4.0,
        bend_radius_factor=5.0,
        pipe_outer_dia_mm=273.1,
        pipe_wall_thk_mm=21.4,
        corrosion_allowance_mm=3.0,
        design_pressure_mpa=34.5,
        water_depth_m=1500.0,
        design_temperature_c=115.0,
        ambient_seawater_temp_c=4.0,
        hub_allowable_moment_knm=320.0,
        num_rov_grab_bars=4,
        viv_suppression_coverage_percent=60.0,
        seabed_current_velocity_ms=1.2,
        steel_grade="API 5L X65 / DNV SAWL 450",
        yield_strength_mpa=450.0
    )

    report = SubseaFlowlineJumperEngine.calculate_design(params)
    assert isinstance(report, SubseaFlowlineJumperDesignReport)
    assert report.internal_design_pressure_mpa == 34.5
    assert report.external_hydrostatic_pressure_mpa > 14.0
    assert report.hoop_stress_utilization < 1.0
    assert report.collapse_utilization < 1.0
    assert report.free_thermal_expansion_mm > 20.0
    assert report.combined_stress_utilization < 1.0
    assert report.hub_moment_utilization < 1.0
    assert report.design_status == "ADEQUATE"

    # Scene elements generation
    elements = SubseaFlowlineJumperEngine.generate_scene_elements(params)
    assert len(elements) >= 10
    elem_types = {e["type"] for e in elements}
    assert "SUBSEA_COLLET_HUB_A" in elem_types
    assert "SUBSEA_COLLET_HUB_B" in elem_types
    assert "VERTICAL_RISER_SPOOL_A" in elem_types
    assert "INDUCTION_BEND_5D_A" in elem_types
    assert "HORIZONTAL_BRIDGE_SPOOL" in elem_types
    assert "VIV_HELICAL_STRAKES_SECTION" in elem_types
    assert "ROV_GRAB_BAR_INTERFACE" in elem_types


def test_subsea_flowline_jumper_dialog_and_shortcuts(qapp):
    """Verifies SubseaFlowlineJumperDialog interactive UI, canvas paint, and Alt+Shift+O trigger."""
    dlg = SubseaFlowlineJumperDialog()
    assert "1086" in dlg.windowTitle()
    assert dlg.preview_widget is not None

    # Paint event simulation
    dlg.preview_widget.resize(600, 350)
    dlg.preview_widget.update()
    dlg.preview_widget.repaint()

    # Modify and recalculate
    dlg.spn_span.setValue(32.0)
    dlg.spn_p_int.setValue(30.0)
    dlg._recalculate()
    assert dlg.params.span_length_m == 32.0
    assert dlg.params.design_pressure_mpa == 30.0
    assert dlg.report.design_status == "ADEQUATE"

    # Modify / Apply emission test
    emitted = []
    dlg.jumper_applied.connect(lambda data: emitted.append(data))
    dlg._on_apply()
    assert len(emitted) == 1
    assert emitted[0]["type"] == "SUBSEA_FLOWLINE_JUMPER_1086"

    # Test Viewport3D dialog opener
    vp = Viewport3D()
    opened_dlg = vp.open_subsea_flowline_jumper_dialog({"span_length_m": 30.0, "design_pressure_mpa": 25.0})
    assert opened_dlg is not None
    assert getattr(vp, "_last_subsea_flowline_jumper_dlg", None) is opened_dlg
    assert opened_dlg.params.span_length_m == 30.0
    assert opened_dlg.params.design_pressure_mpa == 25.0

    # Test Alt+Shift+O keyboard shortcut
    vp._last_subsea_flowline_jumper_dlg = None
    key_event = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_O, Qt.KeyboardModifier.AltModifier | Qt.KeyboardModifier.ShiftModifier)
    vp.keyPressEvent(key_event)
    assert getattr(vp, "_last_subsea_flowline_jumper_dlg", None) is not None


# ==============================================================================
# 5. CONTEXT MENU & SHORTCUT INTEGRATION (PHASE 42)
# ==============================================================================

def test_phase42_context_menu_actions(qapp):
    """Verifies Viewport3D right-click context menu integration for Phase 42 components."""
    vp = Viewport3D()
    menu = vp.show_context_menu(QPointF(100.0, 100.0), exec_menu=False)
    actions = [a.text() for a in menu.actions() if isinstance(a, QAction)]

    assert any("Subsea Mudline Drilling Template" in a and "S81" in a and "Alt+Shift+N" in a for a in actions)
    assert any("S-Lay Pipelay Articulated Stinger" in a and "1092" in a and "Alt+Shift+I" in a for a in actions)
    assert any("Deepwater J-Lay Tower" in a and "1085" in a and "Alt+Shift+Y" in a for a in actions)
    assert any("Subsea Flowline Jumper Spool" in a and "1086" in a and "Alt+Shift+O" in a for a in actions)

    # Trigger each action from menu
    for a in menu.actions():
        txt = a.text()
        if "Subsea Mudline Drilling Template" in txt:
            a.trigger()
            assert getattr(vp, "_last_offshore_subsea_template_dlg", None) is not None
        elif "S-Lay Pipelay Articulated Stinger" in txt:
            a.trigger()
            assert getattr(vp, "_last_slay_pipelay_stinger_dlg", None) is not None
        elif "Deepwater J-Lay Tower" in txt:
            a.trigger()
            assert getattr(vp, "_last_jlay_pipelay_tower_dlg", None) is not None
        elif "Subsea Flowline Jumper Spool" in txt:
            a.trigger()
            assert getattr(vp, "_last_subsea_flowline_jumper_dlg", None) is not None


def test_phase42_main_window_and_catalog_dock(qapp):
    """Verifies MainWindow menus, ribbon buttons, component activation & catalog dock."""
    main_win = MainWindow()

    # 1. Macro S81 Subsea Template
    main_win._on_catalog_component_selected({"name": "Subsea drilling mudline template & guide base (S81)", "category": "Steel-Specialized"})
    assert getattr(main_win.viewport, "_last_offshore_subsea_template_dlg", None) is not None

    # 2. Component 1092 S-Lay Stinger
    main_win._on_catalog_component_selected({"name": "Offshore S-Lay pipelay articulated stinger (1092)", "category": "Steel-Specialized"})
    assert getattr(main_win.viewport, "_last_slay_pipelay_stinger_dlg", None) is not None

    # 3. Component 1085 J-Lay Tower
    main_win._on_catalog_component_selected({"name": "Deepwater J-Lay tower angle & tensioners (1085)", "category": "Steel-Specialized"})
    assert getattr(main_win.viewport, "_last_jlay_pipelay_tower_dlg", None) is not None

    # 4. Component 1086 Flowline Jumper
    main_win._on_catalog_component_selected({"name": "Subsea flowline jumper spool & swivel flanges (1086)", "category": "Steel-Specialized"})
    assert getattr(main_win.viewport, "_last_subsea_flowline_jumper_dlg", None) is not None

    # 5. Components Catalog Dock verification
    dock = ComponentsCatalogDock()
    found_s81 = False
    found_1092 = False
    found_1085 = False
    found_1086 = False

    for i in range(dock.tree.topLevelItemCount()):
        top_item = dock.tree.topLevelItem(i)
        for j in range(top_item.childCount()):
            child = top_item.child(j)
            name_txt = child.text(0)
            if "S81" in name_txt or "subsea drilling" in name_txt.lower():
                found_s81 = True
            if "1092" in name_txt or "stinger" in name_txt.lower():
                found_1092 = True
            if "1085" in name_txt or "j-lay" in name_txt.lower():
                found_1085 = True
            if "1086" in name_txt or "jumper" in name_txt.lower():
                found_1086 = True

    assert found_s81, "S81 Subsea Template not found in catalog dock"
    assert found_1092, "1092 S-Lay Stinger not found in catalog dock"
    assert found_1085, "1085 J-Lay Tower not found in catalog dock"
    assert found_1086, "1086 Flowline Jumper not found in catalog dock"

    main_win.close()
