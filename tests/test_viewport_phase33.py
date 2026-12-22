"""
tests/test_viewport_phase33.py

Comprehensive Automated Test Suite for Phase 33:
1. Parametric Heavy Structural Steel Trapezoidal Box & Tub Girder Engine (Tekla Macro S99 / AASHTO LRFD / Ctrl+Alt+Z)
2. Cable-Stayed & Suspension Bridge Hanger Anchorage Detailing Engine (Tekla Component 105 / 205 / PTI DC35.1 / Ctrl+Alt+I)
3. Heavy Structural Elastomeric Pot & Spherical Bridge Bearing Engine (Tekla Component 1051 / 1052 / EN 1337 / Ctrl+Alt+H)
4. Composite Steel-Concrete Headed Shear Stud Layout & Design Engine (Tekla Component 1010 / 1020 / AISC 360-16 / Ctrl+Alt+X)
5. GUI Dialogs, Live 2D CAD Preview Widgets, Vector Scene Generation, Shortcuts & Catalog Integration
"""

import sys
import os
import math
import pytest

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt, QPointF
from PySide6.QtGui import QImage, QPainter, QKeyEvent

from core.connection_solver import TeklaComponentType
from core.box_girder import (
    BoxGirderAlignment, InternalBracingType, BoxGirderParameters,
    BoxGirderDesignReport, BoxGirderEngine
)
from gui.dialogs.box_girder_dialog import (
    BoxGirderDialog, BoxGirderPreviewWidget
)
from core.cable_stay_anchor import (
    StrandType, AnchorageType, CableStayParameters,
    CableStayDesignReport, CableStayEngine
)
from gui.dialogs.cable_stay_dialog import (
    CableStayDialog, CableStayPreviewWidget
)
from core.pot_bearing import (
    BearingType, PotBearingParameters,
    PotBearingDesignReport, PotBearingEngine
)
from gui.dialogs.pot_bearing_dialog import (
    PotBearingDialog, PotBearingPreviewWidget
)
from core.shear_stud_engine import (
    DeckOrientation, StudDiameterStandard, ShearStudParameters,
    ShearStudDesignReport, ShearStudEngine
)
from gui.dialogs.shear_stud_dialog import (
    ShearStudDialog, ShearStudPreviewWidget
)
from gui.viewport_3d import Viewport3D
from gui.main_window import MainWindow


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if not app:
        app = QApplication(sys.argv)
    return app


def test_box_girder_cross_section_and_torsion():
    """Verifies Component S99 Box Girder geometry, Bredt-Batho torsional constant J, and AASHTO LRFD checks."""
    assert TeklaComponentType.BOX_GIRDER_S99 == 99

    params = BoxGirderParameters(
        name="BOX-GIRDER-MAIN",
        span_length_mm=36000.0,
        top_opening_width_mm=3200.0,
        bottom_flange_width_mm=2200.0,
        girder_depth_mm=1900.0,
        top_flange_width_mm=450.0,
        top_flange_thk_mm=30.0,
        bottom_flange_thk_mm=35.0,
        web_thk_mm=18.0,
        num_bottom_stiffeners=2,
        design_bending_moment_kn_m=18500.0,
        design_shear_force_kn=1650.0,
        design_torsion_kn_m=650.0
    )

    engine = BoxGirderEngine(params)
    report = engine.calculate_design()
    assert isinstance(report, BoxGirderDesignReport)

    # Geometry verification
    assert report.total_cross_section_area_mm2 > 100000.0
    assert report.moment_of_inertia_ix_mm4 > 5.0e10
    # Bredt-Batho closed-cell torsional constant J = 4*A0^2 / sum(ds/t)
    assert report.torsional_constant_j_mm4 > 1.0e10
    assert report.total_steel_weight_kg > 20000.0

    # Stress checks
    assert report.bending_stress_mpa > 0.0
    assert report.shear_stress_mpa > 0.0
    assert report.torsional_shear_stress_mpa > 0.0
    assert report.von_mises_stress_mpa > report.bending_stress_mpa
    assert report.von_mises_stress_mpa <= report.allowable_stress_mpa
    assert report.stress_check_ok is True

    # Deflection check
    assert report.deflection_ok is True
    assert report.midspan_deflection_mm < report.deflection_limit_mm
    assert report.is_overall_ok is True
    assert "ADEQUATE" in report.status_summary


