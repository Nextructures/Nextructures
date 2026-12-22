"""
test_sprint27_3d_icons.py

Unit test suite for High-Fidelity 3D Isometric CAD Vector Icon Suite in NexTructures.
Verifies all 3D procedural drawing functions, resolution-independent scaling,
and key lookup mappings across all ribbon, side strip, and snap switch tools.
"""

import sys
import pytest
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QIcon, QPixmap

from gui.ribbon_icons import RibbonIconPainter
from gui.right_side_strip import RightSideIconStrip
from gui.selection_snap_toolbar import TeklaBottomBar

app = QApplication.instance() or QApplication(sys.argv)


def test_ribbon_3d_icon_painter_drawing_methods():
    """Verify all 3D procedural icon drawing methods return valid non-empty QIcons."""
    drawing_methods = [
        # Steel
        RibbonIconPainter.draw_column_icon,
        RibbonIconPainter.draw_beam_icon,
        RibbonIconPainter.draw_polybeam_icon,
        RibbonIconPainter.draw_curved_beam_icon,
        RibbonIconPainter.draw_plate_icon,
        RibbonIconPainter.draw_bolt_icon,
        RibbonIconPainter.draw_weld_icon,
        RibbonIconPainter.draw_connections_icon,
        RibbonIconPainter.draw_plugins_icon,
        RibbonIconPainter.draw_transform_icon,
        # Concrete
        RibbonIconPainter.draw_footing_icon,
        RibbonIconPainter.draw_strip_footing_icon,
        RibbonIconPainter.draw_slab_icon,
        RibbonIconPainter.draw_wall_icon,
        # Rebar
        RibbonIconPainter.draw_rebar_crossing_icon,
        RibbonIconPainter.draw_rebar_longitudinal_icon,
        RibbonIconPainter.draw_rebar_by_face_icon,
        RibbonIconPainter.draw_rebar_by_guidelines_icon,
        RibbonIconPainter.draw_rebar_group_icon,
        RibbonIconPainter.draw_rebar_single_icon,
        RibbonIconPainter.draw_rebar_mesh_icon,
        RibbonIconPainter.draw_rebar_strand_icon,
        RibbonIconPainter.draw_rebar_coupler_icon,
        RibbonIconPainter.draw_rebar_anchor_icon,
        # Edit
        RibbonIconPainter.draw_measure_icon,
        RibbonIconPainter.draw_polygon_cut_icon,
        RibbonIconPainter.draw_grid_icon,
        RibbonIconPainter.draw_ref_model_icon,
        # Manage
        RibbonIconPainter.draw_organizer_icon,
        RibbonIconPainter.draw_phase_icon,
        RibbonIconPainter.draw_clash_check_icon,
        RibbonIconPainter.draw_bom_report_icon,
        RibbonIconPainter.draw_dstv_nc_icon,
        # Drawings & Reports
        RibbonIconPainter.draw_shop_canvas_icon,
        RibbonIconPainter.draw_grid_views_icon,
        RibbonIconPainter.draw_tile_views_icon,
        RibbonIconPainter.draw_drawing_list_icon,
        RibbonIconPainter.draw_drawing_editor_icon,
        RibbonIconPainter.draw_ga_pdf_icon,
        RibbonIconPainter.draw_reports_icon,
        # View Controls
        RibbonIconPainter.draw_view_list_icon,
        RibbonIconPainter.draw_new_view_icon,
        RibbonIconPainter.draw_clip_plane_icon,
        RibbonIconPainter.draw_work_area_icon,
        RibbonIconPainter.draw_redraw_icon,
        RibbonIconPainter.draw_work_plane_icon,
        RibbonIconPainter.draw_rendering_icon,
        RibbonIconPainter.draw_visualize_icon,
        RibbonIconPainter.draw_switch_to_3d_icon,
        RibbonIconPainter.draw_doc_manager_icon,
        RibbonIconPainter.draw_numbering_icon,
        # Analysis & Design
        RibbonIconPainter.draw_fea_analysis_icon,
        RibbonIconPainter.draw_design_check_icon,
        RibbonIconPainter.draw_code_compliance_icon,
        RibbonIconPainter.draw_load_comb_icon,
        # Right Side Strip
        RibbonIconPainter.draw_help_icon,
        RibbonIconPainter.draw_properties_icon,
        RibbonIconPainter.draw_components_catalog_icon,
        RibbonIconPainter.draw_model_tree_icon,
        RibbonIconPainter.draw_trimble_connect_icon,
        RibbonIconPainter.draw_point_clouds_icon,
        # Bottom Selection & Snap
        RibbonIconPainter.draw_sel_components_icon,
        RibbonIconPainter.draw_sel_assemblies_icon,
        RibbonIconPainter.draw_sel_main_parts_icon,
        RibbonIconPainter.draw_sel_secondary_parts_icon,
        RibbonIconPainter.draw_snap_ortho_icon,
        RibbonIconPainter.draw_snap_grid_icon,
        RibbonIconPainter.draw_snap_endpoint_icon,
        RibbonIconPainter.draw_snap_midpoint_icon,
        RibbonIconPainter.draw_snap_intersection_icon,
        RibbonIconPainter.draw_snap_perpendicular_icon,
        RibbonIconPainter.draw_snap_extension_icon,
        RibbonIconPainter.draw_snap_geometry_icon,
    ]

    for method in drawing_methods:
        icon = method()
        assert isinstance(icon, QIcon)
        assert not icon.isNull(), f"Icon from {method.__name__} must not be null."
        pixmap = icon.pixmap(32, 32)
        assert not pixmap.isNull(), f"Pixmap from {method.__name__} must not be null."
        assert pixmap.width() == 32
        assert pixmap.height() == 32


