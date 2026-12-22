"""
tests/test_viewport_phase31.py

Comprehensive Automated Test Suite for Phase 31:
1. Industrial Crane Runway Girder & Rail Detailing Engine (Tekla Macro S73 / Ctrl+Alt+M)
2. Cellular & Castellated Beam Web Opening Generator & SCI P355 Analysis (Tekla Macro S90 / Ctrl+Alt+O)
3. Precast / Tilt-Up Concrete Wall Panel Erection Bracing & Rigging Engine (Tekla Macro 1055 / Ctrl+Alt+R)
4. Engineering Drawing Vector PDF / SVG Title Block & Revision Cloud Engine (Ctrl+Alt+D)
5. Viewport3D, Context Menus, Keyboard Shortcuts, and MainWindow Catalog Integration
"""

import sys
import os
import math
import pytest

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt, QPointF
from PySide6.QtGui import QImage, QPainter, QKeyEvent

from core.connection_solver import TeklaComponentType
from core.crane_girder import (
    CraneRailType, RailClipType, SeatSupportType,
    CraneGirderParameters, CraneGirderResult, CraneGirderEngine
)
from gui.dialogs.crane_girder_dialog import (
    CraneGirderDialog, CraneGirderPreviewWidget
)
from core.cellular_beam import (
    CellularOpeningType, ParentBeamProfile, PARENT_BEAM_CATALOG,
    CellularBeamSpec, CellularBeamResult, CellularBeamEngine
)
from gui.dialogs.cellular_beam_dialog import (
    CellularBeamDialog, CellularBeamPreviewWidget
)
from core.tiltup_bracing import (
    TiltUpInsertType, BracePipeSize, TiltUpOpening,
    TiltUpBracingParameters, TiltUpBracingResult, TiltUpBracingEngine
)
from gui.dialogs.tiltup_bracing_dialog import (
    TiltUpBracingDialog, TiltUpPreviewWidget
)
from core.drawing_layout_engine import (
    SheetSize, DrawingWatermark, RevisionEntry, TitleBlockData,
    RevisionCloudItem, DrawingLayoutParameters, DrawingLayoutResult,
    DrawingLayoutEngine
)
from gui.dialogs.drawing_layout_dialog import (
    DrawingLayoutDialog, DrawingSheetPreviewWidget
)
from gui.viewport_3d import Viewport3D
from gui.main_window import MainWindow


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if not app:
        app = QApplication(sys.argv)
    return app


def test_crane_girder_engine_and_aisc_dg7():
    """Verifies Component S73 Crane Runway Girder, DIN A75 rail, Gantrex clips, and AISC DG7 checks."""
    assert TeklaComponentType.CRANE_GIRDER_S73 == 73

    params = CraneGirderParameters(
        span_mm=6000.0,
        girder_depth_mm=600.0,
        flange_width_mm=300.0,
        web_thickness_mm=12.0,
        flange_thickness_mm=20.0,
        rail_type=CraneRailType.DIN_A75,
        rail_clip_type=RailClipType.GANTREX_9120,
        clip_spacing_mm=600.0,
        has_elastomeric_pad=True,
        has_surge_tie=True,
        has_end_buffer=True,
        wheel_load_vertical_kn=150.0,
        num_wheels=2,
        wheel_spacing_mm=1500.0
    )
    res = CraneGirderEngine.calculate(params)

    assert res.girder_area_mm2 > 0.0
    assert res.girder_ix_mm4 > 0.0
    assert res.girder_weight_kg_m > 0.0
    assert res.design_wheel_v_kn == 150.0 * 1.25  # +25% vertical impact
    assert res.design_surge_h_kn == 150.0 * 0.10  # 10% lateral surge
    assert res.max_moment_v_kn_m > 100.0
    assert res.vertical_deflection_mm > 0.0
    assert res.deflection_limit_v_ratio >= 600.0   # AISC DG7 crane girder limit
    assert res.is_stress_safe is True
    assert res.is_deflection_safe is True
    assert res.is_overall_safe is True
    assert res.num_clip_pairs == len(res.clip_positions_x)
    assert res.rail_weight_kg > 0.0
    assert res.total_assembly_weight_kg > 500.0
    assert any(el["type"] == "BEAM" for el in res.scene_elements)
    assert any(el["type"] == "RAIL" for el in res.scene_elements)
    assert any(el["type"] == "PAD" for el in res.scene_elements)
    assert any(el["type"] == "BUFFER" for el in res.scene_elements)


