"""
tests/test_viewport_phase47.py

Comprehensive Test Suite for Phase 47 Detailing & Viewport Parity:
1. Subsea Wellhead Protective Structure & Overtrawlable Trapeze (Tekla Macro S67 / Ctrl+Shift+1)
2. Offshore Spar Hull Keel Trunnion & Mid-Depth Truss Node (Tekla Component 1090 / Ctrl+Shift+2)
3. Offshore Wind Jacket Leg Skirt Sleeve Pile Cluster & Grout Seal (Tekla Macro S61 / Ctrl+Shift+3)
4. Marine Quayside Ro-Ro Ferry Linkspan Ramp & Kingpost Hinge (Tekla Component 1071 / Ctrl+Shift+4)
"""

import os
import pytest
from PySide6.QtCore import Qt, QPointF
from PySide6.QtGui import QKeyEvent, QAction
from PySide6.QtWidgets import QApplication

from core.connection_solver import TeklaComponentType

from core.subsea_wellhead_protector_engine import (
    SubseaWellheadProtectorParameters, SubseaWellheadProtectorReport,
    SubseaWellheadProtectorEngine, ProtectorFrameStyle
)
from gui.dialogs.subsea_wellhead_protector_dialog import (
    SubseaWellheadProtectorDialog, SubseaWellheadProtectorPreviewWidget
)

from core.spar_hull_keel_trunnion_engine import (
    SparHullKeelTrunnionParameters, SparHullKeelTrunnionReport,
    SparHullKeelTrunnionEngine, SparHullTrunnionType
)
from gui.dialogs.spar_hull_keel_trunnion_dialog import (
    SparHullKeelTrunnionDialog, SparHullKeelTrunnionPreviewWidget
)

from core.offshore_jacket_skirt_sleeve_engine import (
    OffshoreJacketSkirtSleeveParameters, OffshoreJacketSkirtSleeveReport,
    OffshoreJacketSkirtSleeveEngine, SkirtSleeveConfiguration
)
from gui.dialogs.offshore_jacket_skirt_sleeve_dialog import (
    OffshoreJacketSkirtSleeveDialog, OffshoreJacketSkirtSleevePreviewWidget
)

