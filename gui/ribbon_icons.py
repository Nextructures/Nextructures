"""
ribbon_icons.py

High-Fidelity 3D Isometric CAD Vector Icon Suite for NexTructures / OpenBIM.
Renders pixel-perfect, resolution-independent 3D isometric structural engineering
icons using QPainter onto multi-resolution QIcon canvases (64x64 with 2x HiDPI support).
Features authentic directional lighting, specular edge chamfers, metallic gradients,
and ambient occlusion.
"""
from core.paths import ws_path

import os
from typing import Optional, Dict, Callable
from PySide6.QtGui import (
    QIcon, QPixmap, QPainter, QPen, QBrush, QColor, QPolygon, QPolygonF,
    QLinearGradient, QRadialGradient, QFont, QPainterPath, QImage
)
from PySide6.QtCore import Qt, QPoint, QPointF, QRect, QRectF, QSize


class RibbonIconPainter:
    """
    Renders 3D isometric CAD icons for Tekla Structures 2022 ribbon,
    right-side strip, and bottom snap/selection bar.
    Also bridges authentic Tekla Structures 2022 bitmaps from the official installation.
    """
    _cache: Dict[str, QIcon] = {}
    _bitmap_cache: Dict[str, QIcon] = {}

    TEKLA_BITMAPS_DIR: str = os.environ.get("TEKLA_BITMAPS_DIR", str(ws_path(r"2022.0/Bitmaps")))
    USE_AUTHENTIC_BITMAPS: bool = True

    AUTHENTIC_TEKLA_BITMAPS: Dict[str, str] = {
        # Steel Tools
        "column": "mdl_column_big.bmp",
        "steel column": "mdl_column_big.bmp",
        "beam": "mdl_beam_orthog_big.bmp",
        "steel beam": "mdl_beam_orthog_big.bmp",
        "curved beam": "mdl_curved_beam_big.bmp",
        "twin profile": "mdl_diagon_big.bmp",
        "orthogonal beam": "mdl_beam_orthog_big.bmp",
        "plate": "mdl_concrete_slab.bmp",
        "contour plate": "mdl_concrete_slab.bmp",
        "bent plate": "mdl_folded_big.bmp",
        "folded plate": "mdl_folded_big.bmp",

        # Concrete Tools
        "concrete column": "mdl_concrete_column.bmp",
        "concrete beam": "mdl_concrete_beam.bmp",
        "concrete slab": "mdl_concrete_slab.bmp",
        "concrete panel": "mdl_concrete_panel.bmp",
        "concrete wall": "mdl_concrete_panel.bmp",
        "pad footing": "me_Pad_Strip_Footing_Fitting.bmp",
        "strip footing": "me_Pad_Strip_Footing_Fitting.bmp",

        # Fasteners & Welds
        "bolt": "Auto bolt_big.bmp",
        "auto bolt": "Auto bolt_big.bmp",
        "bolt points": "mdl_bolt_points_big.bmp",
        "edit bolt parts": "mdl_edit_bolt_parts_big.bmp",
        "weld": "mdl_welding_big.bmp",
        "polygon weld": "mdl_welding_with_polygon_big.bmp",
        "weld preparation": "mdl_weld_preparation_big.bmp",
        "weld symbol": "gr_weld_sym_big.bmp",

        # Edit / Cuts / Fittings
        "fitting": "mdl_fitting_big.bmp",
        "fit part end": "mdl_fitting_big.bmp",
        "line cut": "mdl_cut_big.bmp",
        "part cut": "mdl_cut_big.bmp",
        "polygon cut": "mdl_cut_big.bmp",
        "chamfer": "mdl_chamfer_big.bmp",
        "split": "mdl_splitted_bolt_24.bmp",
        "combine": "mdl_combine_member_big.bmp",

        # Grids & Construction
        "grid": "mdl_grid_big.bmp",
        "grid points": "mdl_grid_points_big.bmp",
        "radial grid": "et_element_RadialGrid.bmp",
        "construction line": "mdl_construction_line_big.bmp",
        "construction circle": "mdl_construction_circle_big.bmp",

        # View / Navigation
        "view list": "gr_view_from_model_big.bmp",
        "new view": "gr_add_gview_big.bmp",
        "new view (ctrl+0)": "gr_add_gview_big.bmp",
        "fit work area": "mdl_fit_work_area_big.bmp",
        "work area": "mdl_fit_work_area_big.bmp",
        "work area (insert)": "mdl_fit_work_area_big.bmp",
        "create view": "gr_add_gview_big.bmp",
        "part basic view": "mdl_create_part_basic_view_big.bmp",
        "switch to 3d": "mdl_create_part_basic_view_big.bmp",
        "cut view": "mdl_cut_view_big.bmp",
        "clip plane": "mdl_cut_view_big.bmp",
        "clip box": "mdl_cut_view_big.bmp",
        "section cut": "mdl_cut_view_big.bmp",
        "section view mgr": "gr_view_from_model_big.bmp",
        "redraw": "mdl_activ_all_big.bmp",
        "work plane": "mdl_axis_intersection_big.bmp",
        "rendering": "mdl_activ_part_big.bmp",
        "wireframe": "mdl_hidden_lines_24.bmp",
        "dynamic zoom": "mdl_dynamic_zoom_big.bmp",

        # Edit / Cuts / Transforms
        "cut/fit": "mdl_fitting_big.bmp",
        "b-rep cut": "mdl_cut_big.bmp",
        "copy special": "mdl_copy_with_3_points_big.bmp",
        "move special": "mdl_move_with_3_points_big.bmp",
        "move/copy": "mdl_move_with_3_points_big.bmp",

        # Macros & Components
        "applications &\ncomponents": "mdl_autoconnection_dialog_big.bmp",
        "applications & components": "mdl_autoconnection_dialog_big.bmp",
        "connections": "mdl_auto_connection_setup_big.bmp",
        "custom component": "mdl_autoconnection_dialog_big.bmp",

        # Inquire & Quality Control
        "clash check": "mdl_clash_check_24.bmp",
        "inquire": "xs_inquire_welded_parts_all_24.bmp",
        "measure": "xs_detail_66_colmeasures.bmp",
        "bcf issues": "mdl_clash_check_24.bmp",
        "organizer": "mdl_display_select_filter_big.bmp",
        "phases": "mdl_lotting_24.bmp",
        "weld qa & ndt": "gr_weld_sym_big.bmp",

        # Drawings & Output
        "document manager": "mdl_GA_drawing_big.bmp",
        "create ga drawing": "mdl_GA_drawing_big.bmp",
        "create fabrication drawing": "mdl_assembly_drawing_big.bmp",
        "reports": "mdl_display_selected_object_dialog_big.bmp",
        "bom report": "mdl_display_selected_object_dialog_big.bmp",

        # Numbering
        "perform numbering": "mdl_unnumber_selected_big.bmp",
        "numbering settings": "mdl_unnumber_selected_24.bmp",
        "advanced series": "mdl_unnumber_selected_parts_big.bmp",
        "numbering series": "mdl_unnumber_selected_parts_big.bmp",

        # Rebar & Precast
        "bar group": "et_element_RebarGroupDimension.bmp",
        "rebar coupler": "et_element_RebarCoupler.bmp",
        "rebar coupler (79)": "et_element_RebarCoupler.bmp",
        "coupler": "et_element_RebarCoupler.bmp",
        "foundation": "me_Pad_Strip_Footing_Fitting.bmp",
        "slab/wall": "mdl_concrete_slab.bmp",
        "embed plate": "SF_BasePlate.bmp",
        "tilt-up bracing (1055)": "brace_bolts.bmp",
        "leveling screws": "sel_screws_big.bmp",
        "lifting anchors": "cs_j29_anc_select.bmp",

        # Cloud & Sharing
        "sharing": "mdl_copy_from_model_24.bmp",
        "read in": "mdl_activ_draw_big.bmp",
        "write out": "mdl_activ_draw_big.bmp",

        # Analysis & Design
        "analytical model": "and_display_analysis_results_for_selected.bmp",
        "fea & solve": "and_display_analysis_results_for_selected.bmp",
        "combinations": "mdl_combine_member_big.bmp",
        "loads & cases": "sel_loads_big.bmp",

        # Selection Switches
        "sel_components": "sel_components_big.bmp",
        "sel_parts": "sel_parts_big.bmp",
        "sel_cuts": "sel_cuts_big.bmp",
        "sel_rebars": "sel_rebars_big.bmp",
        "sel_points": "sel_points_big.bmp",
        "sel_construction_lines": "sel_construction_lines_big.bmp",
        "sel_screws": "sel_screws_big.bmp",
        "sel_single_screws": "sel_single_screws_big.bmp",
        "sel_joints": "sel_joints_big.bmp",
        "sel_loads": "sel_loads_big.bmp",
        "sel_views": "sel_views.bmp",

        # Snapping Switches
        "snap_center": "snap_center_big.bmp",
        "snap_end": "snap_end_big.bmp",
        "snap_mid": "snap_mid_big.bmp",
        "snap_intersection": "snap_intersection_big.bmp",
        "snap_perpendicular": "snap_perpendicular_big.bmp",
        "snap_near": "snap_near_big.bmp",
        "snap_points": "snap_points_big.bmp",
        "snap_geometry": "snap_geometry_big.bmp",
        "snap_reference": "snap_reference_big.bmp",
        "snap_free": "snap_free_big.bmp",

        # Drawings & Reports
        "ga drawing": "mdl_GA_drawing_big.bmp",
        "assembly drawing": "mdl_assembly_drawing_big.bmp",
        "multi drawing": "mdl_multi_drawing_big.bmp",

        # Help & Inquire
        "help": "mdl_help_contents_big.bmp",
    }

    # --- Authentic Tekla 3D Palette ---
    STEEL_LIGHT = QColor("#60a5fa")      # Specular top highlight
    STEEL_TOP = QColor("#3b82f6")        # Light steel blue
    STEEL_WEB = QColor("#1d4ed8")        # Medium steel blue
    STEEL_BOT = QColor("#1e3a8a")        # Dark steel blue
    STEEL_DEEP = QColor("#0f172a")       # Recessed / border
    STEEL_BORDER = QColor("#0f172a")     # Crisp outline

    CONC_LIGHT = QColor("#bbf7d0")       # Light concrete top highlight
    CONC_TOP = QColor("#86efac")         # Light concrete green
    CONC_SIDE = QColor("#22c55e")        # Medium concrete green
    CONC_FRONT = QColor("#15803d")       # Dark concrete green
    CONC_BORDER = QColor("#14532d")

    REBAR_ORANGE = QColor("#f97316")
    REBAR_DARK = QColor("#c2410c")
    REBAR_HIGHLIGHT = QColor("#fdba74")

    PLATE_LIGHT = QColor("#fef08a")
    PLATE_TOP = QColor("#facc15")        # Gold/yellow plate
    PLATE_SIDE = QColor("#eab308")
    PLATE_FRONT = QColor("#ca8a04")
    PLATE_DARK = QColor("#854d0e")

    CUT_RED = QColor("#ef4444")
    CUT_RED_DARK = QColor("#991b1b")
    CUT_RED_LIGHT = QColor("#fca5a5")

    DIM_CYAN = QColor("#06b6d4")
    DIM_CYAN_DARK = QColor("#0e7490")
    DIM_CYAN_LIGHT = QColor("#67e8f9")

    METAL_LIGHT = QColor("#f8fafc")
    METAL_MID = QColor("#94a3b8")
    METAL_DARK = QColor("#475569")
    METAL_DEEP = QColor("#1e293b")

    GOLD_LIGHT = QColor("#fef9c3")
    GOLD_MID = QColor("#eab308")
    GOLD_DARK = QColor("#a16207")

    @classmethod
    def _create_icon(cls, paint_func: Callable[[QPainter, int, int], None]) -> QIcon:
        """
        Renders the icon function into a multi-resolution QIcon
        containing both a standard 32x32 pixmap and a 64x64 HiDPI pixmap.
        """
        icon = QIcon()

        # 1. High-resolution 64x64 pixmap
        pixmap64 = QPixmap(64, 64)
        pixmap64.fill(Qt.transparent)
        p64 = QPainter(pixmap64)
        p64.setRenderHint(QPainter.Antialiasing)
        p64.setRenderHint(QPainter.SmoothPixmapTransform)
        p64.setRenderHint(QPainter.TextAntialiasing)
        paint_func(p64, 64, 64)
        p64.end()
        pixmap64.setDevicePixelRatio(2.0)
        icon.addPixmap(pixmap64)

        # 2. Standard resolution 32x32 pixmap
        pixmap32 = QPixmap(32, 32)
        pixmap32.fill(Qt.transparent)
        p32 = QPainter(pixmap32)
        p32.setRenderHint(QPainter.Antialiasing)
        p32.setRenderHint(QPainter.SmoothPixmapTransform)
        p32.setRenderHint(QPainter.TextAntialiasing)
        p32.scale(0.5, 0.5)
        paint_func(p32, 64, 64)
        p32.end()
        icon.addPixmap(pixmap32)

        return icon

    # =========================================================================
    # 3D SHADING HELPERS
    # =========================================================================

    @staticmethod
    def _draw_drop_shadow(p: QPainter, cx: float, cy: float, rx: float, ry: float):
        """Draws a soft ambient occlusion drop shadow under 3D parts."""
        p.save()
        grad = QRadialGradient(cx, cy, max(rx, ry))
        grad.setColorAt(0.0, QColor(0, 0, 0, 70))
        grad.setColorAt(0.7, QColor(0, 0, 0, 30))
        grad.setColorAt(1.0, QColor(0, 0, 0, 0))
        p.setPen(Qt.NoPen)
        p.setBrush(QBrush(grad))
        p.drawEllipse(QPointF(cx, cy), rx, ry)
        p.restore()

    @staticmethod
    def _draw_specular_edge(p: QPainter, p1: QPointF, p2: QPointF, width: float = 1.2, alpha: int = 180):
        """Draws a crisp specular highlight chamfer line on illuminated 3D edges."""
        p.save()
        p.setPen(QPen(QColor(255, 255, 255, alpha), width, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(p1, p2)
        p.restore()

    # =========================================================================
    # 1. STEEL GROUP
    # =========================================================================

    @classmethod
    def draw_column_icon(cls) -> QIcon:
        """3D Isometric I-Column with realistic flanges, web, baseplate, and specular highlights."""
        def paint(p: QPainter, w: int, h: int):
            cls._draw_drop_shadow(p, 32, 58, 22, 5)

            # Base Plate
            base_top = QPolygon([QPoint(16, 48), QPoint(48, 48), QPoint(40, 56), QPoint(8, 56)])
            base_front = QPolygon([QPoint(8, 56), QPoint(40, 56), QPoint(40, 60), QPoint(8, 60)])
            p.setPen(QPen(cls.STEEL_BORDER, 1))
            g_base = QLinearGradient(16, 48, 40, 56)
            g_base.setColorAt(0, QColor("#64748b"))
            g_base.setColorAt(1, QColor("#334155"))
            p.setBrush(QBrush(g_base))
            p.drawPolygon(base_top)
            p.setBrush(QBrush(QColor("#1e293b")))
            p.drawPolygon(base_front)

            # Left Flange (Front face)
            l_flange = QPolygon([QPoint(18, 12), QPoint(26, 16), QPoint(26, 52), QPoint(18, 48)])
            g_left = QLinearGradient(18, 12, 26, 52)
            g_left.setColorAt(0, cls.STEEL_TOP)
            g_left.setColorAt(1, cls.STEEL_WEB)
            p.setBrush(QBrush(g_left))
            p.drawPolygon(l_flange)

            # Central Web (Recessed)
            web = QPolygon([QPoint(26, 16), QPoint(38, 20), QPoint(38, 54), QPoint(26, 52)])
            g_web = QLinearGradient(26, 16, 38, 54)
            g_web.setColorAt(0, cls.STEEL_WEB)
            g_web.setColorAt(1, cls.STEEL_BOT)
            p.setBrush(QBrush(g_web))
            p.drawPolygon(web)

            # Right Flange (Side face in shadow)
            r_flange = QPolygon([QPoint(38, 20), QPoint(46, 16), QPoint(46, 52), QPoint(38, 54)])
            g_right = QLinearGradient(38, 20, 46, 52)
            g_right.setColorAt(0, cls.STEEL_WEB)
            g_right.setColorAt(1, cls.STEEL_DEEP)
            p.setBrush(QBrush(g_right))
            p.drawPolygon(r_flange)

            # Top Flange Horizontal Cap (Isometric Top)
            top_cap = QPolygon([
                QPoint(32, 6), QPoint(46, 16), QPoint(38, 20),
                QPoint(26, 16), QPoint(18, 12), QPoint(26, 8)
            ])
            g_top = QLinearGradient(18, 6, 46, 20)
            g_top.setColorAt(0, cls.STEEL_LIGHT)
            g_top.setColorAt(0.5, cls.STEEL_TOP)
            g_top.setColorAt(1, cls.STEEL_WEB)
            p.setBrush(QBrush(g_top))
            p.drawPolygon(top_cap)

            # Specular Chamfer
            cls._draw_specular_edge(p, QPointF(18, 12), QPointF(26, 16), 1.5, 200)
            cls._draw_specular_edge(p, QPointF(26, 16), QPointF(38, 20), 1.2, 140)

        return cls._create_icon(paint)

    @classmethod
    def draw_beam_icon(cls) -> QIcon:
        """3D Isometric Horizontal I-Beam with depth and flange shading."""
        def paint(p: QPainter, w: int, h: int):
            cls._draw_drop_shadow(p, 34, 54, 26, 6)

            # Front I-Profile Section
            end_top = QPolygon([QPoint(6, 22), QPoint(18, 26), QPoint(18, 30), QPoint(6, 26)])
            end_web = QPolygon([QPoint(10, 30), QPoint(14, 31), QPoint(14, 45), QPoint(10, 44)])
            end_bot = QPolygon([QPoint(6, 44), QPoint(18, 48), QPoint(18, 52), QPoint(6, 48)])

            p.setPen(QPen(cls.STEEL_BORDER, 1))

            # Top Flange Surface (spanning into distance)
            top_surf = QPolygon([QPoint(6, 22), QPoint(44, 10), QPoint(56, 14), QPoint(18, 26)])
            g_top = QLinearGradient(6, 22, 56, 14)
            g_top.setColorAt(0, cls.STEEL_LIGHT)
            g_top.setColorAt(0.4, cls.STEEL_TOP)
            g_top.setColorAt(1, cls.STEEL_WEB)
            p.setBrush(QBrush(g_top))
            p.drawPolygon(top_surf)

            # Web Surface
            web_surf = QPolygon([QPoint(14, 31), QPoint(52, 19), QPoint(52, 33), QPoint(14, 45)])
            g_web = QLinearGradient(14, 31, 52, 33)
            g_web.setColorAt(0, cls.STEEL_WEB)
            g_web.setColorAt(1, cls.STEEL_BOT)
            p.setBrush(QBrush(g_web))
            p.drawPolygon(web_surf)

            # Bottom Flange Side
            bot_surf = QPolygon([QPoint(18, 48), QPoint(56, 36), QPoint(56, 40), QPoint(18, 52)])
            g_bot = QLinearGradient(18, 48, 56, 40)
            g_bot.setColorAt(0, cls.STEEL_BOT)
            g_bot.setColorAt(1, cls.STEEL_DEEP)
            p.setBrush(QBrush(g_bot))
            p.drawPolygon(bot_surf)

            # Front Profile Ends
            p.setBrush(QBrush(cls.STEEL_WEB))
            p.drawPolygon(end_top)
            p.drawPolygon(end_web)
            p.drawPolygon(end_bot)

            # Specular Highlights
            cls._draw_specular_edge(p, QPointF(6, 22), QPointF(44, 10), 1.5, 220)
            cls._draw_specular_edge(p, QPointF(6, 22), QPointF(18, 26), 1.2, 180)

        return cls._create_icon(paint)

    @classmethod
    def draw_polybeam_icon(cls) -> QIcon:
        """3D Isometric Cranked Multi-Point Polybeam."""
        def paint(p: QPainter, w: int, h: int):
            cls._draw_drop_shadow(p, 32, 54, 26, 6)
            p.setPen(QPen(cls.STEEL_BORDER, 1))

            # Segment 1 (flat bottom)
            p1 = QPolygon([QPoint(6, 44), QPoint(22, 30), QPoint(28, 34), QPoint(12, 48)])
            g1 = QLinearGradient(6, 44, 28, 34)
            g1.setColorAt(0, cls.STEEL_LIGHT)
            g1.setColorAt(1, cls.STEEL_WEB)
            p.setBrush(QBrush(g1))
            p.drawPolygon(p1)

            # Segment 2 (cranking up)
            p2 = QPolygon([QPoint(22, 30), QPoint(40, 16), QPoint(46, 20), QPoint(28, 34)])
            g2 = QLinearGradient(22, 30, 46, 20)
            g2.setColorAt(0, cls.STEEL_TOP)
            g2.setColorAt(1, cls.STEEL_BOT)
            p.setBrush(QBrush(g2))
            p.drawPolygon(p2)

            # Segment 3 (cranking flat top)
            p3 = QPolygon([QPoint(40, 16), QPoint(58, 20), QPoint(58, 26), QPoint(46, 20)])
            g3 = QLinearGradient(40, 16, 58, 26)
            g3.setColorAt(0, cls.STEEL_LIGHT)
            g3.setColorAt(1, cls.STEEL_TOP)
            p.setBrush(QBrush(g3))
            p.drawPolygon(p3)

            # Thickness sides
            s1 = QPolygon([QPoint(6, 44), QPoint(12, 48), QPoint(12, 54), QPoint(6, 50)])
            p.setBrush(QBrush(cls.STEEL_DEEP))
            p.drawPolygon(s1)

            # Specular edge
            cls._draw_specular_edge(p, QPointF(6, 44), QPointF(22, 30), 1.5, 200)
            cls._draw_specular_edge(p, QPointF(22, 30), QPointF(40, 16), 1.5, 220)

        return cls._create_icon(paint)

    @classmethod
    def draw_curved_beam_icon(cls) -> QIcon:
        """3D Isometric Curved Arc Beam."""
        def paint(p: QPainter, w: int, h: int):
            cls._draw_drop_shadow(p, 32, 52, 24, 6)
            p.setPen(QPen(cls.STEEL_BORDER, 1))

            path_top = QPainterPath()
            path_top.arcMoveTo(QRectF(8, 12, 48, 36), 30)
            path_top.arcTo(QRectF(8, 12, 48, 36), 30, 120)
            path_top.lineTo(26, 24)
            path_top.arcTo(QRectF(16, 20, 32, 24), 150, -120)
            path_top.closeSubpath()

            g = QLinearGradient(8, 12, 56, 48)
            g.setColorAt(0, cls.STEEL_LIGHT)
            g.setColorAt(0.5, cls.STEEL_TOP)
            g.setColorAt(1, cls.STEEL_BOT)
            p.setBrush(QBrush(g))
            p.drawPath(path_top)

            # 3D Depth front rim
            front_rim = QPolygon([QPoint(10, 30), QPoint(16, 30), QPoint(16, 40), QPoint(10, 40)])
            p.setBrush(QBrush(cls.STEEL_DEEP))
            p.drawPolygon(front_rim)

            cls._draw_specular_edge(p, QPointF(14, 18), QPointF(48, 18), 1.5, 180)

        return cls._create_icon(paint)

    @classmethod
    def draw_plate_icon(cls) -> QIcon:
        """3D Isometric Steel Plate with thickness and 4 corner bolt holes."""
        def paint(p: QPainter, w: int, h: int):
            cls._draw_drop_shadow(p, 32, 52, 24, 6)

            # Top Surface
            top = QPolygon([QPoint(12, 16), QPoint(48, 10), QPoint(54, 36), QPoint(18, 42)])
            p.setPen(QPen(cls.PLATE_DARK, 1))
            g_top = QLinearGradient(12, 16, 54, 36)
            g_top.setColorAt(0, cls.PLATE_LIGHT)
            g_top.setColorAt(0.4, cls.PLATE_TOP)
            g_top.setColorAt(1, cls.PLATE_SIDE)
            p.setBrush(QBrush(g_top))
            p.drawPolygon(top)

            # Front Thickness
            front = QPolygon([QPoint(18, 42), QPoint(54, 36), QPoint(54, 46), QPoint(18, 52)])
            g_front = QLinearGradient(18, 42, 54, 46)
            g_front.setColorAt(0, cls.PLATE_FRONT)
            g_front.setColorAt(1, cls.PLATE_DARK)
            p.setBrush(QBrush(g_front))
            p.drawPolygon(front)

            # Left Side Thickness
            side = QPolygon([QPoint(12, 16), QPoint(18, 42), QPoint(18, 52), QPoint(12, 26)])
            p.setBrush(QBrush(cls.PLATE_SIDE))
            p.drawPolygon(side)

            # 4 Bolt Holes with depth
            p.setPen(Qt.NoPen)
            for bx, by in [(20, 22), (42, 18), (24, 36), (46, 32)]:
                p.setBrush(QBrush(QColor("#451a03")))
                p.drawEllipse(QPointF(bx, by), 4.5, 3.0)
                p.setBrush(QBrush(QColor("#78350f")))
                p.drawEllipse(QPointF(bx, by - 0.5), 3.5, 2.0)

            # Specular edge chamfer
            cls._draw_specular_edge(p, QPointF(12, 16), QPointF(48, 10), 1.5, 220)
            cls._draw_specular_edge(p, QPointF(12, 16), QPointF(18, 42), 1.2, 180)

        return cls._create_icon(paint)

    @classmethod
    def draw_bolt_icon(cls) -> QIcon:
        """3D Hexagonal Bolt with washer and threaded shank."""
        def paint(p: QPainter, w: int, h: int):
            cls._draw_drop_shadow(p, 32, 58, 14, 4)

            # Cylindrical Threaded Shank
            p.setPen(QPen(cls.METAL_DARK, 1))
            g_shank = QLinearGradient(26, 26, 38, 26)
            g_shank.setColorAt(0, cls.METAL_MID)
            g_shank.setColorAt(0.3, cls.METAL_LIGHT)
            g_shank.setColorAt(1, cls.METAL_DARK)
            p.setBrush(QBrush(g_shank))
            p.drawRect(26, 26, 12, 26)

            # Thread grooves
            p.setPen(QPen(cls.METAL_DARK, 1.2))
            for y in range(30, 52, 4):
                p.drawLine(26, y, 38, y + 2)

            # Circular Washer
            p.setPen(QPen(cls.METAL_DEEP, 1))
            g_washer = QLinearGradient(16, 22, 48, 22)
            g_washer.setColorAt(0, cls.METAL_MID)
            g_washer.setColorAt(0.5, cls.METAL_LIGHT)
            g_washer.setColorAt(1, cls.METAL_DARK)
            p.setBrush(QBrush(g_washer))
            p.drawEllipse(QPointF(32, 24), 16, 6)

            # 3D Hex Bolt Head
            head_top = QPolygon([
                QPoint(32, 6), QPoint(44, 11), QPoint(39, 18),
                QPoint(25, 18), QPoint(20, 11)
            ])
            g_head = QLinearGradient(20, 6, 44, 18)
            g_head.setColorAt(0, cls.PLATE_LIGHT)
            g_head.setColorAt(0.5, cls.PLATE_TOP)
            g_head.setColorAt(1, cls.PLATE_SIDE)
            p.setBrush(QBrush(g_head))
            p.drawPolygon(head_top)

            head_front = QPolygon([
                QPoint(20, 11), QPoint(25, 18), QPoint(39, 18),
                QPoint(44, 11), QPoint(44, 19), QPoint(32, 24), QPoint(20, 19)
            ])
            p.setBrush(QBrush(cls.PLATE_FRONT))
            p.drawPolygon(head_front)

            cls._draw_specular_edge(p, QPointF(20, 11), QPointF(32, 6), 1.5, 220)

        return cls._create_icon(paint)

    @classmethod
    def draw_weld_icon(cls) -> QIcon:
        """3D Red Fillet Weld Joint Symbol."""
        def paint(p: QPainter, w: int, h: int):
            cls._draw_drop_shadow(p, 32, 54, 24, 5)

            # Base steel plates
            p.setPen(QPen(cls.STEEL_BORDER, 1))
            g_plate = QLinearGradient(8, 36, 56, 36)
            g_plate.setColorAt(0, cls.METAL_LIGHT)
            g_plate.setColorAt(1, cls.METAL_MID)
            p.setBrush(QBrush(g_plate))
            p.drawRect(8, 36, 48, 16)

            # Vertical plate
            p.drawRect(24, 8, 16, 28)

            # Red 3D Fillet Weld Beads (Triangular ripples)
            p.setPen(QPen(cls.CUT_RED_DARK, 1))
            g_weld = QLinearGradient(14, 26, 24, 36)
            g_weld.setColorAt(0, cls.CUT_RED_LIGHT)
            g_weld.setColorAt(0.5, cls.CUT_RED)
            g_weld.setColorAt(1, cls.CUT_RED_DARK)
            p.setBrush(QBrush(g_weld))

            weld1 = QPolygon([QPoint(24, 26), QPoint(24, 36), QPoint(14, 36)])
            weld2 = QPolygon([QPoint(40, 26), QPoint(40, 36), QPoint(50, 36)])
            p.drawPolygon(weld1)
            p.drawPolygon(weld2)

            # Weld ripple rings
            p.setPen(QPen(QColor(255, 255, 255, 160), 1))
            p.drawArc(QRect(16, 28, 12, 12), 180 * 16, 90 * 16)
            p.drawArc(QRect(36, 28, 12, 12), 270 * 16, 90 * 16)

        return cls._create_icon(paint)

    @classmethod
    def draw_connections_icon(cls) -> QIcon:
        """3D Parametric Connection Macro (Baseplate with gusset and anchor bolts)."""
        def paint(p: QPainter, w: int, h: int):
            cls._draw_drop_shadow(p, 32, 56, 26, 5)
            p.setPen(QPen(cls.STEEL_BORDER, 1))

            # Baseplate
            p.setBrush(QBrush(cls.PLATE_TOP))
            base = QPolygon([QPoint(10, 42), QPoint(46, 36), QPoint(54, 48), QPoint(18, 54)])
            p.drawPolygon(base)
            p.setBrush(QBrush(cls.PLATE_FRONT))
            front = QPolygon([QPoint(18, 54), QPoint(54, 48), QPoint(54, 54), QPoint(18, 60)])
            p.drawPolygon(front)

            # Vertical Column stub
            p.setBrush(QBrush(cls.STEEL_WEB))
            col = QPolygon([QPoint(24, 20), QPoint(40, 20), QPoint(40, 44), QPoint(24, 44)])
            p.drawPolygon(col)

            # Gusset stiffener triangular plate
            p.setBrush(QBrush(cls.PLATE_SIDE))
            gusset = QPolygon([QPoint(16, 46), QPoint(24, 28), QPoint(24, 46)])
            p.drawPolygon(gusset)

            # Bolt heads on plate
            p.setBrush(QBrush(cls.METAL_LIGHT))
            p.drawEllipse(QPointF(14, 46), 2.5, 1.8)
            p.drawEllipse(QPointF(48, 41), 2.5, 1.8)

            cls._draw_specular_edge(p, QPointF(16, 46), QPointF(24, 28), 1.5, 200)

        return cls._create_icon(paint)

    @classmethod
    def draw_plugins_icon(cls) -> QIcon:
        """3D CAD Plugin Puzzle / Extension Connector."""
        def paint(p: QPainter, w: int, h: int):
            cls._draw_drop_shadow(p, 32, 54, 20, 5)
            p.setPen(QPen(cls.STEEL_BORDER, 1))

            top = QPolygon([
                QPoint(20, 14), QPoint(38, 8), QPoint(42, 14), QPoint(46, 11),
                QPoint(50, 16), QPoint(46, 19), QPoint(54, 26), QPoint(36, 32),
                QPoint(20, 14)
            ])
            g = QLinearGradient(20, 14, 54, 26)
            g.setColorAt(0, QColor("#38bdf8"))
            g.setColorAt(1, QColor("#0284c7"))
            p.setBrush(QBrush(g))
            p.drawPolygon(top)

            front = QPolygon([QPoint(20, 14), QPoint(36, 32), QPoint(36, 48), QPoint(20, 30)])
            p.setBrush(QBrush(QColor("#0369a1")))
            p.drawPolygon(front)

            side = QPolygon([QPoint(36, 32), QPoint(54, 26), QPoint(54, 42), QPoint(36, 48)])
            p.setBrush(QBrush(QColor("#075985")))
            p.drawPolygon(side)

            cls._draw_specular_edge(p, QPointF(20, 14), QPointF(38, 8), 1.5, 220)

        return cls._create_icon(paint)

    @classmethod
    def draw_transform_icon(cls) -> QIcon:
        """3D Move / Copy Transformation Triad."""
        def paint(p: QPainter, w: int, h: int):
            cls._draw_drop_shadow(p, 32, 54, 18, 4)

            p.setPen(Qt.NoPen)
            p.setBrush(QBrush(cls.METAL_LIGHT))
            p.drawEllipse(QPointF(24, 38), 5, 5)

            # X Axis (Red)
            p.setPen(QPen(QColor("#ef4444"), 3, Qt.SolidLine, Qt.RoundCap))
            p.drawLine(24, 38, 52, 44)
            p.setBrush(QBrush(QColor("#dc2626")))
            p.drawPolygon(QPolygon([QPoint(52, 44), QPoint(44, 40), QPoint(46, 48)]))

            # Y Axis (Green)
            p.setPen(QPen(QColor("#22c55e"), 3, Qt.SolidLine, Qt.RoundCap))
            p.drawLine(24, 38, 44, 20)
            p.setBrush(QBrush(QColor("#16a34a")))
            p.drawPolygon(QPolygon([QPoint(44, 20), QPoint(36, 22), QPoint(42, 28)]))

            # Z Axis (Blue - Vertical)
            p.setPen(QPen(QColor("#3b82f6"), 3, Qt.SolidLine, Qt.RoundCap))
            p.drawLine(24, 38, 24, 10)
            p.setBrush(QBrush(QColor("#2563eb")))
            p.drawPolygon(QPolygon([QPoint(24, 10), QPoint(20, 18), QPoint(28, 18)]))

        return cls._create_icon(paint)

    @classmethod
    def draw_offshore_icon(cls) -> QIcon:
        """3D Offshore Jacket Leg & Tubular Bracing with Subsea Waterline."""
        def paint(p: QPainter, w: int, h: int):
            cls._draw_drop_shadow(p, 32, 54, 20, 5)
            p.setPen(QPen(cls.STEEL_BORDER, 1.2))

            # Left battered jacket leg (Yellow marine coating)
            leg_l = QPolygon([QPoint(16, 50), QPoint(22, 50), QPoint(28, 12), QPoint(23, 12)])
            g_leg = QLinearGradient(16, 12, 28, 50)
            g_leg.setColorAt(0, QColor("#fbbf24"))
            g_leg.setColorAt(1, QColor("#d97706"))
            p.setBrush(QBrush(g_leg))
            p.drawPolygon(leg_l)

            # Right battered jacket leg
            leg_r = QPolygon([QPoint(48, 50), QPoint(42, 50), QPoint(36, 12), QPoint(41, 12)])
            p.drawPolygon(leg_r)

            # Diagonal K-braces
            p.setPen(QPen(QColor("#0284c7"), 2.2, Qt.SolidLine, Qt.RoundCap))
            p.drawLine(20, 48, 32, 30)
            p.drawLine(44, 48, 32, 30)
            p.drawLine(25, 14, 32, 30)
            p.drawLine(39, 14, 32, 30)

            # Subsea water surface line
            p.setPen(QPen(QColor("#38bdf8"), 2.0))
            p.drawLine(10, 38, 54, 38)

            cls._draw_specular_edge(p, QPointF(23, 12), QPointF(16, 50), 1.2, 200)

        return cls._create_icon(paint)

    @classmethod
    def draw_vessels_icon(cls) -> QIcon:
        """3D Spherical & Cylindrical Storage Vessel / Tank."""
        def paint(p: QPainter, w: int, h: int):
            cls._draw_drop_shadow(p, 32, 54, 20, 5)

            # Tank cylinder body
            g_cyl = QLinearGradient(16, 22, 48, 22)
            g_cyl.setColorAt(0, QColor("#38bdf8"))
            g_cyl.setColorAt(0.5, QColor("#f0f9ff"))
            g_cyl.setColorAt(1, QColor("#0284c7"))

            p.setPen(QPen(cls.STEEL_BORDER, 1.2))
            p.setBrush(QBrush(g_cyl))
            p.drawRect(QRect(18, 22, 28, 26))

            # Bottom dish head
            p.drawPie(QRect(18, 36, 28, 22), 180 * 16, 180 * 16)

            # Top domed head
            g_top = QLinearGradient(18, 12, 46, 24)
            g_top.setColorAt(0, QColor("#7dd3fc"))
            g_top.setColorAt(1, QColor("#0369a1"))
            p.setBrush(QBrush(g_top))
            p.drawEllipse(QPointF(32, 22), 14, 8)

            # Stiffener weld ring
            p.setPen(QPen(QColor("#e0f2fe"), 1.2, Qt.DashLine))
            p.drawLine(18, 34, 46, 34)

            cls._draw_specular_edge(p, QPointF(22, 22), QPointF(22, 48), 1.5, 220)

        return cls._create_icon(paint)

    @classmethod
    def draw_bridges_icon(cls) -> QIcon:
        """3D Cable-Stayed & Truss Bridge Pylon with Deck Girder."""
        def paint(p: QPainter, w: int, h: int):
            cls._draw_drop_shadow(p, 32, 54, 22, 5)

            # Central Pylon Tower (Diamond A-frame)
            p.setPen(QPen(cls.STEEL_BORDER, 1.2))
            g_pyl = QLinearGradient(28, 8, 36, 50)
            g_pyl.setColorAt(0, QColor("#60a5fa"))
            g_pyl.setColorAt(1, QColor("#1e3a8a"))
            p.setBrush(QBrush(g_pyl))

            pylon = QPolygon([QPoint(32, 8), QPoint(36, 10), QPoint(38, 50), QPoint(26, 50), QPoint(28, 10)])
            p.drawPolygon(pylon)

            # Horizontal Bridge Deck Box Girder
            p.setBrush(QBrush(QColor("#475569")))
            p.drawRect(QRect(10, 36, 44, 6))

            # Stay Cables (High tensile steel cables)
            p.setPen(QPen(QColor("#38bdf8"), 1.2))
            for x_deck in (14, 20, 44, 50):
                p.drawLine(32, 14, x_deck, 36)

            cls._draw_specular_edge(p, QPointF(10, 36), QPointF(54, 36), 1.2, 220)

        return cls._create_icon(paint)

    @classmethod
    def draw_industrial_icon(cls) -> QIcon:
        """3D Industrial PEB Portal Frame & Conveyor Gantry."""
        def paint(p: QPainter, w: int, h: int):
            cls._draw_drop_shadow(p, 32, 54, 20, 5)

            # Portal Frame Rafters & Columns
            p.setPen(QPen(cls.STEEL_BORDER, 1.2))
            g_peb = QLinearGradient(14, 16, 50, 48)
            g_peb.setColorAt(0, QColor("#f97316"))
            g_peb.setColorAt(1, QColor("#c2410c"))
            p.setBrush(QBrush(g_peb))

            # Columns
            p.drawRect(QRect(14, 24, 6, 26))
            p.drawRect(QRect(44, 24, 6, 26))

            # Pitched Roof Rafter
            rafter = QPolygon([
                QPoint(14, 24), QPoint(32, 12), QPoint(50, 24),
                QPoint(46, 27), QPoint(32, 17), QPoint(18, 27)
            ])
            p.drawPolygon(rafter)

            # Knee Haunch Gussets
            p.setBrush(QBrush(QColor("#ea580c")))
            p.drawPolygon(QPolygon([QPoint(20, 24), QPoint(26, 24), QPoint(20, 30)]))
            p.drawPolygon(QPolygon([QPoint(44, 24), QPoint(38, 24), QPoint(44, 30)]))

            # Cross Tie Rod
            p.setPen(QPen(QColor("#fdba74"), 1.2, Qt.DashLine))
            p.drawLine(20, 28, 44, 28)

        return cls._create_icon(paint)

    @classmethod
    def draw_detailing_icon(cls) -> QIcon:
        """3D Detailing Plate with Bolt Hole Pattern and Weld Callout."""
        def paint(p: QPainter, w: int, h: int):
            cls._draw_drop_shadow(p, 32, 54, 18, 5)

            # Heavy Connection Plate
            p.setPen(QPen(cls.STEEL_BORDER, 1.2))
            g_pl = QLinearGradient(16, 14, 48, 46)
            g_pl.setColorAt(0, QColor("#fde047"))
            g_pl.setColorAt(1, QColor("#ca8a04"))
            p.setBrush(QBrush(g_pl))

            plate = QPolygon([
                QPoint(16, 18), QPoint(38, 14), QPoint(48, 24),
                QPoint(48, 46), QPoint(24, 48), QPoint(16, 40)
            ])
            p.drawPolygon(plate)

            # Precision Drilled Bolt Holes
            p.setPen(QPen(cls.STEEL_BORDER, 1))
            p.setBrush(QBrush(QColor("#1e293b")))
            for bx, by in ((26, 26), (38, 24), (28, 38), (40, 36)):
                p.drawEllipse(QPointF(bx, by), 2.5, 2.5)

            # Detailing Callout / Weld Flag
            p.setPen(QPen(QColor("#ef4444"), 1.5))
            p.drawLine(44, 16, 54, 10)
            p.drawLine(54, 10, 58, 10)
            p.setBrush(QBrush(QColor("#ef4444")))
            p.drawPolygon(QPolygon([QPoint(50, 13), QPoint(54, 10), QPoint(50, 7)]))

            cls._draw_specular_edge(p, QPointF(16, 18), QPointF(38, 14), 1.2, 220)

        return cls._create_icon(paint)

    # =========================================================================
    # 2. CONCRETE GROUP
    # =========================================================================

    @classmethod
    def draw_footing_icon(cls) -> QIcon:
        """3D Concrete Pad Footing Block with Column Pedestal."""
        def paint(p: QPainter, w: int, h: int):
            cls._draw_drop_shadow(p, 32, 58, 26, 5)
            p.setPen(QPen(cls.CONC_BORDER, 1))

            # Pad Top
            pad_top = QPolygon([QPoint(32, 22), QPoint(58, 34), QPoint(32, 46), QPoint(6, 34)])
            g_pad = QLinearGradient(32, 22, 32, 46)
            g_pad.setColorAt(0, cls.CONC_LIGHT)
            g_pad.setColorAt(1, cls.CONC_TOP)
            p.setBrush(QBrush(g_pad))
            p.drawPolygon(pad_top)

            # Pad Left Front
            pad_left = QPolygon([QPoint(6, 34), QPoint(32, 46), QPoint(32, 56), QPoint(6, 44)])
            p.setBrush(QBrush(cls.CONC_SIDE))
            p.drawPolygon(pad_left)

            # Pad Right Front
            pad_right = QPolygon([QPoint(32, 46), QPoint(58, 34), QPoint(58, 44), QPoint(32, 56)])
            p.setBrush(QBrush(cls.CONC_FRONT))
            p.drawPolygon(pad_right)

            # Pedestal Top
            ped_top = QPolygon([QPoint(32, 8), QPoint(44, 14), QPoint(32, 20), QPoint(20, 14)])
            g_ped = QLinearGradient(20, 8, 44, 20)
            g_ped.setColorAt(0, cls.CONC_LIGHT)
            g_ped.setColorAt(1, cls.CONC_TOP)
            p.setBrush(QBrush(g_ped))
            p.drawPolygon(ped_top)

            # Pedestal Left
            ped_left = QPolygon([QPoint(20, 14), QPoint(32, 20), QPoint(32, 32), QPoint(20, 26)])
            p.setBrush(QBrush(cls.CONC_SIDE))
            p.drawPolygon(ped_left)

            # Pedestal Right
            ped_right = QPolygon([QPoint(32, 20), QPoint(44, 14), QPoint(44, 26), QPoint(32, 32)])
            p.setBrush(QBrush(cls.CONC_FRONT))
            p.drawPolygon(ped_right)

            cls._draw_specular_edge(p, QPointF(20, 14), QPointF(32, 8), 1.5, 200)
            cls._draw_specular_edge(p, QPointF(6, 34), QPointF(32, 22), 1.5, 220)

        return cls._create_icon(paint)

    @classmethod
    def draw_strip_footing_icon(cls) -> QIcon:
        """3D Continuous Strip Footing Trench."""
        def paint(p: QPainter, w: int, h: int):
            cls._draw_drop_shadow(p, 32, 56, 28, 5)
            p.setPen(QPen(cls.CONC_BORDER, 1))

            top = QPolygon([QPoint(10, 18), QPoint(52, 10), QPoint(58, 36), QPoint(16, 44)])
            g_top = QLinearGradient(10, 18, 58, 36)
            g_top.setColorAt(0, cls.CONC_LIGHT)
            g_top.setColorAt(1, cls.CONC_TOP)
            p.setBrush(QBrush(g_top))
            p.drawPolygon(top)

            front = QPolygon([QPoint(16, 44), QPoint(58, 36), QPoint(58, 48), QPoint(16, 56)])
            p.setBrush(QBrush(cls.CONC_FRONT))
            p.drawPolygon(front)

            side = QPolygon([QPoint(10, 18), QPoint(16, 44), QPoint(16, 56), QPoint(10, 30)])
            p.setBrush(QBrush(cls.CONC_SIDE))
            p.drawPolygon(side)

            cls._draw_specular_edge(p, QPointF(10, 18), QPointF(52, 10), 1.5, 220)

        return cls._create_icon(paint)

    @classmethod
    def draw_slab_icon(cls) -> QIcon:
        """3D Concrete Slab Floor Plate."""
        def paint(p: QPainter, w: int, h: int):
            cls._draw_drop_shadow(p, 32, 56, 28, 5)
            p.setPen(QPen(cls.CONC_BORDER, 1))

            top = QPolygon([QPoint(32, 10), QPoint(58, 22), QPoint(32, 38), QPoint(6, 26)])
            g_top = QLinearGradient(32, 10, 32, 38)
            g_top.setColorAt(0, cls.CONC_LIGHT)
            g_top.setColorAt(1, cls.CONC_TOP)
            p.setBrush(QBrush(g_top))
            p.drawPolygon(top)

            left = QPolygon([QPoint(6, 26), QPoint(32, 38), QPoint(32, 50), QPoint(6, 38)])
            p.setBrush(QBrush(cls.CONC_SIDE))
            p.drawPolygon(left)

            right = QPolygon([QPoint(32, 38), QPoint(58, 22), QPoint(58, 34), QPoint(32, 50)])
            p.setBrush(QBrush(cls.CONC_FRONT))
            p.drawPolygon(right)

            cls._draw_specular_edge(p, QPointF(6, 26), QPointF(32, 10), 1.5, 220)

        return cls._create_icon(paint)

    @classmethod
    def draw_wall_icon(cls) -> QIcon:
        """3D Precast Concrete Wall Panel with lifting eyes."""
        def paint(p: QPainter, w: int, h: int):
            cls._draw_drop_shadow(p, 32, 58, 22, 4)
            p.setPen(QPen(cls.CONC_BORDER, 1))

            top = QPolygon([QPoint(16, 12), QPoint(46, 12), QPoint(50, 18), QPoint(20, 18)])
            p.setBrush(QBrush(cls.CONC_LIGHT))
            p.drawPolygon(top)

            front = QPolygon([QPoint(20, 18), QPoint(50, 18), QPoint(50, 56), QPoint(20, 56)])
            g_front = QLinearGradient(20, 18, 50, 56)
            g_front.setColorAt(0, cls.CONC_TOP)
            g_front.setColorAt(1, cls.CONC_SIDE)
            p.setBrush(QBrush(g_front))
            p.drawPolygon(front)

            left = QPolygon([QPoint(16, 12), QPoint(20, 18), QPoint(20, 56), QPoint(16, 50)])
            p.setBrush(QBrush(cls.CONC_FRONT))
            p.drawPolygon(left)

            p.setPen(QPen(cls.METAL_DARK, 2))
            p.setBrush(Qt.NoBrush)
            p.drawArc(QRect(24, 6, 8, 10), 0, 180 * 16)
            p.drawArc(QRect(38, 6, 8, 10), 0, 180 * 16)

        return cls._create_icon(paint)

    # =========================================================================
    # 3. REBAR SUITE
    # =========================================================================

    @classmethod
    def draw_rebar_crossing_icon(cls) -> QIcon:
        """3D Crossed Cylindrical Rebar with Spiral Ribs and Tie Wire."""
        def paint(p: QPainter, w: int, h: int):
            cls._draw_drop_shadow(p, 32, 54, 22, 5)

            p.setPen(QPen(cls.REBAR_DARK, 8, Qt.SolidLine, Qt.RoundCap))
            p.drawLine(10, 10, 54, 54)
            p.setPen(QPen(cls.REBAR_ORANGE, 5, Qt.SolidLine, Qt.RoundCap))
            p.drawLine(10, 10, 54, 54)
            p.setPen(QPen(cls.REBAR_HIGHLIGHT, 2, Qt.SolidLine, Qt.RoundCap))
            p.drawLine(10, 10, 54, 54)

            p.setPen(QPen(cls.REBAR_DARK, 8, Qt.SolidLine, Qt.RoundCap))
            p.drawLine(10, 54, 54, 10)
            p.setPen(QPen(cls.REBAR_ORANGE, 5, Qt.SolidLine, Qt.RoundCap))
            p.drawLine(10, 54, 54, 10)
            p.setPen(QPen(cls.REBAR_HIGHLIGHT, 2, Qt.SolidLine, Qt.RoundCap))
            p.drawLine(10, 54, 54, 10)

            p.setPen(QPen(cls.GOLD_DARK, 2.5))
            p.setBrush(QBrush(cls.GOLD_MID))
            p.drawEllipse(QPointF(32, 32), 6, 6)

        return cls._create_icon(paint)

    @classmethod
    def draw_rebar_longitudinal_icon(cls) -> QIcon:
        """3D Longitudinal Parallel Rebar Bars with End Hooks."""
        def paint(p: QPainter, w: int, h: int):
            cls._draw_drop_shadow(p, 32, 54, 22, 5)

            for offset_y in [-10, 10]:
                y = 32 + offset_y
                p.setPen(QPen(cls.REBAR_DARK, 7, Qt.SolidLine, Qt.RoundCap))
                p.drawLine(12, y, 48, y)
                p.drawArc(QRect(42, y - 8, 12, 16), 270 * 16, 180 * 16)

                p.setPen(QPen(cls.REBAR_ORANGE, 4, Qt.SolidLine, Qt.RoundCap))
                p.drawLine(12, y, 48, y)
                p.setPen(QPen(cls.REBAR_HIGHLIGHT, 1.5, Qt.SolidLine, Qt.RoundCap))
                p.drawLine(12, y - 1, 48, y - 1)

        return cls._create_icon(paint)

    @classmethod
    def draw_rebar_by_face_icon(cls) -> QIcon:
        """3D Rebar by Face (Concrete face with overlaid rebar lines)."""
        def paint(p: QPainter, w: int, h: int):
            face = QPolygon([QPoint(8, 16), QPoint(44, 10), QPoint(54, 46), QPoint(18, 52)])
            p.setPen(QPen(cls.CONC_BORDER, 1))
            p.setBrush(QBrush(cls.CONC_SIDE))
            p.drawPolygon(face)

            p.setPen(QPen(cls.REBAR_ORANGE, 3, Qt.SolidLine, Qt.RoundCap))
            for t in [0.25, 0.5, 0.75]:
                x1 = int(8 + (44 - 8) * t)
                y1 = int(16 + (10 - 16) * t)
                x2 = int(18 + (54 - 18) * t)
                y2 = int(52 + (46 - 52) * t)
                p.drawLine(x1, y1, x2, y2)

        return cls._create_icon(paint)

    @classmethod
    def draw_rebar_by_guidelines_icon(cls) -> QIcon:
        """3D Rebar along Curved Guideline."""
        def paint(p: QPainter, w: int, h: int):
            p.setPen(QPen(cls.DIM_CYAN, 2, Qt.DashLine))
            path = QPainterPath()
            path.moveTo(8, 48)
            path.cubicTo(20, 16, 44, 16, 56, 48)
            p.drawPath(path)

            p.setPen(QPen(cls.REBAR_DARK, 5, Qt.SolidLine, Qt.RoundCap))
            for pt in [(16, 32), (32, 18), (48, 32)]:
                p.drawLine(pt[0] - 6, pt[1] - 8, pt[0] + 6, pt[1] + 8)
            p.setPen(QPen(cls.REBAR_ORANGE, 3, Qt.SolidLine, Qt.RoundCap))
            for pt in [(16, 32), (32, 18), (48, 32)]:
                p.drawLine(pt[0] - 6, pt[1] - 8, pt[0] + 6, pt[1] + 8)

        return cls._create_icon(paint)

    @classmethod
    def draw_rebar_group_icon(cls) -> QIcon:
        """3D Rebar Stirrup Cage Group."""
        def paint(p: QPainter, w: int, h: int):
            cls._draw_drop_shadow(p, 32, 56, 22, 5)

            p.setPen(QPen(cls.REBAR_DARK, 6, Qt.SolidLine, Qt.RoundCap))
            for x, y in [(16, 20), (44, 14), (16, 46), (44, 40)]:
                p.drawLine(x, y, x + 8, y + 6)
            p.setPen(QPen(cls.REBAR_ORANGE, 4, Qt.SolidLine, Qt.RoundCap))
            for x, y in [(16, 20), (44, 14), (16, 46), (44, 40)]:
                p.drawLine(x, y, x + 8, y + 6)

            stirrup = QPolygon([QPoint(16, 20), QPoint(44, 14), QPoint(44, 40), QPoint(16, 46)])
            p.setPen(QPen(cls.PLATE_DARK, 3))
            p.setBrush(Qt.NoBrush)
            p.drawPolygon(stirrup)

        return cls._create_icon(paint)

    @classmethod
    def draw_rebar_single_icon(cls) -> QIcon:
        """3D Single Rebar with Standard 90 Hook."""
        def paint(p: QPainter, w: int, h: int):
            cls._draw_drop_shadow(p, 32, 54, 20, 4)

            path = QPainterPath()
            path.moveTo(12, 14)
            path.lineTo(12, 44)
            path.arcTo(QRectF(12, 34, 20, 20), 180, -90)
            path.lineTo(52, 44)

            p.setPen(QPen(cls.REBAR_DARK, 8, Qt.SolidLine, Qt.RoundCap))
            p.drawPath(path)
            p.setPen(QPen(cls.REBAR_ORANGE, 5, Qt.SolidLine, Qt.RoundCap))
            p.drawPath(path)
            p.setPen(QPen(cls.REBAR_HIGHLIGHT, 2, Qt.SolidLine, Qt.RoundCap))
            p.drawPath(path)

        return cls._create_icon(paint)

    @classmethod
    def draw_rebar_mesh_icon(cls) -> QIcon:
        """3D Welded Wire Reinforcement (WWR) Mesh Grid."""
        def paint(p: QPainter, w: int, h: int):
            cls._draw_drop_shadow(p, 32, 56, 24, 5)

            p.setPen(QPen(cls.REBAR_DARK, 4, Qt.SolidLine, Qt.RoundCap))
            for x in [16, 30, 44]:
                p.drawLine(x, 14, x + 4, 48)
            for y in [22, 34, 46]:
                p.drawLine(10, y, 52, y - 6)

            p.setPen(QPen(cls.REBAR_ORANGE, 2.5, Qt.SolidLine, Qt.RoundCap))
            for x in [16, 30, 44]:
                p.drawLine(x, 14, x + 4, 48)
            for y in [22, 34, 46]:
                p.drawLine(10, y, 52, y - 6)

            p.setPen(Qt.NoPen)
            p.setBrush(QBrush(cls.GOLD_MID))
            for x in [16, 30, 44]:
                for y in [22, 34, 46]:
                    p.drawEllipse(QPointF(x + 2, y - 2), 3, 3)

        return cls._create_icon(paint)

    @classmethod
    def draw_rebar_strand_icon(cls) -> QIcon:
        """3D Twisted Multi-Wire Prestressing Tendon Strand."""
        def paint(p: QPainter, w: int, h: int):
            cls._draw_drop_shadow(p, 32, 54, 22, 5)

            wires = [
                (QColor("#64748b"), -6),
                (QColor("#94a3b8"), -3),
                (QColor("#cbd5e1"), 0),
                (QColor("#94a3b8"), 3),
                (QColor("#475569"), 6)
            ]
            for col, dy in wires:
                p.setPen(QPen(col, 4, Qt.SolidLine, Qt.RoundCap))
                path = QPainterPath()
                path.moveTo(10, 42 + dy)
                path.cubicTo(24, 20 + dy, 38, 48 + dy, 54, 22 + dy)
                p.drawPath(path)

        return cls._create_icon(paint)

    @classmethod
    def draw_rebar_coupler_icon(cls) -> QIcon:
        """3D Hexagonal Threaded Mechanical Rebar Coupler."""
        def paint(p: QPainter, w: int, h: int):
            cls._draw_drop_shadow(p, 32, 54, 22, 5)

            p.setPen(QPen(cls.REBAR_ORANGE, 6, Qt.SolidLine, Qt.RoundCap))
            p.drawLine(8, 32, 22, 32)
            p.drawLine(42, 32, 56, 32)

            coupler = QPolygon([
                QPoint(22, 22), QPoint(42, 22), QPoint(42, 42), QPoint(22, 42)
            ])
            p.setPen(QPen(cls.PLATE_DARK, 1))
            g = QLinearGradient(22, 22, 22, 42)
            g.setColorAt(0, cls.PLATE_LIGHT)
            g.setColorAt(0.5, cls.PLATE_TOP)
            g.setColorAt(1, cls.PLATE_FRONT)
            p.setBrush(QBrush(g))
            p.drawPolygon(coupler)

            p.setPen(QPen(cls.PLATE_DARK, 1))
            p.drawLine(28, 22, 28, 42)
            p.drawLine(36, 22, 36, 42)

        return cls._create_icon(paint)

    @classmethod
    def draw_rebar_anchor_icon(cls) -> QIcon:
        """3D Cast-in J-Bolt Anchor Rod."""
        def paint(p: QPainter, w: int, h: int):
            cls._draw_drop_shadow(p, 32, 58, 16, 4)

            path = QPainterPath()
            path.moveTo(32, 14)
            path.lineTo(32, 46)
            path.arcTo(QRectF(18, 38, 16, 16), 0, -180)

            p.setPen(QPen(cls.METAL_DARK, 6, Qt.SolidLine, Qt.RoundCap))
            p.drawPath(path)
            p.setPen(QPen(cls.METAL_LIGHT, 4, Qt.SolidLine, Qt.RoundCap))
            p.drawPath(path)

            p.setPen(QPen(cls.PLATE_DARK, 1))
            p.setBrush(QBrush(cls.PLATE_TOP))
            p.drawRect(26, 16, 12, 8)

        return cls._create_icon(paint)

    # =========================================================================
    # 4. EDIT SUITE
    # =========================================================================

    @classmethod
    def draw_measure_icon(cls) -> QIcon:
        """3D Dimension Caliper / Tape Measure."""
        def paint(p: QPainter, w: int, h: int):
            cls._draw_drop_shadow(p, 32, 54, 24, 5)

            p.setPen(QPen(cls.DIM_CYAN, 3))
            p.drawLine(10, 14, 10, 48)
            p.drawLine(54, 14, 54, 48)
            p.drawLine(10, 32, 54, 32)

            p.setBrush(QBrush(cls.DIM_CYAN))
            p.drawPolygon(QPolygon([QPoint(10, 32), QPoint(18, 26), QPoint(18, 38)]))
            p.drawPolygon(QPolygon([QPoint(54, 32), QPoint(46, 26), QPoint(46, 38)]))

            p.setPen(QPen(cls.METAL_DEEP, 1))
            p.setBrush(QBrush(cls.PLATE_TOP))
            p.drawRoundedRect(QRectF(22, 22, 20, 20), 4, 4)
            p.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
            p.setPen(QPen(cls.METAL_DEEP))
            p.drawText(QRectF(22, 22, 20, 20), Qt.AlignmentFlag.AlignCenter, "d")

        return cls._create_icon(paint)

    @classmethod
    def draw_polygon_cut_icon(cls) -> QIcon:
        """3D Steel Member with Glowing Red Slicing Plane."""
        def paint(p: QPainter, w: int, h: int):
            cls._draw_drop_shadow(p, 32, 54, 22, 5)

            p.setPen(QPen(cls.STEEL_BORDER, 1))
            p.setBrush(QBrush(cls.STEEL_WEB))
            p.drawRect(12, 16, 40, 32)

            p.setPen(QPen(cls.CUT_RED_DARK, 2))
            g_cut = QLinearGradient(6, 52, 58, 12)
            g_cut.setColorAt(0, QColor(239, 68, 68, 220))
            g_cut.setColorAt(1, QColor(254, 202, 202, 240))
            p.setBrush(QBrush(g_cut))

            plane = QPolygon([QPoint(8, 48), QPoint(48, 8), QPoint(56, 16), QPoint(16, 56)])
            p.drawPolygon(plane)

            cls._draw_specular_edge(p, QPointF(8, 48), QPointF(48, 8), 2.0, 240)

        return cls._create_icon(paint)

    @classmethod
    def draw_grid_icon(cls) -> QIcon:
        """3D Perspective Structural Grid Cage."""
        def paint(p: QPainter, w: int, h: int):
            cls._draw_drop_shadow(p, 32, 56, 26, 5)

            p.setPen(QPen(cls.DIM_CYAN, 2))
            pts_x = [(10, 40), (22, 30), (34, 20), (46, 10)]
            for sx, sy in pts_x:
                p.drawLine(sx, sy, sx + 14, sy + 16)

            pts_y = [(10, 40), (16, 46), (20, 52), (24, 56)]
            for sx, sy in pts_y:
                p.drawLine(sx, sy, sx + 36, sy - 30)

            p.setPen(QPen(cls.STEEL_BORDER, 1))
            p.setBrush(QBrush(cls.PLATE_TOP))
            p.drawEllipse(QPointF(10, 40), 5, 5)
            p.drawEllipse(QPointF(60, 26), 5, 5)

        return cls._create_icon(paint)

    @classmethod
    def draw_ref_model_icon(cls) -> QIcon:
        """3D Architectural BIM Reference Model Building."""
        def paint(p: QPainter, w: int, h: int):
            cls._draw_drop_shadow(p, 32, 56, 24, 5)
            p.setPen(QPen(cls.STEEL_BORDER, 1))

            roof = QPolygon([QPoint(32, 10), QPoint(54, 20), QPoint(32, 30), QPoint(10, 20)])
            p.setBrush(QBrush(QColor("#cbd5e1")))
            p.drawPolygon(roof)

            left = QPolygon([QPoint(10, 20), QPoint(32, 30), QPoint(32, 52), QPoint(10, 42)])
            p.setBrush(QBrush(QColor("#94a3b8")))
            p.drawPolygon(left)

            right = QPolygon([QPoint(32, 30), QPoint(54, 20), QPoint(54, 42), QPoint(32, 52)])
            p.setBrush(QBrush(QColor("#64748b")))
            p.drawPolygon(right)

            p.setPen(QPen(cls.DIM_CYAN_LIGHT, 1.5))
            for y in [34, 40, 46]:
                p.drawLine(14, y - 6, 28, y)
                p.drawLine(36, y, 50, y - 6)

        return cls._create_icon(paint)

    # =========================================================================
    # 5. MANAGE SUITE
    # =========================================================================

    @classmethod
    def draw_organizer_icon(cls) -> QIcon:
        """3D Stacked Categorized Data Cubes."""
        def paint(p: QPainter, w: int, h: int):
            cls._draw_drop_shadow(p, 32, 56, 22, 5)
            p.setPen(QPen(cls.STEEL_BORDER, 1))

            c1_top = QPolygon([QPoint(20, 32), QPoint(36, 24), QPoint(52, 32), QPoint(36, 40)])
            p.setBrush(QBrush(cls.DIM_CYAN))
            p.drawPolygon(c1_top)
            c1_front = QPolygon([QPoint(20, 32), QPoint(36, 40), QPoint(36, 52), QPoint(20, 44)])
            p.setBrush(QBrush(cls.DIM_CYAN_DARK))
            p.drawPolygon(c1_front)

            c2_top = QPolygon([QPoint(20, 16), QPoint(36, 8), QPoint(52, 16), QPoint(36, 24)])
            p.setBrush(QBrush(cls.PLATE_TOP))
            p.drawPolygon(c2_top)
            c2_front = QPolygon([QPoint(20, 16), QPoint(36, 24), QPoint(36, 32), QPoint(20, 24)])
            p.setBrush(QBrush(cls.PLATE_FRONT))
            p.drawPolygon(c2_front)

        return cls._create_icon(paint)

    @classmethod
    def draw_read_in_icon(cls) -> QIcon:
        """3D Downward Delta Packet Download for Read In."""
        def paint(p: QPainter, w: int, h: int):
            cls._draw_drop_shadow(p, 32, 56, 22, 5)
            # 3D Base Cube
            top = QPolygon([QPoint(16, 38), QPoint(32, 30), QPoint(48, 38), QPoint(32, 46)])
            p.setPen(QPen(cls.STEEL_BORDER, 1))
            p.setBrush(QBrush(cls.STEEL_TOP))
            p.drawPolygon(top)
            front = QPolygon([QPoint(16, 38), QPoint(32, 46), QPoint(32, 56), QPoint(16, 48)])
            p.setBrush(QBrush(cls.STEEL_WEB))
            p.drawPolygon(front)
            side = QPolygon([QPoint(32, 46), QPoint(48, 38), QPoint(48, 48), QPoint(32, 56)])
            p.setBrush(QBrush(cls.STEEL_BOT))
            p.drawPolygon(side)
            # Crisp Downward Arrow
            arrow = QPolygon([
                QPoint(26, 10), QPoint(38, 10), QPoint(38, 22),
                QPoint(46, 22), QPoint(32, 36), QPoint(18, 22), QPoint(26, 22)
            ])
            p.setPen(QPen(QColor("#0891b2"), 1))
            g = QLinearGradient(32, 10, 32, 36)
            g.setColorAt(0, QColor("#38bdf8"))
            g.setColorAt(1, QColor("#06b6d4"))
            p.setBrush(QBrush(g))
            p.drawPolygon(arrow)
        return cls._create_icon(paint)

    @classmethod
    def draw_write_out_icon(cls) -> QIcon:
        """3D Upward Delta Packet Upload for Write Out."""
        def paint(p: QPainter, w: int, h: int):
            cls._draw_drop_shadow(p, 32, 56, 22, 5)
            # 3D Base Cube
            top = QPolygon([QPoint(16, 42), QPoint(32, 34), QPoint(48, 42), QPoint(32, 50)])
            p.setPen(QPen(cls.STEEL_BORDER, 1))
            p.setBrush(QBrush(cls.PLATE_TOP))
            p.drawPolygon(top)
            front = QPolygon([QPoint(16, 42), QPoint(32, 50), QPoint(32, 58), QPoint(16, 50)])
            p.setBrush(QBrush(cls.PLATE_FRONT))
            p.drawPolygon(front)
            side = QPolygon([QPoint(32, 50), QPoint(48, 42), QPoint(48, 50), QPoint(32, 58)])
            p.setBrush(QBrush(cls.PLATE_DARK))
            p.drawPolygon(side)
            # Crisp Upward Arrow
            arrow = QPolygon([
                QPoint(32, 8), QPoint(46, 22), QPoint(38, 22),
                QPoint(38, 34), QPoint(26, 34), QPoint(26, 22), QPoint(18, 22)
            ])
            p.setPen(QPen(QColor("#15803d"), 1))
            g = QLinearGradient(32, 34, 32, 8)
            g.setColorAt(0, QColor("#22c55e"))
            g.setColorAt(1, QColor("#86efac"))
            p.setBrush(QBrush(g))
            p.drawPolygon(arrow)
        return cls._create_icon(paint)

    @classmethod
    def draw_model_sharing_icon(cls) -> QIcon:
        """3D Multi-User Interconnected Structural Node Network."""
        def paint(p: QPainter, w: int, h: int):
            cls._draw_drop_shadow(p, 32, 56, 24, 5)
            # Connecting Truss Lines
            p.setPen(QPen(cls.STEEL_WEB, 2))
            nodes = [QPoint(16, 38), QPoint(32, 16), QPoint(48, 38), QPoint(32, 48)]
            p.drawLine(nodes[0], nodes[1])
            p.drawLine(nodes[1], nodes[2])
            p.drawLine(nodes[2], nodes[3])
            p.drawLine(nodes[3], nodes[0])
            p.drawLine(nodes[0], nodes[2])
            # Glowing Node Orbs
            colors = [cls.DIM_CYAN, cls.REBAR_ORANGE, cls.PLATE_TOP, cls.CONC_SIDE]
            for pt, col in zip(nodes, colors):
                p.setPen(QPen(cls.STEEL_BORDER, 1.2))
                p.setBrush(QBrush(col))
                p.drawEllipse(pt, 6, 6)
        return cls._create_icon(paint)

    @classmethod
    def draw_smart_organizer_icon(cls) -> QIcon:
        """Multi-Tier Hierarchical BIM Classification Matrix."""
        def paint(p: QPainter, w: int, h: int):
            cls._draw_drop_shadow(p, 32, 56, 22, 5)
            p.setPen(QPen(cls.STEEL_BORDER, 1))
            # Top Cube
            c1_top = QPolygon([QPoint(20, 18), QPoint(32, 10), QPoint(44, 18), QPoint(32, 26)])
            p.setBrush(QBrush(cls.STEEL_LIGHT))
            p.drawPolygon(c1_top)
            c1_front = QPolygon([QPoint(20, 18), QPoint(32, 26), QPoint(32, 34), QPoint(20, 26)])
            p.setBrush(QBrush(cls.STEEL_TOP))
            p.drawPolygon(c1_front)
            c1_side = QPolygon([QPoint(32, 26), QPoint(44, 18), QPoint(44, 26), QPoint(32, 34)])
            p.setBrush(QBrush(cls.STEEL_WEB))
            p.drawPolygon(c1_side)
            # Bottom Left Cube
            c2_top = QPolygon([QPoint(10, 38), QPoint(22, 30), QPoint(34, 38), QPoint(22, 46)])
            p.setBrush(QBrush(cls.PLATE_TOP))
            p.drawPolygon(c2_top)
            c2_front = QPolygon([QPoint(10, 38), QPoint(22, 46), QPoint(22, 54), QPoint(10, 46)])
            p.setBrush(QBrush(cls.PLATE_FRONT))
            p.drawPolygon(c2_front)
            # Bottom Right Cube
            c3_top = QPolygon([QPoint(30, 38), QPoint(42, 30), QPoint(54, 38), QPoint(42, 46)])
            p.setBrush(QBrush(cls.CONC_TOP))
            p.drawPolygon(c3_top)
            c3_front = QPolygon([QPoint(30, 38), QPoint(42, 46), QPoint(42, 54), QPoint(30, 46)])
            p.setBrush(QBrush(cls.CONC_SIDE))
            p.drawPolygon(c3_front)
            # Hierarchy Connectors
            p.setPen(QPen(QColor("#cbd5e1"), 1.5, Qt.PenStyle.DashLine))
            p.drawLine(QPoint(32, 34), QPoint(22, 38))
            p.drawLine(QPoint(32, 34), QPoint(42, 38))
        return cls._create_icon(paint)

    @classmethod
    def draw_lock_icon(cls) -> QIcon:
        """Precision CAD Metallic Micro-Lock (Locked)."""
        def paint(p: QPainter, w: int, h: int):
            cls._draw_drop_shadow(p, 32, 54, 20, 5)
            # Shackle
            p.setPen(QPen(cls.METAL_DARK, 3.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            p.setBrush(Qt.NoBrush)
            p.drawArc(22, 14, 20, 24, 0 * 16, 180 * 16)
            p.drawLine(22, 26, 22, 32)
            p.drawLine(42, 26, 42, 32)
            # Lock Body
            p.setPen(QPen(cls.PLATE_DARK, 1))
            g = QLinearGradient(16, 30, 48, 54)
            g.setColorAt(0, cls.PLATE_LIGHT)
            g.setColorAt(0.5, cls.PLATE_TOP)
            g.setColorAt(1, cls.PLATE_FRONT)
            p.setBrush(QBrush(g))
            p.drawRoundedRect(QRectF(18, 30, 28, 24), 4, 4)
            # Keyhole
            p.setPen(Qt.NoPen)
            p.setBrush(QBrush(cls.METAL_DEEP))
            p.drawEllipse(QPointF(32, 39), 3, 3)
            p.drawPolygon(QPolygon([QPoint(30, 40), QPoint(34, 40), QPoint(33, 47), QPoint(31, 47)]))
        return cls._create_icon(paint)

    @classmethod
    def draw_unlock_icon(cls) -> QIcon:
        """Precision CAD Metallic Micro-Lock (Unlocked)."""
        def paint(p: QPainter, w: int, h: int):
            cls._draw_drop_shadow(p, 32, 54, 20, 5)
            # Shackle (Raised and open)
            p.setPen(QPen(cls.METAL_DARK, 3.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            p.setBrush(Qt.NoBrush)
            p.drawArc(24, 6, 20, 24, 0 * 16, 180 * 16)
            p.drawLine(24, 18, 24, 32)
            # Lock Body
            p.setPen(QPen(cls.DIM_CYAN_DARK, 1))
            g = QLinearGradient(16, 30, 48, 54)
            g.setColorAt(0, cls.DIM_CYAN_LIGHT)
            g.setColorAt(1, cls.DIM_CYAN)
            p.setBrush(QBrush(g))
            p.drawRoundedRect(QRectF(18, 30, 28, 24), 4, 4)
            # Keyhole
            p.setPen(Qt.NoPen)
            p.setBrush(QBrush(cls.METAL_DEEP))
            p.drawEllipse(QPointF(32, 39), 3, 3)
            p.drawPolygon(QPolygon([QPoint(30, 40), QPoint(34, 40), QPoint(33, 47), QPoint(31, 47)]))
        return cls._create_icon(paint)

    @classmethod
    def draw_heatmap_icon(cls) -> QIcon:
        """3D Viewport Heatmap Colorizer Spectrum Palette."""
        def paint(p: QPainter, w: int, h: int):
            cls._draw_drop_shadow(p, 32, 54, 20, 5)
            p.setPen(QPen(cls.STEEL_BORDER, 1))
            # 4 Color Quadrants
            quads = [
                (QRectF(12, 12, 18, 18), QColor("#06b6d4")),  # Cyan
                (QRectF(34, 12, 18, 18), QColor("#22c55e")),  # Green
                (QRectF(12, 34, 18, 18), QColor("#facc15")),  # Yellow
                (QRectF(34, 34, 18, 18), QColor("#ec4899")),  # Magenta
            ]
            for r, c in quads:
                p.setBrush(QBrush(c))
                p.drawRoundedRect(r, 3, 3)
        return cls._create_icon(paint)

    @classmethod
    def draw_isolate_icon(cls) -> QIcon:
        """Visual Isolation & 3D Ghosting Icon."""
        def paint(p: QPainter, w: int, h: int):
            cls._draw_drop_shadow(p, 32, 56, 22, 5)
            # Ghosted Outer Frame
            p.setPen(QPen(QColor(148, 163, 184, 120), 1.5, Qt.PenStyle.DashLine))
            p.setBrush(Qt.NoBrush)
            p.drawRect(10, 10, 44, 44)
            # Solid High-Visibility Center Cube
            top = QPolygon([QPoint(24, 28), QPoint(32, 22), QPoint(40, 28), QPoint(32, 34)])
            p.setPen(QPen(cls.STEEL_BORDER, 1))
            p.setBrush(QBrush(cls.DIM_CYAN))
            p.drawPolygon(top)
            front = QPolygon([QPoint(24, 28), QPoint(32, 34), QPoint(32, 44), QPoint(24, 38)])
            p.setBrush(QBrush(cls.DIM_CYAN_DARK))
            p.drawPolygon(front)
            side = QPolygon([QPoint(32, 34), QPoint(40, 28), QPoint(40, 38), QPoint(32, 44)])
            p.setBrush(QBrush(cls.STEEL_BOT))
            p.drawPolygon(side)
        return cls._create_icon(paint)

    @classmethod
    def draw_diff_icon(cls) -> QIcon:
        """3D Visual Diff Inspector Split Cube."""
        def paint(p: QPainter, w: int, h: int):
            cls._draw_drop_shadow(p, 32, 56, 22, 5)
            p.setPen(QPen(cls.STEEL_BORDER, 1))
            # Left half: Green (Added)
            p.setBrush(QBrush(cls.CONC_SIDE))
            left = QPolygon([QPoint(16, 24), QPoint(32, 16), QPoint(32, 48), QPoint(16, 40)])
            p.drawPolygon(left)
            # Right half: Amber (Modified)
            p.setBrush(QBrush(cls.REBAR_ORANGE))
            right = QPolygon([QPoint(32, 16), QPoint(48, 24), QPoint(48, 40), QPoint(32, 48)])
            p.drawPolygon(right)
        return cls._create_icon(paint)

    @classmethod
    def draw_phase_icon(cls) -> QIcon:
        """3D Project Construction Tower Crane & Phases."""
        def paint(p: QPainter, w: int, h: int):
            cls._draw_drop_shadow(p, 32, 56, 22, 5)

            p.setPen(QPen(cls.PLATE_DARK, 2))
            p.drawLine(32, 10, 32, 52)
            p.drawLine(10, 18, 54, 18)
            p.drawLine(32, 10, 12, 18)
            p.drawLine(32, 10, 50, 18)

            p.setPen(QPen(cls.STEEL_BORDER, 1))
            p.setBrush(QBrush(cls.STEEL_WEB))
            p.drawRect(20, 36, 24, 8)

        return cls._create_icon(paint)

    @classmethod
    def draw_clash_check_icon(cls) -> QIcon:
        """3D Collision Clash Detection with Red Warning Burst."""
        def paint(p: QPainter, w: int, h: int):
            cls._draw_drop_shadow(p, 32, 56, 24, 5)

            p.setPen(QPen(cls.STEEL_BORDER, 1))
            p.setBrush(QBrush(cls.STEEL_WEB))
            p.drawRect(8, 24, 48, 16)

            p.setBrush(QBrush(cls.REBAR_ORANGE))
            p.drawRect(24, 8, 16, 48)

            p.setPen(QPen(cls.CUT_RED_DARK, 1))
            p.setBrush(QBrush(cls.CUT_RED))
            burst = QPolygon([
                QPoint(32, 16), QPoint(37, 25), QPoint(46, 22), QPoint(41, 31),
                QPoint(47, 39), QPoint(38, 38), QPoint(32, 47), QPoint(26, 38),
                QPoint(17, 39), QPoint(23, 31), QPoint(18, 22), QPoint(27, 25)
            ])
            p.drawPolygon(burst)

            p.setBrush(QBrush(cls.GOLD_LIGHT))
            p.drawEllipse(QPointF(32, 32), 4, 4)

        return cls._create_icon(paint)

    @classmethod
    def draw_bom_report_icon(cls) -> QIcon:
        """3D Bill of Materials Spreadsheet Clipboard."""
        def paint(p: QPainter, w: int, h: int):
            cls._draw_drop_shadow(p, 32, 56, 22, 5)

            p.setPen(QPen(cls.PLATE_DARK, 1))
            p.setBrush(QBrush(QColor("#78350f")))
            p.drawRoundedRect(QRectF(12, 10, 40, 48), 4, 4)

            p.setBrush(QBrush(QColor("#ffffff")))
            p.drawRect(16, 16, 32, 38)

            p.setPen(QPen(QColor("#cbd5e1"), 1.5))
            for y in [24, 30, 36, 42]:
                p.drawLine(20, y, 44, y)

            p.setPen(QPen(cls.METAL_DEEP, 1))
            p.setBrush(QBrush(cls.METAL_LIGHT))
            p.drawRoundedRect(QRectF(24, 8, 16, 6), 2, 2)

        return cls._create_icon(paint)

    @classmethod
    def draw_dstv_nc_icon(cls) -> QIcon:
        """3D CNC Drill Milling Head Punching DSTV Plate."""
        def paint(p: QPainter, w: int, h: int):
            cls._draw_drop_shadow(p, 32, 56, 24, 5)

            p.setPen(QPen(cls.STEEL_BORDER, 1))
            p.setBrush(QBrush(cls.METAL_MID))
            p.drawRect(8, 38, 48, 14)

            p.setBrush(QBrush(cls.METAL_DEEP))
            p.drawEllipse(QPointF(32, 45), 6, 3)

            spindle = QPolygon([
                QPoint(26, 10), QPoint(38, 10), QPoint(34, 34), QPoint(32, 40), QPoint(30, 34)
            ])
            g = QLinearGradient(26, 10, 38, 10)
            g.setColorAt(0, cls.GOLD_MID)
            g.setColorAt(0.5, cls.GOLD_LIGHT)
            g.setColorAt(1, cls.GOLD_DARK)
            p.setBrush(QBrush(g))
            p.drawPolygon(spindle)

        return cls._create_icon(paint)

    # =========================================================================
    # 6. DRAWINGS & REPORTS
    # =========================================================================

    @classmethod
    def draw_shop_canvas_icon(cls) -> QIcon:
        """3D Rolled Blueprint Drawing Sheet with Drafting Triangle."""
        def paint(p: QPainter, w: int, h: int):
            cls._draw_drop_shadow(p, 32, 54, 24, 5)

            p.setPen(QPen(cls.DIM_CYAN_DARK, 1))
            p.setBrush(QBrush(QColor("#0284c7")))
            p.drawRect(10, 14, 44, 34)

            p.setPen(QPen(QColor(255, 255, 255, 120), 1))
            p.drawLine(14, 24, 48, 24)
            p.drawLine(14, 34, 48, 34)
            p.drawLine(26, 18, 26, 44)

            tri = QPolygon([QPoint(22, 20), QPoint(44, 44), QPoint(22, 44)])
            p.setPen(QPen(cls.PLATE_DARK, 1))
            p.setBrush(QBrush(QColor(250, 204, 21, 200)))
            p.drawPolygon(tri)

        return cls._create_icon(paint)

    @classmethod
    def draw_grid_views_icon(cls) -> QIcon:
        """3D Slicing Grid Elevation View Planes."""
        def paint(p: QPainter, w: int, h: int):
            cls._draw_drop_shadow(p, 32, 56, 24, 5)

            p.setPen(QPen(cls.STEEL_BORDER, 1))
            p.setBrush(QBrush(cls.STEEL_WEB))
            p.drawRect(14, 18, 36, 32)

            p.setPen(QPen(cls.DIM_CYAN, 1.5, Qt.DashLine))
            g = QLinearGradient(6, 12, 58, 48)
            g.setColorAt(0, QColor(6, 182, 212, 140))
            g.setColorAt(1, QColor(2, 132, 199, 140))
            p.setBrush(QBrush(g))

            slice1 = QPolygon([QPoint(6, 28), QPoint(48, 12), QPoint(58, 28), QPoint(16, 44)])
            p.drawPolygon(slice1)

        return cls._create_icon(paint)

    @classmethod
    def draw_tile_views_icon(cls) -> QIcon:
        """3D Dual Tiled Viewports Side-by-Side."""
        def paint(p: QPainter, w: int, h: int):
            cls._draw_drop_shadow(p, 32, 54, 24, 5)

            p.setPen(QPen(cls.STEEL_BORDER, 1))
            p.setBrush(QBrush(QColor("#ffffff")))
            p.drawRect(8, 14, 22, 36)
            p.setBrush(QBrush(cls.STEEL_WEB))
            p.drawRect(8, 14, 22, 8)

            p.setBrush(QBrush(QColor("#ffffff")))
            p.drawRect(34, 14, 22, 36)
            p.setBrush(QBrush(cls.DIM_CYAN))
            p.drawRect(34, 14, 22, 8)

        return cls._create_icon(paint)

    @classmethod
    def draw_drawing_list_icon(cls) -> QIcon:
        """3D Drawing Document Binder with Index Tabs."""
        def paint(p: QPainter, w: int, h: int):
            cls._draw_drop_shadow(p, 32, 54, 22, 5)

            p.setPen(QPen(cls.STEEL_BORDER, 1))
            p.setBrush(QBrush(cls.STEEL_BOT))
            p.drawRoundedRect(QRectF(12, 12, 38, 44), 3, 3)

            p.setBrush(QBrush(QColor("#ffffff")))
            p.drawRect(18, 16, 32, 36)

            tabs = [(cls.CUT_RED, 20), (cls.GOLD_MID, 28), (cls.CONC_SIDE, 36)]
            for col, y in tabs:
                p.setBrush(QBrush(col))
                p.drawRoundedRect(QRectF(48, y, 6, 6), 1, 1)

        return cls._create_icon(paint)

    @classmethod
    def draw_drawing_editor_icon(cls) -> QIcon:
        """3D Drafting Pencil on Drawing Sheet."""
        def paint(p: QPainter, w: int, h: int):
            cls._draw_drop_shadow(p, 32, 54, 22, 5)

            p.setPen(QPen(cls.METAL_DARK, 1))
            p.setBrush(QBrush(QColor("#ffffff")))
            p.drawRect(10, 16, 38, 38)
            p.setPen(QPen(QColor("#cbd5e1"), 1))
            p.drawLine(16, 26, 38, 26)
            p.drawLine(16, 34, 38, 34)

            p.setPen(QPen(cls.PLATE_DARK, 1))
            pencil = QPolygon([
                QPoint(26, 44), QPoint(28, 40), QPoint(48, 12), QPoint(54, 16), QPoint(32, 46)
            ])
            p.setBrush(QBrush(cls.PLATE_TOP))
            p.drawPolygon(pencil)

            p.setBrush(QBrush(cls.METAL_DEEP))
            p.drawPolygon(QPolygon([QPoint(26, 44), QPoint(28, 40), QPoint(22, 48)]))

        return cls._create_icon(paint)

    @classmethod
    def draw_ga_pdf_icon(cls) -> QIcon:
        """3D General Arrangement PDF Drawing with Red Official Seal."""
        def paint(p: QPainter, w: int, h: int):
            cls._draw_drop_shadow(p, 32, 54, 22, 5)

            p.setPen(QPen(cls.METAL_DARK, 1))
            p.setBrush(QBrush(QColor("#f8fafc")))
            p.drawRect(12, 10, 36, 46)

            p.setBrush(QBrush(cls.CUT_RED))
            p.drawRect(12, 10, 36, 12)
            p.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
            p.setPen(QPen(QColor("#ffffff")))
            p.drawText(QRectF(12, 10, 36, 12), Qt.AlignmentFlag.AlignCenter, "PDF")

            p.setPen(QPen(cls.DIM_CYAN, 1.5))
            p.drawLine(18, 28, 42, 28)
            p.drawLine(18, 28, 18, 44)
            p.drawLine(42, 28, 42, 44)

        return cls._create_icon(paint)

    @classmethod
    def draw_reports_icon(cls) -> QIcon:
        """3D Custom Reports with 3D Bar Chart Columns."""
        def paint(p: QPainter, w: int, h: int):
            cls._draw_drop_shadow(p, 32, 56, 22, 5)

            p.setPen(QPen(cls.METAL_DARK, 1))
            p.setBrush(QBrush(QColor("#ffffff")))
            p.drawRect(12, 10, 40, 48)

            bars = [(cls.STEEL_TOP, 18, 22), (cls.CONC_SIDE, 28, 30), (cls.PLATE_TOP, 38, 16)]
            for col, x, bh in bars:
                p.setBrush(QBrush(col))
                p.drawRect(x, 50 - bh, 6, bh)

        return cls._create_icon(paint)

    # =========================================================================
    # 7. VIEW CONTROLS
    # =========================================================================

    @classmethod
    def draw_view_list_icon(cls) -> QIcon:
        """3D Stacked Viewports."""
        def paint(p: QPainter, w: int, h: int):
            cls._draw_drop_shadow(p, 32, 54, 22, 5)
            p.setPen(QPen(cls.METAL_DARK, 1))

            p.setBrush(QBrush(cls.METAL_MID))
            p.drawRect(18, 8, 34, 26)

            p.setBrush(QBrush(cls.METAL_LIGHT))
            p.drawRect(12, 16, 34, 26)

            p.setBrush(QBrush(QColor("#ffffff")))
            p.drawRect(6, 24, 34, 26)
            p.setBrush(QBrush(cls.STEEL_WEB))
            p.drawRect(6, 24, 34, 8)

        return cls._create_icon(paint)

    @classmethod
    def draw_new_view_icon(cls) -> QIcon:
        """3D Viewport with Green Addition Badge."""
        def paint(p: QPainter, w: int, h: int):
            cls._draw_drop_shadow(p, 32, 54, 22, 5)

            p.setPen(QPen(cls.STEEL_BORDER, 1))
            p.setBrush(QBrush(QColor("#ffffff")))
            p.drawRect(10, 14, 38, 36)
            p.setBrush(QBrush(cls.STEEL_WEB))
            p.drawRect(10, 14, 38, 8)

            p.setPen(QPen(cls.CONC_BORDER, 1.5))
            p.setBrush(QBrush(cls.CONC_SIDE))
            p.drawEllipse(QPointF(42, 42), 12, 12)
            p.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
            p.setPen(QPen(QColor("#ffffff")))
            p.drawText(QRectF(30, 30, 24, 24), Qt.AlignmentFlag.AlignCenter, "+")

        return cls._create_icon(paint)

    @classmethod
    def draw_clip_plane_icon(cls) -> QIcon:
        """3D Clip Plane Slicing Volume."""
        def paint(p: QPainter, w: int, h: int):
            cls._draw_drop_shadow(p, 32, 56, 24, 5)

            p.setPen(QPen(cls.STEEL_BORDER, 1))
            p.setBrush(QBrush(cls.METAL_MID))
            p.drawPolygon(QPolygon([QPoint(32, 10), QPoint(54, 20), QPoint(32, 30), QPoint(10, 20)]))
            p.drawPolygon(QPolygon([QPoint(10, 20), QPoint(32, 30), QPoint(32, 52), QPoint(10, 42)]))
            p.drawPolygon(QPolygon([QPoint(32, 30), QPoint(54, 20), QPoint(54, 42), QPoint(32, 52)]))

            p.setPen(QPen(cls.DIM_CYAN, 1.5, Qt.DashLine))
            p.setBrush(QBrush(QColor(6, 182, 212, 150)))
            clip = QPolygon([QPoint(4, 26), QPoint(48, 6), QPoint(60, 38), QPoint(16, 58)])
            p.drawPolygon(clip)

        return cls._create_icon(paint)

    @classmethod
    def draw_work_area_icon(cls) -> QIcon:
        """3D Green Work Area Bounding Cage."""
        def paint(p: QPainter, w: int, h: int):
            cls._draw_drop_shadow(p, 32, 56, 24, 5)
            p.setPen(QPen(cls.CONC_SIDE, 2, Qt.DashLine))
            p.setBrush(QBrush(QColor(34, 197, 94, 40)))

            top = QPolygon([QPoint(32, 8), QPoint(56, 20), QPoint(32, 32), QPoint(8, 20)])
            p.drawPolygon(top)
            left = QPolygon([QPoint(8, 20), QPoint(32, 32), QPoint(32, 54), QPoint(8, 42)])
            p.drawPolygon(left)
            right = QPolygon([QPoint(32, 32), QPoint(56, 20), QPoint(56, 42), QPoint(32, 54)])
            p.drawPolygon(right)

        return cls._create_icon(paint)

    @classmethod
    def draw_redraw_icon(cls) -> QIcon:
        """3D Circular Refresh Redraw Arrows."""
        def paint(p: QPainter, w: int, h: int):
            cls._draw_drop_shadow(p, 32, 54, 20, 5)

            p.setPen(QPen(cls.DIM_CYAN, 4, Qt.SolidLine, Qt.RoundCap))
            p.drawArc(QRect(12, 12, 40, 40), 45 * 16, 270 * 16)

            p.setPen(Qt.NoPen)
            p.setBrush(QBrush(cls.DIM_CYAN))
            p.drawPolygon(QPolygon([QPoint(44, 14), QPoint(48, 26), QPoint(36, 22)]))

        return cls._create_icon(paint)

    @classmethod
    def draw_work_plane_icon(cls) -> QIcon:
        """3D Work Plane Coordinate Disk with UCS Triad."""
        def paint(p: QPainter, w: int, h: int):
            cls._draw_drop_shadow(p, 32, 54, 24, 5)

            p.setPen(QPen(cls.STEEL_TOP, 1.5))
            p.setBrush(QBrush(QColor(59, 130, 246, 50)))
            p.drawEllipse(QPointF(32, 36), 24, 14)

            p.setPen(QPen(cls.CUT_RED, 2.5))
            p.drawLine(32, 36, 50, 40)
            p.setPen(QPen(cls.CONC_SIDE, 2.5))
            p.drawLine(32, 36, 44, 28)
            p.setPen(QPen(cls.STEEL_TOP, 2.5))
            p.drawLine(32, 36, 32, 12)

        return cls._create_icon(paint)

    @classmethod
    def draw_rendering_icon(cls) -> QIcon:
        """3D Glossy Rendered Shaded Sphere."""
        def paint(p: QPainter, w: int, h: int):
            cls._draw_drop_shadow(p, 32, 54, 20, 5)

            grad = QRadialGradient(24, 22, 26)
            grad.setColorAt(0, QColor("#ffffff"))
            grad.setColorAt(0.3, cls.STEEL_LIGHT)
            grad.setColorAt(0.7, cls.STEEL_WEB)
            grad.setColorAt(1, cls.STEEL_DEEP)

            p.setPen(QPen(cls.STEEL_BORDER, 1))
            p.setBrush(QBrush(grad))
            p.drawEllipse(QPointF(32, 32), 22, 22)

        return cls._create_icon(paint)

    @classmethod
    def draw_visualize_icon(cls) -> QIcon:
        """3D Camera Aperture / Visualize Lens."""
        def paint(p: QPainter, w: int, h: int):
            cls._draw_drop_shadow(p, 32, 54, 20, 5)

            p.setPen(QPen(cls.METAL_DEEP, 2))
            p.setBrush(QBrush(cls.METAL_LIGHT))
            p.drawEllipse(QPointF(32, 32), 22, 22)

            g = QRadialGradient(26, 26, 16)
            g.setColorAt(0, cls.DIM_CYAN_LIGHT)
            g.setColorAt(1, cls.DIM_CYAN_DARK)
            p.setBrush(QBrush(g))
            p.drawEllipse(QPointF(32, 32), 16, 16)

        return cls._create_icon(paint)

    @classmethod
    def draw_switch_to_3d_icon(cls) -> QIcon:
        """3D Camera Orbit Gimbal / Switch to 3D."""
        def paint(p: QPainter, w: int, h: int):
            cls._draw_drop_shadow(p, 32, 54, 20, 5)

            p.setPen(QPen(cls.DIM_CYAN, 2))
            p.setBrush(Qt.NoBrush)
            p.drawEllipse(QPointF(32, 32), 20, 20)
            p.drawEllipse(QPointF(32, 32), 20, 8)
            p.drawEllipse(QPointF(32, 32), 8, 20)

            p.setPen(Qt.NoPen)
            p.setBrush(QBrush(cls.PLATE_TOP))
            p.drawEllipse(QPointF(32, 32), 4, 4)

        return cls._create_icon(paint)

    @classmethod
    def draw_doc_manager_icon(cls) -> QIcon:
        """3D Technical Document Filing Cabinet."""
        def paint(p: QPainter, w: int, h: int):
            cls._draw_drop_shadow(p, 32, 56, 20, 5)

            p.setPen(QPen(cls.METAL_DEEP, 1))
            p.setBrush(QBrush(cls.STEEL_WEB))
            p.drawRect(14, 12, 36, 44)

            p.setBrush(QBrush(cls.STEEL_TOP))
            p.drawRect(16, 16, 32, 16)
            p.drawRect(16, 36, 32, 16)

            p.setPen(QPen(cls.METAL_LIGHT, 2))
            p.drawLine(28, 24, 36, 24)
            p.drawLine(28, 44, 36, 44)

        return cls._create_icon(paint)

    @classmethod
    def draw_numbering_icon(cls) -> QIcon:
        """3D Part with Glowing Position Number Tag."""
        def paint(p: QPainter, w: int, h: int):
            cls._draw_drop_shadow(p, 32, 54, 22, 5)

            p.setPen(QPen(cls.STEEL_BORDER, 1))
            p.setBrush(QBrush(cls.STEEL_WEB))
            p.drawRect(10, 18, 44, 30)

            p.setPen(QPen(cls.PLATE_DARK, 1.5))
            p.setBrush(QBrush(cls.PLATE_TOP))
            p.drawRoundedRect(QRectF(18, 22, 28, 22), 4, 4)
            p.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
            p.setPen(QPen(cls.STEEL_BORDER))
            p.drawText(QRectF(18, 22, 28, 22), Qt.AlignmentFlag.AlignCenter, "#1")

        return cls._create_icon(paint)

    # =========================================================================
    # 8. ANALYSIS & DESIGN
    # =========================================================================

    @classmethod
    def draw_fea_analysis_icon(cls) -> QIcon:
        """3D FEA Stress Contoured Beam (Blue -> Green -> Red)."""
        def paint(p: QPainter, w: int, h: int):
            cls._draw_drop_shadow(p, 32, 54, 24, 5)

            beam = QPolygon([QPoint(8, 24), QPoint(56, 16), QPoint(56, 40), QPoint(8, 48)])
            p.setPen(QPen(cls.STEEL_BORDER, 1))

            g = QLinearGradient(8, 24, 56, 16)
            g.setColorAt(0.0, QColor("#3b82f6"))
            g.setColorAt(0.3, QColor("#06b6d4"))
            g.setColorAt(0.6, QColor("#22c55e"))
            g.setColorAt(0.8, QColor("#eab308"))
            g.setColorAt(1.0, QColor("#ef4444"))
            p.setBrush(QBrush(g))
            p.drawPolygon(beam)

            p.setPen(QPen(QColor(0, 0, 0, 80), 1))
            for x in [20, 32, 44]:
                p.drawLine(x, 22, x, 44)

        return cls._create_icon(paint)

    @classmethod
    def draw_design_check_icon(cls) -> QIcon:
        """3D Steel Profile Stamped with Green Checkmark Shield."""
        def paint(p: QPainter, w: int, h: int):
            cls._draw_drop_shadow(p, 32, 56, 22, 5)

            p.setPen(QPen(cls.STEEL_BORDER, 1))
            p.setBrush(QBrush(cls.STEEL_WEB))
            p.drawRect(12, 14, 40, 36)

            shield = QPolygon([
                QPoint(32, 18), QPoint(48, 22), QPoint(46, 38), QPoint(32, 50),
                QPoint(18, 38), QPoint(16, 22)
            ])
            p.setPen(QPen(cls.CONC_BORDER, 1.5))
            p.setBrush(QBrush(cls.CONC_SIDE))
            p.drawPolygon(shield)

            p.setPen(QPen(QColor("#ffffff"), 3, Qt.SolidLine, Qt.RoundCap))
            p.drawLine(24, 32, 30, 38)
            p.drawLine(30, 38, 40, 26)

        return cls._create_icon(paint)

    @classmethod
    def draw_code_compliance_icon(cls) -> QIcon:
        """3D Engineering Standard Code Handbook with Gold Seal."""
        def paint(p: QPainter, w: int, h: int):
            cls._draw_drop_shadow(p, 32, 56, 22, 5)

            p.setPen(QPen(cls.STEEL_BORDER, 1))
            p.setBrush(QBrush(QColor("#1e3a8a")))
            p.drawRoundedRect(QRectF(12, 10, 40, 48), 3, 3)

            p.setBrush(QBrush(QColor("#172554")))
            p.drawRect(12, 10, 8, 48)

            p.setPen(QPen(cls.PLATE_DARK, 1.5))
            p.setBrush(QBrush(cls.PLATE_TOP))
            p.drawEllipse(QPointF(34, 34), 10, 10)

            p.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
            p.setPen(QPen(cls.PLATE_DARK))
            p.drawText(QRectF(24, 24, 20, 20), Qt.AlignmentFlag.AlignCenter, "\u00a7")

        return cls._create_icon(paint)

    @classmethod
    def draw_load_comb_icon(cls) -> QIcon:
        """3D Structural Force Vector Arrows Acting on Member."""
        def paint(p: QPainter, w: int, h: int):
            cls._draw_drop_shadow(p, 32, 56, 24, 5)

            p.setPen(QPen(cls.STEEL_BORDER, 1))
            p.setBrush(QBrush(cls.STEEL_WEB))
            p.drawRect(8, 36, 48, 14)

            arrows = [(18, cls.CUT_RED), (32, cls.REBAR_ORANGE), (46, cls.CUT_RED)]
            for x, col in arrows:
                p.setPen(QPen(col, 3))
                p.drawLine(x, 10, x, 34)
                p.setBrush(QBrush(col))
                p.drawPolygon(QPolygon([QPoint(x, 34), QPoint(x - 4, 26), QPoint(x + 4, 26)]))

        return cls._create_icon(paint)

    # =========================================================================
    # 9. RIGHT-SIDE STRIP ICONS
    # =========================================================================

    @classmethod
    def draw_help_icon(cls) -> QIcon:
        """3D Blue Beacon Sphere with Embossed Question Mark."""
        def paint(p: QPainter, w: int, h: int):
            cls._draw_drop_shadow(p, 32, 54, 20, 5)
            grad = QRadialGradient(24, 24, 24)
            grad.setColorAt(0, cls.DIM_CYAN_LIGHT)
            grad.setColorAt(0.7, cls.STEEL_TOP)
            grad.setColorAt(1, cls.STEEL_DEEP)

            p.setPen(QPen(cls.STEEL_BORDER, 1))
            p.setBrush(QBrush(grad))
            p.drawEllipse(QPointF(32, 32), 22, 22)

            p.setFont(QFont("Segoe UI", 24, QFont.Weight.Bold))
            p.setPen(QPen(QColor("#ffffff")))
            p.drawText(QRectF(10, 10, 44, 44), Qt.AlignmentFlag.AlignCenter, "?")

        return cls._create_icon(paint)

    @classmethod
    def draw_properties_icon(cls) -> QIcon:
        """3D Property Inspector Card with Sliders."""
        def paint(p: QPainter, w: int, h: int):
            cls._draw_drop_shadow(p, 32, 54, 20, 5)
            p.setPen(QPen(cls.METAL_DARK, 1))
            p.setBrush(QBrush(QColor("#ffffff")))
            p.drawRoundedRect(QRectF(12, 10, 40, 46), 4, 4)

            p.setPen(QPen(cls.STEEL_TOP, 2))
            p.drawLine(18, 22, 46, 22)
            p.drawLine(18, 34, 46, 34)
            p.drawLine(18, 44, 46, 44)

            p.setBrush(QBrush(cls.PLATE_TOP))
            p.setPen(QPen(cls.PLATE_DARK, 1))
            p.drawEllipse(QPointF(36, 22), 4, 4)
            p.drawEllipse(QPointF(24, 34), 4, 4)
            p.drawEllipse(QPointF(40, 44), 4, 4)

        return cls._create_icon(paint)

    @classmethod
    def draw_components_catalog_icon(cls) -> QIcon:
        """3D Interlocking Metallic Gear & Structural Cube."""
        def paint(p: QPainter, w: int, h: int):
            cls._draw_drop_shadow(p, 32, 54, 20, 5)
            p.setPen(QPen(cls.METAL_DEEP, 1))
            p.setBrush(QBrush(cls.PLATE_TOP))
            p.drawEllipse(QPointF(32, 32), 20, 20)

            p.setBrush(QBrush(cls.METAL_LIGHT))
            p.drawEllipse(QPointF(32, 32), 8, 8)

        return cls._create_icon(paint)

    @classmethod
    def draw_model_tree_icon(cls) -> QIcon:
        """3D Hierarchical Model Tree."""
        def paint(p: QPainter, w: int, h: int):
            cls._draw_drop_shadow(p, 32, 54, 20, 5)

            p.setPen(QPen(cls.METAL_DARK, 2))
            p.drawLine(20, 16, 20, 48)
            p.drawLine(20, 32, 36, 32)
            p.drawLine(20, 48, 36, 48)

            p.setPen(QPen(cls.STEEL_BORDER, 1))
            p.setBrush(QBrush(cls.STEEL_TOP))
            p.drawRect(14, 10, 12, 12)
            p.setBrush(QBrush(cls.CONC_SIDE))
            p.drawRect(36, 26, 12, 12)
            p.setBrush(QBrush(cls.PLATE_TOP))
            p.drawRect(36, 42, 12, 12)

        return cls._create_icon(paint)

    @classmethod
    def draw_trimble_connect_icon(cls) -> QIcon:
        """3D Globe with Glowing Orbital Data Rings."""
        def paint(p: QPainter, w: int, h: int):
            cls._draw_drop_shadow(p, 32, 54, 20, 5)

            grad = QRadialGradient(26, 26, 22)
            grad.setColorAt(0, cls.DIM_CYAN_LIGHT)
            grad.setColorAt(1, cls.DIM_CYAN_DARK)
            p.setPen(QPen(cls.STEEL_BORDER, 1))
            p.setBrush(QBrush(grad))
            p.drawEllipse(QPointF(32, 32), 18, 18)

            p.setPen(QPen(cls.PLATE_TOP, 2))
            p.setBrush(Qt.NoBrush)
            p.drawEllipse(QPointF(32, 32), 24, 8)

        return cls._create_icon(paint)

    @classmethod
    def draw_point_clouds_icon(cls) -> QIcon:
        """3D Volumetric LiDAR Point Cloud Cluster."""
        def paint(p: QPainter, w: int, h: int):
            cls._draw_drop_shadow(p, 32, 54, 20, 5)

            p.setPen(QPen(QColor(148, 163, 184, 100), 1.5, Qt.DashLine))
            p.drawRect(14, 14, 36, 36)

            p.setPen(Qt.NoPen)
            pts = [
                (cls.CUT_RED, 22, 24), (cls.CUT_RED, 28, 20),
                (cls.CONC_SIDE, 32, 34), (cls.CONC_SIDE, 40, 30),
                (cls.DIM_CYAN, 24, 42), (cls.DIM_CYAN, 36, 44), (cls.PLATE_TOP, 42, 22)
            ]
            for col, px, py in pts:
                p.setBrush(QBrush(col))
                p.drawEllipse(QPointF(px, py), 3, 3)

        return cls._create_icon(paint)

    # =========================================================================
    # 10. BOTTOM SELECTION & SNAP ICONS
    # =========================================================================

    @classmethod
    def draw_sel_components_icon(cls) -> QIcon:
        """3D Select Components Switch."""
        def paint(p: QPainter, w: int, h: int):
            p.setPen(QPen(cls.PLATE_DARK, 1))
            p.setBrush(QBrush(cls.PLATE_TOP))
            p.drawPolygon(QPolygon([QPoint(12, 20), QPoint(52, 20), QPoint(44, 48), QPoint(20, 48)]))
            p.setBrush(QBrush(cls.METAL_LIGHT))
            p.drawEllipse(QPointF(32, 34), 5, 5)

        return cls._create_icon(paint)

    @classmethod
    def draw_sel_assemblies_icon(cls) -> QIcon:
        """3D Select Assemblies Switch (Bounding Box)."""
        def paint(p: QPainter, w: int, h: int):
            p.setPen(QPen(cls.STEEL_TOP, 2, Qt.DashLine))
            p.setBrush(QBrush(QColor(59, 130, 246, 40)))
            p.drawRect(10, 10, 44, 44)
            p.setPen(QPen(cls.STEEL_BORDER, 1))
            p.setBrush(QBrush(cls.STEEL_WEB))
            p.drawRect(20, 20, 24, 24)

        return cls._create_icon(paint)

    @classmethod
    def draw_sel_main_parts_icon(cls) -> QIcon:
        """3D Select Main Parts Switch (Primary Column)."""
        def paint(p: QPainter, w: int, h: int):
            p.setPen(QPen(cls.STEEL_BORDER, 1))
            p.setBrush(QBrush(cls.STEEL_TOP))
            p.drawRect(14, 10, 36, 10)
            p.drawRect(26, 20, 12, 24)
            p.drawRect(14, 44, 36, 10)

        return cls._create_icon(paint)

    @classmethod
    def draw_sel_secondary_parts_icon(cls) -> QIcon:
        """3D Select Secondary Parts Switch (Clip Angle)."""
        def paint(p: QPainter, w: int, h: int):
            p.setPen(QPen(cls.PLATE_DARK, 1))
            p.setBrush(QBrush(cls.PLATE_TOP))
            angle = QPolygon([
                QPoint(16, 12), QPoint(28, 12), QPoint(28, 40),
                QPoint(48, 40), QPoint(48, 52), QPoint(16, 52)
            ])
            p.drawPolygon(angle)

        return cls._create_icon(paint)

    @classmethod
    def draw_sel_ref_models_icon(cls) -> QIcon:
        """3D Select Reference Models Switch."""
        return cls.draw_ref_model_icon()

    @classmethod
    def draw_snap_ortho_icon(cls) -> QIcon:
        """3D Ortho Drafting Bracket."""
        def paint(p: QPainter, w: int, h: int):
            p.setPen(QPen(cls.DIM_CYAN, 3))
            p.drawLine(14, 14, 14, 50)
            p.drawLine(14, 50, 50, 50)
            p.setPen(QPen(cls.CUT_RED, 2))
            p.drawRect(14, 38, 12, 12)

        return cls._create_icon(paint)

    @classmethod
    def draw_snap_grid_icon(cls) -> QIcon:
        """3D Snap to Grid / Lines."""
        def paint(p: QPainter, w: int, h: int):
            p.setPen(QPen(cls.DIM_CYAN, 2.5))
            p.drawLine(10, 32, 54, 32)
            p.drawLine(32, 10, 32, 54)
            p.setBrush(QBrush(cls.GOLD_MID))
            p.drawEllipse(QPointF(32, 32), 6, 6)

        return cls._create_icon(paint)

    @classmethod
    def draw_snap_endpoint_icon(cls) -> QIcon:
        """3D Snap to Endpoints (Isometric Green Box)."""
        def paint(p: QPainter, w: int, h: int):
            p.setPen(QPen(cls.CONC_BORDER, 1.5))
            p.setBrush(QBrush(cls.CONC_SIDE))
            p.drawRect(16, 16, 32, 32)
            p.setBrush(QBrush(cls.CONC_LIGHT))
            p.drawRect(22, 22, 20, 20)

        return cls._create_icon(paint)

    @classmethod
    def draw_snap_midpoint_icon(cls) -> QIcon:
        """3D Snap to Midpoints (Isometric Cyan Triangle)."""
        def paint(p: QPainter, w: int, h: int):
            p.setPen(QPen(cls.DIM_CYAN_DARK, 1.5))
            p.setBrush(QBrush(cls.DIM_CYAN))
            tri = QPolygon([QPoint(32, 12), QPoint(54, 50), QPoint(10, 50)])
            p.drawPolygon(tri)
            p.setBrush(QBrush(cls.DIM_CYAN_LIGHT))
            tri_in = QPolygon([QPoint(32, 24), QPoint(44, 46), QPoint(20, 46)])
            p.drawPolygon(tri_in)

        return cls._create_icon(paint)

    @classmethod
    def draw_snap_intersection_icon(cls) -> QIcon:
        """3D Snap to Intersections (Red Volumetric Cross)."""
        def paint(p: QPainter, w: int, h: int):
            p.setPen(QPen(cls.CUT_RED_DARK, 6, Qt.SolidLine, Qt.RoundCap))
            p.drawLine(14, 14, 50, 50)
            p.drawLine(14, 50, 50, 14)
            p.setPen(QPen(cls.CUT_RED_LIGHT, 3, Qt.SolidLine, Qt.RoundCap))
            p.drawLine(14, 14, 50, 50)
            p.drawLine(14, 50, 50, 14)

        return cls._create_icon(paint)

    @classmethod
    def draw_snap_perpendicular_icon(cls) -> QIcon:
        """3D Snap to Perpendicular."""
        def paint(p: QPainter, w: int, h: int):
            p.setPen(QPen(cls.STEEL_TOP, 3))
            p.drawLine(10, 46, 54, 46)
            p.drawLine(32, 14, 32, 46)
            p.setPen(QPen(cls.DIM_CYAN, 2))
            p.drawRect(32, 34, 12, 12)

        return cls._create_icon(paint)

    @classmethod
    def draw_snap_extension_icon(cls) -> QIcon:
        """3D Snap to Extension Lines."""
        def paint(p: QPainter, w: int, h: int):
            p.setPen(QPen(cls.DIM_CYAN, 2.5, Qt.DashLine))
            p.drawLine(10, 50, 50, 14)
            p.setPen(QPen(cls.CUT_RED, 2))
            p.drawEllipse(QPointF(50, 14), 6, 6)

        return cls._create_icon(paint)

    @classmethod
    def draw_snap_geometry_icon(cls) -> QIcon:
        """3D Snap to Geometry Lines / Circle Centers."""
        def paint(p: QPainter, w: int, h: int):
            p.setPen(QPen(cls.STEEL_TOP, 2.5))
            p.setBrush(Qt.NoBrush)
            p.drawEllipse(QPointF(32, 32), 20, 20)
            p.setPen(QPen(cls.CUT_RED, 2))
            p.drawEllipse(QPointF(32, 32), 4, 4)

        return cls._create_icon(paint)

    @classmethod
    def draw_sel_objects_in_components_icon(cls) -> QIcon:
        """3D Select Objects in Components Switch."""
        def paint(p: QPainter, w: int, h: int):
            p.setPen(QPen(cls.METAL_MID, 1, Qt.DashLine))
            p.setBrush(QBrush(QColor(148, 163, 184, 30)))
            p.drawPolygon(QPolygon([QPoint(12, 20), QPoint(52, 20), QPoint(44, 48), QPoint(20, 48)]))
            p.setPen(QPen(cls.PLATE_DARK, 1))
            p.setBrush(QBrush(cls.PLATE_TOP))
            p.drawRect(24, 26, 16, 16)
        return cls._create_icon(paint)

    @classmethod
    def draw_sel_objects_in_assemblies_icon(cls) -> QIcon:
        """3D Select Objects in Assemblies Switch."""
        def paint(p: QPainter, w: int, h: int):
            p.setPen(QPen(cls.STEEL_TOP, 1.5, Qt.DashLine))
            p.setBrush(QBrush(QColor(59, 130, 246, 20)))
            p.drawRect(10, 10, 44, 44)
            p.setPen(QPen(cls.STEEL_BORDER, 1))
            p.setBrush(QBrush(cls.STEEL_WEB))
            p.drawRect(16, 16, 16, 32)
        return cls._create_icon(paint)

    @classmethod
    def draw_sel_parts_icon(cls) -> QIcon:
        """3D Select Parts Switch."""
        def paint(p: QPainter, w: int, h: int):
            p.setPen(QPen(cls.STEEL_BORDER, 1))
            p.setBrush(QBrush(cls.STEEL_TOP))
            p.drawRect(12, 12, 40, 10)
            p.drawRect(26, 22, 12, 20)
            p.drawRect(12, 42, 40, 10)
        return cls._create_icon(paint)

    @classmethod
    def draw_sel_surface_treatments_icon(cls) -> QIcon:
        """3D Select Surface Treatments Switch."""
        def paint(p: QPainter, w: int, h: int):
            p.setPen(QPen(cls.METAL_DARK, 1))
            p.setBrush(QBrush(cls.METAL_MID, Qt.DiagCrossPattern))
            p.drawRect(12, 12, 40, 40)
        return cls._create_icon(paint)

    @classmethod
    def draw_sel_points_icon(cls) -> QIcon:
        """3D Select Points Switch."""
        def paint(p: QPainter, w: int, h: int):
            p.setPen(QPen(cls.DIM_CYAN, 2))
            p.drawLine(16, 32, 48, 32)
            p.drawLine(32, 16, 32, 48)
            p.setPen(QPen(cls.CUT_RED, 1))
            p.setBrush(QBrush(cls.CUT_RED))
            p.drawEllipse(QPointF(32, 32), 4, 4)
        return cls._create_icon(paint)

    @classmethod
    def draw_sel_construction_lines_icon(cls) -> QIcon:
        """3D Select Construction Lines / Circles Switch."""
        def paint(p: QPainter, w: int, h: int):
            p.setPen(QPen(cls.DIM_CYAN, 2, Qt.DashLine))
            p.drawLine(10, 54, 54, 10)
            p.drawEllipse(QPointF(32, 32), 16, 16)
        return cls._create_icon(paint)

    @classmethod
    def draw_sel_grids_icon(cls) -> QIcon:
        """3D Select Grids Switch."""
        def paint(p: QPainter, w: int, h: int):
            p.setPen(QPen(cls.METAL_MID, 2))
            p.drawLine(12, 20, 52, 20)
            p.drawLine(12, 44, 52, 44)
            p.drawLine(20, 12, 20, 52)
            p.drawLine(44, 12, 44, 52)
            p.setPen(QPen(cls.STEEL_TOP, 1.5))
            p.setBrush(QBrush(cls.METAL_LIGHT))
            p.drawEllipse(QPointF(20, 12), 6, 6)
        return cls._create_icon(paint)

    @classmethod
    def draw_sel_cuts_icon(cls) -> QIcon:
        """3D Select Cuts and Fittings Switch."""
        def paint(p: QPainter, w: int, h: int):
            p.setPen(QPen(cls.STEEL_BORDER, 1))
            p.setBrush(QBrush(cls.STEEL_TOP))
            poly = QPolygon([QPoint(12, 14), QPoint(36, 14), QPoint(50, 28), QPoint(50, 50), QPoint(12, 50)])
            p.drawPolygon(poly)
            p.setPen(QPen(cls.CUT_RED, 2.5, Qt.DashLine))
            p.drawLine(36, 14, 50, 28)
        return cls._create_icon(paint)

    @classmethod
    def draw_sel_welds_icon(cls) -> QIcon:
        """3D Select Welds Switch."""
        def paint(p: QPainter, w: int, h: int):
            p.setPen(QPen(cls.CUT_RED_DARK, 1.5))
            p.setBrush(QBrush(cls.CUT_RED))
            weld_tri = QPolygon([QPoint(14, 48), QPoint(50, 48), QPoint(50, 14)])
            p.drawPolygon(weld_tri)
        return cls._create_icon(paint)

    @classmethod
    def draw_sel_rebar_icon(cls) -> QIcon:
        """3D Select Reinforcement Switch."""
        def paint(p: QPainter, w: int, h: int):
            p.setPen(QPen(cls.REBAR_ORANGE, 4, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            p.setBrush(Qt.NoBrush)
            path = QPainterPath()
            path.moveTo(14, 48)
            path.lineTo(14, 18)
            path.quadTo(14, 12, 20, 12)
            path.lineTo(46, 12)
            path.quadTo(52, 12, 52, 18)
            path.lineTo(52, 36)
            p.drawPath(path)
        return cls._create_icon(paint)

    @classmethod
    def draw_snap_center_icon(cls) -> QIcon:
        """3D Snap to Centers (Circle with Centered Cross)."""
        def paint(p: QPainter, w: int, h: int):
            p.setPen(QPen(cls.CONC_SIDE, 2))
            p.setBrush(Qt.NoBrush)
            p.drawEllipse(QPointF(32, 32), 18, 18)
            p.setPen(QPen(cls.CUT_RED, 2))
            p.drawLine(24, 32, 40, 32)
            p.drawLine(32, 24, 32, 40)
        return cls._create_icon(paint)

    @classmethod
    def draw_snap_nearest_icon(cls) -> QIcon:
        """3D Snap to Nearest Points (Hourglass Symbol)."""
        def paint(p: QPainter, w: int, h: int):
            p.setPen(QPen(cls.STEEL_TOP, 2))
            p.drawLine(10, 48, 54, 48)
            p.setPen(QPen(cls.DIM_CYAN_DARK, 1.5))
            p.setBrush(QBrush(cls.DIM_CYAN))
            hg = QPolygon([QPoint(20, 16), QPoint(44, 16), QPoint(20, 40), QPoint(44, 40)])
            p.drawPolygon(hg)
        return cls._create_icon(paint)

    @classmethod
    def draw_snap_free_icon(cls) -> QIcon:
        """3D Snap to Any Position (Free)."""
        def paint(p: QPainter, w: int, h: int):
            p.setPen(QPen(cls.METAL_DARK, 2))
            p.drawLine(20, 12, 20, 36)
            p.drawLine(12, 20, 36, 20)
            p.setPen(QPen(cls.CUT_RED, 2))
            p.setBrush(QBrush(cls.GOLD_MID))
            p.drawEllipse(QPointF(42, 42), 6, 6)
        return cls._create_icon(paint)

    @classmethod
    def draw_snap_ref_points_icon(cls) -> QIcon:
        """3D Snap to Reference Lines and Points (Master 1)."""
        def paint(p: QPainter, w: int, h: int):
            p.setPen(QPen(cls.GOLD_MID, 2.5, Qt.DashLine))
            p.drawLine(10, 50, 50, 10)
            p.setPen(QPen(cls.STEEL_BORDER, 1))
            p.setBrush(QBrush(cls.GOLD_LIGHT))
            p.drawEllipse(QPointF(30, 30), 6, 6)
        return cls._create_icon(paint)

    @classmethod
    def draw_snap_geom_points_icon(cls) -> QIcon:
        """3D Snap to Geometry Lines and Points (Master 2)."""
        def paint(p: QPainter, w: int, h: int):
            p.setPen(QPen(cls.STEEL_TOP, 2.5))
            p.drawLine(10, 50, 50, 10)
            p.setPen(QPen(cls.CUT_RED_DARK, 1))
            p.setBrush(QBrush(cls.CUT_RED))
            p.drawRect(26, 26, 8, 8)
        return cls._create_icon(paint)

    @classmethod
    def draw_pin_icon(cls) -> QIcon:
        """Authentic Tekla Contextual Toolbar Pin Icon."""
        def paint(p: QPainter, w: int, h: int):
            p.setRenderHint(QPainter.Antialiasing, True)
            p.setPen(QPen(QColor("#94a3b8"), 2.0, Qt.SolidLine, Qt.RoundCap))
            p.drawLine(QPointF(w * 0.45, h * 0.55), QPointF(w * 0.22, h * 0.78))
            p.setPen(QPen(QColor("#0f172a"), 1.2))
            p.setBrush(QBrush(QColor("#0284c7")))
            p.drawRoundedRect(QRectF(w * 0.38, h * 0.30, w * 0.30, h * 0.30), 2, 2)
            p.setBrush(QBrush(QColor("#38bdf8")))
            p.drawEllipse(QPointF(w * 0.70, h * 0.28), 3.5, 3.5)
        return cls._create_icon(paint)

    # =========================================================================
    # MASTER GET_ICON LOOKUP & AUTHENTIC BITMAP BRIDGE
    # =========================================================================

    @classmethod
    def get_bitmap_filename_for_tool(cls, key: str) -> Optional[str]:
        """Maps tool key to authentic Tekla bitmap filename if matched."""
        if not key:
            return None
        if key in cls.AUTHENTIC_TEKLA_BITMAPS:
            return cls.AUTHENTIC_TEKLA_BITMAPS[key]
        for pattern, bmp in cls.AUTHENTIC_TEKLA_BITMAPS.items():
            if pattern in key:
                return bmp
        return None

    @classmethod
    def load_tekla_bitmap(cls, bmp_name: str) -> Optional[QIcon]:
        """
        Loads an authentic Tekla Structures 2022 bitmap from the Bitmaps directory,
        applies smart transparency keying to legacy silver/gray/magenta background pixels,
        and generates a high-resolution, multi-DPI QIcon (32x32 standard, 64x64 HiDPI).
        """
        if not bmp_name:
            return None
        if bmp_name in cls._bitmap_cache:
            return cls._bitmap_cache[bmp_name]

        if not os.path.exists(cls.TEKLA_BITMAPS_DIR):
            return None

        # Resolve candidate paths (with or without _big)
        candidates = [bmp_name]
        if "_big.bmp" in bmp_name:
            candidates.append(bmp_name.replace("_big.bmp", ".bmp"))
        elif bmp_name.endswith(".bmp"):
            candidates.append(bmp_name[:-4] + "_big.bmp")

        bmp_path = None
        for cand in candidates:
            p = os.path.join(cls.TEKLA_BITMAPS_DIR, cand)
            if os.path.exists(p):
                bmp_path = p
                break

        if not bmp_path:
            return None

        img = QImage(bmp_path).convertToFormat(QImage.Format_ARGB32)
        if img.isNull():
            return None

        # Detect background color for keying (from top-left corner)
        bg = img.pixelColor(0, 0)
        bg_r, bg_g, bg_b = bg.red(), bg.green(), bg.blue()
        is_key_color = (
            (abs(bg_r - 192) < 25 and abs(bg_g - 192) < 25 and abs(bg_b - 192) < 25) or
            (bg_r > 240 and bg_g > 240 and bg_b > 240) or
            (bg_r > 240 and bg_g < 20 and bg_b > 240)
        )
        if is_key_color:
            for y in range(img.height()):
                for x in range(img.width()):
                    c = img.pixelColor(x, y)
                    if abs(c.red() - bg_r) < 18 and abs(c.green() - bg_g) < 18 and abs(c.blue() - bg_b) < 18:
                        img.setPixelColor(x, y, QColor(0, 0, 0, 0))

        src_pix = QPixmap.fromImage(img)
        icon = QIcon()

        # HiDPI 64x64 pixmap
        pix64 = QPixmap(64, 64)
        pix64.fill(Qt.GlobalColor.transparent)
        p64 = QPainter(pix64)
        p64.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        p64.drawPixmap(QRect(8, 8, 48, 48), src_pix)
        p64.end()
        pix64.setDevicePixelRatio(2.0)
        icon.addPixmap(pix64)

        # Standard 32x32 pixmap
        pix32 = QPixmap(32, 32)
        pix32.fill(Qt.GlobalColor.transparent)
        p32 = QPainter(pix32)
        p32.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        p32.drawPixmap(QRect(4, 4, 24, 24), src_pix)
        p32.end()
        icon.addPixmap(pix32)

        cls._bitmap_cache[bmp_name] = icon
        return icon

    @classmethod
    def get_icon(cls, name: str) -> QIcon:
        """
        Convenient, robust lookup mapper for ALL Tekla ribbon tools,
        right-side strip buttons, and bottom snap/selection switches.
        """
        if not name:
            return cls.draw_beam_icon()

        key = name.lower().strip()
        if key in cls._cache:
            return cls._cache[key]

        # Check authentic Tekla Structures 2022 bitmap bridge first
        if cls.USE_AUTHENTIC_BITMAPS and os.path.exists(cls.TEKLA_BITMAPS_DIR):
            bmp_file = cls.get_bitmap_filename_for_tool(key)
            if bmp_file:
                bmp_icon = cls.load_tekla_bitmap(bmp_file)
                if bmp_icon is not None and not bmp_icon.isNull():
                    cls._cache[key] = bmp_icon
                    return bmp_icon

        icon: QIcon

        # --- Steel ---
        if "polybeam" in key:
            icon = cls.draw_polybeam_icon()
        elif "curved" in key or "arc" in key:
            icon = cls.draw_curved_beam_icon()
        elif "column" in key:
            icon = cls.draw_column_icon()
        elif "beam" in key:
            icon = cls.draw_beam_icon()
        elif "plate" in key or "flange" in key:
            icon = cls.draw_plate_icon()
        elif "bolt" in key:
            icon = cls.draw_bolt_icon()
        elif "weld" in key:
            icon = cls.draw_weld_icon()
        elif "connection" in key:
            icon = cls.draw_connections_icon()
        elif "plugin" in key:
            icon = cls.draw_plugins_icon()
        elif "move" in key or "copy" in key or "transform" in key:
            icon = cls.draw_transform_icon()
        elif "offshore" in key or "subsea" in key or "marine" in key:
            icon = cls.draw_offshore_icon()
        elif "vessel" in key or "tank" in key or "sphere" in key:
            icon = cls.draw_vessels_icon()
        elif "bridge" in key or "tower" in key or "mast" in key:
            icon = cls.draw_bridges_icon()
        elif "industrial" in key or "energy" in key or "conveyor" in key or "chute" in key or "peb" in key:
            icon = cls.draw_industrial_icon()
        elif "detail" in key or "camber" in key or "nesting" in key:
            icon = cls.draw_detailing_icon()

        # --- Concrete ---
        elif "strip" in key:
            icon = cls.draw_strip_footing_icon()
        elif "footing" in key or "foundation" in key:
            icon = cls.draw_footing_icon()
        elif "slab" in key:
            icon = cls.draw_slab_icon()
        elif "wall" in key or "panel" in key:
            icon = cls.draw_wall_icon()

        # --- Rebar ---
        elif "crossing" in key:
            icon = cls.draw_rebar_crossing_icon()
        elif "longitudinal" in key:
            icon = cls.draw_rebar_longitudinal_icon()
        elif "face" in key:
            icon = cls.draw_rebar_by_face_icon()
        elif "guideline" in key:
            icon = cls.draw_rebar_by_guidelines_icon()
        elif "group" in key:
            icon = cls.draw_rebar_group_icon()
        elif "single" in key:
            icon = cls.draw_rebar_single_icon()
        elif "mesh" in key:
            icon = cls.draw_rebar_mesh_icon()
        elif "strand" in key or "tendon" in key:
            icon = cls.draw_rebar_strand_icon()
        elif "coupler" in key:
            icon = cls.draw_rebar_coupler_icon()
        elif "anchor" in key:
            icon = cls.draw_rebar_anchor_icon()
        elif "rebar" in key or "bar" in key:
            icon = cls.draw_rebar_crossing_icon()

        # --- Edit ---
        elif "measure" in key or "dimension" in key:
            icon = cls.draw_measure_icon()
        elif "cut" in key or "fit" in key or "split" in key or "chamfer" in key:
            icon = cls.draw_polygon_cut_icon()
        elif "grid view" in key:
            icon = cls.draw_grid_views_icon()
        elif "grid" in key:
            icon = cls.draw_grid_icon()
        elif "ref model" in key or "reference" in key:
            icon = cls.draw_ref_model_icon()

        # --- Manage & Collaborate ---
        elif "read in" in key or "download" in key:
            icon = cls.draw_read_in_icon()
        elif "write out" in key or "commit" in key:
            icon = cls.draw_write_out_icon()
        elif "sharing" in key or "share" in key or "collab" in key:
            icon = cls.draw_model_sharing_icon()
        elif "smart organizer" in key or "smart_organizer" in key:
            icon = cls.draw_smart_organizer_icon()
        elif "organizer" in key:
            icon = cls.draw_smart_organizer_icon()
        elif "unlock" in key:
            icon = cls.draw_unlock_icon()
        elif "lock" in key:
            icon = cls.draw_lock_icon()
        elif "heatmap" in key or "colorize" in key:
            icon = cls.draw_heatmap_icon()
        elif "isolate" in key or "ghost" in key:
            icon = cls.draw_isolate_icon()
        elif "diff" in key:
            icon = cls.draw_diff_icon()
        elif "phase" in key:
            icon = cls.draw_phase_icon()
        elif "clash" in key or "collision" in key:
            icon = cls.draw_clash_check_icon()
        elif "bom" in key or "bill of material" in key:
            icon = cls.draw_bom_report_icon()
        elif "dstv" in key or "nc" in key:
            icon = cls.draw_dstv_nc_icon()

        # --- Drawings & Reports ---
        elif "shop canvas" in key or "canvas" in key:
            icon = cls.draw_shop_canvas_icon()
        elif "tile" in key:
            icon = cls.draw_tile_views_icon()
        elif "dwg list" in key or "drawing list" in key:
            icon = cls.draw_drawing_list_icon()
        elif "dwg editor" in key or "sheet editor" in key or "drawing editor" in key:
            icon = cls.draw_drawing_editor_icon()
        elif "ga pdf" in key or "pdf" in key:
            icon = cls.draw_ga_pdf_icon()
        elif "report" in key:
            icon = cls.draw_reports_icon()

        # --- View Controls ---
        elif "new view" in key:
            icon = cls.draw_new_view_icon()
        elif "view list" in key:
            icon = cls.draw_view_list_icon()
        elif "clip" in key:
            icon = cls.draw_clip_plane_icon()
        elif "work area" in key or "area" in key:
            icon = cls.draw_work_area_icon()
        elif "redraw" in key or "refresh" in key:
            icon = cls.draw_redraw_icon()
        elif "work plane" in key or "ucs" in key:
            icon = cls.draw_work_plane_icon()
        elif "rendering" in key or "shade" in key:
            icon = cls.draw_rendering_icon()
        elif "visualize" in key:
            icon = cls.draw_visualize_icon()
        elif "switch to 3d" in key or "3d iso" in key:
            icon = cls.draw_switch_to_3d_icon()
        elif "document manager" in key or "doc manager" in key:
            icon = cls.draw_doc_manager_icon()
        elif "numbering" in key:
            icon = cls.draw_numbering_icon()

        # --- Analysis & Design ---
        elif "fea" in key or "finite element" in key:
            icon = cls.draw_fea_analysis_icon()
        elif "design check" in key or "check" in key:
            icon = cls.draw_design_check_icon()
        elif "compliance" in key or "code" in key:
            icon = cls.draw_code_compliance_icon()
        elif "load" in key or "combination" in key:
            icon = cls.draw_load_comb_icon()

        # --- Right Side Strip ---
        elif "help" in key or "instructor" in key or key == "help":
            icon = cls.draw_help_icon()
        elif "propert" in key:
            icon = cls.draw_properties_icon()
        elif "application" in key or "component" in key or key == "applications":
            icon = cls.draw_components_catalog_icon()
        elif "model_tree" in key or "tree" in key or "inquirer" in key:
            icon = cls.draw_model_tree_icon()
        elif "connect" in key or "trimble" in key:
            icon = cls.draw_trimble_connect_icon()
        elif "point_cloud" in key or "cloud" in key:
            icon = cls.draw_point_clouds_icon()

        # --- Bottom Selection Switches ---
        elif "objects in comp" in key:
            icon = cls.draw_sel_objects_in_components_icon()
        elif "sel_comp" in key or "select comp" in key:
            icon = cls.draw_sel_components_icon()
        elif "objects in assem" in key:
            icon = cls.draw_sel_objects_in_assemblies_icon()
        elif "sel_assem" in key or "select assem" in key:
            icon = cls.draw_sel_assemblies_icon()
        elif "main_part" in key or "select main" in key:
            icon = cls.draw_sel_main_parts_icon()
        elif "secondary_part" in key or "select sec" in key:
            icon = cls.draw_sel_secondary_parts_icon()
        elif "surface treatment" in key:
            icon = cls.draw_sel_surface_treatments_icon()
        elif "construction line" in key:
            icon = cls.draw_sel_construction_lines_icon()
        elif "select point" in key or "sel_point" in key:
            icon = cls.draw_sel_points_icon()
        elif "select grid" in key or "sel_grid" in key:
            icon = cls.draw_sel_grids_icon()
        elif "select cut" in key or "sel_cut" in key or "fitting" in key:
            icon = cls.draw_sel_cuts_icon()
        elif "select weld" in key or "sel_weld" in key:
            icon = cls.draw_sel_welds_icon()
        elif "select rebar" in key or "reinforcement" in key:
            icon = cls.draw_sel_rebar_icon()
        elif "select part" in key or "sel_part" in key:
            icon = cls.draw_sel_parts_icon()
        elif "ref_model" in key or "select ref" in key:
            icon = cls.draw_sel_ref_models_icon()

        # --- Bottom Snap Switches ---
        elif "ortho" in key:
            icon = cls.draw_snap_ortho_icon()
        elif "ref line" in key or "snap to ref" in key:
            icon = cls.draw_snap_ref_points_icon()
        elif "geom line" in key or "snap to geom" in key:
            icon = cls.draw_snap_geom_points_icon()
        elif "center" in key or "snap to center" in key:
            icon = cls.draw_snap_center_icon()
        elif "endpoint" in key or "snap to endpoint" in key or "points or end" in key:
            icon = cls.draw_snap_endpoint_icon()
        elif "midpoint" in key or "snap to midpoint" in key or "mid point" in key:
            icon = cls.draw_snap_midpoint_icon()
        elif "intersect" in key or "snap to intersect" in key:
            icon = cls.draw_snap_intersection_icon()
        elif "perp" in key or "snap to perp" in key:
            icon = cls.draw_snap_perpendicular_icon()
        elif "ext" in key or "snap to ext" in key:
            icon = cls.draw_snap_extension_icon()
        elif "nearest" in key or "snap to nearest" in key or "points on line" in key:
            icon = cls.draw_snap_nearest_icon()
        elif "any position" in key or "free" in key:
            icon = cls.draw_snap_free_icon()
        elif "snap" in key or "grid" in key:
            icon = cls.draw_snap_grid_icon()
        elif "pin" in key:
            icon = cls.draw_pin_icon()

        # Fallback
        else:
            icon = cls.draw_beam_icon()

        cls._cache[key] = icon
        return icon
