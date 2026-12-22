"""
tests/test_viewport_phase49.py

Comprehensive Test Suite for Phase 49 Detailing & Viewport Parity:
1. Offshore TLP Tether Anchor Template & Suction Pile Guide Sleeve (Tekla Macro S66 / Ctrl+Shift+9)
2. Marine Gravity Base Structure (GBS) Caisson Ballast Cell & Diaphragm (Tekla Component 1067 / Ctrl+Shift+0)
3. Subsea Riser Base (SRB) Foundation & Articulated Gooseneck Porch (Tekla Macro S55 / Ctrl+Alt+1)
4. Cable-Stayed Bridge Tower Cable Saddle & Anchor Head (Tekla Component 1066 / Ctrl+Alt+2)
"""

import os
import pytest
from PySide6.QtCore import Qt, QPointF
from PySide6.QtGui import QKeyEvent
from PySide6.QtWidgets import QApplication

from core.connection_solver import TeklaComponentType

from core.offshore_tlp_tether_template_engine import (
    OffshoreTlpTetherTemplateParameters, OffshoreTlpTetherTemplateReport,
    OffshoreTlpTetherTemplateEngine, TlpTemplatePattern
)
from gui.dialogs.offshore_tlp_tether_template_dialog import (
    OffshoreTlpTetherTemplateDialog, OffshoreTlpTetherTemplatePreviewWidget
)

from core.marine_gbs_ballast_cell_engine import (
    MarineGbsBallastCellParameters, MarineGbsBallastCellReport,
    MarineGbsBallastCellEngine, GbsCellGeometry
)
from gui.dialogs.marine_gbs_ballast_cell_dialog import (
    MarineGbsBallastCellDialog, MarineGbsBallastCellPreviewWidget
)

from core.subsea_riser_base_foundation_engine import (
    SubseaRiserBaseFoundationParameters, SubseaRiserBaseFoundationReport,
    SubseaRiserBaseFoundationEngine, SrbPorchType
)
from gui.dialogs.subsea_riser_base_foundation_dialog import (
    SubseaRiserBaseFoundationDialog, SubseaRiserBaseFoundationPreviewWidget
)

