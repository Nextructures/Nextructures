"""
tests/test_viewport_phase32.py

Comprehensive Automated Test Suite for Phase 32:
1. Parametric PEB Tapered Frame & Portal Rafter Detailing Engine (Tekla Macro S53 / S40 / Ctrl+Alt+Y)
2. Cold-Formed Steel Z & C Purlin and Cleat Connection Engine (Tekla Component 1 / 102 / Ctrl+Alt+J)
3. Corrugated Metal Roof & Wall Cladding / Sandwich Decking Panelizer (Tekla Component 57 / S91 / Ctrl+Alt+N)
4. Automated Multi-View GA Drawing Generation & Dimensioning Engine (Tekla GA Parity / Ctrl+Alt+G)
5. GUI Dialogs, Live 2D CAD Preview Widgets, Vector PDF/SVG Exports, Shortcuts & Catalog Integration
"""

import sys
import os
import math
import pytest

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt, QPointF
from PySide6.QtGui import QImage, QPainter, QKeyEvent

from core.connection_solver import TeklaComponentType
from core.peb_tapered_frame import (
    PEBFrameType, BaseFixityType, PEBFrameParameters,
    PEBFrameDesignReport, PEBFrameEngine
)
from gui.dialogs.peb_frame_dialog import (
    PEBFrameDialog, PEBFramePreviewWidget
)
from core.purlin_system import (
    PurlinProfileType, PurlinLapType, CleatType, COLD_FORMED_CATALOG,
    PurlinSystemParameters, PurlinSystemDesignReport, PurlinSystemEngine
)
from gui.dialogs.purlin_system_dialog import (
    PurlinSystemDialog, PurlinPreviewWidget
)
from core.cladding_engine import (
    CladdingProfileType, CladdingApplication, FastenerFixingMethod,
    CladdingCutout, CladdingParameters, CladdingBOMReport, CladdingEngine
)
from gui.dialogs.cladding_dialog import (
    CladdingDialog, CladdingPreviewWidget
)
from core.drawing_layout_engine import (
    SheetSize, DrawingWatermark, TitleBlockData
)
from core.drawing_multiview_engine import (
    ViewType, DrawingView, MultiViewDrawingEngine
)
from gui.dialogs.multiview_drawing_dialog import (
    MultiViewDrawingDialog, MultiViewDrawingWidget
)
from gui.viewport_3d import Viewport3D
from gui.main_window import MainWindow


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if not app:
        app = QApplication(sys.argv)
    return app


def test_peb_tapered_frame_geometry_and_inertia():
    """Verifies Component S53 PEB Tapered Frame geometry, non-prismatic column & rafter volumes."""
    assert TeklaComponentType.PEB_PORTAL_FRAME_S53 == 53

    params = PEBFrameParameters(
        span_mm=24000.0,
        eaves_height_mm=6500.0,
        roof_pitch_deg=5.71,
        bay_spacing_mm=6000.0,
        col_base_depth_mm=380.0,
        col_knee_depth_mm=780.0,
        rafter_haunch_depth_mm=850.0,
        rafter_mid_depth_mm=460.0,
        rafter_apex_depth_mm=400.0,
        haunch_length_mm=3000.0
    )

    report = PEBFrameEngine.calculate_design(params)
    assert isinstance(report, PEBFrameDesignReport)

    # Geometry verification
    assert report.ridge_height_mm > params.eaves_height_mm
    expected_ridge = 6500.0 + 12000.0 * math.tan(math.radians(5.71))
    assert abs(report.ridge_height_mm - expected_ridge) < 2.0
    assert report.rafter_slope_length_mm > 12000.0

    # Non-prismatic self-weight
    assert report.total_frame_weight_kg > 1500.0
    assert report.column_weight_kg > 0.0
    assert report.rafter_weight_kg > 0.0
    assert report.haunch_weight_kg > 0.0