def test_box_girder_diaphragms_and_scene_generation():
    """Verifies intermediate K-frames, solid end diaphragms with manholes, and 3D CAD scene elements."""
    params = BoxGirderParameters(
        span_length_mm=30000.0,
        internal_bracing_spacing_mm=5000.0,
        has_access_manhole=True,
        has_top_lateral_truss=True
    )

    engine = BoxGirderEngine(params)
    elements = engine.generate_scene_elements()
    assert len(elements) >= 10

    part_names = [e["part"] for e in elements]
    assert "LEFT_TOP_FLANGE" in part_names
    assert "RIGHT_TOP_FLANGE" in part_names
    assert "LEFT_INCLINED_WEB" in part_names
    assert "RIGHT_INCLINED_WEB" in part_names
    assert "BOTTOM_FLANGE_PLATE" in part_names
    assert any("BOTTOM_LONG_STIFFENER" in p for p in part_names)
    assert "START_END_DIAPHRAGM" in part_names
    assert any("INTERNAL_K_FRAME" in p for p in part_names)
    assert "TOP_LATERAL_TRUSS_SYSTEM" in part_names

    # Check manhole in solid end diaphragm
    end_dia = next(e for e in elements if e["part"] == "START_END_DIAPHRAGM")
    assert end_dia["has_manhole"] is True


def test_cable_stay_strand_bundle_mechanics():
    """Verifies Component 105 stay cable strand bundle capacity and PTI DC35.1 design safety limits."""
    assert TeklaComponentType.CABLE_STAY_ANCHOR_105 == 105

    params = CableStayParameters(
        name="STAY-NORTH-1",
        cable_length_m=120.0,
        stay_angle_deg=32.0,
        strand_type=StrandType.SEVEN_WIRE_STRAND,
        num_strands=43,
        strand_area_mm2=150.0,
        tensile_strength_mpa=1860.0,
        working_tension_kn=3500.0,
        ultimate_tension_kn=5200.0
    )

    report = CableStayEngine.calculate_design(params)
    assert isinstance(report, CableStayDesignReport)

    # Steel Area and Breaking Load (GUTS)
    expected_area = 43 * 150.0  # 6450 mm2
    assert report.total_steel_area_mm2 == expected_area
    expected_guts = (6450.0 * 1860.0) / 1000.0  # 11997 kN
    assert abs(report.breaking_capacity_guts_kn - expected_guts) < 1.0

    # PTI DC35.1 Working Tension Limit (0.45 * GUTS)
    assert abs(report.allowable_service_tension_kn - 0.45 * expected_guts) < 1.0
    assert report.service_tension_ratio < 1.0

    # PTI DC35.1 ULS Limit (0.65 * GUTS)
    assert abs(report.allowable_uls_tension_kn - 0.65 * expected_guts) < 1.0
    assert report.uls_tension_ratio < 1.0
    assert report.is_overall_ok is True


def test_cable_stay_ernst_modulus_and_scene():
    """Verifies Ernst apparent modulus catenary sag calculation and socket/damper 3D scene elements."""
    params = CableStayParameters(
        cable_length_m=180.0,
        stay_angle_deg=28.0,
        working_tension_kn=4000.0,
        has_neoprene_damper=True,
        has_spherical_washer=True
    )

    report = CableStayEngine.calculate_design(params)

    # Ernst modulus E_eq must be less than or equal to pure material modulus E_s due to sag
    assert report.ernst_equivalent_modulus_gpa <= params.modulus_gpa
    assert report.ernst_equivalent_modulus_gpa > 150.0  # Typical stay range 160-195 GPa
    assert report.elastic_elongation_mm > 0.0

    elements = CableStayEngine.generate_scene_elements(params)
    assert len(elements) >= 6

    part_names = [e["part"] for e in elements]
    assert "DECK_BEARING_PLATE" in part_names
    assert "DECK_SOCKET_HEAD" in part_names
    assert "DECK_GUIDE_PIPE" in part_names
    assert "INTERNAL_NEOPRENE_DAMPER" in part_names
    assert "STAY_CABLE_DUCT" in part_names
    assert "PYLON_SOCKET_HEAD" in part_names


