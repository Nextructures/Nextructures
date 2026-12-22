"""
test_viewport_phase29.py

Comprehensive Verification Test Suite for Phase 29:
1. Cast-In Anchor Channels & T-Head Bolts (Tekla Macro 126 / Halfen HTA / HZA).
2. Automated Pipe Truss Miter & Saddle Coping / CNC Tube Profiling Engine (Macro 22).
3. Steel Surface Preparation & Protective Coating System (ISO 12944 / SSPC / Macro 93).
4. Interactive 3D First-Person Fly-Through & Walkthrough Viewport Camera Mode (Ctrl+W).
5. Viewport3D, MainWindow, Shortcuts, Context Menus, and Catalog Integration.
"""

import os
import sys
import math
import pytest
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt, QPointF, QRectF
from PySide6.QtGui import QKeyEvent, QMouseEvent, QPainter, QImage

from core.connection_solver import TeklaComponentType
from core.connections import AnchorChannel126Connection
from gui.dialogs.anchor_channel_dialog import (
    AnchorChannelDialog, AnchorChannelPreviewWidget
)
from core.pipe_saddle import (
    PipeSaddleParameters, PipeSaddleResult, PipeSaddleEngine,
    WeldBevelType, SaddlePoint
)
from gui.dialogs.pipe_saddle_dialog import (
    PipeSaddleDialog, PipeSaddlePreviewWidget
)
from core.coating_engine import (
    CorrosivityCategory, SurfacePrepGrade, PaintCoat, CoatingEngine,
    CoatingCalculationResult
)
from gui.dialogs.coating_dialog import (
    CoatingDialog, CoatingLayerStackWidget
)
from gui.viewport_3d import Viewport3D
from gui.main_window import MainWindow


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if not app:
        app = QApplication(sys.argv)
    return app


def test_anchor_channel_126_connection(qapp):
    """Verifies Component 126 Anchor Channel geometry, stud layouts, T-bolts, and EN 1992-4 Annex G capacities."""
    assert TeklaComponentType.ANCHOR_CHANNEL_126 == 126

    conn = AnchorChannel126Connection(
        element_id="WALL_PRECAST_1",
        channel_profile="HTA 38/17",
        channel_length_mm=1050.0,
        num_studs=5,
        stud_length_mm=125.0,
        stud_diameter_mm=12.0,
        bolt_count=2,
        bolt_size="M16",
        bolt_length_mm=60.0,
        concrete_fck=30.0,
        edge_distance_c1_mm=150.0,
        design_tension_kn=18.0,
        design_shear_kn=12.0
    )

    assert conn.channel_profile == "HTA 38/17"
    assert len(conn.studs) == 5
    assert len(conn.t_bolts) == 2
    assert len(conn.clamping_plates) == 2

    # Verify stud geometry
    assert conn.studs[0]["length"] == 125.0
    assert conn.studs[0]["z"] == -17.5  # Back of channel
    assert conn.studs[0]["head_diameter"] > 12.0

    # Verify capacities
    caps = conn.capacities
    assert caps["N_Rd_lip_kn"] > 0.0
    assert caps["N_Rd_cone_kn"] > 0.0
    assert caps["N_Rd_blowout_kn"] > 0.0
    assert caps["V_Rd_pryout_kn"] > 0.0
    assert caps["N_Rd_governing_kn"] > 0.0
    assert caps["utilization"] > 0.0
    assert caps["total_weight_kg"] > 0.0
    assert conn.is_safe is True


