"""
tests/test_viewport_phase50.py

Comprehensive Test Suite for Phase 50 Detailing & Viewport Parity:
1. FPSO Internal Turret Mooring Bearing Collar & Support Ring Girder (Tekla Component 1065 / Ctrl+Alt+3)
2. Marine Deepwater Breakwater Cellular Caisson Joint & Jarlan Wall (Tekla Macro S60 / Ctrl+Alt+4)
3. Subsea Christmas Tree Permanent Guide Base (PGB) & Gimbal Ring (Tekla Component 1064 / Ctrl+Alt+5)
4. Offshore Drilling Floor Rotary Table Substructure & Setback Truss (Tekla Macro S69 / Ctrl+Alt+6)
"""

import os
import pytest
from PySide6.QtCore import Qt, QPointF
from PySide6.QtGui import QKeyEvent
from PySide6.QtWidgets import QApplication

from core.connection_solver import TeklaComponentType

from core.offshore_internal_turret_mooring_engine import (
    OffshoreInternalTurretMooringParameters, OffshoreInternalTurretMooringReport,
    OffshoreInternalTurretMooringEngine, TurretMooringPattern
)
from gui.dialogs.offshore_internal_turret_mooring_dialog import (
    OffshoreInternalTurretMooringDialog, OffshoreInternalTurretMooringPreviewWidget
)

from core.marine_breakwater_caisson_node_engine import (
    MarineBreakwaterCaissonNodeParameters, MarineBreakwaterCaissonNodeReport,
    MarineBreakwaterCaissonNodeEngine, BreakwaterCaissonType
)
from gui.dialogs.marine_breakwater_caisson_node_dialog import (
    MarineBreakwaterCaissonNodeDialog, MarineBreakwaterCaissonNodePreviewWidget
)

from core.subsea_christmas_tree_guide_base_engine import (
    SubseaChristmasTreeGuideBaseParameters, SubseaChristmasTreeGuideBaseReport,
    SubseaChristmasTreeGuideBaseEngine, PgbGimbalType
)
from gui.dialogs.subsea_christmas_tree_guide_base_dialog import (
    SubseaChristmasTreeGuideBaseDialog, SubseaChristmasTreeGuideBasePreviewWidget
)