def test_pot_bearing_hydrostatic_pressure_and_hoop_stress():
    """Verifies Component 1051 Pot Bearing elastomer confinement and cylinder hoop stress per EN 1337-5."""
    assert TeklaComponentType.POT_BEARING_1051 == 1051

    params = PotBearingParameters(
        name="BRG-P1",
        bearing_type=BearingType.GUIDED_SLIDING_POT_BEARING,
        design_vertical_load_kn=6500.0,
        design_horizontal_load_kn=550.0,
        design_rotation_mrad=20.0,
        pot_inner_dia_mm=540.0,
        pot_wall_thk_mm=40.0,
        elastomer_pad_thk_mm=42.0,
        seal_rings_count=3
    )

    report = PotBearingEngine.calculate_design(params)
    assert isinstance(report, PotBearingDesignReport)

    # Confined hydrostatic pressure
    a_pad = math.pi * (540.0**2) / 4.0
    expected_p = (6500.0 * 1000.0) / a_pad
    assert abs(report.elastomer_pressure_mpa - expected_p) < 0.1
    assert report.elastomer_pressure_mpa <= report.elastomer_pressure_limit_mpa
    assert report.elastomer_pressure_ok is True

    # Cylinder hoop tension sigma = p * D / (2 * t)
    expected_hoop = (expected_p * 540.0) / (2.0 * 40.0)
    assert abs(report.pot_wall_hoop_stress_mpa - expected_hoop) < 0.5
    assert report.pot_wall_ok is True

    # Rotational pad clearance
    assert report.pad_thickness_ok is True
    assert report.is_overall_ok is True
    assert "ADEQUATE" in report.status_summary


def test_pot_bearing_sliding_elements_and_scene():
    """Verifies PTFE sliding stress, lateral guide bar capacity, and CAD scene primitives."""
    params = PotBearingParameters(
        bearing_type=BearingType.GUIDED_SLIDING_POT_BEARING,
        design_vertical_load_kn=5000.0,
        design_horizontal_load_kn=450.0,
        guide_bar_width_mm=60.0,
        guide_bar_thk_mm=35.0,
        anchor_bolt_dia_mm=36.0,
        anchor_bolt_count=4
    )

    report = PotBearingEngine.calculate_design(params)

    # PTFE & Guide Bar Checks
    assert report.ptfe_sliding_pressure_mpa <= report.ptfe_pressure_limit_mpa
    assert report.guide_bar_shear_capacity_kn > params.design_horizontal_load_kn
    assert report.guide_bar_shear_utilization < 1.0
    assert report.anchor_shear_capacity_kn > params.design_horizontal_load_kn
    assert report.anchor_shear_utilization < 1.0

    elements = PotBearingEngine.generate_scene_elements(params)
    assert len(elements) >= 9

    part_names = [e["part"] for e in elements]
    assert "MASONRY_BASE_PLATE" in part_names
    assert "STEEL_POT_CYLINDER" in part_names
    assert "CONFINED_ELASTOMER_DISC" in part_names
    assert "STEEL_PISTON" in part_names
    assert "PTFE_SLIDING_DISC" in part_names
    assert "TOP_SLIDING_SOLE_PLATE" in part_names
    assert any("LATERAL_GUIDE_BAR" in p for p in part_names)
    assert "PIER_ANCHOR_BOLT_GROUP" in part_names
    assert "CHLOROPRENE_DUST_SKIRT" in part_names


def test_shear_stud_nominal_capacity_and_deck_reduction():
    """Verifies Component 1010 headed shear stud capacity Q_n and metal deck reduction factors Rg, Rp."""
    assert TeklaComponentType.SHEAR_STUD_GROUP_1010 == 1010

    # Test Solid Slab (no deck ribs)
    params_solid = ShearStudParameters(
        deck_orientation=DeckOrientation.SOLID_SLAB,
        stud_shank_dia_mm=19.05,
        stud_tensile_strength_mpa=450.0,
        concrete_fck_mpa=30.0,
        stud_length_after_weld_mm=100.0
    )
    rep_solid = ShearStudEngine.calculate_design(params_solid)
    assert rep_solid.deck_reduction_factor_rg == 1.0
    assert rep_solid.deck_reduction_factor_rp == 1.0
    assert rep_solid.single_stud_capacity_kn > 70.0

    # Test Perpendicular Metal Deck Ribs (2 studs per row)
    params_deck = ShearStudParameters(
        deck_orientation=DeckOrientation.PERPENDICULAR,
        studs_per_row=2,
        deck_rib_height_mm=51.0,
        deck_rib_average_width_mm=150.0,
        stud_shank_dia_mm=19.05,
        stud_length_after_weld_mm=100.0
    )
    rep_deck = ShearStudEngine.calculate_design(params_deck)
    assert rep_deck.deck_reduction_factor_rg == 0.85
    assert rep_deck.deck_reduction_factor_rp == 0.60
    assert rep_deck.single_stud_capacity_kn < rep_solid.single_stud_capacity_kn
    assert rep_deck.single_stud_capacity_kn > 40.0


