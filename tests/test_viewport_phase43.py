"""
tests/test_viewport_phase43.py

Comprehensive Test Suite for Phase 43 Detailing & Viewport Parity:
1. Subsea Pipeline End Termination (PLET / PLEM) & Mudmat Foundation Structure (Tekla Macro S72 / DNV-ST-F101 / Alt+Shift+E)
2. Offshore Heavy Lift Rigging Spreader Bar & Spreader Frame (Tekla Component 1081 / DNV-ST-N001 / Alt+Shift+L)
3. Subsea Flexible Riser Mid-Water Arch (MWA) & Tether Gravity Base (Tekla Component 1082 / API RP 17B / Alt+Shift+A)
4. FPSO Internal / External Mooring Turret Gantry & Hawse Table (Tekla Component 1087 / DNVGL-OS-E301 / Alt+Shift+V)
"""

import os
import pytest
from PySide6.QtCore import Qt, QPointF
from PySide6.QtGui import QKeyEvent, QAction
from PySide6.QtWidgets import QApplication

from core.connection_solver import TeklaComponentType

from core.subsea_plet_plem_engine import (
    SubseaPletPlemParameters, SubseaPletPlemDesignReport,
    SubseaPletPlemEngine, PletPlemType, HubOrientation
)
from gui.dialogs.subsea_plet_plem_dialog import (
    SubseaPletPlemDialog, SubseaPletPlemPreviewWidget
)

from core.rigging_spreader_bar_engine import (
    RiggingSpreaderBarParameters, RiggingSpreaderBarDesignReport,
    RiggingSpreaderBarEngine, EndCapType
)
from gui.dialogs.rigging_spreader_bar_dialog import (
    RiggingSpreaderBarDialog, RiggingSpreaderBarPreviewWidget
)

from core.subsea_midwater_arch_engine import (
    SubseaMidwaterArchParameters, SubseaMidwaterArchDesignReport,
    SubseaMidwaterArchEngine, MwaArchLayout
)
from gui.dialogs.subsea_midwater_arch_dialog import (
    SubseaMidwaterArchDialog, SubseaMidwaterArchPreviewWidget
)