from core.cable_stayed_tower_saddle_engine import (
    CableStayedTowerSaddleParameters, CableStayedTowerSaddleReport,
    CableStayedTowerSaddleEngine, SaddleFrictionType
)
from gui.dialogs.cable_stayed_tower_saddle_dialog import (
    CableStayedTowerSaddleDialog, CableStayedTowerSaddlePreviewWidget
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
# 1. OFFSHORE TLP TETHER ANCHOR TEMPLATE (S66)
# ==============================================================================

def test_offshore_tlp_tether_template_engine():
    """Verifies Macro S66 Offshore TLP Tether Template mechanics and 3D CAD element generation."""
    assert TeklaComponentType.OFFSHORE_TLP_TETHER_TEMPLATE_S66 == 66

    params = OffshoreTlpTetherTemplateParameters(
        pattern=TlpTemplatePattern.FOUR_TETHER_SQUARE,
        template_size_mm=12000.0,
        frame_width_mm=1200.0,
        frame_depth_mm=1800.0,
        frame_wall_thk_mm=40.0,
        pile_collar_od_mm=3800.0,
        pile_collar_wt_mm=50.0,
        tether_count=4,
        tether_radius_mm=4200.0,
        receptacle_od_mm=1100.0,
        receptacle_id_mm=650.0,
        forging_yield_mpa=690.0,
        steel_yield_mpa=420.0,
        skirt_depth_mm=1000.0,
        soil_undrained_shear_kpa=35.0,
        tether_storm_tension_kn=12000.0,
        lateral_wave_force_kn=3600.0,
        anode_count=24,
        anode_mass_kg=250.0
    )

    engine = OffshoreTlpTetherTemplateEngine(params)
    report = engine.calculate()

    assert isinstance(report, OffshoreTlpTetherTemplateReport)
    assert report.status == "PASS"
    assert report.overall_utilization < 1.0
    assert report.bearing_utilization < 1.0
    assert report.bursting_utilization < 1.0
    assert report.box_girder_utilization < 1.0
    assert report.collar_shear_utilization < 1.0
    assert report.skirt_lateral_utilization < 1.0
    assert report.anode_utilization < 1.0

    # 3D CAD parametric geometry verification (>= 10 elements)
    elems1 = engine.generate_cad_elements((0.0, 0.0, 0.0), params)
    assert len(elems1) >= 10
    assert any("BOX_GIRDER" in e["type"] for e in elems1)
    assert any("CENTRAL_PILE_COLLAR" in e["type"] for e in elems1)
    assert any("TETHER_LATCH_RECEPTACLE" in e["type"] for e in elems1)
    assert any("FUNNEL" in e["type"] for e in elems1)
    assert any("SKIRT" in e["type"] for e in elems1)
    assert any("ANODE" in e["type"] for e in elems1)

    # Signature flexibility: (params,)
    elems2 = engine.generate_cad_elements(params)
    assert len(elems2) == len(elems1)


# ==============================================================================
# 2. MARINE GBS BALLAST CELL & DIAPHRAGM (1067)
# ==============================================================================

def test_marine_gbs_ballast_cell_engine():
    """Verifies Component 1067 Marine GBS Ballast Cell mechanics and 3D CAD element generation."""
    assert TeklaComponentType.MARINE_GBS_BALLAST_CELL_1067 == 1067

    params = MarineGbsBallastCellParameters(
        cell_shape=GbsCellGeometry.CYLINDRICAL_QUADRANT,
        cell_diameter_mm=16000.0,
        cell_height_mm=24000.0,
        composite_wall_thk_mm=650.0,
        steel_liner_thk_mm=35.0,
        bulkhead_thk_mm=35.0,
        diaphragm_stiffener_spacing_mm=1600.0,
        skirt_depth_mm=1500.0,
        skirt_thk_mm=28.0,
        water_depth_m=60.0,
        ballast_slurry_density_kn_m3=23.5,
        ballasted_weight_kn=85000.0,
        steel_yield_mpa=355.0
    )

    engine = MarineGbsBallastCellEngine(params)
    report = engine.calculate()

    assert isinstance(report, MarineGbsBallastCellReport)
    assert report.status == "PASS"
    assert report.overall_utilization < 1.0
    assert report.shell_buckling_utilization < 1.0
    assert report.bulkhead_utilization < 1.0
    assert report.skirt_utilization < 1.0
    assert report.j_tube_seal_utilization < 1.0
    assert report.ballast_pipe_utilization < 1.0

    # 3D CAD parametric geometry verification (>= 10 elements)
    elems1 = engine.generate_cad_elements((0.0, 0.0, 0.0), params)
    assert len(elems1) >= 10
    assert any("CAISSON" in e["type"] for e in elems1)
    assert any("BULKHEAD" in e["type"] for e in elems1)
    assert any("SKIRT" in e["type"] for e in elems1)
    assert any("STIFFENER" in e["type"] for e in elems1)
    assert any("BALLAST" in e["type"] for e in elems1)
    assert any("J_TUBE" in e["type"] for e in elems1)

    # Signature flexibility: (params,)
    elems2 = engine.generate_cad_elements(params)
    assert len(elems2) == len(elems1)


# ==============================================================================
# 3. SUBSEA RISER BASE FOUNDATION (S55)
# ==============================================================================

def test_subsea_riser_base_foundation_engine():
    """Verifies Macro S55 Subsea Riser Base Foundation mechanics and 3D CAD element generation."""
    assert TeklaComponentType.SUBSEA_RISER_BASE_FOUNDATION_S55 == 55

    params = SubseaRiserBaseFoundationParameters(
        porch_type=SrbPorchType.ARTICULATED_GOOSENECK,
        mudmat_length_mm=8000.0,
        mudmat_width_mm=6000.0,
        mudmat_height_mm=1200.0,
        skirt_depth_mm=600.0,
        soil_undrained_shear_kpa=35.0,
        riser_od_mm=406.4,
        riser_wt_mm=28.6,
        clamp_bolt_count=8,
        clamp_bolt_preload_kn=850.0,
        catenary_riser_tension_kn=3500.0,
        departure_angle_deg=25.0,
        submerged_deadweight_kn=4500.0,
        rov_impact_force_kn=45.0,
        guide_post_spacing_x_mm=2500.0,
        guide_post_height_mm=2600.0,
        brace_od_mm=273.0,
        anode_count=16,
        anode_mass_kg=180.0
    )

    engine = SubseaRiserBaseFoundationEngine(params)
    report = engine.calculate()

    assert isinstance(report, SubseaRiserBaseFoundationReport)
    assert report.status == "PASS"
    assert report.overall_utilization < 1.0
    assert report.uplift_stability_utilization < 1.0
    assert report.sliding_utilization < 1.0
    assert report.clamp_grip_utilization < 1.0
    assert report.brace_buckling_utilization < 1.0
    assert report.guide_post_impact_utilization < 1.0
    assert report.anode_utilization < 1.0

    # 3D CAD parametric geometry verification (>= 10 elements)
    elems1 = engine.generate_cad_elements((0.0, 0.0, 0.0), params)
    assert len(elems1) >= 10
    assert any("MUDMAT" in e["type"] for e in elems1)
    assert any("SKIRT" in e["type"] for e in elems1)
    assert any("CLAMP" in e["type"] for e in elems1)
    assert any("PORCH" in e["type"] for e in elems1)
    assert any("GUIDE" in e["type"] for e in elems1)
    assert any("BRACE" in e["type"] for e in elems1)

    # Signature flexibility: (params,)
    elems2 = engine.generate_cad_elements(params)
    assert len(elems2) == len(elems1)


# ==============================================================================
# 4. CABLE-STAYED BRIDGE TOWER SADDLE & ANCHOR (1066)
# ==============================================================================

def test_cable_stayed_tower_saddle_engine():
    """Verifies Component 1066 Cable-Stayed Tower Saddle mechanics and 3D CAD element generation."""
    assert TeklaComponentType.CABLE_STAYED_TOWER_SADDLE_1066 == 1066

    params = CableStayedTowerSaddleParameters(
        saddle_type=SaddleFrictionType.INDIVIDUAL_STRAND_FRICTION,
        saddle_radius_mm=4500.0,
        saddle_arc_angle_deg=48.0,
        conduit_casing_od_mm=610.0,
        conduit_casing_wt_mm=35.0,
        strand_count=75,
        strand_diameter_mm=15.7,
        bearing_plate_od_mm=1100.0,
        bearing_plate_thk_mm=80.0,
        tie_rod_count=4,
        tie_rod_dia_mm=47.0,
        tie_rod_preload_kn=650.0,
        pylon_concrete_fck_mpa=55.0,
        max_stay_tension_kn=14500.0,
        differential_tension_kn=2400.0
    )

    engine = CableStayedTowerSaddleEngine(params)
    report = engine.calculate()

    assert isinstance(report, CableStayedTowerSaddleReport)
    assert report.status == "PASS"
    assert report.overall_utilization < 1.0
    assert report.concrete_bearing_utilization < 1.0
    assert report.differential_slip_utilization < 1.0
    assert report.casing_utilization < 1.0
    assert report.bearing_plate_utilization < 1.0
    assert report.tie_rod_utilization < 1.0

    # 3D CAD parametric geometry verification (>= 10 elements)
    elems1 = engine.generate_cad_elements((0.0, 0.0, 0.0), params)
    assert len(elems1) >= 10
    assert any("CASING" in e["type"] for e in elems1)
    assert any("STRAND" in e["type"] for e in elems1)
    assert any("BEARING_PLATE" in e["type"] for e in elems1)
    assert any("TIE_RODS" in e["type"] for e in elems1)
    assert any("DIAPHRAGM" in e["type"] for e in elems1)
    assert any("WEDGES" in e["type"] for e in elems1)

    # Signature flexibility: (params,)
    elems2 = engine.generate_cad_elements(params)
    assert len(elems2) == len(elems1)


# ==============================================================================
# 5. DIALOGS & 2D PREVIEWS VERIFICATION
# ==============================================================================

def test_offshore_tlp_tether_template_dialog(qapp):
    """Verifies OffshoreTlpTetherTemplateDialog tabs, inputs, preview rendering and signals."""
    dlg = OffshoreTlpTetherTemplateDialog()
    assert dlg.tabs.count() == 4

    # Preview canvas
    preview = dlg.preview_widget
    assert isinstance(preview, OffshoreTlpTetherTemplatePreviewWidget)
    preview.repaint()

    # Signals
    emitted = []
    dlg.template_applied.connect(lambda p: emitted.append("template_applied"))
    dlg.applied.connect(lambda p: emitted.append("applied"))
    dlg.create_elements_requested.connect(lambda p: emitted.append("create_elements_requested"))

    dlg._apply()
    assert "template_applied" in emitted
    assert "applied" in emitted

    dlg._create_3d()
    assert "create_elements_requested" in emitted
    dlg.close()


def test_marine_gbs_ballast_cell_dialog(qapp):
    """Verifies MarineGbsBallastCellDialog tabs, inputs, preview rendering and signals."""
    dlg = MarineGbsBallastCellDialog()
    assert dlg.tabs.count() == 4

    # Preview canvas
    preview = dlg.preview_widget
    assert isinstance(preview, MarineGbsBallastCellPreviewWidget)
    preview.repaint()

    # Signals
    emitted = []
    dlg.gbs_applied.connect(lambda p: emitted.append("gbs_applied"))
    dlg.applied.connect(lambda p: emitted.append("applied"))
    dlg.create_elements_requested.connect(lambda p: emitted.append("create_elements_requested"))

    dlg._apply()
    assert "gbs_applied" in emitted
    assert "applied" in emitted

    dlg._create_3d()
    assert "create_elements_requested" in emitted
    dlg.close()


def test_subsea_riser_base_foundation_dialog(qapp):
    """Verifies SubseaRiserBaseFoundationDialog tabs, inputs, preview rendering and signals."""
    dlg = SubseaRiserBaseFoundationDialog()
    assert dlg.tabs.count() == 4

    # Preview canvas
    preview = dlg.preview_widget
    assert isinstance(preview, SubseaRiserBaseFoundationPreviewWidget)
    preview.repaint()

    # Signals
    emitted = []
    dlg.srb_applied.connect(lambda p: emitted.append("srb_applied"))
    dlg.applied.connect(lambda p: emitted.append("applied"))
    dlg.create_elements_requested.connect(lambda p: emitted.append("create_elements_requested"))

    dlg._apply()
    assert "srb_applied" in emitted
    assert "applied" in emitted

    dlg._create_3d()
    assert "create_elements_requested" in emitted
    dlg.close()


def test_cable_stayed_tower_saddle_dialog(qapp):
    """Verifies CableStayedTowerSaddleDialog tabs, inputs, preview rendering and signals."""
    dlg = CableStayedTowerSaddleDialog()
    assert dlg.tabs.count() == 4

    # Preview canvas
    preview = dlg.preview_widget
    assert isinstance(preview, CableStayedTowerSaddlePreviewWidget)
    preview.repaint()

    # Signals
    emitted = []
    dlg.saddle_applied.connect(lambda p: emitted.append("saddle_applied"))
    dlg.applied.connect(lambda p: emitted.append("applied"))
    dlg.create_elements_requested.connect(lambda p: emitted.append("create_elements_requested"))

    dlg._apply()
    assert "saddle_applied" in emitted
    assert "applied" in emitted

    dlg._create_3d()
    assert "create_elements_requested" in emitted
    dlg.close()


# ==============================================================================
# 9. VIEWPORT SHORTCUTS & ACTIONS VERIFICATION
# ==============================================================================

def test_viewport_shortcuts_and_actions_phase49(qapp):
    """Verifies keyboard shortcuts (Ctrl+Shift+9, Ctrl+Shift+0, Ctrl+Alt+1, Ctrl+Alt+2) and dialog openers in Viewport3D."""
    viewport = Viewport3D()

    # 1. Dialog Opener Invocations
    dlg1 = viewport.open_offshore_tlp_tether_template_dialog()
    assert isinstance(dlg1, OffshoreTlpTetherTemplateDialog)
    assert hasattr(viewport, "_last_offshore_tlp_tether_template_dlg")

    dlg2 = viewport.open_marine_gbs_ballast_cell_dialog()
    assert isinstance(dlg2, MarineGbsBallastCellDialog)
    assert hasattr(viewport, "_last_marine_gbs_ballast_cell_dlg")

    dlg3 = viewport.open_subsea_riser_base_foundation_dialog()
    assert isinstance(dlg3, SubseaRiserBaseFoundationDialog)
    assert hasattr(viewport, "_last_subsea_riser_base_foundation_dlg")

    dlg4 = viewport.open_cable_stayed_tower_saddle_dialog()
    assert isinstance(dlg4, CableStayedTowerSaddleDialog)
    assert hasattr(viewport, "_last_cable_stayed_tower_saddle_dlg")

    # 2. KeyPressEvent: Ctrl+Shift+9 (TLP Template S66)
    viewport._last_offshore_tlp_tether_template_dlg = None
    event1 = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_9, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier)
    viewport.keyPressEvent(event1)
    assert viewport._last_offshore_tlp_tether_template_dlg is not None

    # 3. KeyPressEvent: Ctrl+Shift+0 (GBS Ballast Cell 1067)
    viewport._last_marine_gbs_ballast_cell_dlg = None
    event2 = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_0, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier)
    viewport.keyPressEvent(event2)
    assert viewport._last_marine_gbs_ballast_cell_dlg is not None

    # 4. KeyPressEvent: Ctrl+Alt+1 (SRB Foundation S55)
    viewport._last_subsea_riser_base_foundation_dlg = None
    event3 = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_1, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier)
    viewport.keyPressEvent(event3)
    assert viewport._last_subsea_riser_base_foundation_dlg is not None

    # 5. KeyPressEvent: Ctrl+Alt+2 (Tower Saddle 1066)
    viewport._last_cable_stayed_tower_saddle_dlg = None
    event4 = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_2, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier)
    viewport.keyPressEvent(event4)
    assert viewport._last_cable_stayed_tower_saddle_dlg is not None

    # 6. Context Menu Actions
    menu = viewport.show_context_menu(QPointF(0, 0), exec_menu=False)
    actions = [a.text() for a in menu.actions() if a.text()]
    assert any("Offshore TLP Tether Foundation Template" in a and "Ctrl+Shift+9" in a for a in actions)
    assert any("Marine GBS Caisson Ballast Cell" in a and "Ctrl+Shift+0" in a for a in actions)
    assert any("Subsea Riser Base Foundation" in a and "Ctrl+Alt+1" in a for a in actions)
    assert any("Cable-Stayed Bridge Tower Saddle" in a and "Ctrl+Alt+2" in a for a in actions)


