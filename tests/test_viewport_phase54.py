"""
tests/test_viewport_phase54.py

Comprehensive Test Suite for Phase 54 Detailing & Viewport Parity:
1. Subsea ROV Tooling Deployment Basket & Skid Frame (Tekla Component 1056 / Ctrl+Alt+Shift+9)
2. Offshore Deepwater Floating Spar Mooring Hawse Pipe & Chain Stopper Node (Tekla Macro S46 / Ctrl+Alt+Shift+0)
3. Offshore Wind Floating Substructure Tether Tensioner Porch & Fairlead Sheave (Tekla Component 1054 / Ctrl+Alt+Shift+A)
4. Offshore Monopile Boat Landing Fender Ladder & Shock Absorber (Tekla Macro S45 / Ctrl+Alt+Shift+B)
"""

import os
import pytest
from PySide6.QtCore import Qt, QPointF
from PySide6.QtGui import QKeyEvent
from PySide6.QtWidgets import QApplication

from core.connection_solver import TeklaComponentType

from core.subsea_rov_tooling_basket_engine import (
    SubseaRovToolingBasketParameters, SubseaRovToolingBasketReport,
    SubseaRovToolingBasketEngine, RovBasketArrangement
)
from gui.dialogs.subsea_rov_tooling_basket_dialog import (
    SubseaRovToolingBasketDialog, SubseaRovToolingBasketPreviewWidget
)

from core.offshore_spar_mooring_hawse_engine import (
    OffshoreSparMooringHawseParameters, OffshoreSparMooringHawseReport,
    OffshoreSparMooringHawseEngine, HawseStopperArrangement
)
from gui.dialogs.offshore_spar_mooring_hawse_dialog import (
    OffshoreSparMooringHawseDialog, OffshoreSparMooringHawsePreviewWidget
)

from core.offshore_fowt_tether_tensioner_engine import (
    OffshoreFowtTetherTensionerParameters, OffshoreFowtTetherTensionerReport,
    OffshoreFowtTetherTensionerEngine, FowtTetherType
)
from gui.dialogs.offshore_fowt_tether_tensioner_dialog import (
    OffshoreFowtTetherTensionerDialog, OffshoreFowtTetherTensionerPreviewWidget
)