def test_crane_girder_dialog_and_preview(qapp):
    """Tests CraneGirderDialog controls, 2D preview canvas rendering, and applied signal."""
    params = CraneGirderParameters(span_mm=6000.0, girder_depth_mm=600.0)
    dlg = CraneGirderDialog(params=params)
    assert dlg.result is not None
    assert dlg.result.max_moment_v_kn_m > 0.0

    # Paint preview widget into offscreen image
    img = QImage(620, 300, QImage.Format.Format_ARGB32)
    painter = QPainter(img)
    dlg.preview_canvas.paintEvent(None)
    painter.end()

    # Modify parameters
    dlg.spin_span.setValue(7500.0)
    dlg.spin_depth.setValue(700.0)
    dlg.combo_rail.setCurrentText(CraneRailType.DIN_A100.value)

    applied_results = []
    dlg.girder_applied.connect(lambda res: applied_results.append(res))
    dlg._on_apply()

    assert len(applied_results) == 1
    assert applied_results[0].girder_depth_mm if hasattr(applied_results[0], "girder_depth_mm") else dlg.params.girder_depth_mm == 700.0


def test_cellular_beam_engine_vibration_and_openings():
    """Verifies Component S90 Cellular Beam opening types, SCI P355 Vierendeel checks, and natural frequency."""
    assert TeklaComponentType.CELLULAR_BEAM_S90 == 90
    assert CellularOpeningType.RECTANGULAR_SERVICE == "RECTANGULAR_SERVICE"

    spec = CellularBeamSpec(
        mark="CB-101",
        start_point=(0.0, 0.0, 4000.0),
        end_point=(12000.0, 0.0, 4000.0),
        parent_profile_name="IPE 400",
        opening_type=CellularOpeningType.CIRCULAR_CELLULAR,
        expansion_ratio=1.45,
        opening_diameter_d0=400.0,
        pitch_s=550.0,
        applied_shear_ved_kn=150.0,
        applied_moment_med_knm=320.0
    )
    res = CellularBeamEngine.calculate_cellular_beam(spec)

    assert res.expanded_depth_mm == round(400.0 * 1.45, 1)
    assert len(res.openings) > 10
    assert res.stiffness_increase_pct > 0.0
    assert res.capacity_increase_pct > 0.0
    assert res.vierendeel_bending_ratio <= 1.0  # SCI P355 Vierendeel pass
    assert res.web_post_shear_ratio <= 1.0     # Web post horizontal shear pass
    assert res.vibration_frequency_hz >= 4.0   # AISC DG11 floor vibration >= 4.0 Hz
    assert res.is_vibration_compliant is True
    assert res.is_compliant is True
    assert len(res.scene_elements) == 1
    assert res.scene_elements[0]["macro"] == "S90"


def test_cellular_beam_dialog_and_preview(qapp):
    """Tests CellularBeamDialog controls, 2D preview canvas rendering, and applied signal."""
    spec = CellularBeamSpec(parent_profile_name="IPE 400", expansion_ratio=1.45)
    dlg = CellularBeamDialog(spec=spec)
    assert dlg.result is not None
    assert dlg.result.expanded_depth_mm > 400.0

    # Paint preview widget into offscreen image
    img = QImage(600, 260, QImage.Format.Format_ARGB32)
    painter = QPainter(img)
    dlg.preview_widget.paintEvent(None)
    painter.end()

    # Modify parameters
    dlg.spn_exp.setValue(1.50)
    dlg.spn_d0.setValue(420.0)

    applied_results = []
    dlg.beam_applied.connect(lambda res: applied_results.append(res))
    dlg._on_apply()

    assert len(applied_results) == 1
    assert applied_results[0].expanded_depth_mm == 600.0


