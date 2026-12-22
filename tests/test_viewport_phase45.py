"""
tests/test_viewport_phase45.py

Comprehensive Test Suite for Phase 45 Detailing & Viewport Parity:
1. Semi-Submersible Column-to-Pontoon Node & Internal Bulkheads (Tekla Macro S65 / DNVGL-OS-C101 / Alt+Shift+3)
2. Subsea Pipeline Pig Launcher / Receiver (PLR) Barrel Skid (Tekla Component 1076 / ASME B31.8 / Alt+Shift+4)
3. Offshore Wind Monopile Transition Piece (TP) Connection (Tekla Macro S63 / DNV-ST-0126 / Alt+Shift+5)
4. Marine Floating Drydock / Caisson Gate Pontoon Truss Frame (Tekla Component 1077 / Lloyd's Register / Alt+Shift+6)
"""

import os
import pytest
from PySide6.QtCore import Qt, QPointF
from PySide6.QtGui import QKeyEvent, QAction
from PySide6.QtWidgets import QApplication

from core.connection_solver import TeklaComponentType

from core.semi_column_pontoon_node_engine import (
    SemiColumnPontoonNodeParameters, SemiColumnPontoonNodeDesignReport,
    SemiColumnPontoonNodeEngine, ColumnCrossSectionType, BulkheadStiffenerType
)
from gui.dialogs.semi_column_pontoon_node_dialog import (
    SemiColumnPontoonNodeDialog, SemiColumnPontoonNodePreviewWidget
)

from core.subsea_plr_barrel_engine import (
    SubseaPlrBarrelParameters, SubseaPlrBarrelDesignReport,
    SubseaPlrBarrelEngine, PlrTrapType, ClosureDoorType
)
from gui.dialogs.subsea_plr_barrel_dialog import (
    SubseaPlrBarrelDialog, SubseaPlrBarrelPreviewWidget
)

from core.monopile_transition_piece_engine import (
    MonopileTransitionPieceParameters, MonopileTransitionPieceDesignReport,
    MonopileTransitionPieceEngine, TpConnectionType, BoatLandingType
)
from gui.dialogs.monopile_transition_piece_dialog import (
    MonopileTransitionPieceDialog, MonopileTransitionPiecePreviewWidget
)