def test_peb_knee_and_apex_connections():
    """Verifies haunch knee moment connection, apex splice plate, and AISC/MBMA stress ratios."""
    params = PEBFrameParameters(
        span_mm=24000.0,
        eaves_height_mm=6500.0,
        roof_pitch_deg=5.71,
        knee_bolt_rows=7,
        knee_bolt_grade="M24 Gr 10.9",
        knee_plate_thk_mm=25.0,
        apex_bolt_rows=4,
        apex_plate_thk_mm=20.0
    )

    report = PEBFrameEngine.calculate_design(params)

    # Moments & Capacities
    assert report.knee_moment_kn_m > 0.0
    assert report.apex_moment_kn_m > 0.0
    assert report.knee_capacity_kn_m > report.knee_moment_kn_m
    assert report.knee_moment_ratio < 1.0

    # Bolt tension & shear
    assert report.bolt_applied_tension_kn > 0.0
    assert report.bolt_tension_capacity_kn > report.bolt_applied_tension_kn
    assert report.bolt_tension_ratio < 1.0
    assert report.web_shear_ratio < 1.0

    # Deflections
    assert report.vertical_deflection_ok is True
    assert report.vertical_deflection_mid_mm < report.vertical_deflection_limit_mm
    assert report.eaves_drift_ok is True
    assert report.is_overall_ok is True
    assert "ADEQUATE" in report.status_summary

    # Scene elements
    elements = PEBFrameEngine.generate_scene_elements(params)
    assert len(elements) >= 12
    part_names = [e["part"] for e in elements]
    assert "LEFT_COLUMN_WEB" in part_names
    assert "RIGHT_COLUMN_WEB" in part_names
    assert "LEFT_HAUNCH_WEB" in part_names
    assert "LEFT_KNEE_ENDPLATE" in part_names
    assert "APEX_SPLICE_PLATE" in part_names
    assert "LEFT_BASE_PLATE" in part_names


def test_purlin_system_catalog_and_continuous_lapping():
    """Verifies Component 102 cold-formed Z & C catalog, continuous overlap, and moment reduction."""
    assert TeklaComponentType.PURLIN_CLEAT_SYSTEM_102 == 102

    # Catalog verification
    assert "Z20020" in COLD_FORMED_CATALOG
    assert "C20020" in COLD_FORMED_CATALOG
    z_spec = COLD_FORMED_CATALOG["Z20020"]
    assert z_spec.depth_mm == 200.0
    assert z_spec.flange_top_mm != z_spec.flange_bottom_mm  # Asymmetric for nesting
    assert z_spec.thickness_mm == 2.0
    assert z_spec.wx_cm3 > 30.0

    params = PurlinSystemParameters(
        profile_name="Z20020",
        lap_type=PurlinLapType.CONTINUOUS_LAPPED,
        bay_spacing_mm=6000.0,
        roof_slope_deg=5.71,
        purlin_spacing_mm=1400.0,
        slope_length_mm=12050.0,
        lap_length_mm=600.0
    )

    report = PurlinSystemEngine.calculate_design(params)
    assert isinstance(report, PurlinSystemDesignReport)

    assert report.purlin_count_per_slope >= 9
    assert report.total_purlin_length_m > 100.0
    assert report.total_purlin_weight_kg > 500.0

    # Bending moment distribution for continuous lapped
    assert report.max_moment_span_kn_m > 0.0
    assert report.max_moment_support_kn_m > 0.0
    # Lap zone double-section capacity
    assert report.bending_capacity_lap_kn_m > report.bending_capacity_span_kn_m
    assert report.bending_util_span < 1.0
    assert report.bending_util_lap < 1.0
    assert report.deflection_ok is True


def test_purlin_cleats_and_sag_rods():
    """Verifies purlin angle cleats, slotted expansion holes, and anti-sag rod tension checks."""
    params = PurlinSystemParameters(
        cleat_profile="L100x75x8",
        cleat_length_mm=150.0,
        slotted_hole_length_mm=24.0,
        slotted_hole_width_mm=14.0,
        has_anti_sag_rods=True,
        sag_rod_dia_mm=12.0,
        has_fly_bracing=True
    )

    report = PurlinSystemEngine.calculate_design(params)

    # Anti-sag check
    assert report.down_slope_gravity_kn_m > 0.0
    assert report.sag_rod_tension_kn > 0.0
    assert report.sag_rod_capacity_kn > report.sag_rod_tension_kn
    assert report.sag_rod_util < 1.0

    # Detailing primitives
    elements = PurlinSystemEngine.generate_scene_elements(params)
    assert len(elements) > 20
    types = set(e["type"] for e in elements)
    assert "COLD_FORMED_PROFILE" in types
    assert "NESTED_LAP_JOINT" in types
    assert "ANGLE_CLEAT" in types
    assert "TENSION_SAG_ROD" in types
    assert "FLY_BRACE_STRUT" in types


