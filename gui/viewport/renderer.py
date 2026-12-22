"""
renderer.py - Tekla Structures 2022 Multi-Pass Viewport Render Pipeline.

Decomposed modular constructive geometry render pipeline for Nextructures OpenBIM:
- Pass 1: Background, Coordinate Grid, Workplane, and Floor Datums
- Pass 2: Primary Constructive Solids (Beams, Columns, Plates, Slabs, Walls)
- Pass 3: Constructive Cuts, Fittings, Chamfers, and Modifiers
- Pass 4: Fasteners, Bolts, Welds, Rebars, Embeds, and Shear Studs
- Pass 5: Direct Manipulation Handles, Dimension Badges, and Snapping Indicators
- Pass 6: Viewport 2D HUD Overlays (Coordinate Box, Distance Tracker, Navigation Gizmo)

Integrates representation tiers (Wireframe, Shaded, Grayscale, Rendered, ShowOnlySelected)
and adaptive Level of Detail (LOD) degradation.

Strict Zero-Emoji Policy Enforced.
"""

from __future__ import annotations
import math
from typing import Dict, Any, List, Optional, Tuple
from PySide6.QtCore import Qt, QPointF, QRectF
from PySide6.QtGui import QPainter, QColor, QPen, QBrush, QPolygonF, QFont

from gui.viewport.camera import ViewportCamera
from gui.viewport.representation_controller import RepresentationController, RepresentationTier
from gui.viewport.tool_controller import ViewportToolController, SnapType
from gui.viewport.direct_manipulation import DirectManipulationController, DMHandle, DMHandleType