def test_anchor_channel_dialog_and_preview(qapp):
    """Tests AnchorChannelDialog, AnchorChannelPreviewWidget painting, parameter sync, and signals."""
    conn = AnchorChannel126Connection(channel_profile="HTA 28/15", channel_length_mm=550.0, num_studs=3)
    dlg = AnchorChannelDialog(connection=conn)
    assert dlg.connection.channel_profile == "HTA 28/15"

    # Paint preview widget into offscreen image
    img = QImage(580, 260, QImage.Format.Format_ARGB32)
    painter = QPainter(img)
    dlg.preview_widget.paintEvent(None)
    painter.end()

    # Change profile and loads
    dlg.combo_profile.setCurrentText("HTA 50/30")
    dlg.spin_bolt_count.setValue(3)
    dlg.spin_ned.setValue(25.0)
    assert dlg.connection.channel_profile == "HTA 50/30"
    assert dlg.connection.bolt_count == 3

    # Apply signal
    applied_channels = []
    dlg.connection_applied.connect(lambda c: applied_channels.append(c))
    dlg._on_apply()
    assert len(applied_channels) == 1
    assert applied_channels[0].channel_profile == "HTA 50/30"
    dlg.close()


def test_pipe_saddle_engine_and_curves(qapp):
    """Verifies 3D saddle curve interpenetration, flat wrapper unrolling, weld bevels, and DXF/NC1 export."""
    assert TeklaComponentType.PIPE_SADDLE_22 == 22

    params = PipeSaddleParameters(
        member_id="BR_01",
        member_mark="TUBE_TRUSS_101",
        branch_diameter_mm=168.3,
        branch_thickness_mm=6.3,
        branch_length_mm=3000.0,
        main_diameter_mm=323.9,
        intersection_angle_deg=45.0,
        eccentricity_mm=0.0,
        weld_bevel_type=WeldBevelType.AWS_D1_1,
        num_stations=36
    )

    res = PipeSaddleEngine.calculate(params)
    assert res.member_id == "BR_01"
    assert res.member_mark == "TUBE_TRUSS_101"
    assert res.saddle_depth_mm > 10.0
    assert abs(res.unfolded_circumference_mm - (math.pi * 168.3)) < 1.0

    # 37 points (0 to 36 inclusive)
    assert len(res.saddle_points) == 37
    assert len(res.flat_wrapper_contour) == 37

    # Flat wrapper coordinate checks
    pt0 = res.saddle_points[0]
    assert pt0.angle_deg == 0.0
    assert pt0.unfolded_u_mm == 0.0

    # AWS D1.1 variable weld bevel
    assert res.max_bevel_deg >= 40.0  # Acute heel
    assert res.min_bevel_deg <= 30.0  # Obtuse toe
    assert res.weld_volume_cm3 > 0.0

    # DXF output
    assert "AC1015" in res.dxf_content
    assert "LWPOLYLINE" in res.dxf_content
    assert "WRAPPER_FRAME" in res.dxf_content
    assert "TUBE_TRUSS_101" in res.dxf_content

    # DSTV NC1 output
    assert "SC" in res.dstv_nc1_block
    assert "PU" in res.dstv_nc1_block
    assert "CHS168.3*6.3" in res.dstv_nc1_block

    # Shop instruction sheet
    assert "5-AXIS CNC PIPE SADDLE COPING" in res.shop_sheet_text

    # Planar chord miter test
    params_planar = PipeSaddleParameters(is_planar_chord=True, intersection_angle_deg=60.0)
    res_planar = PipeSaddleEngine.calculate(params_planar)
    assert res_planar.saddle_depth_mm > 0.0


def test_pipe_saddle_dialog_and_preview(qapp):
    """Tests PipeSaddleDialog, PipeSaddlePreviewWidget 2D/3D dual canvas, and export actions."""
    params = PipeSaddleParameters(member_mark="TRUSS_CH_01")
    dlg = PipeSaddleDialog(params=params)
    assert dlg.result is not None
    assert dlg.result.member_mark == "TRUSS_CH_01"

    # Paint preview widget into offscreen image
    img = QImage(580, 260, QImage.Format.Format_ARGB32)
    painter = QPainter(img)
    dlg.preview_widget.paintEvent(None)
    painter.end()

    # Change angle
    dlg.spin_angle.setValue(60.0)
    assert dlg.result.intersection_angle_deg == 60.0

    # Test export actions
    dlg._on_export_dxf()
    assert getattr(dlg, "_last_dxf_exported", False) is True

    dlg._on_export_shop()
    assert getattr(dlg, "_last_shop_exported", False) is True

    # Test apply signal
    applied_saddles = []
    dlg.saddle_applied.connect(lambda s: applied_saddles.append(s))
    dlg._on_apply()
    assert len(applied_saddles) == 1
    assert applied_saddles[0].member_mark == "TRUSS_CH_01"
    dlg.close()