from core.floating_drydock_pontoon_engine import (
    FloatingDrydockPontoonParameters, FloatingDrydockPontoonDesignReport,
    FloatingDrydockPontoonEngine, DrydockFramingType, KeelBlockArrangement
)
from gui.dialogs.floating_drydock_pontoon_dialog import (
    FloatingDrydockPontoonDialog, FloatingDrydockPontoonPreviewWidget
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
# 1. SEMI-SUBMERSIBLE COLUMN-PONTOON NODE (MACRO S65 / DNVGL-OS-C101)
# ==============================================================================

def test_semi_column_pontoon_node_mechanics(qapp):
    """Verifies Macro S65 Semi-Sub Column-Pontoon Node DNVGL-OS-C101 / ABS MODU engineering calculations & 3D geometry."""
    assert TeklaComponentType.SEMI_COLUMN_PONTOON_NODE_S65 == 65

    params = SemiColumnPontoonNodeParameters(
        column_type=ColumnCrossSectionType.CIRCULAR_CYLINDER,
        column_outer_dia_m=14.0,
        column_shell_thk_mm=35.0,
        column_height_modeled_m=12.0,
        pontoon_width_m=15.0,
        pontoon_depth_m=9.0,
        pontoon_deck_thk_mm=30.0,
        pontoon_side_shell_thk_mm=28.0,
        pontoon_stub_length_m=12.0,
        knuckle_radius_mm=2500.0,
        knuckle_insert_thk_mm=50.0,
        stiffener_type=BulkheadStiffenerType.TEE_PROFILE_STIFFENER,
        num_watertight_bulkheads=2,
        bulkhead_plate_thk_mm=22.0,
        num_column_radial_diaphragms=8,
        radial_diaphragm_thk_mm=25.0,
        manhole_dia_mm=800.0,
        operating_draft_m=22.0,
        wave_prying_moment_knm=350000.0,
        wave_shear_force_kn=24000.0,
        steel_grade="NV-36 / S355ML Offshore",
        yield_strength_mpa=355.0
    )

    report = SemiColumnPontoonNodeEngine.calculate_design(params)
    assert isinstance(report, SemiColumnPontoonNodeDesignReport)
    assert report.global_bending_utilization < 1.0
    assert report.hot_spot_stress_utilization < 1.0
    assert report.bottom_plate_utilization < 1.0
    assert report.bulkhead_shear_utilization < 1.0
    assert report.adequacy == "ADEQUATE"

    # Element generation
    elements = SemiColumnPontoonNodeEngine.generate_node_elements((0.0, 0.0, 0.0), params)
    assert len(elements) >= 10
    names = [el.get("name", "") for el in elements]
    assert any("SEMI_COLUMN" in n for n in names)
    assert any("PONTOON" in n for n in names)
    assert any("KNUCKLE" in n for n in names)
    assert any("BULKHEAD" in n for n in names)
    assert any("DIAPHRAGM" in n for n in names)


def test_semi_column_pontoon_node_dialog_and_shortcuts(qapp):
    """Verifies Semi-Sub Node dialog interaction, preview canvas, and Viewport3D Alt+Shift+3 shortcut."""
    dlg = SemiColumnPontoonNodeDialog()
    assert "Column-to-Pontoon Node" in dlg.windowTitle() and "S65" in dlg.windowTitle()
    assert dlg.preview_widget is not None

    # Paint event simulation
    dlg.preview_widget.resize(600, 350)
    dlg.preview_widget.update()
    dlg.preview_widget.repaint()

    # Parameter modification & recalculation
    dlg.spin_col_d.setValue(15.0)
    dlg.spin_pon_w.setValue(16.0)
    dlg.spin_moment.setValue(380000.0)
    dlg._on_param_change()
    assert dlg.params.column_outer_dia_m == 15.0
    assert dlg.params.pontoon_width_m == 16.0
    assert dlg.params.wave_prying_moment_knm == 380000.0

    # Apply emission test
    emitted = []
    dlg.applied.connect(lambda data: emitted.append(data))
    dlg._on_apply_clicked()
    assert len(emitted) == 1
    assert emitted[0].column_outer_dia_m == 15.0

    # Viewport3D dialog opener
    vp = Viewport3D()
    opened_dlg = vp.open_semi_column_pontoon_node_dialog({"column_outer_dia_m": 16.0, "pontoon_width_m": 17.0})
    assert opened_dlg is not None
    assert getattr(vp, "_last_semi_column_pontoon_node_dlg", None) is opened_dlg
    assert opened_dlg.params.column_outer_dia_m == 16.0

    # Alt+Shift+3 shortcut
    vp._last_semi_column_pontoon_node_dlg = None
    key_event = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_3, Qt.KeyboardModifier.AltModifier | Qt.KeyboardModifier.ShiftModifier)
    vp.keyPressEvent(key_event)
    assert getattr(vp, "_last_semi_column_pontoon_node_dlg", None) is not None


# ==============================================================================
# 2. SUBSEA PLR BARREL SKID (COMPONENT 1076 / ASME B31.8 / BPVC VIII)
# ==============================================================================

def test_subsea_plr_barrel_mechanics(qapp):
    """Verifies Component 1076 PLR Barrel Skid ASME B31.8 / BPVC Sec VIII engineering calculations & 3D geometry."""
    assert TeklaComponentType.SUBSEA_PLR_BARREL_SKID_1076 == 1076

    params = SubseaPlrBarrelParameters(
        trap_type=PlrTrapType.PIG_LAUNCHER,
        closure_type=ClosureDoorType.CLAMP_RING_QUICK_OPENING,
        major_barrel_od_mm=762.0,
        major_barrel_wall_thk_mm=40.0,
        major_barrel_length_m=4.5,
        minor_barrel_od_mm=610.0,
        minor_barrel_wall_thk_mm=28.0,
        minor_barrel_length_m=3.0,
        corrosion_allowance_mm=3.0,
        design_pressure_mpa=25.0,
        design_factor=0.60,
        kicker_line_od_mm=219.1,
        kicker_line_wall_mm=18.0,
        has_subsea_valves=True,
        skid_length_m=9.5,
        skid_width_m=3.6,
        skid_height_m=2.8,
        sliding_saddle_clearance_stroke_mm=100.0,
        dry_mass_tonnes=38.0,
        seabed_allowable_bearing_kpa=65.0,
        mudmat_skirt_depth_mm=300.0,
        steel_grade="API 5L X65 / S355ML",
        yield_strength_mpa=450.0,
        skid_yield_strength_mpa=355.0
    )

    report = SubseaPlrBarrelEngine.calculate_design(params)
    assert isinstance(report, SubseaPlrBarrelDesignReport)
    assert report.major_barrel_hoop_utilization < 1.0
    assert report.closure_clamp_utilization < 1.0
    assert report.soil_bearing_utilization < 1.0
    assert report.adequacy == "ADEQUATE"

    # Element generation
    elements = SubseaPlrBarrelEngine.generate_plr_elements((0.0, 0.0, 0.0), params)
    assert len(elements) >= 8
    names = [el.get("name", "") for el in elements]
    assert any("MAJOR_BARREL" in n for n in names)
    assert any("MINOR_BARREL" in n for n in names)
    assert any("REDUCER" in n for n in names)
    assert any("CLOSURE" in n for n in names)
    assert any("SKID" in n or "MUDMAT" in n for n in names)


