"""
tests/test_viewport_phase48.py

Comprehensive Test Suite for Phase 48 Detailing & Viewport Parity:
1. Subsea Pipeline Gravity Anchor Box & Articulated Tie-Back Yoke (Tekla Component 1069 / Ctrl+Shift+5)
2. Offshore Monopod Clamp Node & Friction Grip Ring Sleeve (Tekla Macro S64 / Ctrl+Shift+6)
3. Harbor Quay Wall Tie-Back Rod, Waling Beam & Deadman Anchor (Tekla Macro S58 / Ctrl+Shift+7)
4. Dynamic Subsea Power Cable Touchdown Protection & Bending Restrictor Arch (Tekla Component 1068 / Ctrl+Shift+8)
"""

import os
import pytest
from PySide6.QtCore import Qt, QPointF
from PySide6.QtGui import QKeyEvent
from PySide6.QtWidgets import QApplication

from core.connection_solver import TeklaComponentType

from core.subsea_pipeline_gravity_anchor_engine import (
    SubseaPipelineGravityAnchorParameters, SubseaPipelineGravityAnchorReport,
    SubseaPipelineGravityAnchorEngine
)
from gui.dialogs.subsea_pipeline_gravity_anchor_dialog import (
    SubseaPipelineGravityAnchorDialog, SubseaPipelineGravityAnchorPreviewWidget
)

from core.offshore_monopod_clamp_node_engine import (
    OffshoreMonopodClampNodeParameters, OffshoreMonopodClampNodeReport,
    OffshoreMonopodClampNodeEngine, MonopodBracePattern
)
from gui.dialogs.offshore_monopod_clamp_node_dialog import (
    OffshoreMonopodClampNodeDialog, OffshoreMonopodClampNodePreviewWidget
)

from core.quay_wall_tieback_waling_engine import (
    QuayWallTiebackWalingParameters, QuayWallTiebackWalingReport,
    QuayWallTiebackWalingEngine, WalingProfileType
)
from gui.dialogs.quay_wall_tieback_waling_dialog import (
    QuayWallTiebackWalingDialog, QuayWallTiebackWalingPreviewWidget
)