class ViewportRenderer:
    """
    Constructive geometry rendering engine coordinating all draw passes.
    """

    def __init__(
        self,
        camera: ViewportCamera,
        rep_controller: RepresentationController,
        tool_controller: ViewportToolController,
        dm_controller: DirectManipulationController
    ) -> None:
        self.camera: ViewportCamera = camera
        self.rep_controller: RepresentationController = rep_controller
        self.tool_controller: ViewportToolController = tool_controller
        self.dm_controller: DirectManipulationController = dm_controller

        # Rendering options
        self.show_grid: bool = True
        self.show_workplane: bool = True
        self.show_dimensions: bool = True
        self.show_snap_indicators: bool = True
        self.background_color: QColor = QColor("#0f172a")  # Deep slate background

    # -------------------------------------------------------------------------
    # Master Render Loop
    # -------------------------------------------------------------------------

    def render_scene(
        self,
        painter: QPainter,
        viewport_width: float,
        viewport_height: float,
        scene_objects: List[Dict[str, Any]],
        selected_ids: List[Any],
        grid_data: Optional[Dict[str, Any]] = None
    ) -> None:
        """
        Executes all 6 rendering passes in strict z-order.
        """
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        # Pass 1: Grid, Floor Datums, and Workplane
        self.render_pass_environment(painter, viewport_width, viewport_height, grid_data)

        # Pass 2 & 3: Primary & Secondary Constructive Solids
        self.render_pass_solids(painter, viewport_width, viewport_height, scene_objects, selected_ids)

        # Pass 4: Fasteners, Welds, and Rebars
        self.render_pass_fasteners(painter, viewport_width, viewport_height, scene_objects, selected_ids)

        # Pass 5: Direct Manipulation & Snapping
        self.render_pass_manipulation(painter, viewport_width, viewport_height)

        # Pass 6: 2D HUD Overlays
        self.render_pass_hud(painter, viewport_width, viewport_height)

    # -------------------------------------------------------------------------
    # Pass 1: Environment & Grid
    # -------------------------------------------------------------------------

    def render_pass_environment(
        self,
        painter: QPainter,
        width: float,
        height: float,
        grid_data: Optional[Dict[str, Any]]
    ) -> None:
        """Renders 3D coordinate grid lines and floor datum planes."""
        if not self.show_grid:
            return

        grid = grid_data or {
            "x_coords": [0.0, 6000.0, 12000.0, 18000.0],
            "y_coords": [0.0, 6000.0, 12000.0],
            "z_coords": [0.0, 3600.0, 7200.0]
        }

        pen_grid = QPen(QColor("#334155"), 1.0, Qt.PenStyle.DashLine)
        painter.setPen(pen_grid)

        x_list = grid.get("x_coords", [0.0, 6000.0])
        y_list = grid.get("y_coords", [0.0, 6000.0])
        min_x, max_x = min(x_list), max(x_list)
        min_y, max_y = min(y_list), max(y_list)

        # Draw X grid lines
        for y in y_list:
            p1 = self.camera.project_to_screen(min_x, y, 0.0, width, height)
            p2 = self.camera.project_to_screen(max_x, y, 0.0, width, height)
            painter.drawLine(QPointF(p1[0], p1[1]), QPointF(p2[0], p2[1]))

        # Draw Y grid lines
        for x in x_list:
            p1 = self.camera.project_to_screen(x, min_y, 0.0, width, height)
            p2 = self.camera.project_to_screen(x, max_y, 0.0, width, height)
            painter.drawLine(QPointF(p1[0], p1[1]), QPointF(p2[0], p2[1]))

    # -------------------------------------------------------------------------
    # Pass 2 & 3: Constructive Solids
    # -------------------------------------------------------------------------

    def render_pass_solids(
        self,
        painter: QPainter,
        width: float,
        height: float,
        scene_objects: List[Dict[str, Any]],
        selected_ids: List[Any]
    ) -> None:
        """Renders structural parts (beams, columns, plates) respecting representation mode."""
        for obj in scene_objects:
            obj_type = str(obj.get("type", "")).upper()
            if obj_type in ("BOLT_GROUP", "WELD", "REBAR", "REBAR_SET"):
                continue  # Handled in Pass 4

            is_selected = obj.get("id") in selected_ids
            base_fill = obj.get("fill") or QColor("#475569")
            base_border = obj.get("border") or QColor("#64748b")

            style = self.rep_controller.get_part_render_style(base_fill, base_border, is_selected)
            if not style.get("visible", True):
                continue

            cx = float(obj.get("cx", 0.0))
            cy = float(obj.get("cy", 0.0))
            cz = float(obj.get("cz", 0.0))
            dx = float(obj.get("dx", 500.0))
            dy = float(obj.get("dy", 300.0))
            dz = float(obj.get("dz", 3000.0))

            # Frustum visibility test
            min_pt = (cx - dx / 2.0, cy - dy / 2.0, cz - dz / 2.0)
            max_pt = (cx + dx / 2.0, cy + dy / 2.0, cz + dz / 2.0)
            if not self.camera.is_box_visible(min_pt, max_pt, width, height):
                continue

            # Draw 3D bounding box / solid projection
            self._draw_box_solid(painter, min_pt, max_pt, width, height, style)

    def _draw_box_solid(
        self,
        painter: QPainter,
        min_pt: Tuple[float, float, float],
        max_pt: Tuple[float, float, float],
        width: float,
        height: float,
        style: Dict[str, Any]
    ) -> None:
        """Projects and renders 3D box faces and wireframe edges."""
        corners = [
            (min_pt[0], min_pt[1], min_pt[2]),
            (max_pt[0], min_pt[1], min_pt[2]),
            (max_pt[0], max_pt[1], min_pt[2]),
            (min_pt[0], max_pt[1], min_pt[2]),
            (min_pt[0], min_pt[1], max_pt[2]),
            (max_pt[0], min_pt[1], max_pt[2]),
            (max_pt[0], max_pt[1], max_pt[2]),
            (min_pt[0], max_pt[1], max_pt[2]),
        ]
        pts = [self.camera.project_to_screen(c[0], c[1], c[2], width, height) for c in corners]

        pen = QPen(style["border"], style.get("edge_width", 1.0))
        brush = QBrush(style["fill"]) if style.get("draw_faces", True) else QBrush(Qt.BrushStyle.NoBrush)

        painter.setPen(pen)
        painter.setBrush(brush)

        faces = [
            [0, 1, 2, 3],  # Bottom
            [4, 5, 6, 7],  # Top
            [0, 1, 5, 4],  # Front
            [2, 3, 7, 6],  # Back
            [1, 2, 6, 5],  # Right
            [3, 0, 4, 7],  # Left
        ]

        for f in faces:
            poly = QPolygonF([QPointF(pts[idx][0], pts[idx][1]) for idx in f])
            painter.drawPolygon(poly)

    # -------------------------------------------------------------------------
    # Pass 4: Fasteners, Welds & Rebar
    # -------------------------------------------------------------------------

    def render_pass_fasteners(
        self,
        painter: QPainter,
        width: float,
        height: float,
        scene_objects: List[Dict[str, Any]],
        selected_ids: List[Any]
    ) -> None:
        """Renders bolts, welds, and reinforcement respecting component representation tier."""
        for obj in scene_objects:
            obj_type = str(obj.get("type", "")).upper()
            is_selected = obj.get("id") in selected_ids

            if obj_type == "BOLT_GROUP":
                spec = self.rep_controller.resolve_bolt_representation(is_selected)
                if not spec.get("visible", True):
                    continue
                self._draw_bolt_group(painter, obj, spec, width, height, is_selected)

            elif obj_type == "WELD":
                spec = self.rep_controller.resolve_weld_representation(is_selected)
                if not spec.get("visible", True):
                    continue
                self._draw_weld(painter, obj, spec, width, height, is_selected)

            elif obj_type in ("REBAR", "REBAR_SET"):
                spec = self.rep_controller.resolve_rebar_representation(is_selected)
                if not spec.get("visible", True):
                    continue
                self._draw_rebar(painter, obj, spec, width, height, is_selected)

    def _draw_bolt_group(
        self,
        painter: QPainter,
        bolt_obj: Dict[str, Any],
        spec: Dict[str, Any],
        width: float,
        height: float,
        is_selected: bool
    ) -> None:
        """Renders bolt group instances under current representation tier."""
        positions = bolt_obj.get("positions")
        if not positions:
            positions = [(float(bolt_obj.get("cx", 0.0)), float(bolt_obj.get("cy", 0.0)), float(bolt_obj.get("cz", 0.0)))]

        dia = float(bolt_obj.get("bolt_size", 20.0))
        grip = float(bolt_obj.get("grip_length", 40.0))
        color = QColor("#38bdf8") if is_selected else (QColor("#64748b") if spec.get("grayscale") else QColor("#fbbf24"))

        for pt in positions:
            s_pt = self.camera.project_to_screen(pt[0], pt[1], pt[2], width, height)

            if spec.get("show_centerline"):
                # Wireframe centerline along bolt axis
                top_3d = (pt[0], pt[1], pt[2] + grip)
                s_top = self.camera.project_to_screen(top_3d[0], top_3d[1], top_3d[2], width, height)
                pen = QPen(color, 1.5, Qt.PenStyle.DashDotLine)
                painter.setPen(pen)
                painter.drawLine(QPointF(s_pt[0], s_pt[1]), QPointF(s_top[0], s_top[1]))

            if spec.get("show_crosshair"):
                # Fast crosshairs (Shift+2)
                pen = QPen(color, 1.5)
                painter.setPen(pen)
                painter.drawLine(QPointF(s_pt[0] - 6, s_pt[1]), QPointF(s_pt[0] + 6, s_pt[1]))
                painter.drawLine(QPointF(s_pt[0], s_pt[1] - 6), QPointF(s_pt[0], s_pt[1] + 6))

            if spec.get("show_solid_mesh"):
                # Render bolt head circle / hexagon
                painter.setPen(QPen(color.darker(150), 1.0))
                brush_color = QColor(color)
                brush_color.setAlpha(spec.get("alpha", 255))
                painter.setBrush(QBrush(brush_color))
                radius_px = max(3.0, (dia * 0.9) * self.camera.zoom_factor * 0.045)
                painter.drawEllipse(QPointF(s_pt[0], s_pt[1]), radius_px, radius_px)

    def _draw_weld(
        self,
        painter: QPainter,
        weld_obj: Dict[str, Any],
        spec: Dict[str, Any],
        width: float,
        height: float,
        is_selected: bool
    ) -> None:
        """Renders weld lines or volumetric beads."""
        p1 = weld_obj.get("start_point", (0.0, 0.0, 0.0))
        p2 = weld_obj.get("end_point", (100.0, 0.0, 0.0))
        s1 = self.camera.project_to_screen(p1[0], p1[1], p1[2], width, height)
        s2 = self.camera.project_to_screen(p2[0], p2[1], p2[2], width, height)

        color = QColor("#38bdf8") if is_selected else (QColor("#94a3b8") if spec.get("grayscale") else QColor("#06b6d4"))
        pen = QPen(color, 2.0 if is_selected else 1.5)
        painter.setPen(pen)
        painter.drawLine(QPointF(s1[0], s1[1]), QPointF(s2[0], s2[1]))

    def _draw_rebar(
        self,
        painter: QPainter,
        rebar_obj: Dict[str, Any],
        spec: Dict[str, Any],
        width: float,
        height: float,
        is_selected: bool
    ) -> None:
        """Renders rebar lines or 3D cylindrical meshes."""
        pts = rebar_obj.get("polyline_points") or [
            (float(rebar_obj.get("cx", 0.0)) - 500.0, float(rebar_obj.get("cy", 0.0)), float(rebar_obj.get("cz", 0.0))),
            (float(rebar_obj.get("cx", 0.0)) + 500.0, float(rebar_obj.get("cy", 0.0)), float(rebar_obj.get("cz", 0.0)))
        ]
        s_pts = [self.camera.project_to_screen(p[0], p[1], p[2], width, height) for p in pts]

        color = QColor("#38bdf8") if is_selected else (QColor("#64748b") if spec.get("grayscale") else QColor("#10b981"))
        pen = QPen(color, 2.5 if spec.get("render_solid") else 1.0)
        painter.setPen(pen)
        for i in range(len(s_pts) - 1):
            painter.drawLine(QPointF(s_pts[i][0], s_pts[i][1]), QPointF(s_pts[i+1][0], s_pts[i+1][1]))

    # -------------------------------------------------------------------------
    # Pass 5: Direct Modification & Snapping Indicators
    # -------------------------------------------------------------------------

    def render_pass_manipulation(
        self,
        painter: QPainter,
        width: float,
        height: float
    ) -> None:
        """Renders 3D handles, dimension draggers, and active snap candidate indicator."""
        # 1. Direct Modification Handles
        for handle in self.dm_controller.handles.values():
            s_pt = self.camera.project_to_screen(handle.world_pt[0], handle.world_pt[1], handle.world_pt[2], width, height)
            handle.screen_pt = s_pt

            painter.setPen(QPen(handle.color.darker(150), 1.0))
            painter.setBrush(QBrush(handle.color))
            half = handle.size_px / 2.0
            rect = QRectF(s_pt[0] - half, s_pt[1] - half, handle.size_px, handle.size_px)

            if handle.handle_type == DMHandleType.START:
                painter.drawRect(rect)
            elif handle.handle_type == DMHandleType.END:
                painter.drawEllipse(rect)
            else:
                painter.drawRoundedRect(rect, 2.0, 2.0)

        # 2. Dimension Badges
        if self.show_dimensions:
            for badge in self.dm_controller.dimension_badges.values():
                p1 = self.camera.project_to_screen(badge.start_world[0], badge.start_world[1], badge.start_world[2], width, height)
                p2 = self.camera.project_to_screen(badge.end_world[0], badge.end_world[1], badge.end_world[2], width, height)
                mid_x = (p1[0] + p2[0]) / 2.0
                mid_y = (p1[1] + p2[1]) / 2.0
                badge.mid_screen = (mid_x, mid_y)

                # Draw dimension line
                pen_dim = QPen(QColor("#38bdf8"), 1.0, Qt.PenStyle.DashLine)
                painter.setPen(pen_dim)
                painter.drawLine(QPointF(p1[0], p1[1]), QPointF(p2[0], p2[1]))

                # Draw dimension text badge
                txt = badge.get_formatted_text()
                painter.setPen(QPen(QColor("#0284c7"), 1.0))
                painter.setBrush(QBrush(QColor("#0f172a")))
                badge_rect = QRectF(mid_x - 35.0, mid_y - 12.0, 70.0, 20.0)
                painter.drawRoundedRect(badge_rect, 4.0, 4.0)

                painter.setPen(QColor("#f8fafc"))
                painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
                painter.drawText(badge_rect, Qt.AlignmentFlag.AlignCenter, txt)

        # 3. Active Snap Candidate Indicator
        if self.show_snap_indicators and self.tool_controller.active_snap_candidate:
            c = self.tool_controller.active_snap_candidate
            pen_snap = QPen(QColor("#22c55e"), 2.0)  # Emerald green snap glyph
            painter.setPen(pen_snap)
            painter.setBrush(QBrush(Qt.BrushStyle.NoBrush))
            sx, sy = c.screen_pt

            if c.snap_type == SnapType.POINT:
                painter.drawRect(QRectF(sx - 5, sy - 5, 10, 10))
            elif c.snap_type == SnapType.MIDPOINT:
                # Triangle
                poly = QPolygonF([QPointF(sx, sy - 6), QPointF(sx - 6, sy + 5), QPointF(sx + 6, sy + 5)])
                painter.drawPolygon(poly)
            elif c.snap_type == SnapType.INTERSECTION:
                # Cross
                painter.drawLine(QPointF(sx - 6, sy - 6), QPointF(sx + 6, sy + 6))
                painter.drawLine(QPointF(sx - 6, sy + 6), QPointF(sx + 6, sy - 6))
            else:
                painter.drawEllipse(QRectF(sx - 5, sy - 5, 10, 10))

    # -------------------------------------------------------------------------
    # Pass 6: 2D HUD Overlays
    # -------------------------------------------------------------------------

    def render_pass_hud(
        self,
        painter: QPainter,
        width: float,
        height: float
    ) -> None:
        """Renders 2D overlay badges (direct numeric distance tracking input, coordinates)."""
        # Direct Numeric Distance Tracking Badge (Tekla typing distance + Enter)
        if self.tool_controller.numeric_input_active:
            buf = self.tool_controller.numeric_input_buffer
            badge_rect = QRectF(width / 2.0 - 75.0, height - 60.0, 150.0, 32.0)
            painter.setPen(QPen(QColor("#38bdf8"), 1.5))
            painter.setBrush(QBrush(QColor("#1e293b")))
            painter.drawRoundedRect(badge_rect, 6.0, 6.0)

            painter.setPen(QColor("#38bdf8"))
            painter.setFont(QFont("Consolas", 11, QFont.Weight.Bold))
            painter.drawText(badge_rect, Qt.AlignmentFlag.AlignCenter, f"Dist: {buf} mm")