from core.offshore_drilling_rotary_table_substructure_engine import (
    OffshoreDrillingRotaryTableSubstructureParameters, OffshoreDrillingRotaryTableSubstructureReport,
    OffshoreDrillingRotaryTableSubstructureEngine, DrillFloorSubstructureType
)
from gui.dialogs.offshore_drilling_rotary_table_substructure_dialog import (
    OffshoreDrillingRotaryTableSubstructureDialog, OffshoreDrillingRotaryTableSubstructurePreviewWidget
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
# 1. FPSO INTERNAL TURRET MOORING COLLAR (1065)
# ==============================================================================

def test_offshore_internal_turret_mooring_engine():
    """Verifies Component 1065 FPSO Internal Turret Mooring Collar mechanics and 3D CAD element generation."""
    assert TeklaComponentType.OFFSHORE_INTERNAL_TURRET_MOORING_1065 == 1065

    params = OffshoreInternalTurretMooringParameters(
        turret_pattern=TurretMooringPattern.BOGIE_ROLLER_BEARING,
        steel_grade="S355ML (fy=355 MPa)",
        steel_yield_mpa=355.0,
        forging_grade="Forged Alloy 42CrMo4 QT (fy=690 MPa)",
        forging_yield_mpa=690.0,
        moonpool_diameter_mm=14000.0,
        moonpool_height_mm=18000.0,
        moonpool_wall_thk_mm=50.0,
        upper_ring_width_mm=2200.0,
        upper_ring_height_mm=2500.0,
        upper_ring_thk_mm=60.0,
        bogie_bearing_count=12,
        bogie_roller_width_mm=500.0,
        bogie_roller_dia_mm=900.0,
        radial_diaphragm_count=24,
        radial_diaphragm_thk_mm=35.0,
        chain_hawse_pipe_od_mm=750.0,
        chain_hawse_count=9,
        umbilical_i_tube_dia_mm=450.0,
        umbilical_i_tube_count=6,
        horizontal_storm_mooring_kn=22000.0,
        vertical_mooring_down_kn=15000.0,
    )

    engine = OffshoreInternalTurretMooringEngine(params)
    report = engine.calculate()

    assert isinstance(report, OffshoreInternalTurretMooringReport)
    assert report.status == "PASS"
    assert report.overall_utilization < 1.0
    assert report.bogie_hertz_utilization < 1.0
    assert report.ring_bending_utilization < 1.0
    assert report.moonpool_shear_utilization < 1.0
    assert report.diaphragm_utilization < 1.0
    assert report.hawse_utilization < 1.0

    # 3D CAD parametric geometry verification (>= 10 elements)
    elems1 = engine.generate_cad_elements((0.0, 0.0, 0.0), params)
    assert len(elems1) >= 10
    assert any("MOONPOOL" in e["type"] for e in elems1)
    assert any("UPPER_BEARING_RING" in e["type"] for e in elems1)
    assert any("LOWER_RADIAL_SLIDE" in e["type"] for e in elems1)
    assert any("BOGIE" in e["type"] for e in elems1)
    assert any("DIAPHRAGM" in e["type"] for e in elems1)
    assert any("HAWSE" in e["type"] for e in elems1)
    assert any("I_TUBE" in e["type"] for e in elems1)
    assert any("BAFFLE" in e["type"] for e in elems1)
    assert any("ANODE" in e["type"] for e in elems1)

    # Signature flexibility: (params,)
    elems2 = engine.generate_cad_elements(params)
    assert len(elems2) == len(elems1)


# ==============================================================================
# 2. MARINE BREAKWATER CAISSON NODE & JARLAN WALL (S60)
# ==============================================================================

def test_marine_breakwater_caisson_node_engine():
    """Verifies Macro S60 Marine Breakwater Caisson Node mechanics and 3D CAD element generation."""
    assert TeklaComponentType.MARINE_BREAKWATER_CAISSON_NODE_S60 == 60

    params = MarineBreakwaterCaissonNodeParameters(
        breakwater_type=BreakwaterCaissonType.PERFORATED_JARLAN,
        concrete_fck_mpa=45.0,
        steel_yield_mpa=500.0,
        caisson_length_mm=28000.0,
        caisson_width_mm=20000.0,
        caisson_height_mm=22000.0,
        outer_wall_thk_mm=700.0,
        bottom_slab_thk_mm=1200.0,
        jarlan_porosity_percent=25.0,
        jarlan_chamber_width_mm=5000.0,
        slot_width_mm=400.0,
        parapet_height_mm=4500.0,
        parapet_bullnose_radius_mm=1200.0,
        cell_count_x=4,
        cell_count_y=3,
        bulkhead_thk_mm=450.0,
        submerged_weight_kn=125000.0,
        water_depth_at_toe_m=18.0,
        significant_wave_height_m=9.5,
        gravel_bed_friction_coeff=0.60,
        allowable_bearing_kpa=650.0
    )

    engine = MarineBreakwaterCaissonNodeEngine(params)
    report = engine.calculate()

    assert isinstance(report, MarineBreakwaterCaissonNodeReport)
    assert report.status == "PASS"
    assert report.overall_utilization < 1.0
    assert report.sliding_utilization < 1.0
    assert report.overturning_ratio < 1.0
    assert report.bearing_utilization < 1.0
    assert report.jarlan_flexure_utilization < 1.0
    assert report.crown_wall_utilization < 1.0

    # 3D CAD parametric geometry verification (>= 10 elements)
    elems1 = engine.generate_cad_elements((0.0, 0.0, 0.0), params)
    assert len(elems1) >= 10
    assert any("CAISSON" in e["type"] for e in elems1)
    assert any("BOTTOM_SLAB" in e["type"] for e in elems1)
    assert any("BULKHEAD" in e["type"] for e in elems1)
    assert any("JARLAN" in e["type"] for e in elems1)
    assert any("PARAPET" in e["type"] for e in elems1)
    assert any("SHEAR_KEY" in e["type"] for e in elems1)
    assert any("TOE_BERM" in e["type"] for e in elems1)
    assert any("BOLLARD" in e["type"] for e in elems1)

    # Signature flexibility: (params,)
    elems2 = engine.generate_cad_elements(params)
    assert len(elems2) == len(elems1)


# ==============================================================================
# 3. SUBSEA CHRISTMAS TREE PERMANENT GUIDE BASE (1064)
# ==============================================================================

def test_subsea_christmas_tree_guide_base_engine():
    """Verifies Component 1064 Subsea Christmas Tree Guide Base mechanics and 3D CAD element generation."""
    assert TeklaComponentType.SUBSEA_CHRISTMAS_TREE_GUIDE_BASE_1064 == 1064

    params = SubseaChristmasTreeGuideBaseParameters(
        gimbal_type=PgbGimbalType.SPHERICAL_GIMBAL_SWIVEL,
        mudmat_size_mm=3800.0,
        mudmat_height_mm=850.0,
        base_plate_thk_mm=20.0,
        skirt_depth_mm=450.0,
        skirt_thk_mm=14.0,
        soil_undrained_shear_kpa=40.0,
        conductor_bore_dia_mm=762.0,
        conductor_housing_od_mm=1050.0,
        gimbal_swivel_angle_deg=5.0,
        gimbal_seat_thickness_mm=80.0,
        guide_post_spacing_mm=2500.0,
        guide_post_height_mm=2600.0,
        guide_cone_top_dia_mm=750.0,
        rov_panel_width_mm=800.0,
        tree_bop_landing_load_kn=4500.0,
        snag_wireline_pull_kn=850.0,
        anode_count=12,
        steel_yield_mpa=355.0,
        forging_yield_mpa=690.0
    )

    engine = SubseaChristmasTreeGuideBaseEngine(params)
    report = engine.calculate()

    assert isinstance(report, SubseaChristmasTreeGuideBaseReport)
    assert report.status == "PASS"
    assert report.overall_utilization < 1.0
    assert report.gimbal_bearing_utilization < 1.0
    assert report.conductor_hoop_utilization < 1.0
    assert report.mudmat_bearing_utilization < 1.0
    assert report.guide_post_impact_utilization < 1.0
    assert report.snag_overturning_ratio < 1.0
    assert report.anode_utilization < 1.0

    # 3D CAD parametric geometry verification (>= 10 elements)
    elems1 = engine.generate_cad_elements((0.0, 0.0, 0.0), params)
    assert len(elems1) >= 10
    assert any("MUDMAT" in e["type"] for e in elems1)
    assert any("SKIRT" in e["type"] for e in elems1)
    assert any("CONDUCTOR" in e["type"] for e in elems1)
    assert any("GIMBAL" in e["type"] for e in elems1)
    assert any("GUIDE" in e["type"] for e in elems1)
    assert any("FUNNEL" in e["type"] for e in elems1)
    assert any("LOCK_DOG" in e["type"] for e in elems1)
    assert any("ROV_HOT_STAB" in e["type"] for e in elems1)
    assert any("DIAGONAL" in e["type"] for e in elems1)
    assert any("ANODE" in e["type"] for e in elems1)

    # Signature flexibility: (params,)
    elems2 = engine.generate_cad_elements(params)
    assert len(elems2) == len(elems1)


# ==============================================================================
# 4. OFFSHORE DRILLING ROTARY TABLE SUBSTRUCTURE (S69)
# ==============================================================================

def test_offshore_drilling_rotary_table_substructure_engine():
    """Verifies Macro S69 Offshore Drilling Rotary Substructure mechanics and 3D CAD element generation."""
    assert TeklaComponentType.OFFSHORE_DRILLING_ROTARY_TABLE_SUBSTRUCTURE_S69 == 69

    params = OffshoreDrillingRotaryTableSubstructureParameters(
        substructure_type=DrillFloorSubstructureType.BOX_ON_BOX_SLINGSHOT,
        rotary_girder_span_mm=8500.0,
        rotary_girder_width_mm=1200.0,
        rotary_girder_depth_mm=2200.0,
        rotary_girder_wall_thk_mm=45.0,
        rotary_table_opening_dia_mm=1500.0,
        master_bushing_seat_od_mm=1800.0,
        well_collar_thk_mm=50.0,
        setback_transverse_w_mm=900.0,
        setback_transverse_h_mm=1800.0,
        setback_area_m2=48.0,
        wear_plate_thk_mm=20.0,
        knee_brace_od_mm=508.0,
        knee_brace_wt_mm=25.0,
        mousehole_dia_mm=350.0,
        rathole_dia_mm=350.0,
        rotary_hook_capacity_tonnes=1250.0,
        setback_capacity_tonnes=850.0,
        drilling_torque_knm=110.0,
        steel_yield_mpa=355.0,
        bolt_yield_mpa=900.0
    )

    engine = OffshoreDrillingRotaryTableSubstructureEngine(params)
    report = engine.calculate()

    assert isinstance(report, OffshoreDrillingRotaryTableSubstructureReport)
    assert report.status == "PASS"
    assert report.overall_utilization < 1.0
    assert report.rotary_flexure_utilization < 1.0
    assert report.web_shear_utilization < 1.0
    assert report.setback_flexure_utilization < 1.0
    assert report.knee_brace_buckling_utilization < 1.0
    assert report.bushing_bearing_utilization < 1.0
    assert report.torque_shear_utilization < 1.0

    # 3D CAD parametric geometry verification (>= 10 elements)
    elems1 = engine.generate_cad_elements((0.0, 0.0, 0.0), params)
    assert len(elems1) >= 10
    assert any("BOX_GIRDER" in e["type"] for e in elems1)
    assert any("ROTARY_TABLE_WELL" in e["type"] for e in elems1)
    assert any("SETBACK_TRANSFER" in e["type"] for e in elems1)
    assert any("WEAR_PLATE" in e["type"] for e in elems1)
    assert any("KNEE_BRACE" in e["type"] for e in elems1)
    assert any("MOUSEHOLE" in e["type"] for e in elems1)
    assert any("TORQUE_REACTION" in e["type"] for e in elems1)
    assert any("SKID_RAIL_CLAW" in e["type"] for e in elems1)
    assert any("SPLICE" in e["type"] for e in elems1)

    # Signature flexibility: (params,)
    elems2 = engine.generate_cad_elements(params)
    assert len(elems2) == len(elems1)



# ==============================================================================
# 5. DIALOGS & 2D PREVIEWS VERIFICATION
# ==============================================================================

def test_offshore_internal_turret_mooring_dialog(qapp):
    """Verifies OffshoreInternalTurretMooringDialog tabs, inputs, preview rendering and signals."""
    dlg = OffshoreInternalTurretMooringDialog()
    assert dlg.tabs.count() >= 3

    # Preview canvas
    preview = dlg.preview_widget
    assert isinstance(preview, OffshoreInternalTurretMooringPreviewWidget)
    preview.repaint()

    # Signals
    emitted = []
    dlg.turret_applied.connect(lambda p: emitted.append("turret_applied"))
    dlg.applied.connect(lambda p: emitted.append("applied"))
    dlg.create_elements_requested.connect(lambda p: emitted.append("create_elements_requested"))

    dlg._apply()
    assert "turret_applied" in emitted
    assert "applied" in emitted

    dlg._create_3d()
    assert "create_elements_requested" in emitted
    dlg.close()


def test_marine_breakwater_caisson_node_dialog(qapp):
    """Verifies MarineBreakwaterCaissonNodeDialog tabs, inputs, preview rendering and signals."""
    dlg = MarineBreakwaterCaissonNodeDialog()
    assert dlg.tabs.count() >= 3

    # Preview canvas
    preview = dlg.preview_widget
    assert isinstance(preview, MarineBreakwaterCaissonNodePreviewWidget)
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


def test_subsea_christmas_tree_guide_base_dialog(qapp):
    """Verifies SubseaChristmasTreeGuideBaseDialog tabs, inputs, preview rendering and signals."""
    dlg = SubseaChristmasTreeGuideBaseDialog()
    assert dlg.tabs.count() >= 3

    # Preview canvas
    preview = dlg.preview_widget
    assert isinstance(preview, SubseaChristmasTreeGuideBasePreviewWidget)
    preview.repaint()

    # Signals
    emitted = []
    dlg.guide_base_applied.connect(lambda p: emitted.append("guide_base_applied"))
    dlg.pgb_applied.connect(lambda p: emitted.append("pgb_applied"))
    dlg.applied.connect(lambda p: emitted.append("applied"))
    dlg.create_elements_requested.connect(lambda p: emitted.append("create_elements_requested"))

    dlg._apply()
    assert "guide_base_applied" in emitted
    assert "pgb_applied" in emitted
    assert "applied" in emitted

    dlg._create_3d()
    assert "create_elements_requested" in emitted
    dlg.close()


def test_offshore_drilling_rotary_table_substructure_dialog(qapp):
    """Verifies OffshoreDrillingRotaryTableSubstructureDialog tabs, inputs, preview rendering and signals."""
    dlg = OffshoreDrillingRotaryTableSubstructureDialog()
    assert dlg.tabs.count() >= 3

    # Preview canvas
    preview = dlg.preview_widget
    assert isinstance(preview, OffshoreDrillingRotaryTableSubstructurePreviewWidget)
    preview.repaint()

    # Signals
    emitted = []
    dlg.rotary_substructure_applied.connect(lambda p: emitted.append("rotary_substructure_applied"))
    dlg.applied.connect(lambda p: emitted.append("applied"))
    dlg.create_elements_requested.connect(lambda p: emitted.append("create_elements_requested"))

    dlg._apply()
    assert "rotary_substructure_applied" in emitted
    assert "applied" in emitted

    dlg._create_3d()
    assert "create_elements_requested" in emitted
    dlg.close()


# ==============================================================================
# 9. VIEWPORT SHORTCUTS & ACTIONS VERIFICATION
# ==============================================================================

def test_viewport_shortcuts_and_actions_phase50(qapp):
    """Verifies keyboard shortcuts (Ctrl+Alt+3, Ctrl+Alt+4, Ctrl+Alt+5, Ctrl+Alt+6) and dialog openers in Viewport3D."""
    viewport = Viewport3D()

    # 1. Dialog Opener Invocations
    dlg1 = viewport.open_offshore_internal_turret_mooring_dialog()
    assert isinstance(dlg1, OffshoreInternalTurretMooringDialog)
    assert hasattr(viewport, "_last_offshore_internal_turret_mooring_dlg")

    dlg2 = viewport.open_marine_breakwater_caisson_node_dialog()
    assert isinstance(dlg2, MarineBreakwaterCaissonNodeDialog)
    assert hasattr(viewport, "_last_marine_breakwater_caisson_node_dlg")

    dlg3 = viewport.open_subsea_christmas_tree_guide_base_dialog()
    assert isinstance(dlg3, SubseaChristmasTreeGuideBaseDialog)
    assert hasattr(viewport, "_last_subsea_christmas_tree_guide_base_dlg")

    dlg4 = viewport.open_offshore_drilling_rotary_table_substructure_dialog()
    assert isinstance(dlg4, OffshoreDrillingRotaryTableSubstructureDialog)
    assert hasattr(viewport, "_last_offshore_drilling_rotary_table_substructure_dlg")

    # 2. KeyPressEvent: Ctrl+Alt+3 (FPSO Internal Turret Mooring 1065)
    viewport._last_offshore_internal_turret_mooring_dlg = None
    event1 = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_3, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier)
    viewport.keyPressEvent(event1)
    assert viewport._last_offshore_internal_turret_mooring_dlg is not None

    # 3. KeyPressEvent: Ctrl+Alt+4 (Breakwater Caisson S60)
    viewport._last_marine_breakwater_caisson_node_dlg = None
    event2 = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_4, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier)
    viewport.keyPressEvent(event2)
    assert viewport._last_marine_breakwater_caisson_node_dlg is not None

    # 4. KeyPressEvent: Ctrl+Alt+5 (Subsea Tree PGB 1064)
    viewport._last_subsea_christmas_tree_guide_base_dlg = None
    event3 = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_5, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier)
    viewport.keyPressEvent(event3)
    assert viewport._last_subsea_christmas_tree_guide_base_dlg is not None

    # 5. KeyPressEvent: Ctrl+Alt+6 (Rotary Substructure S69)
    viewport._last_offshore_drilling_rotary_table_substructure_dlg = None
    event4 = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_6, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier)
    viewport.keyPressEvent(event4)
    assert viewport._last_offshore_drilling_rotary_table_substructure_dlg is not None

    # 6. Context Menu Actions
    menu = viewport.show_context_menu(QPointF(0, 0), exec_menu=False)
    actions = [a.text() for a in menu.actions() if a.text()]
    assert any("Offshore FPSO Internal Turret Mooring" in a and "Ctrl+Alt+3" in a for a in actions)
    assert any("Marine Breakwater Caisson Node & Jarlan Wall" in a and "Ctrl+Alt+4" in a for a in actions)
    assert any("Subsea Christmas Tree Permanent Guide Base" in a and "Ctrl+Alt+5" in a for a in actions)
    assert any("Offshore Drilling Rotary Table Substructure" in a and "Ctrl+Alt+6" in a for a in actions)