def test_coating_engine_and_iso_12944(qapp):
    """Verifies ISO 12944 corrosivity categories, faying surface deduction, paint consumption, and work orders."""
    assert TeklaComponentType.SURFACE_COATING_93 == 93

    res = CoatingEngine.calculate_assembly_coating(
        assembly_mark="BEAM_B201",
        gross_area_m2=50.0,
        faying_surface_deduction_m2=5.0,
        corrosivity=CorrosivityCategory.C3,
        prep_grade=SurfacePrepGrade.SA_2_5
    )

    assert res.assembly_mark == "BEAM_B201"
    assert res.gross_area_m2 == 50.0
    assert res.faying_deduction_m2 == 5.0
    assert res.net_area_m2 == 45.0
    assert res.corrosivity == CorrosivityCategory.C3
    assert res.prep_grade == SurfacePrepGrade.SA_2_5
    assert res.total_dft_um == 210.0  # 60 + 100 + 50
    assert len(res.coat_details) == 3
    assert res.total_paint_liters > 0.0
    assert res.estimated_paint_cost > 0.0

    # Verify work order text
    assert "ISO 12944 / SSPC SPECIFICATION" in res.work_order_text
    assert "BEAM_B201" in res.work_order_text
    assert "80-20 Rule (ISO 19840)" in res.work_order_text


def test_coating_dialog_and_preview(qapp):
    """Tests CoatingDialog, CoatingLayerStackWidget cross-section painting, and export."""
    dlg = CoatingDialog(assembly_mark="COL_C101", gross_area_m2=60.0, faying_deduction_m2=4.0)
    assert dlg.result is not None
    assert dlg.result.assembly_mark == "COL_C101"

    # Paint layer stack widget into offscreen image
    img = QImage(580, 220, QImage.Format.Format_ARGB32)
    painter = QPainter(img)
    dlg.preview_widget.paintEvent(None)
    painter.end()

    # Change to C5 offshore marine
    dlg.combo_env.setCurrentText("C5 (Very High)")
    assert dlg.result.corrosivity == CorrosivityCategory.C5
    assert dlg.result.total_dft_um == 320.0  # 80 + 160 + 80

    # Test work order export
    dlg._on_export_work_order()
    assert getattr(dlg, "_last_order_exported", False) is True

    # Test apply signal
    applied_coatings = []
    dlg.coating_applied.connect(lambda c: applied_coatings.append(c))
    dlg._on_apply()
    assert len(applied_coatings) == 1
    assert applied_coatings[0].assembly_mark == "COL_C101"
    dlg.close()


def test_walk_mode_toggle_and_navigation(qapp):
    """Verifies authentic Tekla Structures 3D Fly / Walk Mode activation, translation steps, and HUD reticle."""
    viewport = Viewport3D()
    viewport.resize(800, 600)

    # Initial state
    assert viewport.walk_mode_enabled is False

    # Toggle on
    assert viewport.toggle_walk_mode(True) is True
    assert viewport.walk_mode_enabled is True
    assert viewport.is_ortho is False  # Perspective for immersion

    # Test forward step
    pan_x_init = viewport.camera_pan_x
    pan_y_init = viewport.camera_pan_y
    viewport._walk_step(forward=1.0, strafe=0.0, vertical=0.0)
    assert (viewport.camera_pan_x != pan_x_init) or (viewport.camera_pan_y != pan_y_init)

    # Test vertical elevation step
    z_init = viewport.camera_z
    viewport._walk_step(forward=0.0, strafe=0.0, vertical=1.0)
    assert viewport.camera_z > z_init

    # Paint HUD offscreen
    img = QImage(800, 600, QImage.Format.Format_ARGB32)
    painter = QPainter(img)
    viewport._draw_walk_mode_hud(painter)
    painter.end()

    # Toggle off
    assert viewport.toggle_walk_mode(False) is False
    assert viewport.walk_mode_enabled is False