from core.fpso_turret_gantry_engine import (
    FpsoTurretGantryParameters, FpsoTurretGantryDesignReport,
    FpsoTurretGantryEngine, TurretType
)
from gui.dialogs.fpso_turret_gantry_dialog import (
    FpsoTurretGantryDialog, FpssoTurretGantryPreviewWidget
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
# 1. SUBSEA PLET / PLEM & MUDMAT (MACRO S72 / DNV-ST-F101)
# ==============================================================================

def test_subsea_plet_plem_mechanics(qapp):
    """Verifies Macro S72 Subsea PLET/PLEM DNV-ST-F101 / ISO 13628-15 engineering calculations & 3D geometry."""
    assert TeklaComponentType.SUBSEA_PLET_PLEM_S72 == 72

    params = SubseaPletPlemParameters(
        structure_type=PletPlemType.PLET_SINGLE_HUB,
        hub_orientation=HubOrientation.HORIZONTAL,
        structure_length_m=10.0,
        structure_width_m=6.0,
        structure_height_m=4.2,
        mudmat_plate_thk_mm=25.0,
        skirt_depth_mm=450.0,
        skirt_thk_mm=16.0,
        seabed_undrained_shear_su_kpa=15.0,
        seabed_soil_friction_angle_deg=22.0,
        seabed_allowable_bearing_kpa=75.0,
        pipe_outer_dia_mm=406.4,
        pipe_wall_thk_mm=25.4,
        design_internal_pressure_mpa=27.6,
        corrosion_allowance_mm=3.0,
        design_factor=0.72,
        pipeline_thermal_expansion_kn=420.0,
        dry_mass_tonnes=62.0,
        lift_daf=1.30,
        lift_consequence_factor=1.25,
        lift_sling_angle_deg=60.0,
        steel_grade="S355ML / API 5L X65",
        yield_strength_mpa=355.0,
        pipe_yield_strength_mpa=450.0
    )

    report = SubseaPletPlemEngine.calculate_design(params)
    assert isinstance(report, SubseaPletPlemDesignReport)
    assert report.mudmat_area_m2 == 10.0 * 6.0
    assert report.submerged_weight_kn > 0.0
    assert report.bearing_utilization < 1.0
    assert report.sliding_utilization < 1.0
    assert report.pipe_utilization < 1.0
    assert report.pad_eye_utilization < 1.0
    assert report.adequacy == "ADEQUATE"

    # Element generation
    elements = SubseaPletPlemEngine.generate_plet_plem_elements((0.0, 0.0, 0.0), params)
    assert len(elements) >= 12
    names = [el.get("name", "") for el in elements]
    assert any("MUDMAT" in n for n in names)
    assert any("SKIRT" in n for n in names)
    assert any("HEADER" in n for n in names)
    assert any("HUB" in n for n in names)
    assert any("PAD_EYE" in n for n in names)


def test_subsea_plet_plem_dialog_and_shortcuts(qapp):
    """Verifies Subsea PLET/PLEM dialog interaction, preview canvas, and Viewport3D Alt+Shift+E shortcut."""
    dlg = SubseaPletPlemDialog()
    assert dlg.windowTitle() == "Subsea Pipeline End Termination (PLET/PLEM) & Mudmat (S72)"
    assert dlg.preview_widget is not None

    # Paint event simulation
    dlg.preview_widget.resize(600, 350)
    dlg.preview_widget.update()
    dlg.preview_widget.repaint()

    # Parameter modification & recalculation
    dlg.spin_len.setValue(11.0)
    dlg.spin_wid.setValue(6.5)
    dlg.spin_push.setValue(450.0)
    dlg._on_param_change()
    assert dlg.params.structure_length_m == 11.0
    assert dlg.params.structure_width_m == 6.5
    assert dlg.params.pipeline_thermal_expansion_kn == 450.0

    # Apply emission test
    emitted = []
    dlg.applied.connect(lambda data: emitted.append(data))
    dlg._on_apply_clicked()
    assert len(emitted) == 1
    assert emitted[0].structure_length_m == 11.0

    # Viewport3D dialog opener
    vp = Viewport3D()
    opened_dlg = vp.open_subsea_plet_plem_dialog({"structure_length_m": 12.0, "structure_width_m": 7.0})
    assert opened_dlg is not None
    assert getattr(vp, "_last_subsea_plet_plem_dlg", None) is opened_dlg
    assert opened_dlg.params.structure_length_m == 12.0

    # Alt+Shift+E shortcut
    vp._last_subsea_plet_plem_dlg = None
    key_event = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_E, Qt.KeyboardModifier.AltModifier | Qt.KeyboardModifier.ShiftModifier)
    vp.keyPressEvent(key_event)
    assert getattr(vp, "_last_subsea_plet_plem_dlg", None) is not None


# ==============================================================================
# 2. RIGGING SPREADER BAR (COMPONENT 1081 / DNV-ST-N001)
# ==============================================================================

def test_rigging_spreader_bar_mechanics(qapp):
    """Verifies Component 1081 Rigging Spreader Bar DNV-ST-N001 / ASME BTH-1 engineering calculations & 3D geometry."""
    assert TeklaComponentType.RIGGING_SPREADER_BAR_1081 == 1081

    params = RiggingSpreaderBarParameters(
        rated_lift_load_tonnes=160.0,
        spreader_span_m=14.0,
        tube_outer_dia_mm=711.2,
        tube_wall_thk_mm=25.4,
        end_cap_type=EndCapType.WELDED_FIXED,
        sling_angle_deg=60.0,
        sling_wire_diameter_mm=96.0,
        bottom_sling_length_m=4.0,
        pin_hole_dia_mm=135.0,
        lug_plate_thk_mm=70.0,
        lug_edge_dist_mm=180.0,
        cheek_plate_thk_mm=25.0,
        has_cheek_plates=True,
        daf=1.30,
        consequence_factor=1.30,
        skew_load_factor=1.10,
        steel_grade="S355ML / ASTM A572 Gr 50",
        yield_strength_mpa=355.0,
        tensile_strength_mpa=490.0
    )

    report = RiggingSpreaderBarEngine.calculate_design(params)
    assert isinstance(report, RiggingSpreaderBarDesignReport)
    assert report.factored_gross_load_kn > 0.0
    assert report.spreader_axial_compression_kn > 0.0
    assert report.euler_buckling_capacity_kn > report.spreader_axial_compression_kn
    assert report.combined_interaction_ratio < 1.0
    assert report.pin_bearing_utilization < 1.0
    assert report.lug_tearout_utilization < 1.0
    assert report.sling_safety_factor >= 3.0
    assert report.adequacy == "ADEQUATE"

    # Element generation
    elements = RiggingSpreaderBarEngine.generate_spreader_bar_elements((0.0, 0.0, 0.0), params)
    assert len(elements) >= 10
    names = [el.get("name", "") for el in elements]
    assert any("SPREADER_BAR" in n for n in names)
    assert any("END_CAP" in n for n in names)
    assert any("UPPER_SLING_LUG" in n for n in names)
    assert any("LOWER_LOAD_LUG" in n for n in names)
    assert any("SHACKLE_PIN" in n for n in names)