# ==============================================================================
# 10. MAIN WINDOW RIBBON, DISPATCHER & CATALOG DOCK VERIFICATION
# ==============================================================================

def test_main_window_ribbon_and_catalog_phase49(qapp):
    """Verifies MainWindow Ribbon buttons, macro clean dispatcher, keywords, and ComponentsCatalogDock."""
    main_win = MainWindow()

    # 1. Macro clean dispatcher: "66" / "s66"
    main_win.viewport._last_offshore_tlp_tether_template_dlg = None
    main_win._on_catalog_component_selected("s66")
    assert main_win.viewport._last_offshore_tlp_tether_template_dlg is not None

    # 2. Macro clean dispatcher: "1067"
    main_win.viewport._last_marine_gbs_ballast_cell_dlg = None
    main_win._on_catalog_component_selected("1067")
    assert main_win.viewport._last_marine_gbs_ballast_cell_dlg is not None

    # 3. Macro clean dispatcher: "55" / "s55"
    main_win.viewport._last_subsea_riser_base_foundation_dlg = None
    main_win._on_catalog_component_selected("s55")
    assert main_win.viewport._last_subsea_riser_base_foundation_dlg is not None

    # 4. Macro clean dispatcher: "1066"
    main_win.viewport._last_cable_stayed_tower_saddle_dlg = None
    main_win._on_catalog_component_selected("1066")
    assert main_win.viewport._last_cable_stayed_tower_saddle_dlg is not None

    # 5. Fallback keyword matching
    main_win.viewport._last_offshore_tlp_tether_template_dlg = None
    main_win._on_catalog_component_selected({"name": "Offshore TLP tether anchor template & suction collar (S66)", "category": "Steel-Specialized"})
    assert main_win.viewport._last_offshore_tlp_tether_template_dlg is not None

    main_win.viewport._last_marine_gbs_ballast_cell_dlg = None
    main_win._on_catalog_component_selected({"name": "Marine GBS caisson ballast cell & cruciform bulkhead (1067)", "category": "Steel-Specialized"})
    assert main_win.viewport._last_marine_gbs_ballast_cell_dlg is not None

    main_win.viewport._last_subsea_riser_base_foundation_dlg = None
    main_win._on_catalog_component_selected({"name": "Subsea riser base foundation & articulated porch (S55)", "category": "Steel-Specialized"})
    assert main_win.viewport._last_subsea_riser_base_foundation_dlg is not None

    main_win.viewport._last_cable_stayed_tower_saddle_dlg = None
    main_win._on_catalog_component_selected({"name": "Cable-stayed bridge tower cable saddle & anchor head (1066)", "category": "Steel-Specialized"})
    assert main_win.viewport._last_cable_stayed_tower_saddle_dlg is not None

    # 6. Components Catalog Dock Tree Items
    dock = ComponentsCatalogDock()
    found_s66 = False
    found_1067 = False
    found_s55 = False
    found_1066 = False

    for i in range(dock.tree.topLevelItemCount()):
        top_item = dock.tree.topLevelItem(i)
        for j in range(top_item.childCount()):
            child = top_item.child(j)
            name_txt = child.text(0)
            if "S66" in name_txt or "tether anchor" in name_txt.lower():
                found_s66 = True
            if "1067" in name_txt or "gbs" in name_txt.lower():
                found_1067 = True
            if "S55" in name_txt or "riser base" in name_txt.lower():
                found_s55 = True
            if "1066" in name_txt or "saddle" in name_txt.lower():
                found_1066 = True

    assert found_s66, "S66 TLP Tether Template not found in catalog dock"
    assert found_1067, "1067 GBS Ballast Cell not found in catalog dock"
    assert found_s55, "S55 Riser Base Foundation not found in catalog dock"
    assert found_1066, "1066 Tower Saddle not found in catalog dock"

    main_win.close()