from core.roro_linkspan_ramp_engine import (
    RoRoLinkspanRampParameters, RoRoLinkspanRampReport,
    RoRoLinkspanRampEngine, LinkspanSupportType
)
from gui.dialogs.roro_linkspan_ramp_dialog import (
    RoRoLinkspanRampDialog, RoRoLinkspanRampPreviewWidget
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
# 1. SUBSEA WELLHEAD PROTECTOR TRAPEZE (MACRO S67 / NORSOK U-001 / DNV-RP-F111)
# ==============================================================================

def test_subsea_wellhead_protector_mechanics(qapp):
    """Verifies Macro S67 Subsea Wellhead Protective Structure mechanics and 3D CAD element generation."""
    assert TeklaComponentType.SUBSEA_WELLHEAD_PROTECTOR_S67 == 67

    params = SubseaWellheadProtectorParameters(
        frame_style=ProtectorFrameStyle.PYRAMIDAL_TRAPEZE_4LEGS,
        base_length_mm=8500.0,
        base_width_mm=8500.0,
        top_length_mm=3500.0,
        top_width_mm=3500.0,
        total_height_mm=3500.0,
        corner_leg_od_mm=457.2,
        corner_leg_wt_mm=22.2,
        mudmat_plate_width_mm=900.0,
        skirt_depth_mm=400.0,
        seabed_shear_strength_kpa=18.0,
        deflector_bar_od_mm=219.1,
        deflector_bars_per_face=3,
        anode_count=12,
        anode_weight_kg=180.0,
        design_life_years=30.0,
        trawl_pull_force_kn=450.0,
        trawl_impact_force_kn=280.0,
        submerged_weight_kn=320.0
    )

    engine = SubseaWellheadProtectorEngine(params)
    report = engine.calculate()

    assert isinstance(report, SubseaWellheadProtectorReport)
    assert report.slope_angle_deg <= 58.0  # NORSOK U-001 overtrawlability limit
    assert report.slope_angle_utilization <= 1.0
    assert report.leg_bending_utilization < 1.0
    assert report.trawl_impact_energy_ratio < 1.0
    assert report.dropped_object_utilization < 1.0
    assert report.sliding_utilization < 1.0
    assert report.cathodic_protection_utilization <= 1.0
    assert report.is_adequate is True

    # 3D CAD Elements Generation
    elements = engine.generate_cad_elements((0.0, 0.0, 0.0), params)
    assert len(elements) >= 10
    names = [el.get("name", "") for el in elements]
    assert any("Mudmat Base Flange" in n for n in names)
    assert any("Penetration Skirt" in n for n in names)
    assert any("Corner Tubular Legs" in n for n in names)
    assert any("Top Collar Perimeter" in n for n in names)
    assert any("Deflector Rails" in n for n in names)
    assert any("Roof Hatch Frame" in n for n in names)
    assert any("Protective Grating" in n for n in names)
    assert any("ROV Latch Handles" in n for n in names)
    assert any("Sacrificial Stand-off Anodes" in n for n in names)
    assert any("Clearance Envelope" in n for n in names)


def test_subsea_wellhead_protector_dialog_and_preview(qapp):
    """Verifies Subsea Wellhead Protector Dialog UI, preview rendering, and signal emissions."""
    params = SubseaWellheadProtectorParameters()
    dialog = SubseaWellheadProtectorDialog(params=params)

    assert isinstance(dialog.preview_widget, SubseaWellheadProtectorPreviewWidget)
    assert dialog.tabs.count() == 4

    dialog.preview_widget.resize(450, 300)
    dialog.preview_widget.repaint()

    applied_emitted = []
    dialog.applied.connect(lambda p: applied_emitted.append(p))
    dialog._apply()
    assert len(applied_emitted) == 1

    create_emitted = []
    dialog.create_elements_requested.connect(lambda p: create_emitted.append(p))
    dialog.create_elements_requested.emit(params)
    assert len(create_emitted) == 1


# ==============================================================================
# 2. SPAR HULL KEEL TRUNNION & TRUSS NODE (COMPONENT 1090 / ABS SPAR / DNVGL-OS-C102)
# ==============================================================================

def test_spar_hull_keel_trunnion_mechanics(qapp):
    """Verifies Component 1090 Spar Hull Keel Trunnion mechanics and 3D CAD generation."""
    assert TeklaComponentType.SPAR_HULL_KEEL_TRUNNION_1090 == 1090

    params = SparHullKeelTrunnionParameters(
        trunnion_type=SparHullTrunnionType.KEEL_UPENDING_TRUNNION,
        hard_tank_diameter_mm=28000.0,
        hard_tank_shell_thk_mm=38.0,
        trunnion_pin_dia_mm=450.0,
        trunnion_pin_length_mm=1200.0,
        cheek_plate_thk_mm=85.0,
        cheek_plate_width_mm=1400.0,
        cheek_projection_mm=1100.0,
        diaphragm_ring_depth_mm=1600.0,
        diaphragm_ring_thk_mm=50.0,
        radial_stiffener_count=8,
        radial_stiffener_thk_mm=30.0,
        truss_chord_od_mm=1800.0,
        truss_brace_od_mm=1000.0,
        design_tension_kn=14500.0,
        load_angle_deg=45.0
    )

    engine = SparHullKeelTrunnionEngine(params)
    report = engine.calculate()

    assert isinstance(report, SparHullKeelTrunnionReport)
    assert report.pin_shear_utilization < 1.0
    assert report.cheek_bearing_utilization < 1.0
    assert report.cheek_tearout_utilization < 1.0
    assert report.diaphragm_utilization < 1.0
    assert report.shell_stress_utilization < 1.0
    assert report.fatigue_damage_25yr <= report.fatigue_limit
    assert report.fatigue_utilization <= 1.0
    assert report.is_adequate is True

    # 3D CAD Elements Generation
    elements = engine.generate_cad_elements((0.0, 0.0, 0.0), params)
    assert len(elements) >= 10
    names = [el.get("name", "") for el in elements]
    assert any("Hard Tank Keel Cylindrical Shell" in n for n in names)
    assert any("Internal Ring Diaphragm Plate" in n for n in names)
    assert any("Internal Radial Stiffener Brackets" in n for n in names)
    assert any("Twin Forged Trunnion Cheek Brackets" in n for n in names)
    assert any("Alloy Forged Trunnion Pin" in n for n in names)
    assert any("Pin Retaining Collars" in n for n in names)
    assert any("Truss Main Chord Stub" in n for n in names)
    assert any("Truss Diagonal Brace Stub" in n for n in names)
    assert any("Hawse Guide Saddle" in n for n in names)
    assert any("Hull Bracelet Cathodic Anodes" in n for n in names)


def test_spar_hull_keel_trunnion_dialog_and_preview(qapp):
    """Verifies Spar Hull Keel Trunnion Dialog UI, preview rendering, and signal emissions."""
    params = SparHullKeelTrunnionParameters()
    dialog = SparHullKeelTrunnionDialog(params=params)

    assert isinstance(dialog.preview_widget, SparHullKeelTrunnionPreviewWidget)
    assert dialog.tabs.count() == 4

    dialog.preview_widget.resize(450, 300)
    dialog.preview_widget.repaint()

    applied_emitted = []
    dialog.applied.connect(lambda p: applied_emitted.append(p))
    dialog._apply()
    assert len(applied_emitted) == 1

    create_emitted = []
    dialog.create_elements_requested.connect(lambda p: create_emitted.append(p))
    dialog.create_elements_requested.emit(params)
    assert len(create_emitted) == 1


# ==============================================================================
# 3. OFFSHORE JACKET SKIRT SLEEVE PILE CLUSTER (MACRO S61 / DNV-ST-0126 / ISO 19902)
# ==============================================================================

def test_offshore_jacket_skirt_sleeve_mechanics(qapp):
    """Verifies Macro S61 Offshore Jacket Skirt Sleeve mechanics and 3D CAD generation."""
    assert TeklaComponentType.OFFSHORE_JACKET_SKIRT_SLEEVE_S61 == 61

    params = OffshoreJacketSkirtSleeveParameters(
        configuration=SkirtSleeveConfiguration.SINGLE_SKIRT_SLEEVE,
        jacket_leg_od_mm=2000.0,
        jacket_leg_wt_mm=50.0,
        sleeve_od_mm=2700.0,
        sleeve_wt_mm=55.0,
        sleeve_length_mm=12000.0,
        sleeve_offset_mm=2200.0,
        pile_od_mm=2400.0,
        pile_wt_mm=50.0,
        grout_fck_mpa=120.0,
        shear_key_height_mm=12.0,
        shear_key_spacing_mm=250.0,
        yoke_plate_count=4,
        yoke_plate_thk_mm=60.0,
        packer_seal_rating_bar=25.0,
        design_axial_load_kn=38000.0
    )

    engine = OffshoreJacketSkirtSleeveEngine(params)
    report = engine.calculate()

    assert isinstance(report, OffshoreJacketSkirtSleeveReport)
    assert report.annulus_radial_gap_mm > 0.0
    assert report.grout_bond_strength_fbk_mpa > 1.0
    assert report.axial_grout_capacity_kn > params.design_axial_load_kn
    assert report.axial_grout_utilization < 1.0
    assert report.shear_key_utilization < 1.0
    assert report.sleeve_hoop_utilization < 1.0
    assert report.yoke_shear_utilization < 1.0
    assert report.packer_seal_utilization < 1.0
    assert report.is_adequate is True

    # 3D CAD Elements Generation
    elements = engine.generate_cad_elements((0.0, 0.0, 0.0), params)
    assert len(elements) >= 10
    names = [el.get("name", "") for el in elements]
    assert any("Main Jacket Corner Leg" in n for n in names)
    assert any("Jacket Leg Bottom Diaphragm" in n for n in names)
    assert any("Skirt Pile Sleeve Outer Cylinder" in n for n in names)
    assert any("Foundation Driven Pin Pile" in n for n in names)
    assert any("High-Strength Grout Annulus" in n for n in names)
    assert any("Connecting Yoke Shear Plates" in n for n in names)
    assert any("Top Flared Pile Guide Cone" in n for n in names)
    assert any("Bottom Inflatable Grout Packer" in n for n in names)
    assert any("Grout Injection Manifold" in n for n in names)
    assert any("Shear Key Weld Bead Group" in n for n in names)


def test_offshore_jacket_skirt_sleeve_dialog_and_preview(qapp):
    """Verifies Offshore Jacket Skirt Sleeve Dialog UI, preview rendering, and signal emissions."""
    params = OffshoreJacketSkirtSleeveParameters()
    dialog = OffshoreJacketSkirtSleeveDialog(params=params)

    assert isinstance(dialog.preview_widget, OffshoreJacketSkirtSleevePreviewWidget)
    assert dialog.tabs.count() == 4

    dialog.preview_widget.resize(450, 300)
    dialog.preview_widget.repaint()

    applied_emitted = []
    dialog.applied.connect(lambda p: applied_emitted.append(p))
    dialog._apply()
    assert len(applied_emitted) == 1

    create_emitted = []
    dialog.create_elements_requested.connect(lambda p: create_emitted.append(p))
    dialog.create_elements_requested.emit(params)
    assert len(create_emitted) == 1


# ==============================================================================
# 4. RORO LINKSPAN RAMP & PIVOT HINGE (COMPONENT 1071 / BS 6349 / EN 1993-2)
# ==============================================================================

def test_roro_linkspan_ramp_mechanics(qapp):
    """Verifies Component 1071 Ro-Ro Ferry Linkspan Ramp mechanics and 3D CAD generation."""
    assert TeklaComponentType.RORO_LINKSPAN_RAMP_1071 == 1071

    params = RoRoLinkspanRampParameters(
        support_type=LinkspanSupportType.HYDRAULIC_SUSPENDED,
        ramp_span_length_m=32.0,
        carriageway_width_m=8.5,
        hinge_pin_dia_mm=280.0,
        pedestal_bearing_width_mm=400.0,
        concrete_fck_mpa=40.0,
        box_girder_depth_mm=2200.0,
        box_girder_width_mm=1000.0,
        design_vehicle_weight_tonnes=60.0,
        abnormal_axle_load_kn=200.0,
        shore_reaction_uls_kn=4200.0
    )

    engine = RoRoLinkspanRampEngine(params)
    report = engine.calculate()

    assert isinstance(report, RoRoLinkspanRampReport)
    assert report.hinge_pin_shear_utilization < 1.0
    assert report.pedestal_bearing_utilization < 1.0
    assert report.concrete_bearing_utilization < 1.0
    assert report.girder_bending_utilization < 1.0
    assert report.live_load_deflection_mm <= report.allowable_deflection_mm
    assert report.deflection_utilization <= 1.0
    assert report.deck_plate_utilization < 1.0
    assert report.toe_flap_shear_utilization < 1.0
    assert report.is_adequate is True

    # 3D CAD Elements Generation
    elements = engine.generate_cad_elements((0.0, 0.0, 0.0), params)
    assert len(elements) >= 10
    names = [el.get("name", "") for el in elements]
    assert any("Concrete Bankseat Abutment" in n for n in names)
    assert any("Hinge Bedding Sole Plates" in n for n in names)
    assert any("Hinge Pedestal Bearing Housings" in n for n in names)
    assert any("Forged Alloy Shore Hinge Pins" in n for n in names)
    assert any("Twin Longitudinal Steel Box Girders" in n for n in names)
    assert any("Transverse Deck Cross-Girders" in n for n in names)
    assert any("Orthotropic Roadway Steel Deck" in n for n in names)
    assert any("Seaward Articulated Toe Finger Flaps" in n for n in names)
    assert any("Hydraulic Hoist Suspension Lugs" in n for n in names)
    assert any("Vehicle Crash Barriers" in n for n in names)


def test_roro_linkspan_ramp_dialog_and_preview(qapp):
    """Verifies Ro-Ro Linkspan Ramp Dialog UI, preview rendering, and signal emissions."""
    params = RoRoLinkspanRampParameters()
    dialog = RoRoLinkspanRampDialog(params=params)

    assert isinstance(dialog.preview_widget, RoRoLinkspanRampPreviewWidget)
    assert dialog.tabs.count() == 4

    dialog.preview_widget.resize(450, 300)
    dialog.preview_widget.repaint()

    applied_emitted = []
    dialog.applied.connect(lambda p: applied_emitted.append(p))
    dialog._apply()
    assert len(applied_emitted) == 1

    create_emitted = []
    dialog.create_elements_requested.connect(lambda p: create_emitted.append(p))
    dialog.create_elements_requested.emit(params)
    assert len(create_emitted) == 1


# ==============================================================================
# 5. VIEWPORT SHORTCUTS & OPENER VERIFICATION (PHASE 47)
# ==============================================================================

def test_viewport_shortcuts_and_actions_phase47(qapp):
    """Verifies keyboard shortcuts (Ctrl+Shift+1..4) and dialog opener methods in Viewport3D."""
    viewport = Viewport3D()

    # 1. Dialog Opener Invocations
    dlg1 = viewport.open_subsea_wellhead_protector_dialog()
    assert isinstance(dlg1, SubseaWellheadProtectorDialog)
    assert hasattr(viewport, "_last_subsea_wellhead_protector_dlg")

    dlg2 = viewport.open_spar_hull_keel_trunnion_dialog()
    assert isinstance(dlg2, SparHullKeelTrunnionDialog)
    assert hasattr(viewport, "_last_spar_hull_keel_trunnion_dlg")

    dlg3 = viewport.open_offshore_jacket_skirt_sleeve_dialog()
    assert isinstance(dlg3, OffshoreJacketSkirtSleeveDialog)
    assert hasattr(viewport, "_last_offshore_jacket_skirt_sleeve_dlg")

    dlg4 = viewport.open_roro_linkspan_ramp_dialog()
    assert isinstance(dlg4, RoRoLinkspanRampDialog)
    assert hasattr(viewport, "_last_roro_linkspan_ramp_dlg")

    # 2. KeyPressEvent: Ctrl+Shift+1 (WHPS Trapeze S67)
    viewport._last_subsea_wellhead_protector_dlg = None
    event1 = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_1, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier)
    viewport.keyPressEvent(event1)
    assert viewport._last_subsea_wellhead_protector_dlg is not None

    # 3. KeyPressEvent: Ctrl+Shift+2 (Spar Keel Trunnion 1090)
    viewport._last_spar_hull_keel_trunnion_dlg = None
    event2 = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_2, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier)
    viewport.keyPressEvent(event2)
    assert viewport._last_spar_hull_keel_trunnion_dlg is not None

    # 4. KeyPressEvent: Ctrl+Shift+3 (Jacket Skirt Sleeve S61)
    viewport._last_offshore_jacket_skirt_sleeve_dlg = None
    event3 = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_3, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier)
    viewport.keyPressEvent(event3)
    assert viewport._last_offshore_jacket_skirt_sleeve_dlg is not None

    # 5. KeyPressEvent: Ctrl+Shift+4 (Ro-Ro Linkspan Ramp 1071)
    viewport._last_roro_linkspan_ramp_dlg = None
    event4 = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_4, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier)
    viewport.keyPressEvent(event4)
    assert viewport._last_roro_linkspan_ramp_dlg is not None

    # 6. Context Menu Actions
    menu = viewport.show_context_menu(QPointF(0, 0), exec_menu=False)
    actions = [a.text() for a in menu.actions() if a.text()]
    assert any("Subsea Wellhead Protector" in a and "Ctrl+Shift+1" in a for a in actions)
    assert any("Spar Hull Keel Trunnion" in a and "Ctrl+Shift+2" in a for a in actions)
    assert any("Jacket Skirt Sleeve" in a and "Ctrl+Shift+3" in a for a in actions)
    assert any("Ro-Ro Linkspan Ramp" in a and "Ctrl+Shift+4" in a for a in actions)