def test_rigging_spreader_bar_dialog_and_shortcuts(qapp):
    """Verifies Rigging Spreader Bar dialog interaction, preview canvas, and Viewport3D Alt+Shift+L shortcut."""
    dlg = RiggingSpreaderBarDialog()
    assert dlg.windowTitle() == "Offshore Heavy Lift Rigging Spreader Bar & Slings (1081)"
    assert dlg.preview_widget is not None

    # Paint event simulation
    dlg.preview_widget.resize(600, 350)
    dlg.preview_widget.update()
    dlg.preview_widget.repaint()

    # Parameter modification & recalculation
    dlg.spin_span.setValue(16.0)
    dlg.spin_load.setValue(180.0)
    dlg.spin_angle.setValue(60.0)
    dlg._on_param_change()
    assert dlg.params.spreader_span_m == 16.0
    assert dlg.params.rated_lift_load_tonnes == 180.0

    # Apply emission test
    emitted = []
    dlg.applied.connect(lambda data: emitted.append(data))
    dlg._on_apply_clicked()
    assert len(emitted) == 1
    assert emitted[0].spreader_span_m == 16.0

    # Viewport3D dialog opener
    vp = Viewport3D()
    opened_dlg = vp.open_rigging_spreader_bar_dialog({"spreader_span_m": 15.0, "rated_lift_load_tonnes": 150.0})
    assert opened_dlg is not None
    assert getattr(vp, "_last_rigging_spreader_bar_dlg", None) is opened_dlg
    assert opened_dlg.params.spreader_span_m == 15.0

    # Alt+Shift+L shortcut
    vp._last_rigging_spreader_bar_dlg = None
    key_event = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_L, Qt.KeyboardModifier.AltModifier | Qt.KeyboardModifier.ShiftModifier)
    vp.keyPressEvent(key_event)
    assert getattr(vp, "_last_rigging_spreader_bar_dlg", None) is not None


# ==============================================================================
# 3. SUBSEA MID-WATER ARCH (COMPONENT 1082 / API RP 17B)
# ==============================================================================

