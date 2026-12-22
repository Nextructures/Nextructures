"""
tests/test_viewport_phase35.py

Comprehensive Automated Test Suite for Phase 35:
1. Wind Turbine Tubular & Conical Shell Tower Segment & Bolted Ring Flange (Tekla Macro S93 / Component 1093 / IEC 61400-6 / EN 1993-1-6 / Ctrl+Shift+W)
2. Blast-Resistant Industrial Wall & Roof Cladding and Rebound Girts (Tekla Macro S84 / ASCE 59-11 / PIP STC01015 / Ctrl+Shift+D)
3. Deepwater Subsea Suction Pile Mooring Anchor (Tekla Component 1079 / S79 / ISO 19901-4 / API RP 2SK / Ctrl+Shift+Q)
4. High-Voltage Electrical Substation Gantry & Takeoff Structure (Tekla Macro S43 / IEEE 605 / ASCE MOP 113 / Ctrl+Shift+G)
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
from core.wind_tower_engine import (
    FlangeType, WindTowerParameters,
    WindTowerDesignReport, WindTowerEngine
)
from gui.dialogs.wind_tower_dialog import (
    WindTowerDialog, WindTowerPreviewWidget
)
from core.blast_cladding_engine import (
    BlastPanelType, BlastProtectionLevel, BlastCladdingParameters,
    BlastCladdingDesignReport, BlastCladdingEngine
)
from gui.dialogs.blast_cladding_dialog import (
    BlastCladdingDialog, BlastCladdingPreviewWidget
)
from core.suction_pile_engine import (
    SoilProfileType, SuctionPileParameters,
    SuctionPileDesignReport, SuctionPileEngine
)
from gui.dialogs.suction_pile_dialog import (
    SuctionPileDialog, SuctionPilePreviewWidget
)
from core.substation_gantry_engine import (
    VoltageClass, StructureType, SubstationGantryParameters,
    SubstationGantryDesignReport, SubstationGantryEngine
)
from gui.dialogs.substation_gantry_dialog import (
    SubstationGantryDialog, SubstationGantryPreviewWidget
)
from gui.viewport_3d import Viewport3D
from gui.main_window import MainWindow
from gui.components_catalog_dock import ComponentsCatalogDock


@pytest.fixture(scope="session")
def qapp():
    os.environ["PYTEST_CURRENT_TEST"] = "1"
    app = QApplication.instance()
    if not app:
        app = QApplication(sys.argv)
    return app


def test_wind_tower_segment_flange_mechanics(qapp):
    """Verifies Component 1093 / Macro S93 Wind Tower Segment & Forged Flange mechanics."""
    assert TeklaComponentType.WIND_TOWER_SEGMENT_1093 == 1093

    params = WindTowerParameters(
        name="TOWER-BASE-SEG",
        flange_type=FlangeType.INTERNAL_L_FLANGE,
        bottom_outer_dia_mm=4800.0,
        top_outer_dia_mm=4400.0,
        segment_length_m=28.0,
        shell_wall_thk_mm=32.0,
        steel_grade="S355NL",
        yield_strength_mpa=355.0,
        flange_width_mm=240.0,
        flange_thk_mm=140.0,
        num_bolts=120,
        bolt_grade="10.9 HV",
        bolt_dia_mm=42.0,
        extreme_bending_moment_knm=85000.0,
        extreme_axial_compression_kn=4500.0,
    )

    report = WindTowerEngine.calculate_design(params)
    assert isinstance(report, WindTowerDesignReport)

    assert report.segment_mass_tonnes > 20.0
    assert report.flange_steel_weight_kg > 1000.0
    assert report.design_buckling_resistance_mpa > 0.0
    assert report.shell_buckling_ratio < 1.0
    assert report.shell_buckling_ok is True
    assert report.single_bolt_tension_kn > 0.0
    assert report.bolt_tensile_capacity_kn > 500.0
    assert report.bolt_tensile_ratio < 1.0
    assert report.bolt_tensile_ok is True
    assert report.flange_contact_ok is True
    assert report.is_overall_ok is True
    assert "ADEQUATE" in report.status_summary


def test_wind_tower_scene_elements_and_dialog(qapp):
    """Verifies 3D CAD scene generation, preview widget, and dialog for Wind Tower Segment."""
    os.environ["PYTEST_CURRENT_TEST"] = "1"
    params = WindTowerParameters(
        bottom_outer_dia_mm=5000.0,
        top_outer_dia_mm=4500.0,
        segment_length_m=30.0,
        num_bolts=112,
        has_internal_platforms=True,
        has_door_opening=True
    )

    elements = WindTowerEngine.generate_scene_elements(params)
    assert len(elements) >= 30

    parts = [e["part"] for e in elements]
    assert "CONICAL_TOWER_SHELL" in parts
    assert "BOTTOM_FORGED_RING_FLANGE" in parts
    assert "TOP_FORGED_RING_FLANGE" in parts
    assert "SAFETY_CLIMBING_LADDER" in parts
    assert "DOOR_OPENING_REINFORCEMENT" in parts
    assert any("HV_BOLT_" in p for p in parts)
    assert any("INTERNAL_PLATFORM_" in p for p in parts)

    # Test Preview Widget Painting
    report = WindTowerEngine.calculate_design(params)
    preview = WindTowerPreviewWidget()
    preview.resize(600, 320)
    preview.update_data(params, report)

    img = QImage(600, 320, QImage.Format.Format_ARGB32)
    img.fill(0)
    painter = QPainter(img)
    preview.paintEvent(None)
    painter.end()

    # Test Dialog Lifecycle
    dlg = WindTowerDialog(params=params)
    assert dlg.report is not None
    assert dlg.report.is_overall_ok is True
    dlg._recalculate()
    assert dlg.params.bottom_outer_dia_mm == 5000.0
    dlg.close()


def test_blast_cladding_sdof_mechanics(qapp):
    """Verifies Macro S84 Blast-Resistant Cladding SDOF dynamic flexure and rebound checks."""
    assert TeklaComponentType.BLAST_CLADDING_WALL_S84 == 84

    params = BlastCladdingParameters(
        name="BLAST-WALL-NORTH",
        panel_type=BlastPanelType.CORRUGATED_STEEL_SHEET,
        bay_width_m=5.0,
        wall_height_m=8.0,
        girt_spacing_m=1.40,
        sheet_thk_mm=1.50,
        corrugation_depth_mm=75.0,
        panel_yield_strength_mpa=345.0,
        peak_reflected_pressure_kpa=35.0,
        positive_phase_duration_ms=20.0,
        rebound_pressure_factor=0.50,
        allowable_ductility_ratio=3.0,
        allowable_support_rotation_deg=2.0,
        num_bolts_per_connection=4,
    )

    report = BlastCladdingEngine.calculate_design(params)
    assert isinstance(report, BlastCladdingDesignReport)

    assert report.reflected_impulse_kpa_ms == 0.5 * 35.0 * 20.0
    assert report.dynamic_design_yield_stress_mpa > 345.0
    assert report.cladding_natural_period_ms > 0.0
    assert report.cladding_max_dynamic_deflection_mm > 0.0
    assert report.cladding_actual_ductility_ratio <= params.allowable_ductility_ratio
    assert report.cladding_support_rotation_deg <= params.allowable_support_rotation_deg
    assert report.cladding_ductility_ok is True
    assert report.cladding_rotation_ok is True
    assert report.girt_response_ok is True
    assert report.connection_rebound_ok is True
    assert report.is_overall_ok is True
    assert "ADEQUATE" in report.status_summary


def test_blast_cladding_scene_elements_and_dialog(qapp):
    """Verifies 3D CAD scene generation, preview canvas, and dialog for Blast-Resistant Wall."""
    os.environ["PYTEST_CURRENT_TEST"] = "1"
    params = BlastCladdingParameters(
        bay_width_m=5.0,
        wall_height_m=8.0,
        girt_spacing_m=1.40
    )

    elements = BlastCladdingEngine.generate_scene_elements(params)
    assert len(elements) >= 10

    parts = [e["part"] for e in elements]
    assert "LEFT_BOUNDARY_COLUMN" in parts
    assert "RIGHT_BOUNDARY_COLUMN" in parts
    assert any("BLAST_GIRT_BEAM_" in p for p in parts)
    assert any("REBOUND_CLIP_LEFT_" in p for p in parts)
    assert "CORRUGATED_BLAST_FACADE" in parts

    # Preview Widget Painting
    report = BlastCladdingEngine.calculate_design(params)
    preview = BlastCladdingPreviewWidget()
    preview.resize(600, 320)
    preview.update_data(params, report)

    img = QImage(600, 320, QImage.Format.Format_ARGB32)
    img.fill(0)
    painter = QPainter(img)
    preview.paintEvent(None)
    painter.end()

    # Dialog
    dlg = BlastCladdingDialog(params=params)
    assert dlg.report is not None
    assert dlg.report.is_overall_ok is True
    dlg.close()


def test_suction_pile_anchor_mechanics_and_iso(qapp):
    """Verifies Component 1079 Subsea Suction Pile holding capacity & buckling per ISO 19901-4."""
    assert TeklaComponentType.SUBSEA_SUCTION_PILE_1079 == 1079

    params = SuctionPileParameters(
        name="SUCTION-ANCHOR-1",
        diameter_m=5.0,
        length_m=18.0,
        wall_thickness_mm=30.0,
        steel_grade="S355ML",
        steel_yield_mpa=355.0,
        mooring_line_angle_deg=35.0,
        mooring_tension_kn=4500.0,
        clay_mudline_su_kpa=6.0,
        clay_strength_gradient_kpa_m=1.60,
        adhesion_factor_alpha=0.65,
        installation_suction_kpa=220.0,
        has_cheek_plates=True,
    )

    report = SuctionPileEngine.calculate_design(params)
    assert isinstance(report, SuctionPileDesignReport)

    assert report.pile_submerged_weight_kn > 100.0
    assert report.tip_undrained_shear_strength_kpa > report.mean_undrained_shear_strength_kpa
    assert report.outer_skin_friction_kn > 1000.0
    assert report.reverse_end_bearing_kn > 2000.0
    assert report.total_ultimate_vertical_holding_kn > 5000.0
    assert report.combined_holding_capacity_kn > params.mooring_tension_kn
    assert report.safety_factor_holding >= 1.60
    assert report.holding_capacity_ok is True
    assert report.safety_factor_buckling >= 1.50
    assert report.buckling_ok is True
    assert report.padeye_bearing_stress_mpa <= report.padeye_allowable_stress_mpa
    assert report.padeye_stress_ok is True
    assert report.is_overall_ok is True
    assert "ADEQUATE" in report.status_summary


def test_suction_pile_scene_elements_and_dialog(qapp):
    """Verifies 3D CAD scene generation, preview canvas, and dialog for Suction Pile Anchor."""
    os.environ["PYTEST_CURRENT_TEST"] = "1"
    params = SuctionPileParameters(
        diameter_m=5.5,
        length_m=20.0,
        stiffener_ring_spacing_m=2.0,
        sacrificial_anodes_count=12,
        has_cheek_plates=True
    )

    elements = SuctionPileEngine.generate_scene_elements(params)
    assert len(elements) >= 20

    parts = [e["part"] for e in elements]
    assert "SUCTION_PILE_SHELL" in parts
    assert "SUCTION_HEAD_LID" in parts
    assert "VENT_VALVE_FLANGE" in parts
    assert "ROV_HOT_STAB_RECEPTACLE" in parts
    assert "PADEYE_MOORING_BRACKET" in parts
    assert "PADEYE_CHEEK_PLATE_1" in parts
    assert "PADEYE_CHEEK_PLATE_2" in parts
    assert "PILE_CUTTING_SHOE" in parts
    assert any("INTERNAL_STIFFENER_RING_" in p for p in parts)
    assert any("SACRIFICIAL_ANODE_" in p for p in parts)

    # Preview Widget Painting
    report = SuctionPileEngine.calculate_design(params)
    preview = SuctionPilePreviewWidget()
    preview.resize(600, 320)
    preview.update_data(params, report)

    img = QImage(600, 320, QImage.Format.Format_ARGB32)
    img.fill(0)
    painter = QPainter(img)
    preview.paintEvent(None)
    painter.end()

    # Dialog
    dlg = SuctionPileDialog(params=params)
    assert dlg.report is not None
    assert dlg.report.is_overall_ok is True
    dlg.close()


def test_substation_gantry_mechanics_and_ieee(qapp):
    """Verifies Macro S43 Substation Gantry clearances and structural checks per IEEE 605 / ASCE."""
    assert TeklaComponentType.SUBSTATION_GANTRY_S43 == 43

    params = SubstationGantryParameters(
        name="EHV-GANTRY-400KV",
        nominal_voltage_kv=400.0,
        basic_impulse_level_bil_kv=1425.0,
        gantry_span_m=18.0,
        column_height_m=14.0,
        phase_spacing_m=5.0,
        insulator_string_length_m=3.20,
        conductor_tension_per_phase_kn=35.0,
        shield_wire_tension_kn=18.0,
        short_circuit_current_ka=50.0,
    )

    report = SubstationGantryEngine.calculate_design(params)
    assert isinstance(report, SubstationGantryDesignReport)

    assert report.required_phase_to_phase_clearance_m > 2.0
    assert report.required_phase_to_ground_clearance_m > 1.5
    assert report.actual_phase_to_phase_clearance_m >= report.required_phase_to_phase_clearance_m
    assert report.actual_phase_to_ground_clearance_m >= report.required_phase_to_ground_clearance_m
    assert report.clearance_ok is True
    assert report.short_circuit_force_n_per_m > 0.0
    assert report.crossbeam_max_moment_knm > 0.0
    assert report.crossbeam_moment_ratio <= 1.0
    assert report.crossbeam_stress_ok is True
    assert report.column_buckling_ratio <= 1.0
    assert report.column_stability_ok is True
    assert report.base_bolts_ok is True
    assert report.is_overall_ok is True
    assert "ADEQUATE" in report.status_summary


def test_substation_gantry_scene_elements_and_dialog(qapp):
    """Verifies 3D CAD scene generation, preview canvas, and dialog for Substation Gantry."""
    os.environ["PYTEST_CURRENT_TEST"] = "1"
    params = SubstationGantryParameters(
        gantry_span_m=20.0,
        column_height_m=15.0,
        num_electrical_phases=3
    )

    elements = SubstationGantryEngine.generate_scene_elements(params)
    assert len(elements) >= 12

    parts = [e["part"] for e in elements]
    assert "COLUMN_LEFT_LEG_A" in parts
    assert "COLUMN_LEFT_LEG_B" in parts
    assert "COLUMN_RIGHT_LEG_A" in parts
    assert "COLUMN_RIGHT_LEG_B" in parts
    assert "CROSSBEAM_CHORD_BOTTOM_FRONT" in parts
    assert "CROSSBEAM_CHORD_TOP_FRONT" in parts
    assert "SHIELD_MAST_LEFT" in parts
    assert "SHIELD_MAST_RIGHT" in parts
    assert "INSULATOR_STRING_PHASE_1" in parts
    assert "INSULATOR_STRING_PHASE_2" in parts
    assert "INSULATOR_STRING_PHASE_3" in parts
    assert any("BASE_PLATE_" in p for p in parts)

    # Preview Widget Painting
    report = SubstationGantryEngine.calculate_design(params)
    preview = SubstationGantryPreviewWidget()
    preview.resize(600, 320)
    preview.update_data(params, report)

    img = QImage(600, 320, QImage.Format.Format_ARGB32)
    img.fill(0)
    painter = QPainter(img)
    preview.paintEvent(None)
    painter.end()

    # Dialog
    dlg = SubstationGantryDialog(params=params)
    assert dlg.report is not None
    assert dlg.report.is_overall_ok is True
    dlg.close()


def test_viewport_openers_and_shortcuts_phase35(qapp):
    """Verifies Viewport3D dialog openers, keyboard shortcuts, and context menu actions for Phase 35."""
    os.environ["PYTEST_CURRENT_TEST"] = "1"
    vp = Viewport3D()

    # 1. Viewport Opener Methods
    dlg_wind = vp.open_wind_tower_dialog()
    assert isinstance(dlg_wind, WindTowerDialog)
    assert vp._last_wind_tower_dlg is dlg_wind
    dlg_wind.close()

    dlg_blast = vp.open_blast_cladding_dialog()
    assert isinstance(dlg_blast, BlastCladdingDialog)
    assert vp._last_blast_cladding_dlg is dlg_blast
    dlg_blast.close()

    dlg_suction = vp.open_suction_pile_dialog()
    assert isinstance(dlg_suction, SuctionPileDialog)
    assert vp._last_suction_pile_dlg is dlg_suction
    dlg_suction.close()

    dlg_gantry = vp.open_substation_gantry_dialog()
    assert isinstance(dlg_gantry, SubstationGantryDialog)
    assert vp._last_substation_gantry_dlg is dlg_gantry
    dlg_gantry.close()

    # 2. Viewport Keyboard Shortcuts: Ctrl+Shift+W, Ctrl+Shift+D, Ctrl+Shift+Q, Ctrl+Shift+G
    ev_w = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_W, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier)
    vp.keyPressEvent(ev_w)
    assert hasattr(vp, "_last_wind_tower_dlg")

    ev_d = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_D, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier)
    vp.keyPressEvent(ev_d)
    assert hasattr(vp, "_last_blast_cladding_dlg")

    ev_q = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_Q, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier)
    vp.keyPressEvent(ev_q)
    assert hasattr(vp, "_last_suction_pile_dlg")

    ev_g = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_G, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier)
    vp.keyPressEvent(ev_g)
    assert hasattr(vp, "_last_substation_gantry_dlg")

    # 3. Context Menu Actions
    menu = vp.show_context_menu(QPointF(100, 100), exec_menu=False)
    action_texts = [a.text() for a in menu.actions()]
    assert any("Wind Tower Segment Flange" in t for t in action_texts)
    assert any("Blast-Resistant Cladding" in t for t in action_texts)
    assert any("Subsea Suction Pile Anchor" in t for t in action_texts)
    assert any("Substation Takeoff Gantry" in t for t in action_texts)


def test_mainwindow_ribbon_and_catalog_phase35(qapp):
    """Verifies MainWindow menu, Ribbon STEEL tab, macro dispatch, and catalog dock items."""
    os.environ["PYTEST_CURRENT_TEST"] = "1"
    mw = MainWindow()

    # 1. Macro Clean Dispatch
    mw.viewport._last_wind_tower_dlg = None
    mw._on_catalog_component_selected({"name": "Wind turbine tower segment (S93/1093)", "macro": "1093"})
    assert mw.viewport._last_wind_tower_dlg is not None
    mw.viewport._last_wind_tower_dlg.close()

    mw.viewport._last_blast_cladding_dlg = None
    mw._on_catalog_component_selected({"name": "Blast-resistant wall cladding (S84)", "macro": "S84"})
    assert mw.viewport._last_blast_cladding_dlg is not None
    mw.viewport._last_blast_cladding_dlg.close()

    mw.viewport._last_suction_pile_dlg = None
    mw._on_catalog_component_selected({"name": "Subsea suction pile anchor (1079)", "macro": "1079"})
    assert mw.viewport._last_suction_pile_dlg is not None
    mw.viewport._last_suction_pile_dlg.close()

    mw.viewport._last_substation_gantry_dlg = None
    mw._on_catalog_component_selected({"name": "Substation takeoff gantry (S43)", "macro": "S43"})
    assert mw.viewport._last_substation_gantry_dlg is not None
    mw.viewport._last_substation_gantry_dlg.close()

    # 2. Keyword fallback dispatch
    mw.viewport._last_wind_tower_dlg = None
    mw._on_catalog_component_selected({"name": "Wind turbine tower segment"})
    assert mw.viewport._last_wind_tower_dlg is not None
    mw.viewport._last_wind_tower_dlg.close()

    mw.viewport._last_blast_cladding_dlg = None
    mw._on_catalog_component_selected({"name": "Blast wall cladding"})
    assert mw.viewport._last_blast_cladding_dlg is not None
    mw.viewport._last_blast_cladding_dlg.close()

    mw.viewport._last_suction_pile_dlg = None
    mw._on_catalog_component_selected({"name": "Subsea suction pile anchor"})
    assert mw.viewport._last_suction_pile_dlg is not None
    mw.viewport._last_suction_pile_dlg.close()

    mw.viewport._last_substation_gantry_dlg = None
    mw._on_catalog_component_selected({"name": "Substation takeoff gantry"})
    assert mw.viewport._last_substation_gantry_dlg is not None
    mw.viewport._last_substation_gantry_dlg.close()

    # 3. Application Shortcuts Registered in MainWindow
    shortcuts_str = [sc.key().toString() for sc in mw._app_shortcuts]
    assert "Ctrl+Shift+W" in shortcuts_str
    assert "Ctrl+Shift+D" in shortcuts_str
    assert "Ctrl+Shift+Q" in shortcuts_str
    assert "Ctrl+Shift+G" in shortcuts_str

    # 4. Components Catalog Dock Tree
    catalog = ComponentsCatalogDock()
    all_items = []
    def _collect_tree(item):
        for i in range(item.childCount()):
            child = item.child(i)
            all_items.append(child.text(0))
            _collect_tree(child)

    root = catalog.tree.invisibleRootItem()
    _collect_tree(root)

    assert any("Wind turbine tower segment (S93/1093)" in t for t in all_items)
    assert any("Blast-resistant wall cladding (S84)" in t for t in all_items)
    assert any("Subsea suction pile anchor (1079)" in t for t in all_items)
    assert any("Substation takeoff gantry (S43)" in t for t in all_items)

    mw.close()