# ==============================================================================
# 6. MAIN WINDOW RIBBON, DISPATCHER & CATALOG DOCK VERIFICATION (PHASE 47)
# ==============================================================================

def test_main_window_ribbon_and_catalog_phase47(qapp):
    """Verifies MainWindow Ribbon buttons, macro clean dispatcher, keywords, and ComponentsCatalogDock."""
    main_win = MainWindow()

    # 1. Macro clean dispatcher: "67" / "s67"
    main_win.viewport._last_subsea_wellhead_protector_dlg = None
    main_win._on_catalog_component_selected("s67")
    assert main_win.viewport._last_subsea_wellhead_protector_dlg is not None

    # 2. Macro clean dispatcher: "1090"
    main_win.viewport._last_spar_hull_keel_trunnion_dlg = None
    main_win._on_catalog_component_selected("1090")
    assert main_win.viewport._last_spar_hull_keel_trunnion_dlg is not None

    # 3. Macro clean dispatcher: "61" / "s61"
    main_win.viewport._last_offshore_jacket_skirt_sleeve_dlg = None
    main_win._on_catalog_component_selected("s61")
    assert main_win.viewport._last_offshore_jacket_skirt_sleeve_dlg is not None

    # 4. Macro clean dispatcher: "1071"
    main_win.viewport._last_roro_linkspan_ramp_dlg = None
    main_win._on_catalog_component_selected("1071")
    assert main_win.viewport._last_roro_linkspan_ramp_dlg is not None

    # 5. Fallback keyword matching
    main_win.viewport._last_subsea_wellhead_protector_dlg = None
    main_win._on_catalog_component_selected({"name": "Subsea wellhead protective structure overtrawlable trapeze (S67)", "category": "Steel-Specialized"})
    assert main_win.viewport._last_subsea_wellhead_protector_dlg is not None

    main_win.viewport._last_spar_hull_keel_trunnion_dlg = None
    main_win._on_catalog_component_selected({"name": "Offshore spar hull keel trunnion & mid-depth node (1090)", "category": "Steel-Specialized"})
    assert main_win.viewport._last_spar_hull_keel_trunnion_dlg is not None

    main_win.viewport._last_offshore_jacket_skirt_sleeve_dlg = None
    main_win._on_catalog_component_selected({"name": "Offshore wind jacket leg skirt sleeve pile cluster (S61)", "category": "Steel-Specialized"})
    assert main_win.viewport._last_offshore_jacket_skirt_sleeve_dlg is not None

    main_win.viewport._last_roro_linkspan_ramp_dlg = None
    main_win._on_catalog_component_selected({"name": "Marine quayside Ro-Ro linkspan ramp & pivot hinge (1071)", "category": "Steel-Specialized"})
    assert main_win.viewport._last_roro_linkspan_ramp_dlg is not None

    # 6. Components Catalog Dock Tree Items
    dock = ComponentsCatalogDock()
    found_s67 = False
    found_1090 = False
    found_s61 = False
    found_1071 = False

    for i in range(dock.tree.topLevelItemCount()):
        top_item = dock.tree.topLevelItem(i)
        for j in range(top_item.childCount()):
            child = top_item.child(j)
            name_txt = child.text(0)
            if "S67" in name_txt or "wellhead" in name_txt.lower():
                found_s67 = True
            if "1090" in name_txt or "trunnion" in name_txt.lower():
                found_1090 = True
            if "S61" in name_txt or "skirt" in name_txt.lower():
                found_s61 = True
            if "1071" in name_txt or "linkspan" in name_txt.lower():
                found_1071 = True

    assert found_s67, "S67 WHPS not found in catalog dock"
    assert found_1090, "1090 Spar Trunnion not found in catalog dock"
    assert found_s61, "S61 Skirt Sleeve not found in catalog dock"
    assert found_1071, "1071 Ro-Ro Linkspan not found in catalog dock"

    main_win.close()