def test_subsea_midwater_arch_mechanics(qapp):
    """Verifies Component 1082 Subsea Mid-Water Arch API RP 17B / API Spec 17L1 engineering calculations & 3D geometry."""
    assert TeklaComponentType.SUBSEA_MIDWATER_ARCH_1082 == 1082

    params = SubseaMidwaterArchParameters(
        layout_type=MwaArchLayout.TWIN_BUOYANCY_CYLINDER,
        tank_outer_dia_mm=2000.0,
        tank_length_m=9.0,
        tank_spacing_m=5.0,
        tank_shell_thk_mm=22.0,
        cradle_radius_m=5.5,
        cradle_width_m=6.0,
        num_risers_supported=4,
        riser_nominal_od_mm=300.0,
        riser_min_bend_radius_mbr_m=4.8,
        riser_submerged_weight_kn_m=1.25,
        tether_height_above_seabed_m=45.0,
        tether_synthetic_dia_mm=110.0,
        num_tether_legs=2,
        max_subsea_current_speed_m_s=1.1,
        gravity_base_dry_mass_tonnes=140.0,
        gravity_base_length_m=10.0,
        gravity_base_width_m=7.5,
        gravity_base_height_m=2.2,
        mud_skirt_depth_mm=500.0,
        seabed_friction_coeff=0.35,
        steel_grade="S355ML / Offshore Subsea",
        yield_strength_mpa=355.0
    )

    report = SubseaMidwaterArchEngine.calculate_design(params)
    assert isinstance(report, SubseaMidwaterArchDesignReport)
    assert report.arch_displaced_volume_m3 > 0.0
    assert report.net_uplift_force_kn > 0.0
    assert report.tether_leg_tension_kn > 0.0
    assert report.mbr_utilization <= 1.0
    assert report.clump_weight_submerged_kn > 0.0
    assert report.uplift_stability_ratio >= 1.5
    assert report.adequacy == "ADEQUATE"

    # Element generation
    elements = SubseaMidwaterArchEngine.generate_midwater_arch_elements((0.0, 0.0, 0.0), params)
    assert len(elements) >= 12
    names = [el.get("name", "") for el in elements]
    assert any("BUOYANCY" in n for n in names)
    assert any("TRANSOM" in n for n in names)
    assert any("TRAY" in n or "GUTTER" in n for n in names)
    assert any("TETHER" in n for n in names)
    assert any("GRAVITY" in n or "CLUMP" in n for n in names)


def test_subsea_midwater_arch_dialog_and_shortcuts(qapp):
    """Verifies Subsea Mid-Water Arch dialog interaction, preview canvas, and Viewport3D Alt+Shift+A shortcut."""
    dlg = SubseaMidwaterArchDialog()
    assert dlg.windowTitle() == "Subsea Flexible Riser Mid-Water Arch (MWA) & Gravity Base (1082)"
    assert dlg.preview_widget is not None

    # Paint event simulation
    dlg.preview_widget.resize(600, 350)
    dlg.preview_widget.update()
    dlg.preview_widget.repaint()

    # Parameter modification & recalculation
    dlg.spin_tank_dia.setValue(2200.0)
    dlg.spin_tank_len.setValue(10.0)
    dlg.spin_clump.setValue(160.0)
    dlg._on_param_change()
    assert dlg.params.tank_outer_dia_mm == 2200.0
    assert dlg.params.tank_length_m == 10.0
    assert dlg.params.gravity_base_dry_mass_tonnes == 160.0

    # Apply emission test
    emitted = []
    dlg.applied.connect(lambda data: emitted.append(data))
    dlg._on_apply_clicked()
    assert len(emitted) == 1
    assert emitted[0].tank_outer_dia_mm == 2200.0

    # Viewport3D dialog opener
    vp = Viewport3D()
    opened_dlg = vp.open_subsea_midwater_arch_dialog({"tank_outer_dia_mm": 2100.0, "tank_length_m": 9.5})
    assert opened_dlg is not None
    assert getattr(vp, "_last_subsea_midwater_arch_dlg", None) is opened_dlg
    assert opened_dlg.params.tank_outer_dia_mm == 2100.0

    # Alt+Shift+A shortcut
    vp._last_subsea_midwater_arch_dlg = None
    key_event = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_A, Qt.KeyboardModifier.AltModifier | Qt.KeyboardModifier.ShiftModifier)
    vp.keyPressEvent(key_event)
    assert getattr(vp, "_last_subsea_midwater_arch_dlg", None) is not None


# ==============================================================================
# 4. FPSO TURRET GANTRY & HAWSE TABLE (COMPONENT 1087 / DNVGL-OS-E301)
# ==============================================================================