from core.dynamic_cable_bend_restrictor_engine import (
    DynamicCableBendRestrictorParameters, DynamicCableBendRestrictorReport,
    DynamicCableBendRestrictorEngine, RestrictorVertebraeMaterial
)
from gui.dialogs.dynamic_cable_bend_restrictor_dialog import (
    DynamicCableBendRestrictorDialog, DynamicCableBendRestrictorPreviewWidget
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
# 1. SUBSEA PIPELINE GRAVITY ANCHOR BOX & YOKE (1069)
# ==============================================================================

def test_subsea_pipeline_gravity_anchor_engine():
    """Verifies Component 1069 Subsea Pipeline Gravity Anchor mechanics and 3D CAD element generation."""
    assert TeklaComponentType.SUBSEA_PIPELINE_GRAVITY_ANCHOR_1069 == 1069

    params = SubseaPipelineGravityAnchorParameters(
        pipeline_od_mm=508.0,
        pipeline_wt_mm=25.4,
        mudmat_length_mm=10000.0,
        mudmat_width_mm=7500.0,
        mudmat_height_mm=1400.0,
        base_plate_thk_mm=25.0,
        ballast_mass_tonnes=180.0,
        skirt_depth_mm=600.0,
        seabed_shear_strength_kpa=25.0,
        pivot_pin_dia_mm=220.0,
        pin_yield_mpa=750.0,
        yoke_arm_width_mm=350.0,
        yoke_arm_thk_mm=30.0,
        clamp_length_mm=1800.0,
        pipeline_walking_force_kn=2200.0,
        anode_count=16,
        anode_weight_kg=200.0,
        design_life_years=30.0
    )

    engine = SubseaPipelineGravityAnchorEngine(params)
    report = engine.calculate()

    assert isinstance(report, SubseaPipelineGravityAnchorReport)
    assert report.is_adequate is True
    assert report.pin_shear_utilization < 1.0
    assert report.pin_bearing_utilization < 1.0
    assert report.yoke_arm_utilization < 1.0
    assert report.clamp_slip_utilization < 1.0
    assert report.sliding_utilization < 1.0
    assert report.overturning_ratio <= 1.0
    assert report.cathodic_protection_utilization <= 1.0

    # 3D CAD parametric geometry elements
    elements = engine.generate_cad_elements((0.0, 0.0, 0.0), params)
    assert len(elements) >= 10
    names = [el.get("name", "") for el in elements]
    assert any("Mudmat Ballast Box Foundation" in n for n in names)
    assert any("Seabed Penetration Skirts" in n for n in names)
    assert any("Internal Ballast Bulkheads" in n for n in names)
    assert any("Central Shear Anchor Stand" in n for n in names)
    assert any("Articulated Swivel Yoke Arms" in n for n in names)
    assert any("Forged Alloy Swivel Pin" in n for n in names)
    assert any("Pipeline Collar Clamp Lower Half" in n for n in names)
    assert any("Pipeline Collar Clamp Upper Half" in n for n in names)
    assert any("Clamp Stud Bolt Array" in n for n in names)
    assert any("Sacrificial Stand-off Anodes" in n for n in names)


def test_subsea_pipeline_gravity_anchor_dialog_and_preview(qapp):
    """Verifies Subsea Pipeline Gravity Anchor Dialog UI, live preview rendering, and signal emissions."""
    params = SubseaPipelineGravityAnchorParameters()
    dialog = SubseaPipelineGravityAnchorDialog(params=params)

    assert isinstance(dialog.preview_widget, SubseaPipelineGravityAnchorPreviewWidget)
    assert dialog.tabs.count() == 4

    dialog.preview_widget.resize(450, 300)
    dialog.preview_widget.repaint()

    applied_emitted = []
    dialog.applied.connect(lambda p: applied_emitted.append(p))
    dialog._apply()
    assert len(applied_emitted) == 1

    create_emitted = []
    dialog.create_elements_requested.connect(lambda p: create_emitted.append(p))
    dialog._create_3d()
    assert len(create_emitted) == 1


# ==============================================================================
# 2. OFFSHORE MONOPOD CLAMP NODE & SLEEVE (S64)
# ==============================================================================

def test_offshore_monopod_clamp_node_engine():
    """Verifies Macro S64 Offshore Monopod Clamp Node mechanics and 3D CAD element generation."""
    assert TeklaComponentType.OFFSHORE_MONOPOD_CLAMP_NODE_S64 == 64

    params = OffshoreMonopodClampNodeParameters(
        pattern=MonopodBracePattern.TRIPOD_3_BRACES,
        caisson_od_mm=2200.0,
        caisson_wt_mm=50.0,
        clamp_shell_thk_mm=65.0,
        clamp_height_mm=3800.0,
        lining_friction_coeff=0.40,
        flange_bolt_count=16,
        flange_bolt_dia_mm=56.0,
        brace_stub_od_mm=914.4,
        brace_stub_wt_mm=35.0,
        brace_batter_angle_deg=45.0,
        radial_gusset_thk_mm=50.0,
        brace_axial_reaction_kn=7500.0,
        horizontal_wave_shear_kn=3200.0
    )

    engine = OffshoreMonopodClampNodeEngine(params)
    report = engine.calculate()

    assert isinstance(report, OffshoreMonopodClampNodeReport)
    assert report.is_adequate is True
    assert report.axial_slip_utilization < 1.0
    assert report.bolt_tension_utilization < 1.0
    assert report.clamp_hoop_utilization < 1.0
    assert report.gusset_shear_utilization < 1.0
    assert report.brace_axial_utilization < 1.0
    assert report.fatigue_utilization <= 1.0

    # 3D CAD parametric geometry elements
    elements = engine.generate_cad_elements((0.0, 0.0, 0.0), params)
    assert len(elements) >= 10
    names = [el.get("name", "") for el in elements]
    assert any("Central Conductor Caisson Column" in n for n in names)
    assert any("Split Clamp Semicircular Front Shell" in n for n in names)
    assert any("Split Clamp Semicircular Rear Shell" in n for n in names)
    assert any("Longitudinal Bolting Flanges" in n for n in names)
    assert any("Pretensioned Clamping Stud Array" in n for n in names)
    assert any("Radial Gusset Shear Stiffeners" in n for n in names)
    assert any("Diagonal Outrigger Brace Stubs" in n for n in names)
    assert any("Internal High-Friction Lining" in n for n in names)
    assert any("Axial Shear Stopper Rings" in n for n in names)
    assert any("Clamp Bracelet Sacrificial Anodes" in n for n in names)


def test_offshore_monopod_clamp_node_dialog_and_preview(qapp):
    """Verifies Offshore Monopod Clamp Node Dialog UI, live preview rendering, and signal emissions."""
    params = OffshoreMonopodClampNodeParameters()
    dialog = OffshoreMonopodClampNodeDialog(params=params)

    assert isinstance(dialog.preview_widget, OffshoreMonopodClampNodePreviewWidget)
    assert dialog.tabs.count() == 4

    dialog.preview_widget.resize(450, 300)
    dialog.preview_widget.repaint()

    applied_emitted = []
    dialog.applied.connect(lambda p: applied_emitted.append(p))
    dialog._apply()
    assert len(applied_emitted) == 1

    create_emitted = []
    dialog.create_elements_requested.connect(lambda p: create_emitted.append(p))
    dialog._create_3d()
    assert len(create_emitted) == 1


# ==============================================================================
# 3. HARBOR QUAY WALL TIE-BACK & WALING (S58)
# ==============================================================================

def test_quay_wall_tieback_waling_engine():
    """Verifies Macro S58 Quay Wall Tie-Back Waling mechanics and 3D CAD element generation."""
    assert TeklaComponentType.QUAY_WALL_TIEBACK_WALING_S58 == 58

    params = QuayWallTiebackWalingParameters(
        waling_type=WalingProfileType.TWIN_CHANNEL_UPN,
        tie_rod_diameter_mm=95.0,
        tie_rod_spacing_m=3.0,
        tie_rod_length_m=24.0,
        inclination_angle_deg=3.0,
        has_articulated_ball_hinge=True,
        waling_profile="2x UPN400",
        anchor_plate_length_mm=450.0,
        anchor_plate_width_mm=450.0,
        anchor_plate_thk_mm=50.0,
        deadman_wall_height_m=4.5,
        deadman_distance_m=24.0,
        factored_tie_force_kn=1250.0,
        deadman_passive_cap_kn=2100.0
    )

    engine = QuayWallTiebackWalingEngine(params)
    report = engine.calculate()

    assert isinstance(report, QuayWallTiebackWalingReport)
    assert report.is_adequate is True
    assert report.tie_rod_tension_utilization < 1.0
    assert report.waling_bending_utilization < 1.0
    assert report.plate_bearing_utilization < 1.0
    assert report.deadman_passive_fos >= 1.50
    assert report.deadman_capacity_utilization < 1.0

    # 3D CAD parametric geometry elements
    elements = engine.generate_cad_elements((0.0, 0.0, 0.0), params)
    assert len(elements) >= 10
    names = [el.get("name", "") for el in elements]
    assert any("Front Sheet Pile Quay Wall" in n for n in names)
    assert any("Continuous Twin Waling Channels" in n for n in names)
    assert any("Waling Spacer Diaphragms" in n for n in names)
    assert any("High-Strength Tie-Rod Bars" in n for n in names)
    assert any("Front Spherical Hinge Anchor Plates" in n for n in names)
    assert any("Forged Turnbuckle Adjusters" in n for n in names)
    assert any("Rear Deadman Anchor Wall" in n for n in names)
    assert any("Rear Deadman Waling Beam" in n for n in names)
    assert any("Rear Locking Anchor Plates" in n for n in names)
    assert any("Waling Bracket Corbel Supports" in n for n in names)


def test_quay_wall_tieback_waling_dialog_and_preview(qapp):
    """Verifies Quay Wall Tie-Back Waling Dialog UI, live preview rendering, and signal emissions."""
    params = QuayWallTiebackWalingParameters()
    dialog = QuayWallTiebackWalingDialog(params=params)

    assert isinstance(dialog.preview_widget, QuayWallTiebackWalingPreviewWidget)
    assert dialog.tabs.count() == 4

    dialog.preview_widget.resize(450, 300)
    dialog.preview_widget.repaint()

    applied_emitted = []
    dialog.applied.connect(lambda p: applied_emitted.append(p))
    dialog._apply()
    assert len(applied_emitted) == 1

    create_emitted = []
    dialog.create_elements_requested.connect(lambda p: create_emitted.append(p))
    dialog._create_3d()
    assert len(create_emitted) == 1


# ==============================================================================
# 4. DYNAMIC SUBSEA POWER CABLE BEND RESTRICTOR (1068)
# ==============================================================================

def test_dynamic_cable_bend_restrictor_engine():
    """Verifies Component 1068 Dynamic Cable Touchdown Restrictor mechanics and 3D CAD element generation."""
    assert TeklaComponentType.DYNAMIC_CABLE_BEND_RESTRICTOR_1068 == 1068

    params = DynamicCableBendRestrictorParameters(
        material_type=RestrictorVertebraeMaterial.POLYURETHANE_ELASTOMER,
        cable_outer_dia_mm=180.0,
        cable_min_bend_radius_m=3.5,
        restrictor_length_m=9.0,
        vertebrae_outer_dia_mm=420.0,
        vertebrae_pitch_length_mm=250.0,
        lock_angle_deg=4.0,
        arch_span_length_mm=7500.0,
        arch_width_mm=5500.0,
        arch_apex_height_mm=1600.0,
        submerged_arch_weight_kn=260.0,
        skirt_depth_mm=350.0,
        bellmouth_flair_dia_mm=600.0,
        clamp_length_mm=1200.0,
        clamp_bolt_count=8,
        clamp_bolt_dia_mm=36.0,
        dynamic_cable_tension_kn=380.0,
        extreme_bending_moment_knm=45.0,
        anode_count=6,
        anode_weight_kg=90.0
    )

    engine = DynamicCableBendRestrictorEngine(params)
    report = engine.calculate()

    assert isinstance(report, DynamicCableBendRestrictorReport)
    assert report.is_adequate is True
    assert report.mbr_utilization <= 1.0
    assert report.bending_moment_utilization < 1.0
    assert report.vertebrae_stress_utilization < 1.0
    assert report.clamp_slip_utilization < 1.0
    assert report.arch_sliding_utilization < 1.0
    assert report.arch_overturning_ratio <= 1.0
    assert report.cathodic_protection_utilization <= 1.0

    # 3D CAD parametric geometry elements
    elements = engine.generate_cad_elements((0.0, 0.0, 0.0), params)
    assert len(elements) >= 10
    names = [el.get("name", "") for el in elements]
    assert any("Seabed Mudmat Arch Base Frame" in n for n in names)
    assert any("Seabed Penetration Skirts" in n for n in names)
    assert any("Tubular Arch Support Legs" in n for n in names)
    assert any("Curved Cable Support Saddle Bed" in n for n in names)
    assert any("Interlocking Bend Restrictor Vertebrae" in n for n in names)
    assert any("Dynamic Subsea Power Cable Core" in n for n in names)
    assert any("Flared Bellmouth Entry Funnel" in n for n in names)
    assert any("Touchdown Clamp Keeper Plate" in n for n in names)
    assert any("Clamp Stud Bolts Array" in n for n in names)
    assert any("Cathodic Protection Sacrificial Anodes" in n for n in names)


def test_dynamic_cable_bend_restrictor_dialog_and_preview(qapp):
    """Verifies Dynamic Cable Bend Restrictor Dialog UI, live preview rendering, and signal emissions."""
    params = DynamicCableBendRestrictorParameters()
    dialog = DynamicCableBendRestrictorDialog(params=params)

    assert isinstance(dialog.preview_widget, DynamicCableBendRestrictorPreviewWidget)
    assert dialog.tabs.count() == 4

    dialog.preview_widget.resize(450, 300)
    dialog.preview_widget.repaint()

    applied_emitted = []
    dialog.applied.connect(lambda p: applied_emitted.append(p))
    dialog._apply()
    assert len(applied_emitted) == 1

    create_emitted = []
    dialog.create_elements_requested.connect(lambda p: create_emitted.append(p))
    dialog._create_3d()
    assert len(create_emitted) == 1


# ==============================================================================
# 5. VIEWPORT SHORTCUTS & ACTIONS VERIFICATION (PHASE 48)
# ==============================================================================

def test_viewport_shortcuts_and_actions_phase48(qapp):
    """Verifies keyboard shortcuts (Ctrl+Shift+5..8) and dialog opener methods in Viewport3D."""
    viewport = Viewport3D()

    # 1. Dialog Opener Invocations
    dlg1 = viewport.open_subsea_pipeline_gravity_anchor_dialog()
    assert isinstance(dlg1, SubseaPipelineGravityAnchorDialog)
    assert hasattr(viewport, "_last_subsea_pipeline_gravity_anchor_dlg")

    dlg2 = viewport.open_offshore_monopod_clamp_node_dialog()
    assert isinstance(dlg2, OffshoreMonopodClampNodeDialog)
    assert hasattr(viewport, "_last_offshore_monopod_clamp_node_dlg")

    dlg3 = viewport.open_quay_wall_tieback_waling_dialog()
    assert isinstance(dlg3, QuayWallTiebackWalingDialog)
    assert hasattr(viewport, "_last_quay_wall_tieback_waling_dlg")

    dlg4 = viewport.open_dynamic_cable_bend_restrictor_dialog()
    assert isinstance(dlg4, DynamicCableBendRestrictorDialog)
    assert hasattr(viewport, "_last_dynamic_cable_bend_restrictor_dlg")

    # 2. KeyPressEvent: Ctrl+Shift+5 (Gravity Anchor 1069)
    viewport._last_subsea_pipeline_gravity_anchor_dlg = None
    event1 = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_5, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier)
    viewport.keyPressEvent(event1)
    assert viewport._last_subsea_pipeline_gravity_anchor_dlg is not None

    # 3. KeyPressEvent: Ctrl+Shift+6 (Monopod Clamp S64)
    viewport._last_offshore_monopod_clamp_node_dlg = None
    event2 = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_6, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier)
    viewport.keyPressEvent(event2)
    assert viewport._last_offshore_monopod_clamp_node_dlg is not None

    # 4. KeyPressEvent: Ctrl+Shift+7 (Quay Tie-Back S58)
    viewport._last_quay_wall_tieback_waling_dlg = None
    event3 = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_7, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier)
    viewport.keyPressEvent(event3)
    assert viewport._last_quay_wall_tieback_waling_dlg is not None

    # 5. KeyPressEvent: Ctrl+Shift+8 (Cable Restrictor 1068)
    viewport._last_dynamic_cable_bend_restrictor_dlg = None
    event4 = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_8, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier)
    viewport.keyPressEvent(event4)
    assert viewport._last_dynamic_cable_bend_restrictor_dlg is not None

    # 6. Context Menu Actions
    menu = viewport.show_context_menu(QPointF(0, 0), exec_menu=False)
    actions = [a.text() for a in menu.actions() if a.text()]
    assert any("Subsea Pipeline Gravity Anchor" in a and "Ctrl+Shift+5" in a for a in actions)
    assert any("Offshore Monopod Clamp" in a and "Ctrl+Shift+6" in a for a in actions)
    assert any("Quay Wall Tie-Back" in a and "Ctrl+Shift+7" in a for a in actions)
    assert any("Dynamic Cable Bend Restrictor" in a and "Ctrl+Shift+8" in a for a in actions)