def test_walk_mode_mouse_look_and_keys(qapp):
    """Tests WASD, QE, Speed +/-, and mouse look pitch/yaw controls in Walk Mode."""
    viewport = Viewport3D()
    viewport.resize(800, 600)
    viewport.toggle_walk_mode(True)

    # 1. Mouse look yaw/pitch
    yaw_before = viewport.camera_rot_y
    pitch_before = viewport.camera_rot_x
    viewport._last_mouse_walk_pos = QPointF(400.0, 300.0)
    ev_move = QMouseEvent(
        QMouseEvent.Type.MouseMove,
        QPointF(450.0, 280.0),
        Qt.MouseButton.NoButton,
        Qt.MouseButton.NoButton,
        Qt.KeyboardModifier.NoModifier
    )
    viewport.mouseMoveEvent(ev_move)
    assert viewport.camera_rot_y != yaw_before
    assert viewport.camera_rot_x != pitch_before

    # 2. Key events in Walk Mode
    # W (Forward)
    ev_w = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_W, Qt.KeyboardModifier.NoModifier)
    viewport.keyPressEvent(ev_w)

    # S (Backward)
    ev_s = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_S, Qt.KeyboardModifier.NoModifier)
    viewport.keyPressEvent(ev_s)

    # A (Left)
    ev_a = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_A, Qt.KeyboardModifier.NoModifier)
    viewport.keyPressEvent(ev_a)

    # D (Right)
    ev_d = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_D, Qt.KeyboardModifier.NoModifier)
    viewport.keyPressEvent(ev_d)

    # E (Ascend)
    ev_e = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_E, Qt.KeyboardModifier.NoModifier)
    viewport.keyPressEvent(ev_e)

    # Q (Descend)
    ev_q = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_Q, Qt.KeyboardModifier.NoModifier)
    viewport.keyPressEvent(ev_q)

    # Plus (Speed up)
    spd_before = viewport.walk_speed
    ev_plus = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_Plus, Qt.KeyboardModifier.NoModifier)
    viewport.keyPressEvent(ev_plus)
    assert viewport.walk_speed > spd_before

    # Escape (Exit Walk Mode)
    ev_esc = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_Escape, Qt.KeyboardModifier.NoModifier)
    viewport.keyPressEvent(ev_esc)
    assert viewport.walk_mode_enabled is False