from core.offshore_boat_landing_ladder_engine import (
    OffshoreBoatLandingLadderParameters, OffshoreBoatLandingLadderReport,
    OffshoreBoatLandingLadderEngine, BoatLandingArrangement
)
from gui.dialogs.offshore_boat_landing_ladder_dialog import (
    OffshoreBoatLandingLadderDialog, OffshoreBoatLandingLadderPreviewWidget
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
# 1. SUBSEA ROV TOOLING BASKET ENGINE (1056)
# ==============================================================================

def test_subsea_rov_tooling_basket_engine():
    """Verifies Component 1056 Subsea ROV Tooling Basket mechanics and 3D CAD element generation."""
    assert TeklaComponentType.SUBSEA_ROV_TOOLING_BASKET_1056 == 1056

    params = SubseaRovToolingBasketParameters(
        arrangement=RovBasketArrangement.RECTANGULAR_HEAVY_INTERVENTION,
        basket_length_mm=3200.0,
        basket_width_mm=2200.0,
        basket_height_mm=1800.0,
        payload_capacity_kg=6000.0,
        tare_weight_kg=2200.0,
        dynamic_amplification_factor=2.0,
        consequence_factor=1.3,
        padeye_main_thk_mm=25.0,
        padeye_cheek_thk_mm=12.0,
        padeye_pin_dia_mm=50.0,
        padeye_hole_dia_mm=55.0,
        padeye_radius_mm=95.0,
    )

    engine = SubseaRovToolingBasketEngine(params)
    report = engine.calculate()

    assert isinstance(report, SubseaRovToolingBasketReport)
    assert report.gross_design_weight_kn > 0.0
    assert report.total_factored_lift_force_kn > 0.0
    assert report.corner_sling_load_kn > 0.0
    assert report.padeye_bearing_stress_mpa > 0.0
    assert report.padeye_tearout_stress_mpa > 0.0
    assert report.bottom_beam_bending_stress_mpa > 0.0
    assert report.grating_bending_stress_mpa > 0.0
    assert report.damper_bearing_pressure_kpa > 0.0
    assert report.status == "PASS"
    assert report.overall_utilization <= 1.0

    # 3D CAD Elements Verification (>= 10 solid elements)
    elements = engine.generate_cad_elements((0.0, 0.0, 0.0), params)
    assert len(elements) >= 10
    required_keys = {"type", "name", "material", "dimensions", "position", "color"}
    for elem in elements:
        assert required_keys.issubset(elem.keys())


# ==============================================================================
# 2. OFFSHORE SPAR MOORING HAWSE ENGINE (S46)
# ==============================================================================

def test_offshore_spar_mooring_hawse_engine():
    """Verifies Macro S46 Offshore Spar Mooring Hawse mechanics and 3D CAD element generation."""
    assert TeklaComponentType.OFFSHORE_SPAR_MOORING_HAWSE_S46 == 46

    params = OffshoreSparMooringHawseParameters(
        arrangement=HawseStopperArrangement.INTEGRAL_CHAIN_STOPPER_PAWL,
        hawse_pipe_od_mm=1200.0,
        hawse_pipe_wt_mm=40.0,
        hawse_pipe_length_mm=6500.0,
        hawse_inclination_deg=45.0,
        bellmouth_flare_dia_mm=1800.0,
        bellmouth_bend_radius_mm=2500.0,
        chain_design_mbl_kn=15000.0,
        chain_nominal_dia_mm=132.0,
        stopper_wall_thk_mm=70.0,
        pawl_jaw_thk_mm=180.0,
        pawl_pin_dia_mm=220.0,
        ring_diaphragm_count=3,
        ring_diaphragm_thk_mm=32.0,
    )

    engine = OffshoreSparMooringHawseEngine(params)
    report = engine.calculate()

    assert isinstance(report, OffshoreSparMooringHawseReport)
    assert report.factored_design_tension_kn > 0.0
    assert report.stopper_bearing_stress_mpa > 0.0
    assert report.pawl_pin_shear_stress_mpa > 0.0
    assert report.hawse_pipe_hoop_burst_stress_mpa > 0.0
    assert report.hull_bulkhead_shear_stress_mpa > 0.0
    assert report.ring_diaphragm_bending_stress_mpa > 0.0
    assert report.status == "PASS"
    assert report.overall_utilization <= 1.0

    # 3D CAD Elements Verification (>= 10 solid elements)
    elements = engine.generate_cad_elements((0.0, 0.0, 0.0), params)
    assert len(elements) >= 10
    required_keys = {"type", "name", "material", "dimensions", "position", "color"}
    for elem in elements:
        assert required_keys.issubset(elem.keys())


# ==============================================================================
# 3. OFFSHORE FOWT TETHER TENSIONER ENGINE (1054)
# ==============================================================================

def test_offshore_fowt_tether_tensioner_engine():
    """Verifies Component 1054 Offshore FOWT Tether Tensioner mechanics and 3D CAD element generation."""
    assert TeklaComponentType.OFFSHORE_FOWT_TETHER_TENSIONER_1054 == 1054

    params = OffshoreFowtTetherTensionerParameters(
        tether_type=FowtTetherType.TAUT_SYNTHETIC_POLYESTER,
        porch_length_mm=3600.0,
        porch_width_mm=2400.0,
        porch_height_mm=1600.0,
        porch_flange_thk_mm=50.0,
        porch_web_thk_mm=35.0,
        backing_doubler_thk_mm=60.0,
        backing_doubler_height_mm=4200.0,
        mooring_design_tension_kn=8500.0,
        tether_inclination_deg=35.0,
        dynamic_fatigue_factor=1.35,
        fairlead_wheel_dia_mm=900.0,
        trunnion_pin_dia_mm=240.0,
        diaphragm_plate_count=4,
        diaphragm_plate_thk_mm=35.0,
    )

    engine = OffshoreFowtTetherTensionerEngine(params)
    report = engine.calculate()

    assert isinstance(report, OffshoreFowtTetherTensionerReport)
    assert report.factored_line_tension_kn > 0.0
    assert report.porch_flange_bending_stress_mpa > 0.0
    assert report.porch_web_shear_stress_mpa > 0.0
    assert report.trunnion_pin_shear_stress_mpa > 0.0
    assert report.hull_backing_doubler_stress_mpa > 0.0
    assert report.shear_key_bearing_stress_mpa > 0.0
    assert report.status == "PASS"
    assert report.overall_utilization <= 1.0

    # 3D CAD Elements Verification (>= 10 solid elements)
    elements = engine.generate_cad_elements((0.0, 0.0, 0.0), params)
    assert len(elements) >= 10
    required_keys = {"type", "name", "material", "dimensions", "position", "color"}
    for elem in elements:
        assert required_keys.issubset(elem.keys())


# ==============================================================================
# 4. OFFSHORE BOAT LANDING LADDER ENGINE (S45)
# ==============================================================================

def test_offshore_boat_landing_ladder_engine():
    """Verifies Macro S45 Offshore Boat Landing Ladder mechanics and 3D CAD element generation."""
    assert TeklaComponentType.OFFSHORE_BOAT_LANDING_LADDER_S45 == 45

    params = OffshoreBoatLandingLadderParameters(
        arrangement=BoatLandingArrangement.TWIN_VERTICAL_FENDER_LADDER,
        monopile_od_mm=8000.0,
        clamp_standoff_distance_mm=1500.0,
        fender_tube_od_mm=406.4,
        fender_tube_wt_mm=25.0,
        fender_tube_height_mm=12000.0,
        fender_spacing_mm=1200.0,
        support_arm_count=4,
        elastomer_damper_deflection_mm=80.0,
        ctv_displacement_tonnes=160.0,
        ctv_approach_velocity_mps=0.75,
        clamp_bolt_count=16,
        clamp_bolt_dia_mm=42.0,
        ladder_width_mm=500.0,
    )

    engine = OffshoreBoatLandingLadderEngine(params)
    report = engine.calculate()

    assert isinstance(report, OffshoreBoatLandingLadderReport)
    assert report.berthing_kinetic_energy_kj > 0.0
    assert report.absorbed_energy_kj > 0.0
    assert report.fender_tube_bending_stress_mpa > 0.0
    assert report.shock_arm_axial_comp_kn > 0.0
    assert report.shock_arm_stress_mpa > 0.0
    assert report.clamp_bolt_tensile_stress_mpa > 0.0
    assert report.uhmwpe_contact_pressure_mpa > 0.0
    assert report.status == "PASS"
    assert report.overall_utilization <= 1.0

    # 3D CAD Elements Verification (>= 10 solid elements)
    elements = engine.generate_cad_elements((0.0, 0.0, 0.0), params)
    assert len(elements) >= 10
    required_keys = {"type", "name", "material", "dimensions", "position", "color"}
    for elem in elements:
        assert required_keys.issubset(elem.keys())


# ==============================================================================
# 5. SUBSEA ROV TOOLING BASKET DIALOG (1056)
# ==============================================================================

def test_subsea_rov_tooling_basket_dialog(qapp):
    """Verifies Subsea ROV Tooling Basket interactive CAD dialog and live preview canvas."""
    params = SubseaRovToolingBasketParameters()
    dlg = SubseaRovToolingBasketDialog(params=params)

    assert dlg.tabs.count() == 3
    assert dlg.sb_length.value() == params.basket_length_mm
    assert dlg.sb_width.value() == params.basket_width_mm
    assert dlg.sb_payload.value() == params.payload_capacity_kg
    assert dlg.sb_tare.value() == params.tare_weight_kg

    applied_results = []
    dlg.applied.connect(lambda rep: applied_results.append(rep))
    dlg._on_apply_clicked()
    assert len(applied_results) == 1
    assert applied_results[0].status == "PASS"

    created_results = []
    dlg.create_elements_requested.connect(lambda rep: created_results.append(rep))
    dlg._on_create_clicked()
    assert len(created_results) == 1

    dlg.sb_payload.setValue(7000.0)
    assert dlg.params.payload_capacity_kg == 7000.0
    assert dlg.preview_widget.report.status in ("PASS", "FAIL")

    dlg.close()


# ==============================================================================
# 6. OFFSHORE SPAR MOORING HAWSE DIALOG (S46)
# ==============================================================================

def test_offshore_spar_mooring_hawse_dialog(qapp):
    """Verifies Offshore Spar Mooring Hawse interactive CAD dialog and live preview canvas."""
    params = OffshoreSparMooringHawseParameters()
    dlg = OffshoreSparMooringHawseDialog(params=params)

    assert dlg.tabs.count() == 3
    assert dlg.sb_pipe_od.value() == params.hawse_pipe_od_mm
    assert dlg.sb_pipe_wt.value() == params.hawse_pipe_wt_mm
    assert dlg.sb_mbl.value() == params.chain_design_mbl_kn
    assert dlg.sb_flare_dia.value() == params.bellmouth_flare_dia_mm

    applied_results = []
    dlg.applied.connect(lambda rep: applied_results.append(rep))
    dlg._on_apply_clicked()
    assert len(applied_results) == 1
    assert applied_results[0].status == "PASS"

    created_results = []
    dlg.create_elements_requested.connect(lambda rep: created_results.append(rep))
    dlg._on_create_clicked()
    assert len(created_results) == 1

    dlg.sb_mbl.setValue(16000.0)
    assert dlg.params.chain_design_mbl_kn == 16000.0
    assert dlg.preview_widget.report.status in ("PASS", "FAIL")

    dlg.close()


# ==============================================================================
# 7. OFFSHORE FOWT TETHER TENSIONER DIALOG (1054)
# ==============================================================================

def test_offshore_fowt_tether_tensioner_dialog(qapp):
    """Verifies Offshore FOWT Tether Tensioner interactive CAD dialog and live preview canvas."""
    params = OffshoreFowtTetherTensionerParameters()
    dlg = OffshoreFowtTetherTensionerDialog(params=params)

    assert dlg.tabs.count() == 3
    assert dlg.sb_porch_len.value() == params.porch_length_mm
    assert dlg.sb_porch_w.value() == params.porch_width_mm
    assert dlg.sb_tension.value() == params.mooring_design_tension_kn
    assert dlg.sb_flange_t.value() == params.porch_flange_thk_mm

    applied_results = []
    dlg.applied.connect(lambda rep: applied_results.append(rep))
    dlg._on_apply_clicked()
    assert len(applied_results) == 1
    assert applied_results[0].status == "PASS"

    created_results = []
    dlg.create_elements_requested.connect(lambda rep: created_results.append(rep))
    dlg._on_create_clicked()
    assert len(created_results) == 1

    dlg.sb_tension.setValue(8000.0)
    assert dlg.params.mooring_design_tension_kn == 8000.0
    assert dlg.preview_widget.report.status == "PASS"

    dlg.close()


# ==============================================================================
# 8. OFFSHORE BOAT LANDING LADDER DIALOG (S45)
# ==============================================================================

def test_offshore_boat_landing_ladder_dialog(qapp):
    """Verifies Offshore Monopile Boat Landing Ladder interactive CAD dialog and live preview canvas."""
    params = OffshoreBoatLandingLadderParameters()
    dlg = OffshoreBoatLandingLadderDialog(params=params)

    assert dlg.tabs.count() == 3
    assert dlg.sb_monopile_od.value() == params.monopile_od_mm
    assert dlg.sb_fender_od.value() == params.fender_tube_od_mm
    assert dlg.sb_fender_h.value() == params.fender_tube_height_mm
    assert dlg.sb_spacing.value() == params.fender_spacing_mm

    applied_results = []
    dlg.applied.connect(lambda rep: applied_results.append(rep))
    dlg._on_apply_clicked()
    assert len(applied_results) == 1
    assert applied_results[0].status == "PASS"

    created_results = []
    dlg.create_elements_requested.connect(lambda rep: created_results.append(rep))
    dlg._on_create_clicked()
    assert len(created_results) == 1

    dlg.sb_fender_h.setValue(14000.0)
    assert dlg.params.fender_tube_height_mm == 14000.0
    assert dlg.preview_widget.report.status == "PASS"

    dlg.close()


# ==============================================================================
# 9. VIEWPORT OPENERS, KEYPRESSEVENT SHORTCUTS & CONTEXT MENU
# ==============================================================================

def test_viewport_openers_and_shortcuts_phase54(qapp):
    """Verifies Viewport3D dialog openers, keyboard shortcuts, and context menu actions for Phase 54."""
    viewport = Viewport3D()

    # 1. Dialog Opener Invocations
    dlg1 = viewport.open_subsea_rov_tooling_basket_dialog()
    assert isinstance(dlg1, SubseaRovToolingBasketDialog)
    assert hasattr(viewport, "_last_subsea_rov_tooling_basket_dlg")

    dlg2 = viewport.open_offshore_spar_mooring_hawse_dialog()
    assert isinstance(dlg2, OffshoreSparMooringHawseDialog)
    assert hasattr(viewport, "_last_offshore_spar_mooring_hawse_dlg")

    dlg3 = viewport.open_offshore_fowt_tether_tensioner_dialog()
    assert isinstance(dlg3, OffshoreFowtTetherTensionerDialog)
    assert hasattr(viewport, "_last_offshore_fowt_tether_tensioner_dlg")

    dlg4 = viewport.open_offshore_boat_landing_ladder_dialog()
    assert isinstance(dlg4, OffshoreBoatLandingLadderDialog)
    assert hasattr(viewport, "_last_offshore_boat_landing_ladder_dlg")

    # 2. KeyPressEvent: Ctrl+Alt+Shift+9 (Subsea ROV Tooling Basket 1056)
    viewport._last_subsea_rov_tooling_basket_dlg = None
    event1 = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_9, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier | Qt.KeyboardModifier.ShiftModifier)
    viewport.keyPressEvent(event1)
    assert viewport._last_subsea_rov_tooling_basket_dlg is not None

    # 3. KeyPressEvent: Ctrl+Alt+Shift+0 (Offshore Spar Mooring Hawse S46)
    viewport._last_offshore_spar_mooring_hawse_dlg = None
    event2 = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_0, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier | Qt.KeyboardModifier.ShiftModifier)
    viewport.keyPressEvent(event2)
    assert viewport._last_offshore_spar_mooring_hawse_dlg is not None

    # 4. KeyPressEvent: Ctrl+Alt+Shift+A (Offshore FOWT Tether Tensioner Porch 1054)
    viewport._last_offshore_fowt_tether_tensioner_dlg = None
    event3 = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_A, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier | Qt.KeyboardModifier.ShiftModifier)
    viewport.keyPressEvent(event3)
    assert viewport._last_offshore_fowt_tether_tensioner_dlg is not None

    # 5. KeyPressEvent: Ctrl+Alt+Shift+B (Offshore Monopile Boat Landing Ladder S45)
    viewport._last_offshore_boat_landing_ladder_dlg = None
    event4 = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_B, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier | Qt.KeyboardModifier.ShiftModifier)
    viewport.keyPressEvent(event4)
    assert viewport._last_offshore_boat_landing_ladder_dlg is not None

    # 6. Context Menu Actions
    menu = viewport.show_context_menu(QPointF(0, 0), exec_menu=False)
    actions = [a.text() for a in menu.actions() if a.text()]
    assert any("Subsea ROV Tooling Deployment Basket" in a and "Ctrl+Alt+Shift+9" in a for a in actions)
    assert any("Offshore Floating Spar Mooring Hawse" in a and "Ctrl+Alt+Shift+0" in a for a in actions)
    assert any("Offshore Wind Floating Substructure Tether Tensioner" in a and "Ctrl+Alt+Shift+A" in a for a in actions)
    assert any("Offshore Monopile Boat Landing Fender Ladder" in a and "Ctrl+Alt+Shift+B" in a for a in actions)


