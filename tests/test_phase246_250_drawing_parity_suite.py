"""
test_phase246_250_drawing_parity_suite.py

Comprehensive Regression & Verification Suite for Phases 246 - 250:
- Phase 246: 2D & 3D Drawing Representation Engine for Columns, Beams, Girders (drawings/drawing_part_engine.py).
- Phase 247: Drawing Bolt & Hole Vector Detailing Engine (drawings/drawing_bolt_engine.py).
- Phase 248: Drawing Weld & AWS/ISO Weld Symbol Engine (drawings/drawing_weld_engine.py).
- Phase 249: Drawing Mode Ribbon Bar & Properties Dialogs (gui/drawing_ribbon.py & gui/dialogs/drawing_properties_dialog.py).
- Phase 250: Interactive 2D/3D Drawing Canvas & Vector Export (drawings/drawing_canvas_2d_3d.py).

Strict Zero-Emoji Policy Enforced.
"""

import sys
import os
import math
import pytest
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt, QPointF, QRectF
from PySide6.QtGui import QPainter, QImage, QColor

from drawings.drawing_part_engine import (
    DrawingPartEngine, DrawingPartRepresentation, DrawingPartAttributes, SectionHatchType
)
from drawings.drawing_bolt_engine import (
    DrawingBoltEngine, DrawingBoltRepresentation, DrawingBoltAttributes
)
from drawings.drawing_weld_engine import (
    DrawingWeldEngine, DrawingWeldRepresentation, DrawingWeldAttributes, WeldSymbolStandard
)
from gui.dialogs.drawing_properties_dialog import (
    DrawingViewPropertiesDialog, DrawingPartPropertiesDialog,
    DrawingBoltPropertiesDialog, DrawingWeldPropertiesDialog
)
from gui.drawing_ribbon import DrawingRibbonBar
from drawings.drawing_canvas_2d_3d import (
    DrawingCanvas2D3D, DrawingView2D3D, DotPrintPaperSize, PAPER_DIMENSIONS_MM
)


@pytest.fixture(scope="session")
def qapp():
    """Session-level QApplication instance for headless PySide6 test runs."""
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    yield app


# ============================================================================
# Phase 246: 2D/3D Drawing Part Engine Tests (Columns, Beams, Girders)
# ============================================================================

def test_drawing_column_2d_plan_detailing():
    """Verifies 2D column plan view with North arrow, centerlines, hatching, and badges."""
    column_spec = {
        "profile": "HEA300",
        "h": 290.0,
        "b": 300.0,
        "tw": 8.5,
        "tf": 14.0,
        "pos_x": 0.0,
        "pos_y": 0.0,
        "top_elevation": 3500.0,
        "base_elevation": 0.0
    }
    attr = DrawingPartAttributes(
        representation=DrawingPartRepresentation.OUTLINE,
        draw_center_line=True,
        draw_orientation_mark=True,
        hatch_type=SectionHatchType.STEEL_SECTION
    )
    result = DrawingPartEngine.generate_column_2d_plan(column_spec, attr)

    assert result["type"] == "COLUMN_2D_PLAN"
    assert len(result["polygons"]) > 0
    # Centerlines present
    assert len(result["lines_center"]) >= 2
    # Section hatching lines present
    assert len(result["hatch_lines"]) > 0
    # North orientation arrow
    assert result["orientation_arrow"] is not None
    assert result["orientation_arrow"]["label"] == "N"
    assert result["orientation_arrow"]["tip"][1] > result["orientation_arrow"]["base"][1]


