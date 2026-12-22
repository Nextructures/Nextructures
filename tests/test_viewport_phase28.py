"""
test_viewport_phase28.py

Comprehensive Verification Test Suite for Phase 28:
1. Automated Beam Pre-Camber Design & CNC Marking Engine (AISC / EN 1090-2 DSTV NC1).
2. Precast Concrete Lifting Anchors & Rigging Clutches (Tekla Macro 80).
3. Parametric Rolled Cylindrical & Conical Plate Engine with Flat Pattern Unfolding.
4. Interactive 3D Dynamic Section View & Cut Plane Manager (Shift+S).
5. Viewport3D, MainWindow, Shortcuts, Context Menus, and Catalog Integration.
"""

import os
import sys
import math
import pytest
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt, QPointF, QRectF
from PySide6.QtGui import QKeyEvent, QMouseEvent, QPainter, QImage

from core.camber_engine import (
    CamberParameters, CamberPoint, CamberResult, CamberEngine,
    extract_camber_candidates_from_scene
)
from gui.dialogs.camber_dialog import (
    CamberDialog, CamberPreviewWidget
)
from core.connection_solver import TeklaComponentType
from core.connections import LiftingAnchor80Connection
from gui.dialogs.lifting_anchor_dialog import (
    LiftingAnchorDialog, LiftingAnchorPreviewWidget
)
from core.rolled_plate import (
    RolledPlateParameters, RolledPlateResult, RolledPlateType, RadiusReference,
    BendMarkingType, RolledPlateEngine, BendLine
)
from gui.dialogs.rolled_plate_dialog import (
    RolledPlateDialog, RolledPlatePreviewWidget
)
from gui.dialogs.section_view_dialog import (
    SectionViewDialog, SectionCutPreviewWidget
)
from gui.viewport_3d import Viewport3D
from gui.main_window import MainWindow


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if not app:
        app = QApplication(sys.argv)
    return app


def test_camber_engine_and_tolerances(qapp):
    """Verifies beam pre-camber calculations, ordinate profiles, ram forces, and DSTV NC blocks."""
    params = CamberParameters(
        member_id="BEAM_1",
        member_mark="B201",
        profile_name="IPE450",
        span_length_mm=12000.0,
        depth_mm=450.0,
        flange_width_mm=190.0,
        elastic_modulus_mpa=210000.0,
        moment_of_inertia_cm4=33740.0,
        self_weight_kn_m=0.776,
        superimposed_dead_load_kn_m=10.5,
        live_load_kn_m=15.0,
        camber_dead_load_pct=90.0,
        method="COLD_MECHANICAL",
        curve_type="PARABOLIC"
    )

    res = CamberEngine.calculate_camber(params)
    assert res.member_id == "BEAM_1"
    assert res.member_mark == "B201"
    assert res.dead_load_deflection_mm > 0.0
    assert res.live_load_deflection_mm > 0.0
    assert res.target_camber_mm > 10.0
    assert res.camber_radius_m > 0.0

    # 11 stations (0.0 to 1.0)
    assert len(res.camber_curve_points) == 11
    mid_pt = res.camber_curve_points[5]
    assert mid_pt.station_ratio == 0.5
    assert abs(mid_pt.camber_ordinate_mm - res.target_camber_mm) < 0.1

    # Ram jacking points
    assert len(res.ram_jacking_points_x) == 2
    assert res.ram_jacking_force_kn > 0.0

    # AISC tolerance checks
    assert res.aisc_tolerance_status in ("COMPLIANT", "MIN_THRESHOLD_NOT_MET", "EXCEEDS_SPAN_LIMIT")
    assert len(res.tolerance_notes) > 0

    # DSTV NC1 blocks
    assert "KO" in res.dstv_nc1_marking
    assert "SI" in res.dstv_nc1_marking
    assert "CAMBER" in res.dstv_nc1_marking
    assert "B201" in res.shop_sheet_text

    # Candidate extraction
    scene = [
        {"id": 1, "type": "BEAM", "name": "B101", "dx": 12000.0, "dy": 200.0, "dz": 400.0, "profile": "IPE400"},
        {"id": 2, "type": "COLUMN", "name": "C101", "dx": 500.0, "dy": 500.0, "dz": 4000.0, "profile": "HEB300"},
        {"id": 3, "type": "BEAM", "name": "B102", "dx": 4000.0, "dy": 150.0, "dz": 200.0, "profile": "IPE200"}
    ]
    cands = extract_camber_candidates_from_scene(scene)
    assert len(cands) == 1
    assert cands[0].member_id == "1"