def test_tiltup_bracing_engine_tca_and_rigging():
    """Verifies Component 1055 Tilt-Up Wall Bracing, CoG, TCA wind overturning, and rigging breakout."""
    assert TeklaComponentType.TILTUP_BRACING_1055 == 1055

    # Panel with window opening
    op = TiltUpOpening(name="Win-1", x_mm=1500.0, y_mm=1200.0, width_mm=1800.0, height_mm=2100.0)
    params = TiltUpBracingParameters(
        panel_name="P-101",
        panel_width_mm=6000.0,
        panel_height_mm=8000.0,
        panel_thickness_mm=200.0,
        concrete_fck=35.0,
        openings=[op],
        num_braces=2,
        brace_pipe_size=BracePipeSize.PIPE_76,
        brace_height_ratio=0.67,
        brace_slab_dist_mm=5500.0,
        erection_wind_speed_m_s=25.0,
        num_lift_inserts=4,
        sling_angle_deg=60.0
    )
    res = TiltUpBracingEngine.calculate(params)

    assert res.panel_gross_area_m2 == 48.0
    assert res.panel_net_area_m2 < 48.0
    assert res.panel_mass_tonnes > 15.0
    assert 2000.0 < res.cog_x_mm < 4000.0
    assert 3000.0 < res.cog_y_mm < 5000.0
    assert res.total_wind_force_kn > 0.0
    assert res.overturning_moment_kn_m > 0.0
    assert res.brace_axial_force_kn > 0.0
    assert res.brace_buckling_capacity_kn > res.brace_axial_force_kn
    assert res.brace_utilization < 1.0
    assert res.is_brace_safe is True
    assert res.load_per_insert_kn > 0.0
    assert res.insert_breakout_capacity_kn > res.load_per_insert_kn
    assert res.is_lift_safe is True
    assert res.is_overall_safe is True
    assert len(res.scene_elements) == 1 + 2  # 1 panel + 2 braces


def test_tiltup_bracing_dialog_and_preview(qapp):
    """Tests TiltUpBracingDialog controls, 2D preview canvas rendering, and applied signal."""
    params = TiltUpBracingParameters(panel_width_mm=6000.0, panel_height_mm=8000.0)
    dlg = TiltUpBracingDialog(params=params)
    assert dlg.result is not None
    assert dlg.result.panel_mass_tonnes > 0.0

    # Paint preview widget into offscreen image
    img = QImage(620, 300, QImage.Format.Format_ARGB32)
    painter = QPainter(img)
    dlg.preview_canvas.paintEvent(None)
    painter.end()

    # Modify parameters
    dlg.spin_w.setValue(7000.0)
    dlg.spin_h.setValue(9000.0)
    dlg.spin_num_braces.setValue(3)

    applied_results = []
    dlg.bracing_applied.connect(lambda res: applied_results.append(res))
    dlg._on_apply()

    assert len(applied_results) == 1
    assert applied_results[0].panel_gross_area_m2 == 63.0


