"""
tests/test_viewport_phase38.py

Comprehensive Automated Test Suite for Phase 38:
1. High-Head Hydroelectric Steel Penstock & Slip Joint (Tekla Macro S96 / USBR / AWWA M11 / EN 13480 / Alt+Shift+P)
2. Penstock Wye Bifurcation Branch & Internal Sickle Beam (Tekla Component 1096 / Escher Wyss Theory / AWWA M11 / Alt+Shift+B)
3. Spillway Tainter / Radial Crest Gate & Trunnion Hub Assembly (Tekla Component 1098 / DIN 19704 / USACE / Alt+Shift+T)
4. Vertical Lift Roller Sluice Gate & Wheel Carriages (Tekla Macro S87 / DIN 19704 / USACE / Alt+Shift+R)
5. GUI Dialogs, Live 2D CAD Preview Widgets, Vector Scene Generation, Shortcuts & Catalog Integration
"""

import sys
import os
import math
import pytest

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt, QPointF
from PySide6.QtGui import QImage, QPainter, QKeyEvent, QAction

from core.connection_solver import TeklaComponentType
from core.hydro_penstock_engine import (
    PenstockSupportType, ExpansionJointType, HydroPenstockParameters,
    HydroPenstockDesignReport, HydroPenstockEngine
)
from gui.dialogs.hydro_penstock_dialog import (
    HydroPenstockDialog, HydroPenstockPreviewWidget
)
from core.penstock_bifurcation_engine import (
    BifurcationType, ReinforcementStiffenerType, PenstockBifurcationParameters,
    PenstockBifurcationDesignReport, PenstockBifurcationEngine
)
from gui.dialogs.penstock_bifurcation_dialog import (
    PenstockBifurcationDialog, PenstockBifurcationPreviewWidget
)
from core.tainter_radial_gate_engine import (
    GateArmConfiguration, TrunnionBearingType, TainterRadialGateParameters,
    TainterRadialGateDesignReport, TainterRadialGateEngine
)
from gui.dialogs.tainter_radial_gate_dialog import (
    TainterRadialGateDialog, TainterRadialGatePreviewWidget
)
from core.roller_gate_engine import (
    RollerCarriageType, BottomLipProfile, RollerGateParameters,
    RollerGateDesignReport, RollerGateEngine
)
from gui.dialogs.roller_gate_dialog import (
    RollerGateDialog, RollerGatePreviewWidget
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


def test_hydro_penstock_mechanics(qapp):
    """Verifies Macro S96 High-Head Hydroelectric Penstock & Slip Joint engineering calculations."""
    assert TeklaComponentType.HYDRO_PENSTOCK_S96 == 96

    params = HydroPenstockParameters(
        name="HYDRO-PENSTOCK-TEST-S96",
        penstock_internal_dia_mm=2400.0,
        shell_plate_thk_mm=28.0,
        penstock_total_length_m=120.0,
        static_water_head_m=350.0,
        design_flow_discharge_m3_s=18.5,
        water_hammer_surge_pct=25.0,
        steel_grade="S460ML",
        steel_yield_mpa=460.0,
        support_type=PenstockSupportType.CONCRETE_SADDLE_PIER,
        support_pier_spacing_m=12.0,
        slip_joint_travel_capacity_mm=150.0,
        temperature_range_delta_c=40.0,
    )

    report = HydroPenstockEngine.calculate_design(params)
    assert isinstance(report, HydroPenstockDesignReport)

    assert report.total_design_head_m > 400.0
    assert report.design_internal_pressure_mpa > 4.0
    assert report.water_flow_velocity_m_s > 3.0
    assert report.hoop_tensile_stress_mpa > 150.0
    assert report.hoop_stress_ratio < 1.0
    assert report.hoop_stress_ok is True
    assert report.combined_stress_ok is True
    assert report.thermal_axial_expansion_mm < params.slip_joint_travel_capacity_mm
    assert report.expansion_joint_stroke_ok is True
    assert report.critical_external_collapse_kpa >= 101.3
    assert report.external_buckling_ok is True
    assert report.saddle_reaction_load_kn > 100.0
    assert report.is_overall_ok is True
    assert "ADEQUATE" in report.status_summary


def test_hydro_penstock_scene_and_dialog_preview(qapp):
    """Verifies Hydro Penstock S96 3D scene elements, CAD dialog, preview widget, and signals."""
    params = HydroPenstockParameters(penstock_total_length_m=60.0, support_pier_spacing_m=12.0)
    elements = HydroPenstockEngine.generate_scene_elements(params)
    assert len(elements) >= 20
    parts = [e["part"] for e in elements]
    assert any("PENSTOCK_SHELL" in p for p in parts)
    assert any("RING_STIFFENER" in p for p in parts)
    assert any("SADDLE_PIER" in p for p in parts)
    assert any("EXPANSION_SLIP_JOINT" in p for p in parts)

    report = HydroPenstockEngine.calculate_design(params)
    dlg = HydroPenstockDialog(params=params)
    assert "Penstock" in dlg.windowTitle() and "S96" in dlg.windowTitle()

    # Live 2D CAD Preview Widget paint event
    preview = dlg.preview_widget
    assert isinstance(preview, HydroPenstockPreviewWidget)
    img = QImage(540, 280, QImage.Format.Format_ARGB32_Premultiplied)
    painter = QPainter(img)
    preview.paintEvent(None)
    painter.end()

    applied_data = {}
    def _slot(data):
        applied_data.update(data)
    dlg.hydro_penstock_applied.connect(_slot)
    dlg._on_apply()

    assert applied_data.get("name") == params.name
    assert applied_data.get("diameter_mm") == params.penstock_internal_dia_mm
    assert applied_data.get("is_overall_ok") is True
    dlg.close()


def test_penstock_bifurcation_mechanics(qapp):
    """Verifies Component 1096 Penstock Wye Bifurcation & Internal Sickle Beam engineering."""
    assert TeklaComponentType.PENSTOCK_BIFURCATION_1096 == 1096

    params = PenstockBifurcationParameters(
        name="BIFURCATION-TEST-1096",
        inlet_main_dia_mm=2400.0,
        inlet_shell_thk_mm=28.0,
        branch_1_dia_mm=1700.0,
        branch_2_dia_mm=1700.0,
        branch_shell_thk_mm=24.0,
        bifurcation_deflection_angle_deg=60.0,
        design_internal_pressure_mpa=4.29,
        steel_grade="S460ML",
        steel_yield_mpa=460.0,
        sickle_web_depth_mm=850.0,
        sickle_plate_thk_mm=70.0,
        has_splitter_nose_fairing=True,
    )

    report = PenstockBifurcationEngine.calculate_design(params)
    assert isinstance(report, PenstockBifurcationDesignReport)

    assert report.crotch_splitting_area_m2 > 1.5
    assert report.total_crotch_splitting_force_kn > 5000.0
    assert report.sickle_direct_tension_kn > 1000.0
    assert report.sickle_bending_moment_knm > 500.0
    assert report.sickle_combined_stress_mpa > 100.0
    assert report.sickle_stress_ratio < 1.0
    assert report.sickle_stress_ok is True
    assert report.branch_hoop_stress_mpa > 100.0
    assert report.branch_hoop_ok is True
    assert report.hydraulic_head_loss_m > 0.0
    assert report.is_overall_ok is True
    assert "ADEQUATE" in report.status_summary


def test_penstock_bifurcation_scene_and_dialog_preview(qapp):
    """Verifies Penstock Bifurcation 1096 3D scene elements, CAD dialog, preview widget, and signals."""
    params = PenstockBifurcationParameters()
    elements = PenstockBifurcationEngine.generate_scene_elements(params)
    assert len(elements) >= 7
    parts = [e["part"] for e in elements]
    assert any("INLET_CONE" in p for p in parts)
    assert any("BRANCH_PIPE" in p for p in parts)
    assert any("SICKLE_BEAM" in p for p in parts)
    assert any("NOSE_FAIRING" in p for p in parts)

    report = PenstockBifurcationEngine.calculate_design(params)
    dlg = PenstockBifurcationDialog(params=params)
    assert "Bifurcation" in dlg.windowTitle() and "1096" in dlg.windowTitle()

    # Live 2D CAD Preview Widget paint event
    preview = dlg.preview_widget
    assert isinstance(preview, PenstockBifurcationPreviewWidget)
    img = QImage(540, 280, QImage.Format.Format_ARGB32_Premultiplied)
    painter = QPainter(img)
    preview.paintEvent(None)
    painter.end()

    applied_data = {}
    def _slot(data):
        applied_data.update(data)
    dlg.penstock_bifurcation_applied.connect(_slot)
    dlg._on_apply()

    assert applied_data.get("name") == params.name
    assert applied_data.get("inlet_dia_mm") == params.inlet_main_dia_mm
    assert applied_data.get("is_overall_ok") is True
    dlg.close()


def test_tainter_radial_gate_mechanics(qapp):
    """Verifies Component 1098 Spillway Tainter Crest Gate & Trunnion Hub engineering."""
    assert TeklaComponentType.TAINTER_RADIAL_GATE_1098 == 1098

    params = TainterRadialGateParameters(
        name="TAINTER-GATE-TEST-1098",
        gate_clear_width_m=12.0,
        crest_water_head_m=8.50,
        skin_plate_radius_m=10.5,
        gate_leaf_height_m=9.0,
        skin_plate_thk_mm=18.0,
        steel_grade="S355J2W",
        steel_yield_mpa=355.0,
        num_radial_strut_arms=4,
        strut_arm_profile="HEB 400",
        trunnion_pin_dia_mm=280.0,
        trunnion_pin_yield_mpa=650.0,
    )

    report = TainterRadialGateEngine.calculate_design(params)
    assert isinstance(report, TainterRadialGateDesignReport)

    assert report.total_hydrostatic_thrust_kn > 3000.0
    assert report.total_design_thrust_kn > 4000.0
    assert report.single_trunnion_reaction_kn > 2000.0
    assert report.trunnion_pin_double_shear_stress_mpa > 10.0
    assert report.trunnion_pin_shear_ok is True
    assert report.bearing_pressure_ok is True
    assert report.strut_axial_compression_kn > 500.0
    assert report.strut_buckling_ok is True
    assert report.skin_plate_stress_ok is True
    assert report.operating_hoist_capacity_kn > 100.0
    assert report.is_overall_ok is True
    assert "ADEQUATE" in report.status_summary


def test_tainter_radial_gate_scene_and_dialog_preview(qapp):
    """Verifies Spillway Tainter Gate 1098 3D scene elements, CAD dialog, preview widget, and signals."""
    params = TainterRadialGateParameters(gate_clear_width_m=10.0, crest_water_head_m=7.5)
    elements = TainterRadialGateEngine.generate_scene_elements(params)
    assert len(elements) >= 12
    parts = [e["part"] for e in elements]
    assert any("SKIN_PLATE" in p for p in parts)
    assert any("MAIN_HORIZONTAL_BOX_GIRDER" in p for p in parts)
    assert any("RADIAL_STRUT_ARM" in p for p in parts)
    assert any("TRUNNION" in p for p in parts)

    report = TainterRadialGateEngine.calculate_design(params)
    dlg = TainterRadialGateDialog(params=params)
    assert "Tainter" in dlg.windowTitle() and "1098" in dlg.windowTitle()

    # Live 2D CAD Preview Widget paint event
    preview = dlg.preview_widget
    assert isinstance(preview, TainterRadialGatePreviewWidget)
    img = QImage(540, 280, QImage.Format.Format_ARGB32_Premultiplied)
    painter = QPainter(img)
    preview.paintEvent(None)
    painter.end()

    applied_data = {}
    def _slot(data):
        applied_data.update(data)
    dlg.tainter_radial_gate_applied.connect(_slot)
    dlg._on_apply()

    assert applied_data.get("name") == params.name
    assert applied_data.get("width_m") == params.gate_clear_width_m
    assert applied_data.get("is_overall_ok") is True
    dlg.close()


def test_roller_gate_mechanics(qapp):
    """Verifies Macro S87 Vertical Lift Roller Sluice Gate & Wheel Carriages engineering."""
    assert TeklaComponentType.ROLLER_GATE_S87 == 87

    params = RollerGateParameters(
        name="ROLLER-GATE-TEST-S87",
        sluice_clear_span_m=8.0,
        gate_leaf_height_m=6.50,
        operating_water_head_m=6.00,
        skin_plate_thk_mm=16.0,
        steel_grade="S355J2",
        steel_yield_mpa=355.0,
        num_wheels_per_side=4,
        wheel_tread_dia_mm=550.0,
        wheel_rim_width_mm=120.0,
        wheel_axle_dia_mm=160.0,
        bottom_lip=BottomLipProfile.KNIFE_EDGE_DOWNPULL_DEFLECTOR,
    )

    report = RollerGateEngine.calculate_design(params)
    assert isinstance(report, RollerGateDesignReport)

    assert report.total_hydrostatic_thrust_kn > 1000.0
    assert report.design_thrust_kn > 1500.0
    assert report.single_wheel_reaction_kn > 100.0
    assert report.hertzian_contact_stress_mpa > 200.0
    assert report.hertz_contact_ok is True
    assert report.axle_shear_ok is True
    assert report.girder_stress_ok is True
    assert report.hydrodynamic_downpull_kn > 0.0
    assert report.operating_hoist_capacity_kn > 100.0
    assert report.is_overall_ok is True
    assert "ADEQUATE" in report.status_summary


def test_roller_gate_scene_and_dialog_preview(qapp):
    """Verifies Roller Sluice Gate S87 3D scene elements, CAD dialog, preview widget, and signals."""
    params = RollerGateParameters(sluice_clear_span_m=7.0, operating_water_head_m=5.5)
    elements = RollerGateEngine.generate_scene_elements(params)
    assert len(elements) >= 14
    parts = [e["part"] for e in elements]
    assert any("SKIN_PLATE" in p for p in parts)
    assert any("GIRDER" in p for p in parts)
    assert any("WHEEL" in p for p in parts)
    assert any("KNIFE_EDGE" in p or "LIP" in p for p in parts)

    report = RollerGateEngine.calculate_design(params)
    dlg = RollerGateDialog(params=params)
    assert "Roller" in dlg.windowTitle() and "S87" in dlg.windowTitle()

    # Live 2D CAD Preview Widget paint event
    preview = dlg.preview_widget
    assert isinstance(preview, RollerGatePreviewWidget)
    img = QImage(540, 280, QImage.Format.Format_ARGB32_Premultiplied)
    painter = QPainter(img)
    preview.paintEvent(None)
    painter.end()

    applied_data = {}
    def _slot(data):
        applied_data.update(data)
    dlg.roller_gate_applied.connect(_slot)
    dlg._on_apply()

    assert applied_data.get("name") == params.name
    assert applied_data.get("span_m") == params.sluice_clear_span_m
    assert applied_data.get("is_overall_ok") is True
    dlg.close()


def test_phase38_viewport3d_integration_and_shortcuts(qapp):
    """Verifies Viewport3D openers, shortcuts (Alt+Shift+P/B/T/R), and context menu actions."""
    vp = Viewport3D()

    # 1. Openers return active dialogs
    dlg_hp = vp.open_hydro_penstock_dialog({"diameter": 2600.0, "head": 400.0})
    assert isinstance(dlg_hp, HydroPenstockDialog)
    assert dlg_hp.params.penstock_internal_dia_mm == 2600.0
    dlg_hp.close()

    dlg_pb = vp.open_penstock_bifurcation_dialog({"inlet_dia": 2800.0})
    assert isinstance(dlg_pb, PenstockBifurcationDialog)
    assert dlg_pb.params.inlet_main_dia_mm == 2800.0
    dlg_pb.close()

    dlg_tg = vp.open_tainter_radial_gate_dialog({"width": 14.0})
    assert isinstance(dlg_tg, TainterRadialGateDialog)
    assert dlg_tg.params.gate_clear_width_m == 14.0
    dlg_tg.close()

    dlg_rg = vp.open_roller_gate_dialog({"span": 10.0})
    assert isinstance(dlg_rg, RollerGateDialog)
    assert dlg_rg.params.sluice_clear_span_m == 10.0
    dlg_rg.close()

    # 2. Key events (Alt+Shift+P, Alt+Shift+B, Alt+Shift+T, Alt+Shift+R)
    vp._last_hydro_penstock_dlg = None
    vp._last_penstock_bifurcation_dlg = None
    vp._last_tainter_radial_gate_dlg = None
    vp._last_roller_gate_dlg = None

    # Key_P + Alt+Shift -> Hydro Penstock
    ev_p = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_P, Qt.KeyboardModifier.AltModifier | Qt.KeyboardModifier.ShiftModifier)
    vp.keyPressEvent(ev_p)
    assert vp._last_hydro_penstock_dlg is not None
    assert isinstance(vp._last_hydro_penstock_dlg, HydroPenstockDialog)
    vp._last_hydro_penstock_dlg.close()

    # Key_B + Alt+Shift -> Penstock Bifurcation
    ev_b = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_B, Qt.KeyboardModifier.AltModifier | Qt.KeyboardModifier.ShiftModifier)
    vp.keyPressEvent(ev_b)
    assert vp._last_penstock_bifurcation_dlg is not None
    assert isinstance(vp._last_penstock_bifurcation_dlg, PenstockBifurcationDialog)
    vp._last_penstock_bifurcation_dlg.close()

    # Key_T + Alt+Shift -> Tainter Gate
    ev_t = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_T, Qt.KeyboardModifier.AltModifier | Qt.KeyboardModifier.ShiftModifier)
    vp.keyPressEvent(ev_t)
    assert vp._last_tainter_radial_gate_dlg is not None
    assert isinstance(vp._last_tainter_radial_gate_dlg, TainterRadialGateDialog)
    vp._last_tainter_radial_gate_dlg.close()

    # Key_R + Alt+Shift -> Roller Gate
    ev_r = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_R, Qt.KeyboardModifier.AltModifier | Qt.KeyboardModifier.ShiftModifier)
    vp.keyPressEvent(ev_r)
    assert vp._last_roller_gate_dlg is not None
    assert isinstance(vp._last_roller_gate_dlg, RollerGateDialog)
    vp._last_roller_gate_dlg.close()

    # 3. Context Menu Actions
    menu = vp.show_context_menu(QPointF(100, 100), exec_menu=False)
    actions = [a.text() for a in menu.actions()]
    assert any("Hydroelectric Penstock" in a and "S96" in a and "Alt+Shift+P" in a for a in actions)
    assert any("Penstock Wye Bifurcation" in a and "1096" in a and "Alt+Shift+B" in a for a in actions)
    assert any("Spillway Tainter" in a and "1098" in a and "Alt+Shift+T" in a for a in actions)
    assert any("Vertical Lift Roller Sluice Gate" in a and "S87" in a and "Alt+Shift+R" in a for a in actions)