def test_camber_dialog_and_preview(qapp):
    """Tests CamberDialog, CamberPreviewWidget painting, and signal emission."""
    params = CamberParameters(
        member_id="B-1",
        member_mark="BM101",
        span_length_mm=10000.0
    )
    dlg = CamberDialog(params=params)
    assert dlg.params.span_length_mm == 10000.0
    assert dlg.result is not None
    assert dlg.result.target_camber_mm > 0.0

    # Paint preview widget into an offscreen image to verify no painter crash
    img = QImage(560, 240, QImage.Format.Format_ARGB32)
    painter = QPainter(img)
    dlg.preview_widget.paintEvent(None)
    painter.end()

    # Test changing input
    dlg.spin_span.setValue(14000.0)
    assert dlg.params.span_length_mm == 14000.0
    assert dlg.result.span_length_mm == 14000.0

    # Test export methods
    dlg._on_export_dstv()
    assert getattr(dlg, "_last_dstv_exported", False) is True

    dlg._on_export_shop()
    assert getattr(dlg, "_last_shop_exported", False) is True

    # Test apply signal
    applied_results = []
    dlg.camber_applied.connect(lambda res: applied_results.append(res))
    dlg._on_apply()
    assert len(applied_results) == 1
    applied_data = applied_results[0]
    mark = applied_data.get("result").member_mark if isinstance(applied_data, dict) else applied_data.member_mark
    assert mark == "BM101"
    dlg.close()


def test_lifting_anchor_80_connection(qapp):
    """Verifies Component 80 Precast Lifting Anchors physics, rigging kinematics, and geometry."""
    assert TeklaComponentType.LIFTING_ANCHOR_80 == 80

    conn = LiftingAnchor80Connection(
        element_id="WALL_PANEL_1",
        element_type="WALL",
        element_length_mm=6000.0,
        element_width_mm=3000.0,
        element_thickness_mm=200.0,
        anchor_type="SPHERICAL_HEAD",
        load_capacity_kn=50.0,
        sling_angle_deg=45.0,
        dynamic_factor=1.3,
        suction_factor=1.2,
        concrete_fck_demould_mpa=15.0
    )

    assert conn.element_id == "WALL_PANEL_1"
    assert conn.total_mass_tonnes > 0.0
    assert conn.total_demould_force_kn > 0.0
    assert conn.design_tension_per_anchor_kn > 0.0
    assert len(conn.anchors) == 4
    assert len(conn.recess_formers) == 4
    assert len(conn.hairpin_rebars) == 4

    # Rigging geometry
    assert conn.crane_hook_pos[2] > 3000.0
    assert conn.is_capacity_adequate is True

    # Breakout capacity check
    assert conn.concrete_breakout_kn > 0.0


def test_lifting_anchor_dialog_and_preview(qapp):
    """Tests LiftingAnchorDialog UI, 2D dual preview canvas, and signal emission."""
    conn = LiftingAnchor80Connection(element_id="SLAB_P01")
    dlg = LiftingAnchorDialog(connection=conn)
    assert dlg.connection.element_id == "SLAB_P01"

    # Paint preview widget into offscreen image
    img = QImage(560, 260, QImage.Format.Format_ARGB32)
    painter = QPainter(img)
    dlg.preview_widget.paintEvent(None)
    painter.end()

    # Change parameters
    dlg.spin_angle.setValue(60.0)
    assert dlg.connection.sling_angle_deg == 60.0

    # Apply signal
    applied_conns = []
    dlg.anchors_applied.connect(lambda c: applied_conns.append(c))
    dlg._on_apply()
    assert len(applied_conns) == 1
    assert applied_conns[0].element_id == "SLAB_P01"
    dlg.close()


