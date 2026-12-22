"""
tests/test_viewport_phase34.py

Comprehensive Automated Test Suite for Phase 34:
1. Automated Parametric Offshore Tubular Jacket Leg & Ring-Stiffened Node Detailing Engine (Tekla Component S76 / API RP 2A-WSD / Ctrl+Alt+Q)
2. Heavy Offshore Lift Trunnions & Pad Eyes with Cheek Reinforcing Plates (Tekla Component 70 / DNV-ST-N001 / AISC / Ctrl+Alt+W)
3. Precast Segmental Box Girder Match-Cast Post-Tensioning Tendon Duct Layout Engine (Tekla Component S98 / fib / AASHTO / Ctrl+Shift+E)
4. Quay Wall Mooring Bollard & Rubber Marine Fender Substructure Anchorage Detailing Engine (Tekla Component 1070 / PIANC 2002 / BS 6349 / Ctrl+Shift+F)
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
from core.offshore_jacket_node import (
    JointType, RingStiffenerType, OffshoreJacketNodeParameters,
    OffshoreJacketNodeDesignReport, OffshoreJacketNodeEngine
)
from gui.dialogs.offshore_jacket_node_dialog import (
    OffshoreJacketNodeDialog, OffshoreJacketPreviewWidget
)
from core.pad_eye_engine import (
    LiftPointType, PadEyeParameters,
    PadEyeDesignReport, PadEyeEngine
)
from gui.dialogs.pad_eye_dialog import (
    PadEyeDialog, PadEyePreviewWidget
)
from core.post_tension_tendon import (
    TendonDuctType, AnchorSystemType, PostTensionParameters,
    PostTensionDesignReport, PostTensionEngine
)
from gui.dialogs.post_tension_tendon_dialog import (
    PostTensionTendonDialog, PostTensionPreviewWidget
)
from core.marine_fender_engine import (
    BollardType, FenderType, QuayType, MarineFenderParameters,
    MarineFenderDesignReport, MarineFenderEngine
)
from gui.dialogs.marine_fender_dialog import (
    MarineFenderDialog, MarineFenderPreviewWidget
)
from gui.viewport_3d import Viewport3D
from gui.main_window import MainWindow


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if not app:
        app = QApplication(sys.argv)
    return app


def test_offshore_jacket_node_mechanics_and_api():
    """Verifies Component S76 Offshore Jacket Node geometry and API RP 2A-WSD punching shear capacity."""
    assert TeklaComponentType.OFFSHORE_JACKET_NODE_S76 == 76

    params = OffshoreJacketNodeParameters(
        name="OFFSHORE-K1",
        joint_type=JointType.K_JOINT,
        chord_outer_dia_mm=1600.0,
        chord_nominal_thk_mm=40.0,
        can_wall_thk_mm=65.0,
        can_length_mm=3800.0,
        brace1_outer_dia_mm=800.0,
        brace1_wall_thk_mm=25.0,
        brace1_angle_deg=45.0,
        brace1_axial_load_kn=6500.0,
        brace2_outer_dia_mm=800.0,
        brace2_wall_thk_mm=25.0,
        brace2_angle_deg=45.0,
        has_joint_can=True,
        has_internal_rings=True
    )

    engine = OffshoreJacketNodeEngine(params)
    report = engine.calculate_design()
    assert isinstance(report, OffshoreJacketNodeDesignReport)

    # API Dimensionless Ratios
    # gamma = D / (2 * T_can) = 1600 / (2 * 65) \u2248 12.31
    assert abs(report.gamma_ratio - (1600.0 / (2.0 * 65.0))) < 0.1
    # beta = d1 / D = 800 / 1600 = 0.50
    assert abs(report.beta1_ratio - 0.50) < 0.01

    # Punching shear and capacity checks
    assert report.punching_shear_stress_mpa > 0.0
    assert report.allowable_punching_shear_mpa > 0.0
    assert report.punching_shear_ok is True
    assert report.allowable_axial_capacity_kn > params.brace1_axial_load_kn
    assert report.capacity_ok is True
    assert report.capacity_utilization < 1.0
    assert report.is_overall_ok is True
    assert "ADEQUATE" in report.status_summary


def test_offshore_jacket_node_internal_rings_and_scene():
    """Verifies internal annular T-ring stiffeners and 3D CAD scene generation for Component S76."""
    params = OffshoreJacketNodeParameters(
        chord_length_mm=7000.0,
        has_joint_can=True,
        has_internal_rings=True,
        ring_type=RingStiffenerType.INTERNAL_T_RING,
        num_rings=3,
        ring_spacing_mm=700.0,
        ring_web_depth_mm=250.0,
        ring_flange_width_mm=200.0
    )

    engine = OffshoreJacketNodeEngine(params)
    report = engine.calculate_design()
    assert report.ring_stiffener_ok is True
    assert report.rings_steel_weight_kg > 0.0

    elements = engine.generate_scene_elements()
    assert len(elements) >= 5

    elem_parts = [e["part"] for e in elements]
    assert "CHORD_LEG_CYLINDER" in elem_parts
    assert "HEAVY_JOINT_CAN" in elem_parts
    assert "BRANCH_BRACE_1" in elem_parts
    assert "BRANCH_BRACE_2" in elem_parts
    # Check that annular ring stiffeners are generated
    assert any("INTERNAL_RING_STIFFENER_" in p for p in elem_parts)


def test_pad_eye_mechanics_and_dnv_bearing():
    """Verifies Component 70 Heavy Pad Eye pin contact bearing and DNV-ST-N001 design checks."""
    assert TeklaComponentType.OFFSHORE_PAD_EYE_70 == 70

    params = PadEyeParameters(
        name="PADEYE-100T",
        point_type=LiftPointType.PAD_EYE_WITH_CHEEKS,
        working_lift_load_tonnes=75.0,
        dynamic_amp_factor_daf=1.30,
        consequence_factor=1.30,
        sling_angle_to_horizontal_deg=60.0,
        lateral_load_percentage=5.0,
        main_plate_thk_mm=50.0,
        main_plate_height_mm=650.0,
        main_plate_width_mm=500.0,
        pin_hole_dia_mm=95.0,
        hole_center_height_mm=450.0,
        hole_radius_head_mm=175.0,
        shackle_pin_dia_mm=89.0,
        has_cheek_plates=True,
        cheek_plate_thk_mm=25.0,
        cheek_plate_outer_dia_mm=260.0,
        cheek_weld_size_mm=14.0
    )

    report = PadEyeEngine.calculate_design(params)
    assert isinstance(report, PadEyeDesignReport)

    # Factored load P_des = 75 * 9.81 * 1.30 * 1.30 \u2248 1243.0 kN
    assert report.factored_sling_pull_kn > 1200.0
    assert report.out_of_plane_lateral_kn > 50.0

    # Total bearing thickness = 50 + 2*25 = 100 mm
    assert report.total_bearing_thk_mm == 100.0

    # Stresses and checks
    assert report.pin_bearing_stress_mpa < report.pin_bearing_allowable_mpa
    assert report.bearing_stress_ok is True
    assert report.net_section_ok is True
    assert report.shear_tear_out_ok is True
    assert report.cheek_weld_ok is True
    assert report.is_overall_ok is True
    assert "ADEQUATE" in report.status_summary


def test_pad_eye_cheek_plates_and_scene():
    """Verifies cheek plate doublers and 3D CAD scene elements for Component 70."""
    params = PadEyeParameters(
        has_cheek_plates=True,
        point_type=LiftPointType.PAD_EYE_WITH_CHEEKS
    )

    engine = PadEyeEngine(params)
    elements = engine.generate_scene_elements()
    assert len(elements) >= 4

    elem_parts = [e["part"] for e in elements]
    assert "MAIN_PAD_EYE_PLATE" in elem_parts
    assert "LEFT_CHEEK_PLATE" in elem_parts
    assert "RIGHT_CHEEK_PLATE" in elem_parts
    assert "SHACKLE_PIN_CYLINDER" in elem_parts


def test_post_tension_mechanics_and_losses():
    """Verifies Component S98 Post-Tensioning strand capacity, friction, and seating slip losses."""
    assert TeklaComponentType.POST_TENSION_TENDON_S98 == 98

    params = PostTensionParameters(
        name="TENDON-SPAN1",
        total_span_length_mm=36000.0,
        segment_length_mm=3000.0,
        segment_height_mm=2200.0,
        num_strands_per_tendon=19,
        strand_dia_mm=15.7,
        strand_area_mm2=150.0,
        strand_fpu_mpa=1860.0,
        jacking_stress_ratio=0.75,
        duct_type=TendonDuctType.CORRUGATED_HDPE,
        wobble_coeff_k_per_m=0.0007,
        curvature_friction_mu=0.20,
        anchor_draw_in_slip_mm=6.0
    )

    report = PostTensionEngine.calculate_design(params)
    assert isinstance(report, PostTensionDesignReport)

    # Steel Area: 19 * 150 = 2850 mm2
    assert report.total_prestressing_steel_area_mm2 == 2850.0

    # Jacking force P0 = 2850 * (0.75 * 1860) / 1000 = 3975.75 kN
    assert abs(report.initial_jacking_force_kn - 3975.8) < 1.0

    # Losses
    assert report.friction_loss_at_midspan_kn > 0.0
    assert report.wedge_slip_loss_kn > 0.0
    assert report.midspan_prestress_force_kn < report.initial_jacking_force_kn

    # Duct bend radius check
    assert report.min_radius_of_curvature_m >= report.code_min_radius_m
    assert report.radius_ok is True
    assert report.is_overall_ok is True
    assert "ADEQUATE" in report.status_summary


def test_post_tension_segmental_box_and_scene():
    """Verifies match-cast segments, shear keys, and 3D CAD scene generation for Component S98."""
    params = PostTensionParameters(
        total_span_length_mm=24000.0,
        segment_length_mm=3000.0,
        has_shear_keys=True,
        num_shear_keys_per_web=4
    )

    engine = PostTensionEngine(params)
    report = engine.calculate_design()
    # 24000 / 3000 = 8 segments
    assert report.num_segments == 8

    elements = engine.generate_scene_elements()
    assert len(elements) >= 8

    elem_parts = [e["part"] for e in elements]
    assert any("PRECAST_SEGMENT_" in p for p in elem_parts)
    assert any("SHEAR_KEYS_JOINT_" in p for p in elem_parts)
    assert "POST_TENSION_TENDON_DUCT" in elem_parts
    assert "START_ANCHOR_HEAD_TRUMPET" in elem_parts
    assert "END_ANCHOR_HEAD_TRUMPET" in elem_parts


def test_marine_fender_pianc_berthing_energy():
    """Verifies Component 1070 PIANC 2002 vessel berthing energy and cone fender reaction."""
    assert TeklaComponentType.MARINE_FENDER_BOLLARD_1070 == 1070

    params = MarineFenderParameters(
        name="BERTH-1",
        vessel_displacement_dwt=20000.0,
        vessel_length_oa_m=160.0,
        vessel_beam_m=25.0,
        vessel_draft_m=8.5,
        berthing_velocity_ms=0.12,
        berthing_angle_deg=6.0,
        fender_type=FenderType.CONE_FENDER,
        rated_energy_absorption_knm=550.0,
        rated_reaction_force_kn=850.0,
        panel_width_mm=2200.0,
        panel_height_mm=2400.0,
        allowable_hull_pressure_kpa=200.0
    )

    report = MarineFenderEngine.calculate_design(params)
    assert isinstance(report, MarineFenderDesignReport)

    # Berthing kinetic energy & PIANC factors
    assert report.berthing_kinetic_energy_knm > 100.0
    assert 0.40 <= report.eccentricity_ce <= 1.0
    assert 1.10 <= report.hydrodynamic_mass_cm <= 2.5
    assert report.design_berthing_energy_knm > 0.0

    # Fender energy check
    assert report.fender_energy_ratio <= 1.0
    assert report.fender_energy_ok is True

    # Frontal panel hull contact pressure check
    assert report.fender_panel_area_m2 >= 5.0
    assert report.hull_contact_pressure_kpa < params.allowable_hull_pressure_kpa
    assert report.hull_pressure_ok is True
    assert report.is_overall_ok is True
    assert "ADEQUATE" in report.status_summary


def test_marine_fender_anchor_cage_and_scene():
    """Verifies mooring bollard anchor cage tension, concrete breakout, and 3D CAD primitives for Component 1070."""
    params = MarineFenderParameters(
        bollard_type=BollardType.T_HEAD,
        rated_pull_capacity_kn=1000.0,
        num_anchor_bolts=6,
        anchor_bolt_dia_mm=48.0,
        anchor_embedment_depth_mm=900.0,
        has_bottom_embed_plate=True,
        has_restraint_chains=True
    )

    report = MarineFenderEngine.calculate_design(params)
    assert report.bolt_tensile_ok is True
    assert report.concrete_breakout_ok is True
    assert report.concrete_breakout_capacity_kn > 100.0

    elements = MarineFenderEngine.generate_scene_elements(params)
    assert len(elements) >= 10

    elem_ids = [e["id"] for e in elements]
    assert "quay_coping_block" in elem_ids
    assert "bollard_base_flange" in elem_ids
    assert "bollard_stem" in elem_ids
    assert "bollard_horns" in elem_ids
    assert any("anchor_bolt_" in eid for eid in elem_ids)
    assert "bottom_reaction_plate" in elem_ids
    assert "rubber_fender_body" in elem_ids
    assert "frontal_steel_panel" in elem_ids
    assert "uhmwpe_friction_pads" in elem_ids
    assert "tension_chain_port" in elem_ids


def test_phase34_dialogs_and_preview_widgets(qapp):
    """Verifies all 4 Phase 34 interactive CAD dialogs, live 2D preview painters, and apply signals."""
    # 1. Offshore Jacket Node Dialog S76
    offshore_dlg = OffshoreJacketNodeDialog()
    assert offshore_dlg.windowTitle().startswith("Offshore Tubular Jacket Node S76")
    assert isinstance(offshore_dlg.preview_widget, OffshoreJacketPreviewWidget)

    img1 = QImage(600, 300, QImage.Format.Format_ARGB32)
    p1 = QPainter(img1)
    offshore_dlg.preview_widget.paintEvent(None)
    p1.end()

    offshore_payload = {}
    def _on_offshore(payload):
        offshore_payload.update(payload)
    offshore_dlg.jacket_node_applied.connect(_on_offshore)
    offshore_dlg._on_apply()
    assert offshore_payload.get("component_type") == 76

    # 2. Pad Eye Dialog 70
    padeye_dlg = PadEyeDialog()
    assert padeye_dlg.windowTitle().startswith("Heavy Offshore Pad Eye & Trunnion 70")
    assert isinstance(padeye_dlg.preview_widget, PadEyePreviewWidget)

    img2 = QImage(600, 300, QImage.Format.Format_ARGB32)
    p2 = QPainter(img2)
    padeye_dlg.preview_widget.paintEvent(None)
    p2.end()

    padeye_payload = {}
    def _on_padeye(payload):
        padeye_payload.update(payload)
    padeye_dlg.pad_eye_applied.connect(_on_padeye)
    padeye_dlg._on_apply()
    assert padeye_payload.get("component_type") == 70

    # 3. Post-Tension Tendon Dialog S98
    pt_dlg = PostTensionTendonDialog()
    assert pt_dlg.windowTitle().startswith("Precast Segmental Match-Cast Post-Tensioning S98")
    assert isinstance(pt_dlg.preview_widget, PostTensionPreviewWidget)

    img3 = QImage(600, 300, QImage.Format.Format_ARGB32)
    p3 = QPainter(img3)
    pt_dlg.preview_widget.paintEvent(None)
    p3.end()

    pt_payload = {}
    def _on_pt(payload):
        pt_payload.update(payload)
    pt_dlg.post_tension_applied.connect(_on_pt)
    pt_dlg._on_apply()
    assert pt_payload.get("component_type") == 98

    # 4. Marine Fender Dialog 1070
    marine_dlg = MarineFenderDialog()
    assert marine_dlg.windowTitle().startswith("Marine Fender & Mooring Bollard 1070")
    assert isinstance(marine_dlg.preview_widget, MarineFenderPreviewWidget)

    img4 = QImage(600, 300, QImage.Format.Format_ARGB32)
    p4 = QPainter(img4)
    marine_dlg.preview_widget.paintEvent(None)
    p4.end()

    marine_payload = {}
    def _on_marine(payload):
        marine_payload.update(payload)
    marine_dlg.marine_fender_applied.connect(_on_marine)
    marine_dlg._on_apply()
    assert marine_payload.get("component_type") == 1070


def test_viewport_phase34_openers_shortcuts_and_catalog(qapp):
    """Verifies Viewport3D dialog openers, keyboard shortcuts Ctrl+Alt+Q/W, Ctrl+Shift+E/F, and catalog registration."""
    os.environ["PYTEST_CURRENT_TEST"] = "1"
    vp = Viewport3D()

    # Viewport Opener Methods
    dlg_offshore = vp.open_offshore_jacket_dialog({"diameter": 1800.0})
    assert isinstance(dlg_offshore, OffshoreJacketNodeDialog)
    assert dlg_offshore.params.chord_outer_dia_mm == 1800.0

    dlg_padeye = vp.open_pad_eye_dialog({"wll": 120.0})
    assert isinstance(dlg_padeye, PadEyeDialog)
    assert dlg_padeye.params.working_lift_load_tonnes == 120.0

    dlg_pt = vp.open_post_tension_dialog({"length": 48000.0})
    assert isinstance(dlg_pt, PostTensionTendonDialog)
    assert dlg_pt.params.total_span_length_mm == 48000.0

    dlg_marine = vp.open_marine_fender_dialog({"pull": 1500.0})
    assert isinstance(dlg_marine, MarineFenderDialog)
    assert dlg_marine.params.rated_pull_capacity_kn == 1500.0

    # Keyboard Shortcut Dispatch in Viewport3D
    # Ctrl+Alt+Q -> open_offshore_jacket_dialog
    ev_q = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_Q, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier)
    vp.keyPressEvent(ev_q)
    assert hasattr(vp, "_last_offshore_jacket_dlg")

    # Ctrl+Alt+W -> open_pad_eye_dialog
    ev_w = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_W, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier)
    vp.keyPressEvent(ev_w)
    assert hasattr(vp, "_last_pad_eye_dlg")

    # Ctrl+Shift+E -> open_post_tension_dialog
    ev_e = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_E, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier)
    vp.keyPressEvent(ev_e)
    assert hasattr(vp, "_last_post_tension_dlg")

    # Ctrl+Shift+F -> open_marine_fender_dialog
    ev_f = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_F, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier)
    vp.keyPressEvent(ev_f)
    assert hasattr(vp, "_last_marine_fender_dlg")

    # MainWindow Catalog Tree & Macro dispatch verification
    mw = MainWindow()

    # 1. Macro dispatch
    mw.viewport._last_offshore_jacket_dlg = None
    mw._on_catalog_component_selected({"name": "Offshore jacket node (S76)", "macro": "S76"})
    assert mw.viewport._last_offshore_jacket_dlg is not None
    mw.viewport._last_offshore_jacket_dlg.close()

    mw.viewport._last_pad_eye_dlg = None
    mw._on_catalog_component_selected({"name": "Offshore heavy pad eye (70)", "macro": "70"})
    assert mw.viewport._last_pad_eye_dlg is not None
    mw.viewport._last_pad_eye_dlg.close()

    mw.viewport._last_post_tension_dlg = None
    mw._on_catalog_component_selected({"name": "Segmental post-tensioning (S98)", "macro": "S98"})
    assert mw.viewport._last_post_tension_dlg is not None
    mw.viewport._last_post_tension_dlg.close()

    mw.viewport._last_marine_fender_dlg = None
    mw._on_catalog_component_selected({"name": "Marine fender & bollard (1070)", "macro": "1070"})
    assert mw.viewport._last_marine_fender_dlg is not None
    mw.viewport._last_marine_fender_dlg.close()

    # 2. Keyword fallback dispatch
    mw.viewport._last_offshore_jacket_dlg = None
    mw._on_catalog_component_selected({"name": "Tubular Jacket Node Can"})
    assert mw.viewport._last_offshore_jacket_dlg is not None
    mw.viewport._last_offshore_jacket_dlg.close()

    mw.viewport._last_pad_eye_dlg = None
    mw._on_catalog_component_selected({"name": "Heavy Lift Pad Eye"})
    assert mw.viewport._last_pad_eye_dlg is not None
    mw.viewport._last_pad_eye_dlg.close()

    mw.viewport._last_post_tension_dlg = None
    mw._on_catalog_component_selected({"name": "Match-Cast Post-Tension Tendon"})
    assert mw.viewport._last_post_tension_dlg is not None
    mw.viewport._last_post_tension_dlg.close()

    mw.viewport._last_marine_fender_dlg = None
    mw._on_catalog_component_selected({"name": "Quay Marine Fender"})
    assert mw.viewport._last_marine_fender_dlg is not None
    mw.viewport._last_marine_fender_dlg.close()

    # 3. Application Shortcuts Registered in MainWindow
    shortcuts_str = [sc.key().toString() for sc in mw._app_shortcuts]
    assert "Ctrl+Alt+Q" in shortcuts_str
    assert "Ctrl+Alt+W" in shortcuts_str
    assert "Ctrl+Shift+E" in shortcuts_str
    assert "Ctrl+Shift+F" in shortcuts_str

    mw.close()