def test_ribbon_3d_icon_lookup_mapper():
    """Verify get_icon accurately resolves queries across all tool types."""
    test_queries = [
        "Column", "Steel Column", "Beam", "Polybeam", "Curved Arc Beam", "Plate",
        "Bolt", "Weld", "Connections", "Plugins", "Move/Copy",
        "Foundation", "Pad Footing", "Strip Footing", "Slab", "Wall",
        "Crossing", "Longitudinal", "By face", "By guidelines", "Bar group",
        "Single bar", "Mesh", "Strand", "Coupler", "Anchor",
        "Measure", "Cut/Fit", "Grid", "Ref Model",
        "Organizer", "Phases", "Clash Check", "BOM Report", "DSTV NC",
        "Shop Canvas", "Grid Views", "Tile Views", "Dwg List", "Dwg Editor", "GA PDF", "Reports",
        "View list", "New view", "Clip plane", "Work area", "Redraw", "Work plane",
        "Rendering", "Visualize", "Switch to 3D", "Document manager", "Perform numbering",
        "FEA Analysis", "Design Check", "Code Compliance", "Load Combinations",
        "HELP", "PROPERTIES", "REF_MODELS", "APPLICATIONS", "MODEL_TREE", "CONNECT", "POINT_CLOUDS",
        "Select components", "Select assemblies", "Select main parts", "Select secondary parts",
        "Ortho (F8)", "Snap to lines/points", "Snap to endpoints", "Snap to midpoints",
        "Snap to intersections", "Snap to perpendicular points", "Snap to extension lines", "Snap to geometry lines"
    ]

    for q in test_queries:
        icon = RibbonIconPainter.get_icon(q)
        assert isinstance(icon, QIcon)
        assert not icon.isNull(), f"get_icon('{q}') must return a non-null QIcon."


def test_right_side_strip_3d_icons():
    """Verify RightSideIconStrip buttons have non-null 3D QIcons."""
    strip = RightSideIconStrip()
    for pid, btn in strip.buttons.items():
        assert not btn.icon().isNull(), f"Side strip button [{pid}] must have a 3D icon."
        assert btn.iconSize().width() >= 20
    strip.close()


def test_bottom_bar_3d_icons():
    """Verify TeklaBottomBar selection and snap buttons have non-null 3D QIcons."""
    bar = TeklaBottomBar()
    toggle_buttons = [
        bar.sel_components, bar.sel_assemblies, bar.sel_main_parts,
        bar.sel_sec_parts, bar.sel_ref_models,
        bar.snap_ortho, bar.snap_grid, bar.snap_endpoint,
        bar.snap_midpoint, bar.snap_intersect, bar.snap_perp,
        bar.snap_ext, bar.snap_geom
    ]
    for btn in toggle_buttons:
        assert not btn.icon().isNull(), f"Bottom bar toggle [{btn.toolTip()}] must have a 3D icon."
        assert btn.iconSize().width() >= 16
    bar.close()