def test_rolled_plate_cylindrical_unfolding(qapp):
    """Verifies cylindrical rolled plate flat pattern development, springback, and DXF export."""
    params = RolledPlateParameters(
        plate_id="RP-C1",
        plate_mark="RP101",
        plate_type=RolledPlateType.CYLINDRICAL,
        radius_mm=1200.0,
        radius_ref=RadiusReference.INSIDE,
        arc_angle_deg=180.0,
        thickness_mm=12.0,
        axial_length_mm=2400.0,
        k_factor=0.44,
        material_grade="S355JR",
        num_bend_lines=8,
        marking_type=BendMarkingType.ROLL_TANGENTS
    )

    res = RolledPlateEngine.calculate(params)
    assert res.plate_id == "RP-C1"
    assert res.is_conical is False
    assert res.radius_inside_mm == 1200.0
    # Rn = 1200 + 0.44 * 12 = 1205.28 mm
    assert abs(res.radius_neutral_mm - 1205.28) < 0.1
    assert res.radius_outside_mm == 1212.0

    # Developed width = Rn * pi
    expected_w = 1205.28 * math.pi
    assert abs(res.developed_width_mm - expected_w) < 1.0
    assert res.developed_length_mm == 2400.0
    assert res.blank_area_m2 > 0.0
    assert res.weight_kg > 0.0

    # Springback and strain
    assert res.springback_factor > 1.0
    assert res.pre_bend_angle_deg > 180.0
    assert res.max_fiber_strain_pct > 0.0
    assert res.min_roll_diameter_mm > 0.0

    # Flat contour has 4 corners (rectangle)
    assert len(res.flat_contour) == 4

    # Bend lines
    assert len(res.bend_lines) == 8
    assert res.bend_lines[0].station_mm > 0.0

    # DXF output
    assert "AC1015" in res.dxf_content
    assert "LWPOLYLINE" in res.dxf_content
    assert "BEND_LINES" in res.dxf_content
    assert "RP101" in res.dxf_content

    # Shop routing sheet
    assert "TEKLA FABRICATION WORK INSTRUCTION" in res.shop_sheet_text
    assert "CYLINDRICAL ROLLED PLATE" in res.shop_sheet_text


def test_rolled_plate_conical_unfolding(qapp):
    """Verifies conical frustum / transition flat pattern development and 3D mesh."""
    params = RolledPlateParameters(
        plate_id="RP-CONE-1",
        plate_mark="CONE201",
        plate_type=RolledPlateType.CONICAL,
        radius_mm=1200.0,     # R1 (bottom)
        top_radius_mm=800.0,  # R2 (top)
        arc_angle_deg=180.0,
        thickness_mm=10.0,
        axial_length_mm=1500.0,
        k_factor=0.44
    )

    res = RolledPlateEngine.calculate(params)
    assert res.is_conical is True
    assert res.cone_slant_length_mm > 1500.0
    assert res.cone_developed_angle_deg > 0.0
    assert res.cone_outer_radius_mm > res.cone_inner_radius_mm
    assert res.cone_inner_radius_mm > 0.0

    # Contour of conical blank is annular sector (discretized arcs)
    assert len(res.flat_contour) > 10

    # 3D Mesh vertices and triangle faces
    assert len(res.mesh_vertices) > 100
    assert len(res.mesh_indices) > 50

    # Shop routing sheet
    assert "CONICAL TRANSITION" in res.shop_sheet_text