# ==============================================================================
# 10. MAIN WINDOW RIBBON, DISPATCHER & CATALOG DOCK VERIFICATION
# ==============================================================================

def test_main_window_ribbon_and_catalog_phase54(qapp):
    """Verifies MainWindow Ribbon buttons, macro clean dispatcher, keywords, and ComponentsCatalogDock."""
    main_win = MainWindow()

    # 1. Macro clean dispatcher: "1056"
    main_win.viewport._last_subsea_rov_tooling_basket_dlg = None
    main_win._on_catalog_component_selected("1056")
    assert main_win.viewport._last_subsea_rov_tooling_basket_dlg is not None

    # 2. Macro clean dispatcher: "spar_hawse" / "s46"
    main_win.viewport._last_offshore_spar_mooring_hawse_dlg = None
    main_win._on_catalog_component_selected("spar_hawse")
    assert main_win.viewport._last_offshore_spar_mooring_hawse_dlg is not None

    # 3. Macro clean dispatcher: "1054"
    main_win.viewport._last_offshore_fowt_tether_tensioner_dlg = None
    main_win._on_catalog_component_selected("1054")
    assert main_win.viewport._last_offshore_fowt_tether_tensioner_dlg is not None

    # 4. Macro clean dispatcher: "boat_landing" / "s45"
    main_win.viewport._last_offshore_boat_landing_ladder_dlg = None
    main_win._on_catalog_component_selected("s45")
    assert main_win.viewport._last_offshore_boat_landing_ladder_dlg is not None

    # 5. Fallback keyword matching
    main_win.viewport._last_subsea_rov_tooling_basket_dlg = None
    main_win._on_catalog_component_selected({"name": "Subsea ROV tooling deployment basket & skid (1056)", "category": "Steel-Specialized"})
    assert main_win.viewport._last_subsea_rov_tooling_basket_dlg is not None

    main_win.viewport._last_offshore_spar_mooring_hawse_dlg = None
    main_win._on_catalog_component_selected({"name": "Offshore floating spar mooring hawse pipe & chain stopper (S46)", "category": "Steel-Specialized"})
    assert main_win.viewport._last_offshore_spar_mooring_hawse_dlg is not None

    main_win.viewport._last_offshore_fowt_tether_tensioner_dlg = None
    main_win._on_catalog_component_selected({"name": "Offshore wind floating substructure tether tensioner porch (1054)", "category": "Steel-Specialized"})
    assert main_win.viewport._last_offshore_fowt_tether_tensioner_dlg is not None

    main_win.viewport._last_offshore_boat_landing_ladder_dlg = None
    main_win._on_catalog_component_selected({"name": "Offshore monopile boat landing fender ladder & shock absorber (S45)", "category": "Steel-Specialized"})
    assert main_win.viewport._last_offshore_boat_landing_ladder_dlg is not None

    # 6. Components Catalog Dock Tree Items
    dock = ComponentsCatalogDock()
    found_1056 = False
    found_s46 = False
    found_1054 = False
    found_s45 = False

    for i in range(dock.tree.topLevelItemCount()):
        top_item = dock.tree.topLevelItem(i)
        for j in range(top_item.childCount()):
            child = top_item.child(j)
            name_txt = child.text(0)
            if "1056" in name_txt or "rov tooling" in name_txt.lower():
                found_1056 = True
            if "S46" in name_txt or "spar mooring" in name_txt.lower():
                found_s46 = True
            if "1054" in name_txt or "tether tensioner" in name_txt.lower():
                found_1054 = True
            if "S45" in name_txt or "boat landing" in name_txt.lower():
                found_s45 = True

    assert found_1056, "1056 Subsea ROV Basket not found in catalog dock"
    assert found_s46, "S46 Offshore Spar Mooring Hawse not found in catalog dock"
    assert found_1054, "1054 Offshore FOWT Tether Tensioner not found in catalog dock"
    assert found_s45, "S45 Offshore Monopile Boat Landing Ladder not found in catalog dock"

    main_win.close()