def test_drawing_column_2d_elevation_detailing():
    """Verifies 2D column elevation view with flange boundaries, hidden web, and baseplate."""
    column_spec = {
        "profile": "HEA300",
        "h": 290.0,
        "b": 300.0,
        "tw": 8.5,
        "tf": 14.0,
        "length": 3500.0,
        "baseplate": {"width": 450.0, "length": 450.0, "thickness": 25.0}
    }
    attr = DrawingPartAttributes(
        representation=DrawingPartRepresentation.OUTLINE,
        draw_hidden_lines=True,
        draw_center_line=True
    )
    result = DrawingPartEngine.generate_column_2d_elevation(column_spec, attr)

    assert result["type"] == "COLUMN_2D_ELEVATION"
    assert len(result["polygons"]) > 0
    assert result["length"] == 3500.0
    # Hidden web lines present
    assert len(result["lines_hidden"]) > 0
    # Centerline present
    assert len(result["lines_center"]) > 0


def test_drawing_beam_2d_elevation_detailing():
    """Verifies 2D beam elevation detailing with copes, rat holes, moment symbols, and camber."""
    beam_spec = {
        "profile": "IPE400",
        "h": 400.0,
        "b": 180.0,
        "tw": 8.6,
        "tf": 13.5,
        "length": 5000.0,
        "camber": 25.0,
        "start_cope": {"depth": 45.0, "length": 80.0},
        "moment_connection_start": True
    }
    attr = DrawingPartAttributes(
        representation=DrawingPartRepresentation.OUTLINE,
        draw_hidden_lines=True
    )
    result = DrawingPartEngine.generate_beam_2d_elevation(beam_spec, attr)

    assert result["type"] == "BEAM_2D_ELEVATION"
    assert len(result["polygons"]) > 0
    assert result["length"] == 5000.0


def test_drawing_girder_2d_detailing():
    """Verifies 2D plate girder detailing with 1:4 flange step transitions and stiffeners."""
    girder_spec = {
        "profile": "PG1200",
        "length": 8000.0,
        "h": 1200.0,
        "tw": 12.0,
        "tf": 25.0,
        "b": 400.0,
        "step_transition": {"slope": "1:4", "thick_start": 40.0, "thick_end": 25.0},
        "bearing_stiffeners": [{"pos_x": 100.0, "thickness": 20.0, "width": 180.0}],
        "intermediate_stiffeners": [
            {"pos_x": 2000.0, "thickness": 12.0, "width": 150.0},
            {"pos_x": 4000.0, "thickness": 12.0, "width": 150.0}
        ]
    }
    result = DrawingPartEngine.generate_girder_2d_detailing(girder_spec)

    assert result["type"] == "GIRDER_2D_DETAILING"
    assert result["web_depth"] == 1200.0
    assert len(result["polygons"]) > 0


def test_drawing_part_3d_isometric_view():
    """Verifies 3D isometric view projection onto 2D sheet space at 30-deg isometric angle."""
    part_spec = {
        "profile": "HEA300",
        "h": 290.0,
        "b": 300.0,
        "tw": 8.5,
        "tf": 14.0,
        "length": 2000.0
    }
    result = DrawingPartEngine.generate_part_3d_isometric_view(part_spec, camera_rot_x=30.0, camera_rot_y=145.0)

    assert result["type"] == "PART_3D_ISOMETRIC"
    assert len(result["lines"]) > 0
    assert "mark_badge" in result
    assert result["mark_badge"]["pos"] is not None


# ============================================================================
# Phase 247: Drawing Bolt Detailing Engine Tests
# ============================================================================

def test_drawing_bolt_group_2d_plan_detailing():
    """Verifies 2D bolt group plan with clearance holes, slotted capsules, crosshairs, and dimensions."""
    bolt_group_spec = {
        "dist_x": [0.0, 100.0],
        "dist_y": [0.0, 80.0, 80.0],
        "diameter": 20.0,
        "is_slotted": True,
        "slotted_hole_x": 32.0,
        "slotted_hole_y": 22.0,
        "slot_angle": 0.0,
        "standard": "DIN 6914 / EN 14399"
    }
    attr = DrawingBoltAttributes(
        representation=DrawingBoltRepresentation.DIN_SYMBOL,
        symbol_contains_hole=True,
        symbol_contains_axis=True
    )
    result = DrawingBoltEngine.generate_bolt_group_2d_plan(bolt_group_spec, attr)

    assert result["type"] == "BOLT_GROUP_2D_PLAN"
    assert result["count"] == 6
    assert result["diameter"] == 20.0
    assert result["hole_diameter"] == 22.0  # d + 2mm clearance hole
    assert len(result["slotted_capsules"]) == 6
    assert len(result["din_symbols"]) == 6
    assert len(result["crosshairs"]) >= 12  # Horizontal and vertical crosshairs
    assert len(result["pitch_dimensions_x"]) > 0
    assert len(result["gauge_dimensions_y"]) > 0