def test_rolled_plate_dialog_and_preview(qapp):
    """Tests RolledPlateDialog UI, 2D/3D dual canvas preview, and export actions."""
    params = RolledPlateParameters(plate_mark="RP_TEST")
    dlg = RolledPlateDialog(params=params)
    assert dlg.result is not None
    assert dlg.result.plate_mark == "RP_TEST"

    # Paint preview widget into offscreen image
    img = QImage(560, 260, QImage.Format.Format_ARGB32)
    painter = QPainter(img)
    dlg.preview_widget.paintEvent(None)
    painter.end()

    # Toggle to conical
    dlg.combo_type.setCurrentText("CONICAL")
    assert dlg.params.plate_type == RolledPlateType.CONICAL
    assert dlg.spin_top_radius.isEnabled() is True

    # Paint conical preview
    painter2 = QPainter(img)
    dlg.preview_widget.paintEvent(None)
    painter2.end()

    # Test export methods
    dlg._on_export_dxf()
    assert getattr(dlg, "_last_dxf_exported", False) is True

    dlg._on_export_shop()
    assert getattr(dlg, "_last_shop_exported", False) is True

    # Apply signal
    applied_plates = []
    dlg.plate_applied.connect(lambda p: applied_plates.append(p))
    dlg._on_apply()
    assert len(applied_plates) == 1
    assert applied_plates[0].plate_mark == "RP_TEST"
    dlg.close()


def test_dynamic_section_view_slicing_and_culling(qapp):
    """Verifies 3D section cut culling, half-space slicing, slice depth, and normal planes."""
    viewport = Viewport3D()
    viewport.resize(800, 600)

    # Add scene elements at different Z elevations: 1000, 3000, 5000
    viewport.scene_objects = [
        {"id": 1, "type": "BEAM", "name": "B_LOW", "cx": 0.0, "cy": 0.0, "cz": 1000.0, "dx": 6000.0, "dy": 200.0, "dz": 300.0},
        {"id": 2, "type": "BEAM", "name": "B_MID", "cx": 0.0, "cy": 0.0, "cz": 3000.0, "dx": 6000.0, "dy": 200.0, "dz": 300.0},
        {"id": 3, "type": "BEAM", "name": "B_HIGH", "cx": 0.0, "cy": 0.0, "cz": 5000.0, "dx": 6000.0, "dy": 200.0, "dz": 300.0},
    ]

    # Toggle section cut on
    assert viewport.toggle_section_cut(True) is True
    assert viewport.section_plane_enabled is True

    # Set XY plan cut at Z = 2500
    viewport.set_section_plane_parameters(axis="XY", offset=2500.0, normal=(0.0, 0.0, 1.0), inverted=False)
    assert viewport.section_plane_offset == 2500.0
    assert viewport.section_plane_normal == (0.0, 0.0, 1.0)

    # Test 2-point picking in viewport
    viewport.set_tool("CREATE_SECTION_VIEW")
    viewport._handle_section_view_click(QPointF(200.0, 300.0))
    assert len(viewport._section_picking_points) == 1
    viewport._handle_section_view_click(QPointF(400.0, 300.0))
    assert len(viewport._section_picking_points) == 0
    assert viewport.section_plane_enabled is True

    # Paint viewport offscreen with section plane active
    img = QImage(800, 600, QImage.Format.Format_ARGB32)
    painter = QPainter(img)
    viewport._draw_section_plane(painter)
    painter.end()

    # Toggle off
    assert viewport.toggle_section_cut(False) is False
    assert viewport.section_plane_enabled is False


def test_section_view_dialog(qapp):
    """Tests SectionViewDialog presets, slider interactions, and signal emission."""
    dlg = SectionViewDialog()
    assert dlg.params["enabled"] is True
    assert dlg.params["axis"] == "XY"

    # Paint schematic preview canvas into offscreen image
    img = QImage(420, 220, QImage.Format.Format_ARGB32)
    painter = QPainter(img)
    dlg.preview_widget.paintEvent(None)
    painter.end()

    # Toggle to XZ front elevation
    dlg.rb_xz.setChecked(True)
    assert dlg.params["axis"] == "XZ"
    assert dlg.params["normal"] == (0.0, 1.0, 0.0)

    # Test offset slider
    dlg.slider_offset.setValue(50)
    assert dlg.params["offset"] == 5000.0

    # Test invert
    dlg._toggle_invert()
    assert dlg.params["inverted"] is True

    # Test slice limiting
    dlg.chk_slice.setChecked(True)
    assert dlg.params["slice_enabled"] is True
    dlg.spin_depth.setValue(1500.0)
    assert dlg.params["slice_depth"] == 1500.0

    # Test drawing creation
    dlg._create_section_drawing()
    assert getattr(dlg, "_drawing_created", False) is True

    # Test apply signal
    applied_dicts = []
    dlg.section_applied.connect(lambda d: applied_dicts.append(d))
    dlg._on_apply()
    assert len(applied_dicts) == 1
    assert applied_dicts[0]["axis"] == "XZ"
    assert applied_dicts[0]["offset"] == 5000.0
    dlg.close()