def test_subsea_plr_barrel_dialog_and_shortcuts(qapp):
    """Verifies Subsea PLR Barrel dialog interaction, preview canvas, and Viewport3D Alt+Shift+4 shortcut."""
    dlg = SubseaPlrBarrelDialog()
    assert "PLR" in dlg.windowTitle() and "1076" in dlg.windowTitle()
    assert dlg.preview_widget is not None

    # Paint event simulation
    dlg.preview_widget.resize(600, 350)
    dlg.preview_widget.update()
    dlg.preview_widget.repaint()

    # Parameter modification & recalculation
    dlg.spin_maj_od.setValue(800.0)
    dlg.spin_press.setValue(28.0)
    dlg.spin_skid_l.setValue(10.0)
    dlg._on_param_change()
    assert dlg.params.major_barrel_od_mm == 800.0
    assert dlg.params.design_pressure_mpa == 28.0
    assert dlg.params.skid_length_m == 10.0

    # Apply emission test
    emitted = []
    dlg.applied.connect(lambda data: emitted.append(data))
    dlg._on_apply_clicked()
    assert len(emitted) == 1
    assert emitted[0].major_barrel_od_mm == 800.0

    # Viewport3D dialog opener
    vp = Viewport3D()
    opened_dlg = vp.open_subsea_plr_barrel_dialog({"major_barrel_od_mm": 812.8, "design_pressure_mpa": 26.0})
    assert opened_dlg is not None
    assert getattr(vp, "_last_subsea_plr_barrel_dlg", None) is opened_dlg
    assert opened_dlg.params.major_barrel_od_mm == 812.8

    # Alt+Shift+4 shortcut
    vp._last_subsea_plr_barrel_dlg = None
    key_event = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_4, Qt.KeyboardModifier.AltModifier | Qt.KeyboardModifier.ShiftModifier)
    vp.keyPressEvent(key_event)
    assert getattr(vp, "_last_subsea_plr_barrel_dlg", None) is not None


# ==============================================================================
# 3. OFFSHORE MONOPILE TRANSITION PIECE (MACRO S63 / DNV-ST-0126)
# ==============================================================================