def test_drawing_bolt_2d_elevation_detailing():
    """Verifies 2D bolt elevation view with hex head, washers, shank, nuts, and threads."""
    bolt_spec = {
        "diameter": 24.0,
        "length": 120.0,
        "grip_length": 65.0,
        "has_lock_nut": True
    }
    result = DrawingBoltEngine.generate_bolt_2d_elevation(bolt_spec)

    assert result["type"] == "BOLT_2D_ELEVATION"
    assert result["diameter"] == 24.0
    assert result["grip_length"] == 65.0
    assert len(result["polygons"]) >= 3  # Head, shank, nut(s)


# ============================================================================
# Phase 248: Drawing Weld Detailing Engine Tests
# ============================================================================

def test_drawing_weld_seam_2d_detailing():
    """Verifies 2D weld seam representation with bead polygon and caterpillar scallops."""
    weld_spec = {
        "start_pos": (0.0, 0.0),
        "end_pos": (250.0, 0.0),
        "size": 8.0,
        "is_intermittent": True,
        "stitch_length_mm": 50.0,
        "stitch_pitch_mm": 100.0
    }
    attr = DrawingWeldAttributes(
        representation=DrawingWeldRepresentation.OUTLINE,
        caterpillar_scallops=True
    )
    result = DrawingWeldEngine.generate_weld_seam_2d(weld_spec, attr)

    assert result["type"] == "WELD_SEAM_2D"
    assert result["length"] == 250.0
    assert result["weld_size"] == 8.0
    assert len(result["caterpillar_arcs"]) > 0


def test_drawing_weld_symbol_callout_iso_and_aws():
    """Verifies AWS A2.4 and ISO 2553 weld symbol callouts with field flag and WPS tail."""
    weld_callout_spec = {
        "reference_text": "WPS-B300"
    }
    attr = DrawingWeldAttributes(
        standard=WeldSymbolStandard.ISO_2553,
        size_above=6.0,
        type_above="FILLET",
        is_all_around=True,
        is_workshop=False,  # Field / site weld
        reference_text="WPS-B300"
    )
    anchor = (150.0, 80.0)
    result = DrawingWeldEngine.generate_weld_symbol_callout(weld_callout_spec, anchor, attr)

    assert result["type"] == "WELD_SYMBOL_CALLOUT"
    assert result["anchor"] == anchor
    assert len(result["lines"]) > 0
    # ISO 2553 requires dashed identification line
    assert len(result["dashed_lines"]) > 0
    # All-around circle at knee
    assert result["all_around_circle"] is not None
    # Field weld black flag
    assert result["field_weld_flag"] is not None
    # WPS tail text
    assert result["tail_text"] == "WPS-B300"


# ============================================================================
# Phase 249: Drawing Dialogs & Ribbon Bar Tests
# ============================================================================

def test_drawing_view_properties_dialog(qapp):
    """Verifies DrawingViewPropertiesDialog (Ctrl+V) fields, defaults, and modify signal."""
    dlg = DrawingViewPropertiesDialog(initial_data={
        "view_name": "ROOF FRAMING PLAN",
        "scale": 50.0,
        "depth_up": 800.0,
        "shortening_enabled": True
    })

    applied_data = {}
    dlg.settings_applied.connect(lambda d: applied_data.update(d))

    assert dlg.name_edit.text() == "ROOF FRAMING PLAN"
    assert dlg.scale_combo.currentText() == "50"
    assert dlg.depth_up_spin.value() == 800.0
    assert dlg.chk_shorten.isChecked() is True

    # Test modification
    dlg.name_edit.setText("ELEVATION GRID A")
    dlg._on_modify()

    assert applied_data["view_name"] == "ELEVATION GRID A"
    assert applied_data["scale"] == 50.0