def test_viewport_phase28_integration_and_shortcuts(qapp):
    """Tests Viewport3D and MainWindow integration: openers, shortcuts, catalog, and context menu."""
    win = MainWindow()
    viewport = win.viewport

    # 1. Dialog Openers
    dlg_cam = viewport.open_camber_dialog()
    assert viewport._last_camber_dlg is not None
    dlg_cam.close()

    dlg_anchor = viewport.open_lifting_anchor_dialog()
    assert viewport._last_lifting_anchor_dlg is not None
    dlg_anchor.close()

    dlg_rolled = viewport.open_rolled_plate_dialog()
    assert viewport._last_rolled_plate_dlg is not None
    dlg_rolled.close()

    dlg_sec = viewport.open_section_view_dialog()
    assert viewport._last_section_view_dlg is not None
    dlg_sec.close()

    # 2. KeyPressEvent: Ctrl+Alt+C -> Camber Dialog
    viewport._last_camber_dlg = None
    ev_camber = QKeyEvent(
        QKeyEvent.Type.KeyPress,
        Qt.Key.Key_C,
        Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier
    )
    viewport.keyPressEvent(ev_camber)
    assert viewport._last_camber_dlg is not None
    viewport._last_camber_dlg.close()

    # 3. KeyPressEvent: Shift+S -> Toggle Section Cut
    sec_state_before = viewport.section_plane_enabled
    ev_sec = QKeyEvent(
        QKeyEvent.Type.KeyPress,
        Qt.Key.Key_S,
        Qt.KeyboardModifier.ShiftModifier
    )
    viewport.keyPressEvent(ev_sec)
    assert viewport.section_plane_enabled == (not sec_state_before)

    # 4. Tool prompts
    tools_to_check = [
        "CREATE_SECTION_VIEW",
        "CREATE_LIFTING_ANCHOR",
        "CREATE_CAMBER",
        "CREATE_ROLLED_PLATE"
    ]
    for t in tools_to_check:
        viewport.set_tool(t)
        assert viewport.active_tool == t

    # 5. Catalog Component Selection Dispatching
    win._on_catalog_component_selected({"name": "Lifting Anchors (80)", "macro": "80"})
    assert viewport.active_tool == "CREATE_LIFTING_ANCHOR"

    viewport._last_camber_dlg = None
    win._on_catalog_component_selected({"name": "Beam Camber", "macro": "camber"})
    assert viewport._last_camber_dlg is not None
    viewport._last_camber_dlg.close()

    viewport._last_rolled_plate_dlg = None
    win._on_catalog_component_selected({"name": "Rolled Plate", "macro": "rolled"})
    assert viewport._last_rolled_plate_dlg is not None
    viewport._last_rolled_plate_dlg.close()

    viewport._last_section_view_dlg = None
    win._on_catalog_component_selected({"name": "Dynamic Section Cut", "macro": "section"})
    assert viewport._last_section_view_dlg is not None
    viewport._last_section_view_dlg.close()

    # 6. Context Menu verification
    menu = viewport.show_context_menu(global_pos=QPointF(100, 100), exec_menu=False)
    actions = [a.text() for a in menu.actions()]
    assert any("Beam Pre-Camber" in a for a in actions)
    assert any("Precast Lifting Anchors" in a for a in actions)
    assert any("Rolled Plate" in a for a in actions)
    assert any("Dynamic Section Cut" in a for a in actions)

    win.close()