def test_shear_stud_composite_action_and_scene_layout():
    """Verifies AISC 360-16 degree of composite connection, edge distance, and full 3D coordinates array."""
    params = ShearStudParameters(
        beam_span_length_mm=9000.0,
        beam_flange_width_mm=200.0,
        studs_per_row=2,
        transverse_gauge_mm=75.0,
        longitudinal_pitch_mm=300.0,
        end_offset_start_mm=150.0,
        end_offset_end_mm=150.0,
        stud_length_after_weld_mm=100.0,
        deck_rib_height_mm=51.0
    )

    report = ShearStudEngine.calculate_design(params)
    assert isinstance(report, ShearStudDesignReport)

    assert report.total_stud_count == 60
    assert report.rows_count == 30
    assert report.composite_action_ratio > report.minimum_composite_action_limit
    assert report.composite_action_adequate is True

    # Code detailing checks
    # Extension above rib: 100 - 51 = 49 mm >= 38 mm
    assert report.actual_stud_height_over_rib_mm == 49.0
    assert report.height_over_rib_ok is True
    # Edge distance: (200 - 75) / 2 = 62.5 mm >= 25 mm
    assert report.actual_edge_distance_mm == 62.5
    assert report.edge_distance_ok is True
    assert report.is_overall_ok is True

    # 3D Scene Elements
    elements = ShearStudEngine.generate_scene_elements(params)
    assert len(elements) == 4
    stud_elem = next(e for e in elements if e["part"] == "HEADED_SHEAR_STUDS")
    assert stud_elem["count"] == 60
    assert len(stud_elem["coordinates"]) == 60
    # First pair at x = 150.0
    assert stud_elem["coordinates"][0][0] == 150.0
    assert stud_elem["coordinates"][0][1] == -37.5
    assert stud_elem["coordinates"][1][1] == 37.5


def test_gui_dialogs_paint_and_signals(qapp):
    """Verifies all 4 dialogs instantiate, paint preview canvases without error, and emit payloads."""
    # 1. Box Girder Dialog & Preview
    box_dlg = BoxGirderDialog()
    assert "Box Girder" in box_dlg.windowTitle()
    box_img = QImage(600, 300, QImage.Format.Format_ARGB32)
    p1 = QPainter(box_img)
    box_dlg.preview_widget.paintEvent(None)
    p1.end()

    box_payload = {}
    def _on_box(payload):
        box_payload.update(payload)
    box_dlg.box_girder_applied.connect(_on_box)
    box_dlg._on_apply()
    assert box_payload.get("component_type") == 99

    # 2. Cable Stay Dialog & Preview
    cable_dlg = CableStayDialog()
    assert "Cable" in cable_dlg.windowTitle()
    cable_img = QImage(600, 300, QImage.Format.Format_ARGB32)
    p2 = QPainter(cable_img)
    cable_dlg.preview_widget.paintEvent(None)
    p2.end()

    cable_payload = {}
    def _on_cable(payload):
        cable_payload.update(payload)
    cable_dlg.cable_stay_applied.connect(_on_cable)
    cable_dlg._on_apply()
    assert cable_payload.get("component_type") == 105

    # 3. Pot Bearing Dialog & Preview
    pot_dlg = PotBearingDialog()
    assert "Pot Bearing" in pot_dlg.windowTitle()
    pot_img = QImage(600, 300, QImage.Format.Format_ARGB32)
    p3 = QPainter(pot_img)
    pot_dlg.preview_widget.paintEvent(None)
    p3.end()

    pot_payload = {}
    def _on_pot(payload):
        pot_payload.update(payload)
    pot_dlg.pot_bearing_applied.connect(_on_pot)
    pot_dlg._on_apply()
    assert pot_payload.get("component_type") == 1051

    # 4. Shear Stud Dialog & Preview
    stud_dlg = ShearStudDialog()
    assert "Shear Stud" in stud_dlg.windowTitle()
    stud_img = QImage(600, 300, QImage.Format.Format_ARGB32)
    p4 = QPainter(stud_img)
    stud_dlg.preview_widget.paintEvent(None)
    p4.end()

    stud_payload = {}
    def _on_stud(payload):
        stud_payload.update(payload)
    stud_dlg.shear_stud_applied.connect(_on_stud)
    stud_dlg._on_apply()
    assert stud_payload.get("component_type") == 1010