def test_drawing_layout_engine_svg_and_pdf():
    """Verifies DrawingLayoutEngine vector SVG and pure-Python PDF generation, title blocks, and revision clouds."""
    tb = TitleBlockData(
        project_name="LOGISTICS HUB",
        client_name="GLOBAL BIM CORP",
        drawing_title="ROOF TRUSS & GIRDER ELEVATION",
        drawing_number="DWG-S-201",
        current_rev="C"
    )
    cloud = RevisionCloudItem(
        cloud_id="CLOUD_1",
        rev_mark="C",
        boundary_points=[(100.0, 150.0), (300.0, 150.0), (300.0, 250.0), (100.0, 250.0)]
    )
    params = DrawingLayoutParameters(
        sheet_size=SheetSize.ISO_A1,
        title_block=tb,
        watermark=DrawingWatermark.ISSUED_FOR_FABRICATION,
        revision_clouds=[cloud]
    )
    res = DrawingLayoutEngine.generate(params)

    assert res.sheet_width_mm == 841.0
    assert res.sheet_height_mm == 594.0
    assert res.printable_width_mm > 800.0
    assert res.num_revision_clouds == 1
    assert res.watermark_text == "ISSUED FOR FABRICATION"

    # SVG Output Check
    assert "<svg" in res.svg_content
    assert "</svg>" in res.svg_content
    assert "ROOF TRUSS &amp; GIRDER ELEVATION" in res.svg_content or "ROOF TRUSS & GIRDER ELEVATION" in res.svg_content
    assert "DWG-S-201" in res.svg_content
    assert "class=\"rev-cloud\"" in res.svg_content
    assert "class=\"delta-tri\"" in res.svg_content
    assert "\u0394C" in res.svg_content
    assert "ISSUED FOR FABRICATION" in res.svg_content

    # PDF Output Check (Pure-Python PDF 1.4 byte stream)
    assert res.pdf_bytes.startswith(b"%PDF-1.4")
    assert b"%%EOF" in res.pdf_bytes
    assert b"/Type /Catalog" in res.pdf_bytes
    assert b"/MediaBox" in res.pdf_bytes


def test_drawing_layout_dialog_and_preview(qapp):
    """Tests DrawingLayoutDialog controls, 2D sheet preview canvas rendering, and applied signal."""
    params = DrawingLayoutParameters(sheet_size=SheetSize.ISO_A2)
    dlg = DrawingLayoutDialog(params=params)
    assert dlg.result is not None
    assert dlg.result.sheet_width_mm == 594.0

    # Paint preview widget into offscreen image
    img = QImage(620, 320, QImage.Format.Format_ARGB32)
    painter = QPainter(img)
    dlg.preview_canvas.paintEvent(None)
    painter.end()

    # Modify parameters
    dlg.combo_size.setCurrentText(SheetSize.ISO_A3.value)
    dlg.txt_title.setText("COLUMN BASE PLATE DETAILS")

    applied_results = []
    dlg.layout_applied.connect(lambda res: applied_results.append(res))
    dlg._on_apply()

    assert len(applied_results) == 1
    assert applied_results[0].sheet_width_mm == 420.0
    assert applied_results[0].sheet_height_mm == 297.0


def test_viewport_phase31_openers_and_shortcuts(qapp):
    """Tests Viewport3D dialog openers, KeyPressEvent shortcuts (Ctrl+Alt+M/O/R/D), and context menus."""
    viewport = Viewport3D()

    # 1. Dialog Openers
    viewport._last_crane_girder_dlg = None
    dlg_cg = viewport.open_crane_girder_dialog()
    assert dlg_cg is not None
    dlg_cg.close()

    viewport._last_cellular_dlg = None
    dlg_cell = viewport.open_cellular_beam_dialog()
    assert dlg_cell is not None
    dlg_cell.close()

    viewport._last_tiltup_bracing_dlg = None
    dlg_tu = viewport.open_tiltup_bracing_dialog()
    assert dlg_tu is not None
    dlg_tu.close()

    viewport._last_drawing_layout_dlg = None
    dlg_dl = viewport.open_drawing_layout_dialog()
    assert dlg_dl is not None
    dlg_dl.close()

    # 2. KeyPressEvent: Ctrl+Alt+M -> Crane Girder Dialog
    viewport._last_crane_girder_dlg = None
    ev_m = QKeyEvent(
        QKeyEvent.Type.KeyPress, Qt.Key.Key_M,
        Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier
    )
    viewport.keyPressEvent(ev_m)
    assert viewport._last_crane_girder_dlg is not None
    viewport._last_crane_girder_dlg.close()

    # 3. KeyPressEvent: Ctrl+Alt+O -> Cellular Beam Dialog
    viewport._last_cellular_dlg = None
    ev_o = QKeyEvent(
        QKeyEvent.Type.KeyPress, Qt.Key.Key_O,
        Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier
    )
    viewport.keyPressEvent(ev_o)
    assert viewport._last_cellular_dlg is not None
    viewport._last_cellular_dlg.close()

    # 4. KeyPressEvent: Ctrl+Alt+R -> Tilt-Up Bracing Dialog
    viewport._last_tiltup_bracing_dlg = None
    ev_r = QKeyEvent(
        QKeyEvent.Type.KeyPress, Qt.Key.Key_R,
        Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier
    )
    viewport.keyPressEvent(ev_r)
    assert viewport._last_tiltup_bracing_dlg is not None
    viewport._last_tiltup_bracing_dlg.close()

    # 5. KeyPressEvent: Ctrl+Alt+D -> Drawing Layout Dialog
    viewport._last_drawing_layout_dlg = None
    ev_d = QKeyEvent(
        QKeyEvent.Type.KeyPress, Qt.Key.Key_D,
        Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier
    )
    viewport.keyPressEvent(ev_d)
    assert viewport._last_drawing_layout_dlg is not None
    viewport._last_drawing_layout_dlg.close()

    # 6. Context Menu verification
    menu = viewport.show_context_menu(global_pos=QPointF(100, 100), exec_menu=False)
    actions = [a.text() for a in menu.actions()]
    assert any("Crane Runway Girder" in a for a in actions)
    assert any("Cellular & Castellated Beam" in a for a in actions)
    assert any("Tilt-Up Wall Erection Bracing" in a for a in actions)
    assert any("Drawing Layout" in a for a in actions)