def test_monopile_transition_piece_mechanics(qapp):
    """Verifies Macro S63 Monopile Transition Piece DNV-ST-0126 / IEC 61400-3 engineering calculations & 3D geometry."""
    assert TeklaComponentType.MONOPILE_TRANSITION_PIECE_S63 == 63

    params = MonopileTransitionPieceParameters(
        connection_type=TpConnectionType.GROUTED_CONNECTION_SHEAR_KEYS,
        boat_landing_type=BoatLandingType.TWIN_RUB_RAIL_LADDER,
        monopile_outer_dia_m=8.5,
        monopile_wall_thk_mm=85.0,
        monopile_top_level_m=8.0,
        tp_outer_dia_m=8.9,
        tp_wall_thk_mm=75.0,
        tp_height_m=26.0,
        tp_overlap_length_m=10.0,
        annulus_grout_width_mm=120.0,
        num_flange_bolts=120,
        bolt_diameter_mm=72.0,
        j_tube_outer_dia_mm=457.2,
        j_tube_wall_thk_mm=16.0,
        has_boat_landing=True,
        has_external_platform=True,
        platform_width_m=2.4,
        extreme_overturning_moment_knm=180000.0,
        extreme_base_shear_kn=4500.0,
        extreme_vertical_thrust_kn=18000.0,
        steel_grade="S355ML / S420ML Offshore",
        yield_strength_mpa=355.0,
        grout_compressive_strength_mpa=130.0
    )

    report = MonopileTransitionPieceEngine.calculate_design(params)
    assert isinstance(report, MonopileTransitionPieceDesignReport)
    assert report.tp_shell_bending_utilization < 1.0
    assert report.connection_utilization < 1.0
    assert report.monopile_bending_utilization < 1.0
    assert report.ovalization_utilization < 1.0
    assert report.adequacy == "ADEQUATE"

    # Element generation
    elements = MonopileTransitionPieceEngine.generate_tp_elements((0.0, 0.0, 0.0), params)
    assert len(elements) >= 6
    names = [el.get("name", "") for el in elements]
    assert any("MONOPILE" in n for n in names)
    assert any("TRANSITION_PIECE" in n for n in names)
    assert any("GROUTED" in n or "ANNULUS" in n or "FLANGE" in n for n in names)
    assert any("J_TUBE" in n for n in names)
    assert any("BOAT_LANDING" in n or "PLATFORM" in n for n in names)


def test_monopile_transition_piece_dialog_and_shortcuts(qapp):
    """Verifies Monopile TP dialog interaction, preview canvas, and Viewport3D Alt+Shift+5 shortcut."""
    dlg = MonopileTransitionPieceDialog()
    assert "Transition Piece" in dlg.windowTitle() and "S63" in dlg.windowTitle()
    assert dlg.preview_widget is not None

    # Paint event simulation
    dlg.preview_widget.resize(600, 350)
    dlg.preview_widget.update()
    dlg.preview_widget.repaint()

    # Parameter modification & recalculation
    dlg.spin_mp_d.setValue(9.0)
    dlg.spin_tp_d.setValue(9.5)
    dlg.spin_moment.setValue(200000.0)
    dlg._on_param_change()
    assert dlg.params.monopile_outer_dia_m == 9.0
    assert dlg.params.tp_outer_dia_m == 9.5
    assert dlg.params.extreme_overturning_moment_knm == 200000.0

    # Apply emission test
    emitted = []
    dlg.applied.connect(lambda data: emitted.append(data))
    dlg._on_apply_clicked()
    assert len(emitted) == 1
    assert emitted[0].monopile_outer_dia_m == 9.0

    # Viewport3D dialog opener
    vp = Viewport3D()
    opened_dlg = vp.open_monopile_transition_piece_dialog({"monopile_outer_dia_m": 9.2, "tp_outer_dia_m": 9.7})
    assert opened_dlg is not None
    assert getattr(vp, "_last_monopile_transition_piece_dlg", None) is opened_dlg
    assert opened_dlg.params.monopile_outer_dia_m == 9.2

    # Alt+Shift+5 shortcut
    vp._last_monopile_transition_piece_dlg = None
    key_event = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_5, Qt.KeyboardModifier.AltModifier | Qt.KeyboardModifier.ShiftModifier)
    vp.keyPressEvent(key_event)
    assert getattr(vp, "_last_monopile_transition_piece_dlg", None) is not None


# ==============================================================================
# 4. MARINE FLOATING DRYDOCK PONTOON (COMPONENT 1077 / LLOYD'S REGISTER)
# ==============================================================================