def test_cladding_engine_panel_tiling_and_cutouts():
    """Verifies Component S91 metal cladding panel layout, edge cut panels, and cutout deductions."""
    assert TeklaComponentType.CLADDING_PANEL_S91 == 91

    params = CladdingParameters(
        building_length_mm=30000.0,
        slope_length_mm=12050.0,
        sheet_cover_width_mm=1000.0,
        cutouts=[
            CladdingCutout("Skylight 1", 6000.0, 3000.0, 1000.0, 4000.0, is_skylight=True),
            CladdingCutout("Smoke Vent", 12000.0, 7000.0, 1200.0, 1500.0, is_skylight=False)
        ]
    )

    report = CladdingEngine.calculate_layout(params)
    assert isinstance(report, CladdingBOMReport)

    assert report.num_full_width_panels == 30
    assert report.total_panels_per_tier == 30
    assert report.gross_envelope_area_m2 > 350.0
    assert report.skylight_area_m2 == 4.0
    assert report.cutout_opening_area_m2 == 1.8
    assert report.net_steel_sheeting_area_m2 < report.gross_envelope_area_m2
    assert report.daylight_percentage > 0.0


def test_cladding_fasteners_and_flashing_takeoff():
    """Verifies self-drilling screw count, side stitching, and flashings linear meters."""
    params = CladdingParameters(
        building_length_mm=24000.0,
        slope_length_mm=10000.0,
        profile_type=CladdingProfileType.INSULATED_SANDWICH_PANEL,
        sandwich_core_thk_mm=80.0
    )

    report = CladdingEngine.calculate_layout(params)

    assert report.primary_screws_count > 0
    assert report.side_lap_stitch_screws_count > 0
    assert report.total_fasteners_count == (report.primary_screws_count + report.side_lap_stitch_screws_count)

    # Flashings
    assert report.eaves_drip_flashing_m == 24.0
    assert report.ridge_capping_m == 24.0
    assert report.barge_board_rake_m > 0.0
    assert report.total_flashings_m > 60.0

    # Thermal U-value for 80mm sandwich panel
    assert report.thermal_u_value_w_m2k < 0.35

    elements = CladdingEngine.generate_scene_elements(params)
    assert len(elements) > 20
    types = set(e["type"] for e in elements)
    assert "CLADDING_PANEL" in types
    assert "SEAM_STITCH_LINE" in types
    assert "FLASHING_STRIP" in types


def test_multiview_drawing_generation():
    """Verifies 4 orthographic views generation, dimension chains, datum markers, and part marks."""
    params = PEBFrameParameters(span_mm=24000.0, eaves_height_mm=6500.0)
    title_meta = TitleBlockData(
        project_name="LOGISTICS HUB",
        drawing_title="PORTAL FRAME GA",
        drawing_number="GA-01",
        drawn_by="TEKLA",
        checked_by="QC",
        scale_str="1:100"
    )

    sheet_data = MultiViewDrawingEngine.generate_peb_multiview(
        params=params,
        sheet_size=SheetSize.ISO_A1,
        title_meta=title_meta,
        watermark=DrawingWatermark.ISSUED_FOR_FABRICATION
    )

    assert sheet_data["total_views"] == 4
    views: list[DrawingView] = sheet_data["views"]

    view_types = [v.view_type for v in views]
    assert ViewType.TRANSVERSE_SECTION in view_types
    assert ViewType.PLAN_ROOF in view_types
    assert ViewType.FRONT_ELEVATION in view_types
    assert ViewType.DETAIL_KNEE in view_types

    # Section A-A view checks
    sec_v = next(v for v in views if v.view_type == ViewType.TRANSVERSE_SECTION)
    assert len(sec_v.lines) >= 6
    assert len(sec_v.dimensions) >= 3
    dim_texts = [d.dim_text for d in sec_v.dimensions]
    assert any("CLEAR SPAN" in dt for dt in dim_texts)
    assert len(sec_v.datums) >= 3
    datum_labels = [dt.label for dt in sec_v.datums]
    assert "FINISHED FLOOR" in datum_labels
    assert "EAVES LEVEL" in datum_labels

    # Knee detail view checks
    det_v = next(v for v in views if v.view_type == ViewType.DETAIL_KNEE)
    assert len(det_v.dimensions) >= 1
    assert len(det_v.part_marks) >= 2