# ==============================================================================
# 6. MAIN WINDOW RIBBON, DISPATCHER & CATALOG DOCK VERIFICATION (PHASE 48)
# ==============================================================================

def test_main_window_ribbon_and_catalog_phase48(qapp):
    """Verifies MainWindow Ribbon buttons, macro clean dispatcher, keywords, and ComponentsCatalogDock."""
    main_win = MainWindow()

    # 1. Macro clean dispatcher: "1069"
    main_win.viewport._last_subsea_pipeline_gravity_anchor_dlg = None
    main_win._on_catalog_component_selected("1069")
    assert main_win.viewport._last_subsea_pipeline_gravity_anchor_dlg is not None

    # 2. Macro clean dispatcher: "64" / "s64"
    main_win.viewport._last_offshore_monopod_clamp_node_dlg = None
    main_win._on_catalog_component_selected("s64")
    assert main_win.viewport._last_offshore_monopod_clamp_node_dlg is not None

    # 3. Macro clean dispatcher: "58" / "s58"
    main_win.viewport._last_quay_wall_tieback_waling_dlg = None
    main_win._on_catalog_component_selected("s58")
    assert main_win.viewport._last_quay_wall_tieback_waling_dlg is not None

    # 4. Macro clean dispatcher: "1068"
    main_win.viewport._last_dynamic_cable_bend_restrictor_dlg = None
    main_win._on_catalog_component_selected("1068")
    assert main_win.viewport._last_dynamic_cable_bend_restrictor_dlg is not None

    # 5. Fallback keyword matching
    main_win.viewport._last_subsea_pipeline_gravity_anchor_dlg = None
    main_win._on_catalog_component_selected({"name": "Subsea pipeline gravity anchor box & articulated yoke (1069)", "category": "Steel-Specialized"})
    assert main_win.viewport._last_subsea_pipeline_gravity_anchor_dlg is not None

    main_win.viewport._last_offshore_monopod_clamp_node_dlg = None
    main_win._on_catalog_component_selected({"name": "Offshore monopod clamp node & friction grip sleeve (S64)", "category": "Steel-Specialized"})
    assert main_win.viewport._last_offshore_monopod_clamp_node_dlg is not None

    main_win.viewport._last_quay_wall_tieback_waling_dlg = None
    main_win._on_catalog_component_selected({"name": "Harbor quay wall tie-back rod, waling & deadman (S58)", "category": "Steel-Specialized"})
    assert main_win.viewport._last_quay_wall_tieback_waling_dlg is not None

    main_win.viewport._last_dynamic_cable_bend_restrictor_dlg = None
    main_win._on_catalog_component_selected({"name": "Subsea dynamic cable touchdown protection & restrictor (1068)", "category": "Steel-Specialized"})
    assert main_win.viewport._last_dynamic_cable_bend_restrictor_dlg is not None

    # 6. Components Catalog Dock Tree Items
    dock = ComponentsCatalogDock()
    found_1069 = False
    found_s64 = False
    found_s58 = False
    found_1068 = False

    for i in range(dock.tree.topLevelItemCount()):
        top_item = dock.tree.topLevelItem(i)
        for j in range(top_item.childCount()):
            child = top_item.child(j)
            name_txt = child.text(0)
            if "1069" in name_txt or "gravity anchor" in name_txt.lower():
                found_1069 = True
            if "S64" in name_txt or "monopod" in name_txt.lower():
                found_s64 = True
            if "S58" in name_txt or "tie-back" in name_txt.lower():
                found_s58 = True
            if "1068" in name_txt or "restrictor" in name_txt.lower():
                found_1068 = True

    assert found_1069, "1069 Gravity Anchor not found in catalog dock"
    assert found_s64, "S64 Monopod Clamp not found in catalog dock"
    assert found_s58, "S58 Quay Wall Tieback not found in catalog dock"
    assert found_1068, "1068 Cable Restrictor not found in catalog dock"

    main_win.close()