def test_floating_drydock_pontoon_mechanics(qapp):
    """Verifies Component 1077 Floating Drydock Pontoon Lloyd's Register / MIL-STD-1625 engineering calculations & 3D geometry."""
    assert TeklaComponentType.FLOATING_DRYDOCK_PONTOON_1077 == 1077

    params = FloatingDrydockPontoonParameters(
        framing_type=DrydockFramingType.TRANSVERSE_WARREN_TRUSS,
        block_layout=KeelBlockArrangement.CENTERLINE_AND_BILGE_BLOCKS,
        pontoon_clear_breadth_m=38.0,
        pontoon_depth_m=4.5,
        wing_wall_width_m=4.0,
        wing_wall_height_m=12.0,
        module_section_length_m=24.0,
        dock_deck_plate_thk_mm=22.0,
        bottom_keel_plate_thk_mm=20.0,
        wing_wall_plate_thk_mm=16.0,
        num_watertight_compartments=4,
        transverse_truss_spacing_m=2.0,
        rated_vessel_keel_load_kn_m=2200.0,
        maximum_submergence_draft_m=15.0,
        seawater_density_tonnes_m3=1.025,
        steel_grade="Grade A / S275JR / S355ML",
        yield_strength_mpa=355.0
    )

    report = FloatingDrydockPontoonEngine.calculate_design(params)
    assert isinstance(report, FloatingDrydockPontoonDesignReport)
    assert report.transverse_bending_utilization < 1.0
    assert report.bottom_plate_utilization < 1.0
    assert report.wing_wall_shear_utilization < 1.0
    assert report.net_lifting_capacity_tonnes > 0.0
    assert report.submerged_reserve_freeboard_m >= 1.0
    assert report.adequacy == "ADEQUATE"

    # Element generation
    elements = FloatingDrydockPontoonEngine.generate_drydock_elements((0.0, 0.0, 0.0), params)
    assert len(elements) >= 6
    names = [el.get("name", "") for el in elements]
    assert any("PONTOON" in n for n in names)
    assert any("WING_WALL" in n for n in names)
    assert any("KEEL_BLOCK" in n for n in names)
    assert any("BULKHEAD" in n for n in names)


def test_floating_drydock_pontoon_dialog_and_shortcuts(qapp):
    """Verifies Floating Drydock dialog interaction, preview canvas, and Viewport3D Alt+Shift+6 shortcut."""
    dlg = FloatingDrydockPontoonDialog()
    assert "Floating Drydock" in dlg.windowTitle() and "1077" in dlg.windowTitle()
    assert dlg.preview_widget is not None

    # Paint event simulation
    dlg.preview_widget.resize(600, 350)
    dlg.preview_widget.update()
    dlg.preview_widget.repaint()

    # Parameter modification & recalculation
    dlg.spin_breadth.setValue(40.0)
    dlg.spin_keel_load.setValue(2400.0)
    dlg.spin_sub_draft.setValue(16.0)
    dlg._on_param_change()
    assert dlg.params.pontoon_clear_breadth_m == 40.0
    assert dlg.params.rated_vessel_keel_load_kn_m == 2400.0
    assert dlg.params.maximum_submergence_draft_m == 16.0

    # Apply emission test
    emitted = []
    dlg.applied.connect(lambda data: emitted.append(data))
    dlg._on_apply_clicked()
    assert len(emitted) == 1
    assert emitted[0].pontoon_clear_breadth_m == 40.0

    # Viewport3D dialog opener
    vp = Viewport3D()
    opened_dlg = vp.open_floating_drydock_pontoon_dialog({"pontoon_clear_breadth_m": 42.0, "rated_vessel_keel_load_kn_m": 2500.0})
    assert opened_dlg is not None
    assert getattr(vp, "_last_floating_drydock_pontoon_dlg", None) is opened_dlg
    assert opened_dlg.params.pontoon_clear_breadth_m == 42.0

    # Alt+Shift+6 shortcut
    vp._last_floating_drydock_pontoon_dlg = None
    key_event = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_6, Qt.KeyboardModifier.AltModifier | Qt.KeyboardModifier.ShiftModifier)
    vp.keyPressEvent(key_event)
    assert getattr(vp, "_last_floating_drydock_pontoon_dlg", None) is not None


# ==============================================================================
# 5. CONTEXT MENU & SHORTCUT INTEGRATION (PHASE 45)
# ==============================================================================