def test_viewport_phase29_dialog_openers_and_shortcuts(qapp):
    """Tests Viewport3D openers, shortcuts (Ctrl+W, Ctrl+Alt+A/P/K), double-click, and context menu."""
    viewport = Viewport3D()
    viewport.resize(800, 600)

    # 1. Dialog Openers
    dlg_chan = viewport.open_anchor_channel_dialog()
    assert viewport._last_anchor_channel_dlg is not None
    dlg_chan.close()

    dlg_saddle = viewport.open_pipe_saddle_dialog()
    assert viewport._last_pipe_saddle_dlg is not None
    dlg_saddle.close()

    dlg_coat = viewport.open_coating_dialog()
    assert viewport._last_coating_dlg is not None
    dlg_coat.close()

    # 2. KeyPressEvent: Ctrl+W -> Toggle Walk Mode
    ev_walk = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_W, Qt.KeyboardModifier.ControlModifier)
    viewport.keyPressEvent(ev_walk)
    assert viewport.walk_mode_enabled is True
    viewport.keyPressEvent(ev_walk)
    assert viewport.walk_mode_enabled is False

    # 3. KeyPressEvent: Ctrl+Alt+A -> Anchor Channel Dialog
    viewport._last_anchor_channel_dlg = None
    ev_a = QKeyEvent(
        QKeyEvent.Type.KeyPress, Qt.Key.Key_A,
        Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier
    )
    viewport.keyPressEvent(ev_a)
    assert viewport._last_anchor_channel_dlg is not None
    viewport._last_anchor_channel_dlg.close()

    # 4. KeyPressEvent: Ctrl+Alt+P -> Pipe Saddle Dialog
    viewport._last_pipe_saddle_dlg = None
    ev_p = QKeyEvent(
        QKeyEvent.Type.KeyPress, Qt.Key.Key_P,
        Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier
    )
    viewport.keyPressEvent(ev_p)
    assert viewport._last_pipe_saddle_dlg is not None
    viewport._last_pipe_saddle_dlg.close()

    # 5. KeyPressEvent: Ctrl+Alt+K -> Coating Dialog
    viewport._last_coating_dlg = None
    ev_k = QKeyEvent(
        QKeyEvent.Type.KeyPress, Qt.Key.Key_K,
        Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier
    )
    viewport.keyPressEvent(ev_k)
    assert viewport._last_coating_dlg is not None
    viewport._last_coating_dlg.close()

    # 6. Context Menu verification
    menu = viewport.show_context_menu(global_pos=QPointF(100, 100), exec_menu=False)
    actions = [a.text() for a in menu.actions()]
    assert any("Anchor Channel (126)" in a for a in actions)
    assert any("Pipe Saddle Coping (22)" in a for a in actions)
    assert any("Protective Coating System (93)" in a for a in actions)
    assert any("Walk / Fly Mode" in a for a in actions)


def test_main_window_phase29_integration(qapp):
    """Tests MainWindow integration: Ribbon buttons, Component Catalog dispatches, and App Shortcuts."""
    win = MainWindow()
    viewport = win.viewport

    # 1. Catalog Component Selection Dispatching
    viewport._last_anchor_channel_dlg = None
    win._on_catalog_component_selected({"name": "Anchor channel cast-in (126)", "macro": "126"})
    assert viewport._last_anchor_channel_dlg is not None
    viewport._last_anchor_channel_dlg.close()

    viewport._last_pipe_saddle_dlg = None
    win._on_catalog_component_selected({"name": "Pipe saddle coping (22)", "macro": "22"})
    assert viewport._last_pipe_saddle_dlg is not None
    viewport._last_pipe_saddle_dlg.close()

    viewport._last_coating_dlg = None
    win._on_catalog_component_selected({"name": "Protective coating (93)", "macro": "93"})
    assert viewport._last_coating_dlg is not None
    viewport._last_coating_dlg.close()

    # 2. Catalog selection by keyword
    viewport._last_anchor_channel_dlg = None
    win._on_catalog_component_selected({"name": "Halfen HTA Channel"})
    assert viewport._last_anchor_channel_dlg is not None
    viewport._last_anchor_channel_dlg.close()

    viewport._last_pipe_saddle_dlg = None
    win._on_catalog_component_selected({"name": "Tubular Saddle Coping"})
    assert viewport._last_pipe_saddle_dlg is not None
    viewport._last_pipe_saddle_dlg.close()

    viewport._last_coating_dlg = None
    win._on_catalog_component_selected({"name": "Protective Paint Coating"})
    assert viewport._last_coating_dlg is not None
    viewport._last_coating_dlg.close()

    # 3. App shortcuts exist
    shortcuts_str = [sc.key().toString() for sc in win._app_shortcuts]
    assert "Ctrl+W" in shortcuts_str
    assert "Ctrl+Alt+A" in shortcuts_str
    assert "Ctrl+Alt+P" in shortcuts_str
    assert "Ctrl+Alt+K" in shortcuts_str

    win.close()
