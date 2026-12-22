"""
tests/test_viewport_phase37.py

Comprehensive Automated Test Suite for Phase 37:
1. Industrial Flue Gas Stack & Aerodynamic Helical Strakes (Tekla Macro S94 / ASME STS-1 / CICIND / EN 13084 / Ctrl+Shift+A)
2. Guyed Communication & Flare Mast with Stay Cable Anchors (Tekla Component S39 / TIA-222-H / EN 1993-3-1 / Ctrl+Shift+J)
3. High-Temperature Flue Ductwork Expansion Joint & Baffles (Tekla Component 1088 / EJMA 10th Ed. / ASCE / Ctrl+Shift+I)
4. Bulk Storage Silo Transition Ring Girder & Skirt Support (Tekla Component 1095 / EN 1993-4-1 / DIN 18800 / Ctrl+Shift+Z)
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
from core.flue_gas_stack_engine import (
    StackBaseType, StrakeConfiguration, FlueGasStackParameters,
    FlueGasStackDesignReport, FlueGasStackEngine
)
from gui.dialogs.flue_gas_stack_dialog import (
    FlueGasStackDialog, FlueGasStackPreviewWidget
)
from core.guyed_mast_engine import (
    MastLegType, MastCrossSection, GuyedMastParameters,
    GuyedMastDesignReport, GuyedMastEngine
)
from gui.dialogs.guyed_mast_dialog import (
    GuyedMastDialog, GuyedMastPreviewWidget
)
from core.expansion_joint_engine import (
    ExpansionJointShape, BellowsMaterialType, ExpansionJointParameters,
    ExpansionJointDesignReport, ExpansionJointEngine
)
from gui.dialogs.expansion_joint_dialog import (
    ExpansionJointDialog, ExpansionJointPreviewWidget
)
from core.silo_ring_girder_engine import (
    RingGirderProfile, SiloSupportType, SiloRingGirderParameters,
    SiloRingGirderDesignReport, SiloRingGirderEngine
)
from gui.dialogs.silo_ring_girder_dialog import (
    SiloRingGirderDialog, SiloRingGirderPreviewWidget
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


def test_flue_gas_stack_mechanics(qapp):
    """Verifies Macro S94 Industrial Flue Gas Stack & Helical Strakes engineering calculations."""
    assert TeklaComponentType.FLUE_GAS_STACK_S94 == 94

    params = FlueGasStackParameters(
        name="FLUE-STACK-TEST-S94",
        stack_total_height_m=65.0,
        stack_outer_dia_mm=3200.0,
        base_type=StackBaseType.CONICAL_FLARED_SKIRT,
        conical_base_height_m=12.0,
        base_outer_dia_mm=4800.0,
        shell_plate_thk_mm=14.0,
        corrosion_allowance_mm=2.0,
        strake_config=StrakeConfiguration.THREE_START_HELIX_TOP_THIRD,
        basic_wind_speed_m_s=38.0,
        structural_damping_log_dec=0.03,
    )

    report = FlueGasStackEngine.calculate_design(params)
    assert isinstance(report, FlueGasStackDesignReport)

    assert report.total_stack_mass_tonnes > 20.0
    assert report.first_mode_natural_freq_hz > 0.1
    assert report.critical_vortex_wind_speed_m_s > 0.0
    assert report.scruton_number > 0.0
    assert report.vortex_shedding_mitigated is True
    assert report.along_wind_base_shear_kn > 10.0
    assert report.along_wind_base_moment_knm > 100.0
    assert report.design_overturning_moment_knm >= report.along_wind_base_moment_knm
    assert report.max_meridional_stress_mpa > 0.0
    assert report.shell_buckling_ok is True
    assert report.max_anchor_bolt_tension_kn > 0.0
    assert report.anchor_bolts_ok is True
    assert report.chair_stress_ok is True
    assert report.is_overall_ok is True
    assert "ADEQUATE" in report.status_summary


def test_flue_gas_stack_scene_and_dialog_preview(qapp):
    """Verifies Flue Gas Stack S94 3D scene elements, CAD dialog, preview widget, and signals."""
    params = FlueGasStackParameters(stack_total_height_m=50.0, stack_outer_dia_mm=3000.0)
    elements = FlueGasStackEngine.generate_scene_elements(params)
    assert len(elements) >= 20
    parts = [e["part"] for e in elements]
    assert any("SHELL" in p for p in parts)
    assert any("STRAKE" in p for p in parts)
    assert any("BASE_RING" in p or "SKIRT" in p for p in parts)

    report = FlueGasStackEngine.calculate_design(params)
    dlg = FlueGasStackDialog(params=params)
    assert "Flue Gas Stack" in dlg.windowTitle() and "S94" in dlg.windowTitle()

    # Live 2D CAD Preview Widget paint event
    preview = dlg.preview_widget
    assert isinstance(preview, FlueGasStackPreviewWidget)
    img = QImage(520, 280, QImage.Format.Format_ARGB32_Premultiplied)
    painter = QPainter(img)
    preview.paintEvent(None)
    painter.end()

    applied_data = {}
    def _slot(data):
        applied_data.update(data)
    dlg.flue_gas_stack_applied.connect(_slot)
    dlg._on_apply()

    assert applied_data.get("name") == params.name
    assert applied_data.get("height_m") == params.stack_total_height_m
    assert applied_data.get("is_overall_ok") is True
    dlg.close()


def test_guyed_mast_mechanics(qapp):
    """Verifies Component S39 Guyed Communication & Flare Mast with Cable Stays engineering."""
    assert TeklaComponentType.GUYED_MAST_S39 == 39

    params = GuyedMastParameters(
        name="GUYED-MAST-TEST-S39",
        mast_total_height_m=90.0,
        mast_cross_section=MastCrossSection.TRIANGULAR_THREE_LEG,
        mast_face_width_m=1.20,
        leg_type=MastLegType.SOLID_ROUND_BAR,
        leg_diameter_mm=90.0,
        num_guy_levels=3,
        guy_anchor_radius_m=55.0,
        guy_cable_dia_mm=28.0,
        guy_cable_uts_kn=580.0,
        basic_wind_speed_m_s=40.0,
        radial_ice_thk_mm=15.0,
    )

    report = GuyedMastEngine.calculate_design(params)
    assert isinstance(report, GuyedMastDesignReport)

    assert report.mast_steel_mass_tonnes > 5.0
    assert report.guy_cables_total_mass_tonnes > 0.5
    assert report.total_structure_mass_tonnes > 5.0
    assert report.initial_pretension_kn > 0.0
    assert report.max_windward_cable_tension_kn > report.initial_pretension_kn
    assert report.min_leeward_cable_tension_kn > 0.0
    assert report.cable_factor_of_safety >= 2.0
    assert report.cable_tension_ok is True
    assert report.total_mast_axial_load_kn > 50.0
    assert report.leg_axial_compression_kn > 0.0
    assert report.leg_design_capacity_kn > report.leg_axial_compression_kn
    assert report.leg_buckling_ok is True
    assert report.top_mast_lateral_sway_mm < report.allowable_lateral_sway_mm
    assert report.lateral_sway_ok is True
    assert report.turnbuckle_stress_ok is True
    assert report.is_overall_ok is True
    assert "ADEQUATE" in report.status_summary


def test_guyed_mast_scene_and_dialog_preview(qapp):
    """Verifies Guyed Mast S39 3D scene elements, CAD dialog, preview widget, and signals."""
    params = GuyedMastParameters(mast_total_height_m=75.0, guy_anchor_radius_m=45.0)
    elements = GuyedMastEngine.generate_scene_elements(params)
    assert len(elements) >= 20
    parts = [e["part"] for e in elements]
    assert any("LEG" in p for p in parts)
    assert any("CABLE" in p for p in parts)
    assert any("TURNBUCKLE" in p for p in parts)
    assert any("ANCHOR" in p for p in parts)

    report = GuyedMastEngine.calculate_design(params)
    dlg = GuyedMastDialog(params=params)
    assert "Guyed" in dlg.windowTitle() and "S39" in dlg.windowTitle()

    # Live 2D CAD Preview Widget paint event
    preview = dlg.preview_widget
    assert isinstance(preview, GuyedMastPreviewWidget)
    img = QImage(520, 280, QImage.Format.Format_ARGB32_Premultiplied)
    painter = QPainter(img)
    preview.paintEvent(None)
    painter.end()

    applied_data = {}
    def _slot(data):
        applied_data.update(data)
    dlg.guyed_mast_applied.connect(_slot)
    dlg._on_apply()

    assert applied_data.get("name") == params.name
    assert applied_data.get("height_m") == params.mast_total_height_m
    assert applied_data.get("is_overall_ok") is True
    dlg.close()


def test_expansion_joint_mechanics(qapp):
    """Verifies Component 1088 High-Temperature Flue Ductwork Expansion Joint engineering."""
    assert TeklaComponentType.EXPANSION_JOINT_1088 == 1088

    params = ExpansionJointParameters(
        name="EXP-JOINT-TEST-1088",
        joint_shape=ExpansionJointShape.RECTANGULAR_DUCT,
        duct_width_mm=3500.0,
        duct_height_mm=2800.0,
        face_to_face_length_mm=850.0,
        bellows_material=BellowsMaterialType.INCONEL_625_ALLOY,
        operating_temp_deg_c=480.0,
        operating_pressure_kpa=12.0,
        num_convolutions=4,
        convolution_depth_mm=110.0,
        convolution_pitch_mm=65.0,
        axial_thermal_expansion_mm=45.0,
        lateral_shear_offset_mm=18.0,
        has_internal_flow_liner=True,
        has_insulation_bolster=True,
        has_external_tie_rods=True,
        num_tie_rods=4,
        tie_rod_dia_mm=36.0,
    )

    report = ExpansionJointEngine.calculate_design(params)
    assert isinstance(report, ExpansionJointDesignReport)

    assert report.total_joint_weight_kg > 100.0
    assert report.effective_pressure_thrust_area_m2 > 5.0
    assert report.total_axial_spring_rate_kn_per_mm > 0.0
    assert report.internal_pressure_thrust_kn > 10.0
    assert report.axial_thermal_reaction_force_kn > 0.0
    assert report.meridional_pressure_stress_mpa > 0.0
    assert report.meridional_deflection_stress_mpa > 0.0
    assert report.total_cyclic_stress_range_mpa > 0.0
    assert report.predicted_fatigue_cycles >= 5000
    assert report.fatigue_life_ok is True
    assert report.tie_rods_ok is True
    assert report.is_overall_ok is True
    assert "ADEQUATE" in report.status_summary


def test_expansion_joint_scene_and_dialog_preview(qapp):
    """Verifies Ductwork Expansion Joint 1088 3D scene elements, CAD dialog, preview widget, and signals."""
    params = ExpansionJointParameters(duct_width_mm=3000.0, duct_height_mm=2500.0)
    elements = ExpansionJointEngine.generate_scene_elements(params)
    assert len(elements) >= 10
    parts = [e["part"] for e in elements]
    assert any("FLANGE" in p for p in parts)
    assert any("CONVOLUTION" in p for p in parts)
    assert any("ROD" in p for p in parts)

    report = ExpansionJointEngine.calculate_design(params)
    dlg = ExpansionJointDialog(params=params)
    assert "Expansion Joint" in dlg.windowTitle() and "1088" in dlg.windowTitle()

    # Live 2D CAD Preview Widget paint event
    preview = dlg.preview_widget
    assert isinstance(preview, ExpansionJointPreviewWidget)
    img = QImage(520, 280, QImage.Format.Format_ARGB32_Premultiplied)
    painter = QPainter(img)
    preview.paintEvent(None)
    painter.end()

    applied_data = {}
    def _slot(data):
        applied_data.update(data)
    dlg.expansion_joint_applied.connect(_slot)
    dlg._on_apply()

    assert applied_data.get("name") == params.name
    assert applied_data.get("duct_width_mm") == params.duct_width_mm
    assert applied_data.get("is_overall_ok") is True
    dlg.close()


def test_silo_ring_girder_mechanics(qapp):
    """Verifies Component 1095 Bulk Storage Silo Hopper Transition Ring Girder engineering."""
    assert TeklaComponentType.SILO_RING_GIRDER_1095 == 1095

    params = SiloRingGirderParameters(
        name="SILO-RING-TEST-1095",
        silo_diameter_m=8.50,
        cylinder_height_m=18.0,
        hopper_apex_half_angle_deg=30.0,
        discharge_gate_dia_m=0.80,
        cyl_shell_thk_mm=12.0,
        hopper_plate_thk_mm=14.0,
        bulk_material_density_t_m3=1.60,
        ring_profile=RingGirderProfile.FABRICATED_BOX_RING,
        ring_flange_width_mm=450.0,
        ring_flange_thk_mm=30.0,
        ring_web_depth_mm=650.0,
        ring_web_thk_mm=20.0,
        support_type=SiloSupportType.DISCRETE_COLUMN_POSTS,
        num_support_columns=8,
        column_height_m=7.50,
        column_profile="W14X120",
    )

    report = SiloRingGirderEngine.calculate_design(params)
    assert isinstance(report, SiloRingGirderDesignReport)

    assert report.silo_storage_volume_m3 > 500.0
    assert report.total_bulk_payload_tonnes > 500.0
    assert report.total_vertical_load_kn > 5000.0
    assert report.hopper_meridional_tension_kn_per_m > 100.0
    assert report.radial_inward_pinch_force_kn_per_m > 50.0
    assert report.ring_circumferential_hoop_force_kn > 200.0
    assert report.ring_hoop_compressive_stress_mpa > 0.0
    assert report.ring_combined_stress_mpa > 0.0
    assert report.ring_stress_ratio < 1.0
    assert report.ring_stress_ok is True
    assert report.ring_buckling_safety_factor >= 1.75
    assert report.ring_buckling_ok is True
    assert report.single_column_vertical_load_kn > 100.0
    assert report.columns_ok is True
    assert report.is_overall_ok is True
    assert "ADEQUATE" in report.status_summary


def test_silo_ring_girder_scene_and_dialog_preview(qapp):
    """Verifies Silo Ring Girder 1095 3D scene elements, CAD dialog, preview widget, and signals."""
    params = SiloRingGirderParameters(silo_diameter_m=7.0, cylinder_height_m=15.0)
    elements = SiloRingGirderEngine.generate_scene_elements(params)
    assert len(elements) >= 20
    parts = [e["part"] for e in elements]
    assert any("SHELL" in p for p in parts)
    assert any("HOPPER" in p for p in parts)
    assert any("RING_GIRDER" in p for p in parts)
    assert any("COLUMN" in p for p in parts)

    report = SiloRingGirderEngine.calculate_design(params)
    dlg = SiloRingGirderDialog(params=params)
    assert "Silo" in dlg.windowTitle() and "1095" in dlg.windowTitle()

    # Live 2D CAD Preview Widget paint event
    preview = dlg.preview_widget
    assert isinstance(preview, SiloRingGirderPreviewWidget)
    img = QImage(520, 280, QImage.Format.Format_ARGB32_Premultiplied)
    painter = QPainter(img)
    preview.paintEvent(None)
    painter.end()

    applied_data = {}
    def _slot(data):
        applied_data.update(data)
    dlg.silo_ring_girder_applied.connect(_slot)
    dlg._on_apply()

    assert applied_data.get("name") == params.name
    assert applied_data.get("silo_diameter_m") == params.silo_diameter_m
    assert applied_data.get("is_overall_ok") is True
    dlg.close()


def test_phase37_viewport3d_integration_and_shortcuts(qapp):
    """Verifies Viewport3D openers, shortcuts (Ctrl+Shift+A/J/I/Z), and context menu actions."""
    vp = Viewport3D()

    # 1. Openers return active dialogs
    dlg_fs = vp.open_flue_gas_stack_dialog({"height": 70.0})
    assert isinstance(dlg_fs, FlueGasStackDialog)
    assert dlg_fs.params.stack_total_height_m == 70.0
    dlg_fs.close()

    dlg_gm = vp.open_guyed_mast_dialog({"mast_height": 100.0})
    assert isinstance(dlg_gm, GuyedMastDialog)
    assert dlg_gm.params.mast_total_height_m == 100.0
    dlg_gm.close()

    dlg_ej = vp.open_expansion_joint_dialog({"duct_width": 4000.0})
    assert isinstance(dlg_ej, ExpansionJointDialog)
    assert dlg_ej.params.duct_width_mm == 4000.0
    dlg_ej.close()

    dlg_sg = vp.open_silo_ring_girder_dialog({"diameter": 9.0})
    assert isinstance(dlg_sg, SiloRingGirderDialog)
    assert dlg_sg.params.silo_diameter_m == 9.0
    dlg_sg.close()

    # 2. Key events (Ctrl+Shift+A, Ctrl+Shift+J, Ctrl+Shift+I, Ctrl+Shift+Z)
    vp._last_flue_gas_stack_dlg = None
    vp._last_guyed_mast_dlg = None
    vp._last_expansion_joint_dlg = None
    vp._last_silo_ring_girder_dlg = None

    # Key_A -> Flue Gas Stack
    ev_a = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_A, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier)
    vp.keyPressEvent(ev_a)
    assert vp._last_flue_gas_stack_dlg is not None
    assert isinstance(vp._last_flue_gas_stack_dlg, FlueGasStackDialog)
    vp._last_flue_gas_stack_dlg.close()

    # Key_J -> Guyed Mast
    ev_j = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_J, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier)
    vp.keyPressEvent(ev_j)
    assert vp._last_guyed_mast_dlg is not None
    assert isinstance(vp._last_guyed_mast_dlg, GuyedMastDialog)
    vp._last_guyed_mast_dlg.close()

    # Key_I -> Expansion Joint
    ev_i = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_I, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier)
    vp.keyPressEvent(ev_i)
    assert vp._last_expansion_joint_dlg is not None
    assert isinstance(vp._last_expansion_joint_dlg, ExpansionJointDialog)
    vp._last_expansion_joint_dlg.close()

    # Key_Z -> Silo Ring Girder
    ev_z = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier)
    vp.keyPressEvent(ev_z)
    assert vp._last_silo_ring_girder_dlg is not None
    assert isinstance(vp._last_silo_ring_girder_dlg, SiloRingGirderDialog)
    vp._last_silo_ring_girder_dlg.close()

    # 3. Context Menu Actions
    menu = vp.show_context_menu(QPointF(100, 100), exec_menu=False)
    actions = [a.text() for a in menu.actions()]
    assert any("Flue Gas Stack" in a and "S94" in a and "Ctrl+Shift+A" in a for a in actions)
    assert any("Guyed Lattice Mast" in a and "S39" in a and "Ctrl+Shift+J" in a for a in actions)
    assert any("Ductwork Expansion Joint" in a and "1088" in a and "Ctrl+Shift+I" in a for a in actions)
    assert any("Silo Transition Ring Girder" in a and "1095" in a and "Ctrl+Shift+Z" in a for a in actions)


def test_phase37_main_window_and_catalog_dock(qapp):
    """Verifies MainWindow menus, ribbon buttons, catalog keyword dispatch, and catalog dock items."""
    mw = MainWindow()

    # 1. Tools Menu Actions & Shortcuts
    all_actions = [a.text() for a in mw.findChildren(QAction)]

    assert any("Flue Gas Stack" in a and "S94" in a for a in all_actions)
    assert any("Guyed Lattice Mast" in a and "S39" in a for a in all_actions)
    assert any("Ductwork Expansion Joint" in a and "1088" in a for a in all_actions)
    assert any("Silo Transition Ring Girder" in a and "1095" in a for a in all_actions)

    # 2. Clean Macro Dispatch
    mw.viewport._last_flue_gas_stack_dlg = None
    mw._on_catalog_component_selected({"name": "Industrial flue gas stack & strakes (S94)", "macro": "S94"})
    assert isinstance(mw.viewport._last_flue_gas_stack_dlg, FlueGasStackDialog)
    mw.viewport._last_flue_gas_stack_dlg.close()

    mw.viewport._last_guyed_mast_dlg = None
    mw._on_catalog_component_selected({"name": "Guyed communication & flare mast (S39)", "macro": "S39"})
    assert isinstance(mw.viewport._last_guyed_mast_dlg, GuyedMastDialog)
    mw.viewport._last_guyed_mast_dlg.close()

    mw.viewport._last_expansion_joint_dlg = None
    mw._on_catalog_component_selected({"name": "Flue ductwork expansion joint (1088)", "macro": "1088"})
    assert isinstance(mw.viewport._last_expansion_joint_dlg, ExpansionJointDialog)
    mw.viewport._last_expansion_joint_dlg.close()

    mw.viewport._last_silo_ring_girder_dlg = None
    mw._on_catalog_component_selected({"name": "Silo transition ring girder (1095)", "macro": "1095"})
    assert isinstance(mw.viewport._last_silo_ring_girder_dlg, SiloRingGirderDialog)
    mw.viewport._last_silo_ring_girder_dlg.close()

    # 3. Keyword Dispatch
    mw.viewport._last_flue_gas_stack_dlg = None
    mw._on_catalog_component_selected({"name": "Flue Gas Stack Section with Helical Strakes", "macro": ""})
    assert isinstance(mw.viewport._last_flue_gas_stack_dlg, FlueGasStackDialog)
    mw.viewport._last_flue_gas_stack_dlg.close()

    mw.viewport._last_guyed_mast_dlg = None
    mw._on_catalog_component_selected({"name": "Guyed Mast Communication Tower with Cable Stays", "macro": ""})
    assert isinstance(mw.viewport._last_guyed_mast_dlg, GuyedMastDialog)
    mw.viewport._last_guyed_mast_dlg.close()

    mw.viewport._last_expansion_joint_dlg = None
    mw._on_catalog_component_selected({"name": "Ductwork Expansion Joint Bellows with Tie Rods", "macro": ""})
    assert isinstance(mw.viewport._last_expansion_joint_dlg, ExpansionJointDialog)
    mw.viewport._last_expansion_joint_dlg.close()

    mw.viewport._last_silo_ring_girder_dlg = None
    mw._on_catalog_component_selected({"name": "Silo Ring Girder Cone Junction", "macro": ""})
    assert isinstance(mw.viewport._last_silo_ring_girder_dlg, SiloRingGirderDialog)
    mw.viewport._last_silo_ring_girder_dlg.close()

    # 4. Catalog Dock Tree Items
    dock = ComponentsCatalogDock()
    all_dock_items = []
    def _traverse(item):
        all_dock_items.append(item.text(0))
        for i in range(item.childCount()):
            _traverse(item.child(i))

    for i in range(dock.tree.topLevelItemCount()):
        _traverse(dock.tree.topLevelItem(i))

    assert any("Industrial flue gas stack & strakes (S94)" in t for t in all_dock_items)
    assert any("Guyed communication & flare mast (S39)" in t for t in all_dock_items)
    assert any("Flue ductwork expansion joint (1088)" in t for t in all_dock_items)
    assert any("Silo transition ring girder (1095)" in t for t in all_dock_items)

    mw.close()