# ==============================================================================
# 10. MAIN WINDOW RIBBON, DISPATCHER & CATALOG DOCK VERIFICATION
# ==============================================================================

def test_main_window_ribbon_and_catalog_phase50(qapp):
    """Verifies MainWindow Ribbon buttons, macro clean dispatcher, keywords, and ComponentsCatalogDock."""
    main_win = MainWindow()

    # 1. Macro clean dispatcher: "1065"
    main_win.viewport._last_offshore_internal_turret_mooring_dlg = None
    main_win._on_catalog_component_selected("1065")
    assert main_win.viewport._last_offshore_internal_turret_mooring_dlg is not None

    # 2. Macro clean dispatcher: "60" / "s60"
    main_win.viewport._last_marine_breakwater_caisson_node_dlg = None
    main_win._on_catalog_component_selected("s60")
    assert main_win.viewport._last_marine_breakwater_caisson_node_dlg is not None

    # 3. Macro clean dispatcher: "1064"
    main_win.viewport._last_subsea_christmas_tree_guide_base_dlg = None
    main_win._on_catalog_component_selected("1064")
    assert main_win.viewport._last_subsea_christmas_tree_guide_base_dlg is not None

    # 4. Macro clean dispatcher: "69" / "s69"
    main_win.viewport._last_offshore_drilling_rotary_table_substructure_dlg = None
    main_win._on_catalog_component_selected("s69")
    assert main_win.viewport._last_offshore_drilling_rotary_table_substructure_dlg is not None

    # 5. Fallback keyword matching
    main_win.viewport._last_offshore_internal_turret_mooring_dlg = None
    main_win._on_catalog_component_selected({"name": "FPSO internal turret mooring bearing collar & support ring girder (1065)", "category": "Steel-Specialized"})
    assert main_win.viewport._last_offshore_internal_turret_mooring_dlg is not None

    main_win.viewport._last_marine_breakwater_caisson_node_dlg = None
    main_win._on_catalog_component_selected({"name": "Marine deepwater breakwater cellular caisson joint & Jarlan wall (S60)", "category": "Steel-Specialized"})
    assert main_win.viewport._last_marine_breakwater_caisson_node_dlg is not None

    main_win.viewport._last_subsea_christmas_tree_guide_base_dlg = None
    main_win._on_catalog_component_selected({"name": "Subsea Christmas tree permanent guide base & gimbal ring (1064)", "category": "Steel-Specialized"})
    assert main_win.viewport._last_subsea_christmas_tree_guide_base_dlg is not None

    main_win.viewport._last_offshore_drilling_rotary_table_substructure_dlg = None
    main_win._on_catalog_component_selected({"name": "Offshore drilling rotary table substructure & setback truss (S69)", "category": "Steel-Specialized"})
    assert main_win.viewport._last_offshore_drilling_rotary_table_substructure_dlg is not None

    # 6. Components Catalog Dock Tree Items
    dock = ComponentsCatalogDock()
    found_1065 = False
    found_s60 = False
    found_1064 = False
    found_s69 = False

    for i in range(dock.tree.topLevelItemCount()):
        top_item = dock.tree.topLevelItem(i)
        for j in range(top_item.childCount()):
            child = top_item.child(j)
            name_txt = child.text(0)
            if "1065" in name_txt or "turret mooring" in name_txt.lower():
                found_1065 = True
            if "S60" in name_txt or "breakwater" in name_txt.lower():
                found_s60 = True
            if "1064" in name_txt or "guide base" in name_txt.lower():
                found_1064 = True
            if "S69" in name_txt or "rotary" in name_txt.lower():
                found_s69 = True

    assert found_1065, "1065 FPSO Internal Turret Mooring not found in catalog dock"
    assert found_s60, "S60 Marine Breakwater Caisson Node not found in catalog dock"
    assert found_1064, "1064 Subsea Christmas Tree Guide Base not found in catalog dock"
    assert found_s69, "S69 Offshore Drilling Rotary Substructure not found in catalog dock"

    main_win.close()