def test_phase38_main_window_and_catalog_dock(qapp):
    """Verifies MainWindow menus, ribbon buttons, catalog keyword dispatch, and catalog dock items."""
    mw = MainWindow()

    # 1. Tools Menu Actions & Shortcuts
    all_actions = [a.text() for a in mw.findChildren(QAction)]

    assert any("Hydroelectric Penstock" in a and "S96" in a for a in all_actions)
    assert any("Penstock Wye Bifurcation" in a and "1096" in a for a in all_actions)
    assert any("Spillway Tainter" in a and "1098" in a for a in all_actions)
    assert any("Vertical Lift Roller Sluice Gate" in a and "S87" in a for a in all_actions)

    # 2. Clean Macro Dispatch
    mw.viewport._last_hydro_penstock_dlg = None
    mw._on_catalog_component_selected({"name": "Hydroelectric steel penstock & slip joint (S96)", "macro": "S96"})
    assert isinstance(mw.viewport._last_hydro_penstock_dlg, HydroPenstockDialog)
    mw.viewport._last_hydro_penstock_dlg.close()

    mw.viewport._last_penstock_bifurcation_dlg = None
    mw._on_catalog_component_selected({"name": "Penstock wye bifurcation branch & sickle (1096)", "macro": "1096"})
    assert isinstance(mw.viewport._last_penstock_bifurcation_dlg, PenstockBifurcationDialog)
    mw.viewport._last_penstock_bifurcation_dlg.close()

    mw.viewport._last_tainter_radial_gate_dlg = None
    mw._on_catalog_component_selected({"name": "Spillway tainter / radial crest gate (1098)", "macro": "1098"})
    assert isinstance(mw.viewport._last_tainter_radial_gate_dlg, TainterRadialGateDialog)
    mw.viewport._last_tainter_radial_gate_dlg.close()

    mw.viewport._last_roller_gate_dlg = None
    mw._on_catalog_component_selected({"name": "Vertical lift roller sluice gate (S87)", "macro": "S87"})
    assert isinstance(mw.viewport._last_roller_gate_dlg, RollerGateDialog)
    mw.viewport._last_roller_gate_dlg.close()

    # 3. Keyword Dispatch
    mw.viewport._last_hydro_penstock_dlg = None
    mw._on_catalog_component_selected({"name": "Hydroelectric Penstock Run with Expansion Joint", "macro": ""})
    assert isinstance(mw.viewport._last_hydro_penstock_dlg, HydroPenstockDialog)
    mw.viewport._last_hydro_penstock_dlg.close()

    mw.viewport._last_penstock_bifurcation_dlg = None
    mw._on_catalog_component_selected({"name": "Penstock Wye Bifurcation with Sickle Beam", "macro": ""})
    assert isinstance(mw.viewport._last_penstock_bifurcation_dlg, PenstockBifurcationDialog)
    mw.viewport._last_penstock_bifurcation_dlg.close()

    mw.viewport._last_tainter_radial_gate_dlg = None
    mw._on_catalog_component_selected({"name": "Spillway Tainter Gate with Radial Arms", "macro": ""})
    assert isinstance(mw.viewport._last_tainter_radial_gate_dlg, TainterRadialGateDialog)
    mw.viewport._last_tainter_radial_gate_dlg.close()

    mw.viewport._last_roller_gate_dlg = None
    mw._on_catalog_component_selected({"name": "Vertical Roller Sluice Gate Leaf", "macro": ""})
    assert isinstance(mw.viewport._last_roller_gate_dlg, RollerGateDialog)
    mw.viewport._last_roller_gate_dlg.close()

    # 4. Catalog Dock Tree Items
    dock = ComponentsCatalogDock()
    all_dock_items = []
    def _traverse(item):
        all_dock_items.append(item.text(0))
        for i in range(item.childCount()):
            _traverse(item.child(i))

    for i in range(dock.tree.topLevelItemCount()):
        _traverse(dock.tree.topLevelItem(i))

    assert any("Hydroelectric steel penstock & slip joint (S96)" in t for t in all_dock_items)
    assert any("Penstock wye bifurcation branch & sickle (1096)" in t for t in all_dock_items)
    assert any("Spillway tainter / radial crest gate (1098)" in t for t in all_dock_items)
    assert any("Vertical lift roller sluice gate (S87)" in t for t in all_dock_items)

    mw.close()