def test_fpso_turret_gantry_mechanics(qapp):
    """Verifies Component 1087 FPSO Mooring Turret Gantry DNVGL-OS-E301 / API RP 2SK engineering calculations & 3D geometry."""
    assert TeklaComponentType.FPSO_TURRET_GANTRY_1087 == 1087

    params = FpsoTurretGantryParameters(
        turret_type=TurretType.INTERNAL_MOONPOOL,
        turret_outer_dia_m=12.0,
        turret_height_m=18.0,
        swivel_gantry_height_m=14.0,
        num_swivel_tiers=3,
        num_mooring_lines=9,
        chain_diameter_mm=142.0,
        hawse_pipe_dia_mm=762.0,
        hawse_pipe_thk_mm=35.0,
        chain_catenary_angle_deg=40.0,
        design_line_tension_kn=4200.0,
        bearing_ring_dia_m=14.0,
        num_bogie_wheels=24,
        bogie_wheel_dia_mm=1000.0,
        bogie_wheel_width_mm=400.0,
        vessel_lateral_accel_g=0.35,
        storm_wind_speed_m_s=45.0,
        gantry_equipment_mass_tonnes=85.0,
        steel_grade="S355ML / S460ML Offshore",
        yield_strength_mpa=355.0,
        bearing_steel_yield_mpa=750.0
    )

    report = FpsoTurretGantryEngine.calculate_design(params)
    assert isinstance(report, FpsoTurretGantryDesignReport)
    assert report.total_mooring_vertical_pull_kn > 0.0
    assert report.total_mooring_horizontal_pull_kn > 0.0
    assert report.hawse_shear_utilization < 1.0
    assert report.bogie_wheel_utilization < 1.0
    assert report.gantry_chord_utilization < 1.0
    assert report.adequacy == "ADEQUATE"

    # Element generation
    elements = FpsoTurretGantryEngine.generate_turret_gantry_elements((0.0, 0.0, 0.0), params)
    assert len(elements) >= 14
    names = [el.get("name", "") for el in elements]
    assert any("TURRET" in n for n in names)
    assert any("HAWSE" in n for n in names)
    assert any("BOGIE" in n for n in names)
    assert any("GANTRY" in n for n in names)
    assert any("SWIVEL" in n for n in names)


def test_fpso_turret_gantry_dialog_and_shortcuts(qapp):
    """Verifies FPSO Turret Gantry dialog interaction, preview canvas, and Viewport3D Alt+Shift+V shortcut."""
    dlg = FpsoTurretGantryDialog()
    assert dlg.windowTitle() == "FPSO Mooring Turret Gantry & Hawse Table (1087)"
    assert dlg.preview_widget is not None

    # Paint event simulation
    dlg.preview_widget.resize(600, 350)
    dlg.preview_widget.update()
    dlg.preview_widget.repaint()

    # Parameter modification & recalculation
    dlg.spin_turret_dia.setValue(14.0)
    dlg.spin_gantry_h.setValue(16.0)
    dlg.spin_tension.setValue(4500.0)
    dlg._on_param_change()
    assert dlg.params.turret_outer_dia_m == 14.0
    assert dlg.params.swivel_gantry_height_m == 16.0
    assert dlg.params.design_line_tension_kn == 4500.0

    # Apply emission test
    emitted = []
    dlg.applied.connect(lambda data: emitted.append(data))
    dlg._on_apply_clicked()
    assert len(emitted) == 1
    assert emitted[0].turret_outer_dia_m == 14.0

    # Viewport3D dialog opener
    vp = Viewport3D()
    opened_dlg = vp.open_fpso_turret_gantry_dialog({"turret_outer_dia_m": 13.0, "swivel_gantry_height_m": 15.0})
    assert opened_dlg is not None
    assert getattr(vp, "_last_fpso_turret_gantry_dlg", None) is opened_dlg
    assert opened_dlg.params.turret_outer_dia_m == 13.0

    # Alt+Shift+V shortcut
    vp._last_fpso_turret_gantry_dlg = None
    key_event = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_V, Qt.KeyboardModifier.AltModifier | Qt.KeyboardModifier.ShiftModifier)
    vp.keyPressEvent(key_event)
    assert getattr(vp, "_last_fpso_turret_gantry_dlg", None) is not None


# ==============================================================================
# 5. CONTEXT MENU & SHORTCUT INTEGRATION (PHASE 43)
# ==============================================================================