def test_multiview_drawing_pdf_svg_export(tmp_path):
    """Verifies pure-Python vector PDF 1.4 and SVG exports of the multi-view drawing sheet."""
    params = PEBFrameParameters()
    sheet_data = MultiViewDrawingEngine.generate_peb_multiview(params=params, sheet_size=SheetSize.ISO_A1)

    # 1. SVG Export
    svg_content = MultiViewDrawingEngine.export_multiview_svg(sheet_data)
    assert "<svg" in svg_content
    assert "</svg>" in svg_content
    assert "SECTION A-A: TYPICAL PORTAL FRAME" in svg_content
    assert "ROOF FRAMING PLAN" in svg_content
    assert "DETAIL 1: KNEE MOMENT CONNECTION" in svg_content
    assert "ISSUED FOR FABRICATION" in svg_content

    # 2. PDF Export
    pdf_path = str(tmp_path / "test_ga_sheet.pdf")
    written_path = MultiViewDrawingEngine.export_multiview_pdf(sheet_data, pdf_path)
    assert os.path.exists(written_path)
    assert os.path.getsize(written_path) > 1000

    with open(written_path, "rb") as f:
        pdf_bytes = f.read()
    assert pdf_bytes.startswith(b"%PDF-1.4")
    assert b"%%EOF" in pdf_bytes


def test_gui_dialogs_and_preview_widgets(qapp):
    """Verifies instantiation and paint rendering of PEB, Purlin, Cladding, and MultiView dialogs."""
    # 1. PEB Frame Dialog & Preview
    peb_dlg = PEBFrameDialog()
    assert "PEB" in peb_dlg.windowTitle()
    peb_img = QImage(600, 300, QImage.Format.Format_ARGB32)
    p1 = QPainter(peb_img)
    peb_dlg.preview_widget.paintEvent(None)
    p1.end()

    applied_payload = {}
    def _on_frame(payload):
        applied_payload.update(payload)
    peb_dlg.frame_applied.connect(_on_frame)
    peb_dlg._on_apply()
    assert applied_payload.get("component_type") == 53

    # 2. Purlin System Dialog & Preview
    purlin_dlg = PurlinSystemDialog()
    assert "Purlin" in purlin_dlg.windowTitle()
    purlin_img = QImage(600, 300, QImage.Format.Format_ARGB32)
    p2 = QPainter(purlin_img)
    purlin_dlg.preview_widget.paintEvent(None)
    p2.end()

    purlin_payload = {}
    def _on_purlin(payload):
        purlin_payload.update(payload)
    purlin_dlg.purlins_applied.connect(_on_purlin)
    purlin_dlg._on_apply()
    assert purlin_payload.get("component_type") == 102

    # 3. Cladding Dialog & Preview
    clad_dlg = CladdingDialog()
    assert "Cladding" in clad_dlg.windowTitle()
    clad_img = QImage(600, 300, QImage.Format.Format_ARGB32)
    p3 = QPainter(clad_img)
    clad_dlg.preview_widget.paintEvent(None)
    p3.end()

    clad_payload = {}
    def _on_clad(payload):
        clad_payload.update(payload)
    clad_dlg.cladding_applied.connect(_on_clad)
    clad_dlg._on_apply()
    assert clad_payload.get("component_type") == 91

    # 4. MultiView Drawing Dialog & Preview
    mv_dlg = MultiViewDrawingDialog()
    assert "Multi-View" in mv_dlg.windowTitle()
    mv_img = QImage(600, 400, QImage.Format.Format_ARGB32)
    p4 = QPainter(mv_img)
    mv_dlg.sheet_widget.paintEvent(None)
    p4.end()