def test_viewport_phase33_openers_shortcuts_and_catalog(qapp):
    """Verifies Viewport3D dialog openers, keyboard shortcuts Ctrl+Alt+Z/I/H/X, and catalog registration."""
    os.environ["PYTEST_CURRENT_TEST"] = "1"
    vp = Viewport3D()

    # Viewport Opener Methods
    dlg_box = vp.open_box_girder_dialog({"dx": 36000.0, "dz": 1900.0})
    assert isinstance(dlg_box, BoxGirderDialog)
    assert dlg_box.params.span_length_mm == 36000.0

    dlg_cable = vp.open_cable_stay_dialog({"length": 150000.0})
    assert isinstance(dlg_cable, CableStayDialog)
    assert dlg_cable.params.cable_length_m == 150.0

    dlg_pot = vp.open_pot_bearing_dialog({"load": 6500.0})
    assert isinstance(dlg_pot, PotBearingDialog)
    assert dlg_pot.params.design_vertical_load_kn == 6500.0

    dlg_stud = vp.open_shear_stud_dialog({"dx": 9000.0, "width": 200.0})
    assert isinstance(dlg_stud, ShearStudDialog)
    assert dlg_stud.params.beam_span_length_mm == 9000.0

    # Keyboard Shortcut Dispatch in Viewport3D
    # Ctrl+Alt+Z -> open_box_girder_dialog
    ev_z = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier)
    vp.keyPressEvent(ev_z)
    assert hasattr(vp, "_last_box_girder_dlg")

    # Ctrl+Alt+I -> open_cable_stay_dialog
    ev_i = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_I, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier)
    vp.keyPressEvent(ev_i)
    assert hasattr(vp, "_last_cable_stay_dlg")

    # Ctrl+Alt+H -> open_pot_bearing_dialog
    ev_h = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_H, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier)
    vp.keyPressEvent(ev_h)
    assert hasattr(vp, "_last_pot_bearing_dlg")

    # Ctrl+Alt+X -> open_shear_stud_dialog
    ev_x = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_X, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier)
    vp.keyPressEvent(ev_x)
    assert hasattr(vp, "_last_shear_stud_dlg")

    # MainWindow Catalog Tree & Macro dispatch verification
    mw = MainWindow()

    # 1. Macro dispatch
    mw.viewport._last_box_girder_dlg = None
    mw._on_catalog_component_selected({"name": "Box girder system (S99)", "macro": "S99"})
    assert mw.viewport._last_box_girder_dlg is not None
    mw.viewport._last_box_girder_dlg.close()

    mw.viewport._last_cable_stay_dlg = None
    mw._on_catalog_component_selected({"name": "Cable stay anchor (105)", "macro": "105"})
    assert mw.viewport._last_cable_stay_dlg is not None
    mw.viewport._last_cable_stay_dlg.close()

    mw.viewport._last_pot_bearing_dlg = None
    mw._on_catalog_component_selected({"name": "Pot bearing (1051)", "macro": "1051"})
    assert mw.viewport._last_pot_bearing_dlg is not None
    mw.viewport._last_pot_bearing_dlg.close()

    mw.viewport._last_shear_stud_dlg = None
    mw._on_catalog_component_selected({"name": "Composite shear studs (1010)", "macro": "1010"})
    assert mw.viewport._last_shear_stud_dlg is not None
    mw.viewport._last_shear_stud_dlg.close()

    # 2. Keyword fallback dispatch
    mw.viewport._last_box_girder_dlg = None
    mw._on_catalog_component_selected({"name": "Trapezoidal Box Girder"})
    assert mw.viewport._last_box_girder_dlg is not None
    mw.viewport._last_box_girder_dlg.close()

    mw.viewport._last_cable_stay_dlg = None
    mw._on_catalog_component_selected({"name": "Bridge Cable Stay Anchor"})
    assert mw.viewport._last_cable_stay_dlg is not None
    mw.viewport._last_cable_stay_dlg.close()

    mw.viewport._last_pot_bearing_dlg = None
    mw._on_catalog_component_selected({"name": "Heavy Pot Bearing"})
    assert mw.viewport._last_pot_bearing_dlg is not None
    mw.viewport._last_pot_bearing_dlg.close()

    mw.viewport._last_shear_stud_dlg = None
    mw._on_catalog_component_selected({"name": "Headed Shear Studs"})
    assert mw.viewport._last_shear_stud_dlg is not None
    mw.viewport._last_shear_stud_dlg.close()

    # 3. Application Shortcuts Registered in MainWindow
    shortcuts_str = [sc.key().toString() for sc in mw._app_shortcuts]
    assert "Ctrl+Alt+Z" in shortcuts_str
    assert "Ctrl+Alt+I" in shortcuts_str
    assert "Ctrl+Alt+H" in shortcuts_str
    assert "Ctrl+Alt+X" in shortcuts_str

    mw.close()