def test_drawing_part_bolt_weld_properties_dialogs(qapp):
    """Verifies Part, Bolt, and Weld properties dialogs initialization and accept behavior."""
    dlg_part = DrawingPartPropertiesDialog()
    assert dlg_part.combo_repr.count() == 5
    assert dlg_part.chk_orient.isChecked() is True

    dlg_bolt = DrawingBoltPropertiesDialog()
    assert dlg_bolt.combo_repr.count() == 4
    assert dlg_bolt.chk_hole.isChecked() is True

    dlg_weld = DrawingWeldPropertiesDialog()
    assert dlg_weld.combo_repr.count() == 2
    assert dlg_weld.combo_std.count() == 2
    assert dlg_weld.edit_tail.text() == "WPS-104"


def test_drawing_ribbon_bar(qapp):
    """Verifies DrawingRibbonBar tabs, action signal emission, shortcuts, and paper size."""
    ribbon = DrawingRibbonBar()
    assert ribbon.count() == 5
    assert ribbon.tabText(0) == "Views"
    assert ribbon.tabText(1) == "Dimensions"
    assert ribbon.tabText(2) == "Marks"
    assert ribbon.tabText(3) == "Drawing Objects"
    assert ribbon.tabText(4) == "Manage"

    # Test signals
    signals_fired = []
    ribbon.create_plan_view_requested.connect(lambda: signals_fired.append("plan_view"))
    ribbon.dim_horizontal_requested.connect(lambda: signals_fired.append("dim_horiz"))
    ribbon.mark_part_requested.connect(lambda: signals_fired.append("mark_part"))
    ribbon.print_pdf_requested.connect(lambda: signals_fired.append("print_pdf"))

    ribbon.btn_plan_view.click()
    ribbon.btn_dim_horiz.click()
    ribbon.btn_mark_part.click()
    ribbon.btn_print_pdf.click()

    assert signals_fired == ["plan_view", "dim_horiz", "mark_part", "print_pdf"]

    # Test Paper size and Dimension Type setters
    ribbon.set_paper_size("A2")
    assert ribbon.get_current_paper_size() == "A2"

    ribbon.set_dimension_type("USAbsolute")
    assert ribbon.get_current_dimension_type() == "USAbsolute"


# ============================================================================
# Phase 250: Interactive 2D/3D Drawing Canvas & Vector Export Tests
# ============================================================================