def test_viewport_phase32_shortcuts_and_catalog(qapp):
    """Verifies Viewport3D dialog openers, keyboard shortcuts Ctrl+Alt+Y/J/N/G, and catalog registration."""
    os.environ["PYTEST_CURRENT_TEST"] = "1"
    vp = Viewport3D()

    # Viewport Opener Methods
    dlg_peb = vp.open_peb_frame_dialog({"dx": 24000.0, "dz": 6500.0})
    assert isinstance(dlg_peb, PEBFrameDialog)
    assert dlg_peb.params.span_mm == 24000.0

    dlg_pur = vp.open_purlin_system_dialog({"dx": 6000.0, "dy": 12000.0})
    assert isinstance(dlg_pur, PurlinSystemDialog)
    assert dlg_pur.params.bay_spacing_mm == 6000.0

    dlg_clad = vp.open_cladding_dialog({"dx": 30000.0, "dy": 12000.0})
    assert isinstance(dlg_clad, CladdingDialog)
    assert dlg_clad.params.building_length_mm == 30000.0

    dlg_mv = vp.open_multiview_drawing_dialog()
    assert isinstance(dlg_mv, MultiViewDrawingDialog)

    # Keyboard Shortcut Dispatch in Viewport3D
    # Ctrl+Alt+Y -> open_peb_frame_dialog
    ev_y = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_Y, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier)
    vp.keyPressEvent(ev_y)
    assert hasattr(vp, "_last_peb_frame_dlg")

    # Ctrl+Alt+J -> open_purlin_system_dialog
    ev_j = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_J, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier)
    vp.keyPressEvent(ev_j)
    assert hasattr(vp, "_last_purlin_system_dlg")

    # Ctrl+Alt+N -> open_cladding_dialog
    ev_n = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_N, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier)
    vp.keyPressEvent(ev_n)
    assert hasattr(vp, "_last_cladding_dlg")

    # Ctrl+Alt+G -> open_multiview_drawing_dialog
    ev_g = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_G, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier)
    vp.keyPressEvent(ev_g)
    assert hasattr(vp, "_last_multiview_drawing_dlg")

    # MainWindow Catalog Tree & Macro dispatch verification
    mw = MainWindow()

    # 1. Macro dispatch
    mw.viewport._last_peb_frame_dlg = None
    mw._on_catalog_component_selected({"name": "PEB tapered frame (S53)", "macro": "S53"})
    assert mw.viewport._last_peb_frame_dlg is not None
    mw.viewport._last_peb_frame_dlg.close()

    mw.viewport._last_purlin_system_dlg = None
    mw._on_catalog_component_selected({"name": "Purlin & girt cleat (102)", "macro": "102"})
    assert mw.viewport._last_purlin_system_dlg is not None
    mw.viewport._last_purlin_system_dlg.close()

    mw.viewport._last_cladding_dlg = None
    mw._on_catalog_component_selected({"name": "Roof & wall cladding (S91)", "macro": "S91"})
    assert mw.viewport._last_cladding_dlg is not None
    mw.viewport._last_cladding_dlg.close()

    mw.viewport._last_multiview_drawing_dlg = None
    mw._on_catalog_component_selected({"name": "Multi-view GA drawing generator (Ctrl+Alt+G)", "macro": "multiview"})
    assert mw.viewport._last_multiview_drawing_dlg is not None
    mw.viewport._last_multiview_drawing_dlg.close()

    # 2. Keyword fallback dispatch
    mw.viewport._last_peb_frame_dlg = None
    mw._on_catalog_component_selected({"name": "Tapered Portal Frame"})
    assert mw.viewport._last_peb_frame_dlg is not None
    mw.viewport._last_peb_frame_dlg.close()

    mw.viewport._last_purlin_system_dlg = None
    mw._on_catalog_component_selected({"name": "Cold-Formed Z/C Purlin System"})
    assert mw.viewport._last_purlin_system_dlg is not None
    mw.viewport._last_purlin_system_dlg.close()

    mw.viewport._last_cladding_dlg = None
    mw._on_catalog_component_selected({"name": "Corrugated Metal Sheeting"})
    assert mw.viewport._last_cladding_dlg is not None
    mw.viewport._last_cladding_dlg.close()

    mw.viewport._last_multiview_drawing_dlg = None
    mw._on_catalog_component_selected({"name": "Multi-View GA Drawing"})
    assert mw.viewport._last_multiview_drawing_dlg is not None
    mw.viewport._last_multiview_drawing_dlg.close()

    # 3. Application Shortcuts Registered in MainWindow
    shortcuts_str = [sc.key().toString() for sc in mw._app_shortcuts]
    assert "Ctrl+Alt+Y" in shortcuts_str
    assert "Ctrl+Alt+J" in shortcuts_str
    assert "Ctrl+Alt+N" in shortcuts_str
    assert "Ctrl+Alt+G" in shortcuts_str

    mw.close()