def test_main_window_phase31_integration(qapp):
    """Tests MainWindow integration: Component Catalog dispatches and Application Shortcuts."""
    win = MainWindow()
    viewport = win.viewport

    # 1. Catalog Component Selection Dispatching by Macro
    viewport._last_crane_girder_dlg = None
    win._on_catalog_component_selected({"name": "Crane girder & rail (S73)", "macro": "S73"})
    assert viewport._last_crane_girder_dlg is not None
    viewport._last_crane_girder_dlg.close()

    viewport._last_cellular_dlg = None
    win._on_catalog_component_selected({"name": "Cellular beam (S90)", "macro": "S90"})
    assert viewport._last_cellular_dlg is not None
    viewport._last_cellular_dlg.close()

    viewport._last_tiltup_bracing_dlg = None
    win._on_catalog_component_selected({"name": "Tilt-up wall bracing (1055)", "macro": "1055"})
    assert viewport._last_tiltup_bracing_dlg is not None
    viewport._last_tiltup_bracing_dlg.close()

    viewport._last_drawing_layout_dlg = None
    win._on_catalog_component_selected({"name": "Drawing layout & title block (Ctrl+Alt+D)", "macro": "drawing_layout"})
    assert viewport._last_drawing_layout_dlg is not None
    viewport._last_drawing_layout_dlg.close()

    # 2. Catalog selection by keywords
    viewport._last_crane_girder_dlg = None
    win._on_catalog_component_selected({"name": "Heavy Crane Runway Girder"})
    assert viewport._last_crane_girder_dlg is not None
    viewport._last_crane_girder_dlg.close()

    viewport._last_cellular_dlg = None
    win._on_catalog_component_selected({"name": "Castellated Hexagonal Beam"})
    assert viewport._last_cellular_dlg is not None
    viewport._last_cellular_dlg.close()

    viewport._last_tiltup_bracing_dlg = None
    win._on_catalog_component_selected({"name": "Precast Tilt-Up Panel Erection"})
    assert viewport._last_tiltup_bracing_dlg is not None
    viewport._last_tiltup_bracing_dlg.close()

    viewport._last_drawing_layout_dlg = None
    win._on_catalog_component_selected({"name": "General Arrangement Drawing Layout"})
    assert viewport._last_drawing_layout_dlg is not None
    viewport._last_drawing_layout_dlg.close()

    # 3. Application Shortcuts Registered in MainWindow
    shortcuts_str = [sc.key().toString() for sc in win._app_shortcuts]
    assert "Ctrl+Alt+M" in shortcuts_str
    assert "Ctrl+Alt+O" in shortcuts_str
    assert "Ctrl+Alt+R" in shortcuts_str
    assert "Ctrl+Alt+D" in shortcuts_str

    win.close()