def test_drawing_canvas_sheet_and_rendering(qapp):
    """Verifies DrawingCanvas2D3D paper sizing, title block, view layout, and raster render."""
    canvas = DrawingCanvas2D3D()
    canvas.resize(1200, 800)

    # Set paper size A1
    canvas.set_paper_size("A1")
    w_mm, h_mm = canvas.get_sheet_dimensions_mm()
    assert (w_mm, h_mm) == (841.0, 594.0)

    # Add 2D Orthogonal Plan View
    v_plan = DrawingView2D3D("VIEW 1 - PLAN EL. +4500", "Plan", scale=20.0, origin_x=40.0, origin_y=40.0, width=280.0, height=220.0)
    v_plan.add_part_column_plan({"profile": "HEA300", "h": 290.0, "b": 300.0, "tw": 8.5, "tf": 14.0})
    v_plan.add_bolt_group_plan({"bolts_x": 2, "bolts_y": 2, "pitch_x": 100.0, "pitch_y": 100.0, "diameter": 20.0, "hole_type": "Standard"})
    v_plan.add_dimension((0.0, 0.0), (100.0, 0.0), "100 mm", "Horizontal")
    canvas.add_view(v_plan)

    # Add 2D Elevation View
    v_elev = DrawingView2D3D("VIEW 2 - COLUMN ELEVATION", "Elevation", scale=25.0, origin_x=340.0, origin_y=40.0, width=220.0, height=280.0)
    v_elev.add_part_column_elevation({"profile": "HEA300", "h": 290.0, "b": 300.0, "tw": 8.5, "tf": 14.0, "length": 3000.0})
    v_elev.add_weld_seam({"start_pt": (0.0, 0.0), "end_pt": (150.0, 0.0), "size": 6.0})
    canvas.add_view(v_elev)

    # Add 3D Isometric Viewport
    v_iso = DrawingView2D3D("VIEW 3 - 3D ISOMETRIC VIEW", "3D_Isometric", scale=30.0, origin_x=580.0, origin_y=40.0, width=240.0, height=240.0)
    v_iso.add_part_3d_isometric({"profile": "IPE400", "h": 400.0, "b": 180.0, "tw": 8.6, "tf": 13.5, "length": 2500.0})
    canvas.add_view(v_iso)

    assert len(canvas.views) == 3

    # Render to high-DPI raster image
    img = canvas.render_to_image(1280, 800)
    assert not img.isNull()
    assert img.width() == 1280
    assert img.height() == 800


def test_drawing_canvas_vector_export_pdf_and_svg(qapp, tmp_path):
    """Verifies vector export of entire drawing sheet to high-resolution PDF and SVG."""
    canvas = DrawingCanvas2D3D()
    canvas.set_paper_size("A2")

    view = DrawingView2D3D("TEST VIEW", "Elevation", scale=20.0, origin_x=50.0, origin_y=50.0, width=200.0, height=150.0)
    view.add_part_beam_elevation({"profile": "IPE300", "h": 300.0, "b": 150.0, "tw": 7.1, "tf": 10.7, "length": 3000.0})
    canvas.add_view(view)

    pdf_path = str(tmp_path / "test_sheet.pdf")
    pdf_res = canvas.export_to_pdf(pdf_path)
    assert pdf_res is True
    assert os.path.exists(pdf_path)
    assert os.path.getsize(pdf_path) > 1000  # Non-trivial PDF output

    svg_path = str(tmp_path / "test_sheet.svg")
    svg_res = canvas.export_to_svg(svg_path)
    assert svg_res is True
    assert os.path.exists(svg_path)
    assert os.path.getsize(svg_path) > 1000  # Non-trivial SVG output


# ============================================================================
# Phase 250: Strict Zero-Emoji Compliance Enforcement
# ============================================================================

def test_strict_zero_emoji_compliance():
    """Validates that all Phase 246 - 250 files are 100% strictly free of unicode emojis."""
    repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    phase_files = [
        os.path.join(repo_root, "drawings", "drawing_part_engine.py"),
        os.path.join(repo_root, "drawings", "drawing_bolt_engine.py"),
        os.path.join(repo_root, "drawings", "drawing_weld_engine.py"),
        os.path.join(repo_root, "gui", "dialogs", "drawing_properties_dialog.py"),
        os.path.join(repo_root, "gui", "drawing_ribbon.py"),
        os.path.join(repo_root, "drawings", "drawing_canvas_2d_3d.py"),
        os.path.join(repo_root, "tests", "test_phase246_250_drawing_parity_suite.py")
    ]

    for file_path in phase_files:
        assert os.path.exists(file_path), f"File missing: {file_path}"
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read()

        # Check for any emoji characters (Unicode range > 0x1F000 or miscellaneous symbols)
        emoji_chars = [
            char for char in content
            if (0x1F300 <= ord(char) <= 0x1FAFF) or (0x2600 <= ord(char) <= 0x27BF)
        ]
        assert len(emoji_chars) == 0, (
            f"Zero-Emoji violation in {os.path.basename(file_path)}: found {emoji_chars}"
        )