def test_phase43_context_menu_actions(qapp):
    """Verifies Viewport3D right-click context menu integration for Phase 43 components."""
    vp = Viewport3D()
    menu = vp.show_context_menu(QPointF(100.0, 100.0), exec_menu=False)
    actions = [a.text() for a in menu.actions() if isinstance(a, QAction)]

    assert any("Subsea PLET / PLEM & Mudmat" in a and "S72" in a and "Alt+Shift+E" in a for a in actions)
    assert any("Rigging Spreader Bar & Slings" in a and "1081" in a and "Alt+Shift+L" in a for a in actions)
    assert any("Subsea Mid-Water Arch & Gravity Base" in a and "1082" in a and "Alt+Shift+A" in a for a in actions)
    assert any("FPSO Turret Gantry & Hawse Table" in a and "1087" in a and "Alt+Shift+V" in a for a in actions)

    # Trigger each action from menu
    for a in menu.actions():
        txt = a.text()
        if "Subsea PLET / PLEM & Mudmat" in txt:
            a.trigger()
            assert getattr(vp, "_last_subsea_plet_plem_dlg", None) is not None
        elif "Rigging Spreader Bar & Slings" in txt:
            a.trigger()
            assert getattr(vp, "_last_rigging_spreader_bar_dlg", None) is not None
        elif "Subsea Mid-Water Arch & Gravity Base" in txt:
            a.trigger()
            assert getattr(vp, "_last_subsea_midwater_arch_dlg", None) is not None
        elif "FPSO Turret Gantry & Hawse Table" in txt:
            a.trigger()
            assert getattr(vp, "_last_fpso_turret_gantry_dlg", None) is not None


def test_phase43_main_window_and_catalog_dock(qapp):
    """Verifies MainWindow menus, ribbon buttons, component activation & catalog dock."""
    main_win = MainWindow()

    # 1. Macro S72 Subsea PLET/PLEM
    main_win._on_catalog_component_selected({"name": "Subsea PLET / PLEM mudmat foundation (S72)", "category": "Steel-Specialized"})
    assert getattr(main_win.viewport, "_last_subsea_plet_plem_dlg", None) is not None

    # 2. Component 1081 Spreader Bar
    main_win._on_catalog_component_selected({"name": "Rigging spreader bar & spreader frame (1081)", "category": "Steel-Specialized"})
    assert getattr(main_win.viewport, "_last_rigging_spreader_bar_dlg", None) is not None

    # 3. Component 1082 Mid-Water Arch
    main_win._on_catalog_component_selected({"name": "Subsea mid-water arch & tether base (1082)", "category": "Steel-Specialized"})
    assert getattr(main_win.viewport, "_last_subsea_midwater_arch_dlg", None) is not None

    # 4. Component 1087 Turret Gantry
    main_win._on_catalog_component_selected({"name": "FPSO mooring turret gantry & hawse table (1087)", "category": "Steel-Specialized"})
    assert getattr(main_win.viewport, "_last_fpso_turret_gantry_dlg", None) is not None

    # 5. Components Catalog Dock tree verification
    dock = ComponentsCatalogDock()
    found_s72 = False
    found_1081 = False
    found_1082 = False
    found_1087 = False

    for i in range(dock.tree.topLevelItemCount()):
        top_item = dock.tree.topLevelItem(i)
        for j in range(top_item.childCount()):
            child = top_item.child(j)
            name_txt = child.text(0)
            if "S72" in name_txt or "plet" in name_txt.lower():
                found_s72 = True
            if "1081" in name_txt or "spreader" in name_txt.lower():
                found_1081 = True
            if "1082" in name_txt or "mid-water" in name_txt.lower() or "midwater" in name_txt.lower():
                found_1082 = True
            if "1087" in name_txt or "turret" in name_txt.lower():
                found_1087 = True

    assert found_s72, "S72 Subsea PLET/PLEM not found in catalog dock"
    assert found_1081, "1081 Rigging Spreader Bar not found in catalog dock"
    assert found_1082, "1082 Mid-Water Arch not found in catalog dock"
    assert found_1087, "1087 FPSO Turret Gantry not found in catalog dock"

    main_win.close()