def test_phase45_context_menu_actions(qapp):
    """Verifies Viewport3D right-click context menu integration for Phase 45 components."""
    vp = Viewport3D()
    menu = vp.show_context_menu(QPointF(100.0, 100.0), exec_menu=False)
    actions = [a.text() for a in menu.actions() if isinstance(a, QAction)]

    assert any("Semi-Sub Column-to-Pontoon Node" in a and "S65" in a and "Alt+Shift+3" in a for a in actions)
    assert any("Subsea PLR Barrel Skid" in a and "1076" in a and "Alt+Shift+4" in a for a in actions)
    assert any("Monopile Transition Piece" in a and "S63" in a and "Alt+Shift+5" in a for a in actions)
    assert any("Marine Floating Drydock Pontoon" in a and "1077" in a and "Alt+Shift+6" in a for a in actions)

    # Trigger each action from menu
    for a in menu.actions():
        txt = a.text()
        if "Semi-Sub Column-to-Pontoon Node" in txt:
            a.trigger()
            assert getattr(vp, "_last_semi_column_pontoon_node_dlg", None) is not None
        elif "Subsea PLR Barrel Skid" in txt:
            a.trigger()
            assert getattr(vp, "_last_subsea_plr_barrel_dlg", None) is not None
        elif "Monopile Transition Piece" in txt:
            a.trigger()
            assert getattr(vp, "_last_monopile_transition_piece_dlg", None) is not None
        elif "Marine Floating Drydock Pontoon" in txt:
            a.trigger()
            assert getattr(vp, "_last_floating_drydock_pontoon_dlg", None) is not None


def test_phase45_main_window_and_catalog_dock(qapp):
    """Verifies MainWindow menus, ribbon buttons, component activation & catalog dock."""
    main_win = MainWindow()

    # 1. Macro S65 Semi-Sub Node
    main_win._on_catalog_component_selected({"name": "Semi-submersible column-to-pontoon node & bulkheads (S65)", "category": "Steel-Specialized"})
    assert getattr(main_win.viewport, "_last_semi_column_pontoon_node_dlg", None) is not None

    # 2. Component 1076 PLR Barrel Skid
    main_win._on_catalog_component_selected({"name": "Subsea pipeline pig launcher / receiver (PLR) skid (1076)", "category": "Steel-Specialized"})
    assert getattr(main_win.viewport, "_last_subsea_plr_barrel_dlg", None) is not None

    # 3. Macro S63 Monopile TP
    main_win._on_catalog_component_selected({"name": "Offshore wind monopile transition piece (TP) connection (S63)", "category": "Steel-Specialized"})
    assert getattr(main_win.viewport, "_last_monopile_transition_piece_dlg", None) is not None

    # 4. Component 1077 Floating Drydock
    main_win._on_catalog_component_selected({"name": "Marine floating drydock pontoon truss frame (1077)", "category": "Steel-Specialized"})
    assert getattr(main_win.viewport, "_last_floating_drydock_pontoon_dlg", None) is not None

    # Macro number direct invocation tests
    main_win.viewport._last_semi_column_pontoon_node_dlg = None
    main_win._on_catalog_component_selected("65")
    assert getattr(main_win.viewport, "_last_semi_column_pontoon_node_dlg", None) is not None

    main_win.viewport._last_subsea_plr_barrel_dlg = None
    main_win._on_catalog_component_selected("1076")
    assert getattr(main_win.viewport, "_last_subsea_plr_barrel_dlg", None) is not None

    main_win.viewport._last_monopile_transition_piece_dlg = None
    main_win._on_catalog_component_selected("63")
    assert getattr(main_win.viewport, "_last_monopile_transition_piece_dlg", None) is not None

    main_win.viewport._last_floating_drydock_pontoon_dlg = None
    main_win._on_catalog_component_selected("1077")
    assert getattr(main_win.viewport, "_last_floating_drydock_pontoon_dlg", None) is not None

    # 5. Components Catalog Dock tree verification
    dock = ComponentsCatalogDock()
    found_s65 = False
    found_1076 = False
    found_s63 = False
    found_1077 = False

    for i in range(dock.tree.topLevelItemCount()):
        top_item = dock.tree.topLevelItem(i)
        for j in range(top_item.childCount()):
            child = top_item.child(j)
            name_txt = child.text(0)
            if "S65" in name_txt or "semi-sub" in name_txt.lower():
                found_s65 = True
            if "1076" in name_txt or "plr" in name_txt.lower():
                found_1076 = True
            if "S63" in name_txt or "monopile" in name_txt.lower():
                found_s63 = True
            if "1077" in name_txt or "drydock" in name_txt.lower():
                found_1077 = True

    assert found_s65, "S65 Semi-Sub Node not found in catalog dock"
    assert found_1076, "1076 PLR Barrel Skid not found in catalog dock"
    assert found_s63, "S63 Monopile TP not found in catalog dock"
    assert found_1077, "1077 Floating Drydock not found in catalog dock"

    main_win.close()
