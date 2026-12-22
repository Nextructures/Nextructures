"""
drawing_workspace_window.py

Tekla Structures 2022 Full-Screen 2D/3D Drawing Workspace Window.
Integrates:
- DrawingRibbonBar (gui/drawing_ribbon.py)
- DrawingCanvas2D3D (drawings/drawing_canvas_2d_3d.py)
- DrawingViewPropertiesDialog (gui/dialogs/drawing_properties_dialog.py)
- Dual-mode workflow with 3D model synchronization

Strict Zero-Emoji Policy Enforced.
"""

import os
from typing import Optional, Dict, Any, List

from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QDockWidget, QListWidget,
    QFileDialog, QMessageBox
)
from PySide6.QtCore import Qt, Signal

from gui.drawing_ribbon import DrawingRibbonBar
from drawings.drawing_canvas_2d_3d import DrawingCanvas2D3D, DrawingView2D3D
from gui.dialogs.drawing_properties_dialog import DrawingViewPropertiesDialog


class DrawingWorkspaceWindow(QMainWindow):
    """
    Full-Screen 2D/3D Drawing Workspace Window for Tekla Structures 2022 Parity.
    Hosts the authentic Drawing Ribbon Bar and interactive vector canvas.
    """
    drawing_closed = Signal()

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setWindowTitle("NexTructures - 2D/3D Drawing Workspace (Tekla 2022 Parity)")
        self.resize(1366, 850)

        # 1. Authentic 5-Tab Drawing Mode Ribbon Bar
        self.ribbon = DrawingRibbonBar(self)
        self.setMenuWidget(self.ribbon)

        # 2. Central High-Precision Vector Canvas
        self.canvas = DrawingCanvas2D3D(self)
        self.canvas_widget = self.canvas
        self.setCentralWidget(self.canvas)

        # 3. Dock Property Inspector
        self._init_dock()

        # 4. Connect Ribbon Signals
        self._connect_ribbon_signals()

    def _init_dock(self) -> None:
        self.property_dock = QDockWidget("Drawing Properties Inspector", self)
        self.property_dock.setAllowedAreas(Qt.LeftDockWidgetArea | Qt.RightDockWidgetArea)
        self.property_list = QListWidget()
        self.property_list.setStyleSheet("""
            QListWidget {
                background-color: #0f172a;
                color: #e2e8f0;
                font-size: 11px;
                border: 1px solid #334155;
            }
            QListWidget::item {
                padding: 4px 8px;
                border-bottom: 1px solid #1e293b;
            }
        """)
        self._refresh_property_list()
        self.property_dock.setWidget(self.property_list)
        self.addDockWidget(Qt.RightDockWidgetArea, self.property_dock)

    def _refresh_property_list(self) -> None:
        sheet_w, sheet_h = self.canvas.get_sheet_dimensions_mm()
        scale_str = getattr(self, "_scale", "1:20")
        self.property_list.clear()
        self.property_list.addItems([
            f"Paper Size: {self.canvas.paper_size} ({int(sheet_w)} x {int(sheet_h)} mm)",
            f"Orientation: {self.canvas.paper_orientation}",
            f"Scale: {scale_str}",
            f"Active Views: {len(self.canvas.views)}",
            f"Drawing Title: {self.canvas.title_block.drawing_title}",
            f"Drawing Number: {self.canvas.title_block.drawing_number}",
            f"Drawn By: {self.canvas.title_block.drawn_by}",
            f"Date: {self.canvas.title_block.date_str}",
            f"Revision: {self.canvas.title_block.revision}"
        ])

    def _connect_ribbon_signals(self) -> None:
        # Views Tab
        self.ribbon.create_plan_view_requested.connect(self._create_plan_view)
        self.ribbon.create_elevation_view_requested.connect(self._create_elevation_view)
        self.ribbon.create_section_view_requested.connect(self._create_section_view)
        self.ribbon.create_detail_view_requested.connect(self._create_detail_view)
        self.ribbon.create_3d_view_requested.connect(self._create_3d_view)
        self.ribbon.arrange_views_requested.connect(self._arrange_views)
        self.ribbon.open_view_properties_requested.connect(self._open_view_properties)
        if hasattr(self.ribbon, 'btn_zoom_fit'):
            self.ribbon.btn_zoom_fit.clicked.connect(self.canvas.zoom_fit)

        # Dimensions Tab
        self.ribbon.dim_horizontal_requested.connect(lambda: self._add_sample_dimension("Horizontal"))
        self.ribbon.dim_vertical_requested.connect(lambda: self._add_sample_dimension("Vertical"))
        self.ribbon.dim_parallel_requested.connect(lambda: self._add_sample_dimension("Parallel"))

        # Manage Tab
        self.ribbon.paper_size_changed.connect(self._on_paper_size_changed)
        self.ribbon.print_pdf_requested.connect(self._export_pdf)
        self.ribbon.export_dwg_requested.connect(self._export_dwg)
        self.ribbon.close_drawing_requested.connect(self._close_drawing)

    # --- View Creation Helpers ---
    def _create_plan_view(self) -> None:
        v = DrawingView2D3D(
            f"VIEW {len(self.canvas.views) + 1} - PLAN VIEW",
            view_type="Plan",
            scale=20.0,
            origin_x=40.0 + len(self.canvas.views) * 20.0,
            origin_y=40.0 + len(self.canvas.views) * 20.0,
            width=260.0,
            height=200.0
        )
        v.add_part_column_plan({"profile": "HEA300", "h": 290.0, "b": 300.0, "tw": 8.5, "tf": 14.0})
        v.add_bolt_group_plan({"bolts_x": 2, "bolts_y": 2, "pitch_x": 100.0, "pitch_y": 100.0, "diameter": 20.0})
        self.canvas.add_view(v)
        self._refresh_property_list()

    def _create_elevation_view(self) -> None:
        v = DrawingView2D3D(
            f"VIEW {len(self.canvas.views) + 1} - ELEVATION VIEW",
            view_type="Elevation",
            scale=25.0,
            origin_x=320.0,
            origin_y=40.0,
            width=260.0,
            height=240.0
        )
        v.add_part_column_elevation({"profile": "HEA300", "h": 290.0, "b": 300.0, "tw": 8.5, "tf": 14.0, "length": 3000.0})
        v.add_weld_seam({"start_pos": (0.0, 0.0), "end_pos": (150.0, 0.0), "size": 6.0})
        self.canvas.add_view(v)
        self._refresh_property_list()

    def _create_section_view(self) -> None:
        v = DrawingView2D3D(
            f"SECTION A-A",
            view_type="Section",
            scale=10.0,
            origin_x=600.0,
            origin_y=40.0,
            width=180.0,
            height=180.0
        )
        v.add_part_column_plan({"profile": "HEA300", "h": 290.0, "b": 300.0, "tw": 8.5, "tf": 14.0})
        self.canvas.add_view(v)
        self._refresh_property_list()

    def _create_detail_view(self) -> None:
        v = DrawingView2D3D(
            f"DETAIL 1 - BASEPLATE",
            view_type="Detail",
            scale=5.0,
            origin_x=600.0,
            origin_y=240.0,
            width=180.0,
            height=160.0
        )
        v.add_bolt_elevation({"diameter": 24.0, "length": 120.0, "grip_length": 60.0})
        self.canvas.add_view(v)
        self._refresh_property_list()

    def _create_3d_view(self) -> None:
        v = DrawingView2D3D(
            f"VIEW {len(self.canvas.views) + 1} - 3D ISOMETRIC",
            view_type="3D_Isometric",
            scale=30.0,
            origin_x=320.0,
            origin_y=300.0,
            width=260.0,
            height=220.0
        )
        v.add_part_3d_isometric({"profile": "IPE400", "h": 400.0, "b": 180.0, "tw": 8.6, "tf": 13.5, "length": 2500.0})
        self.canvas.add_view(v)
        self._refresh_property_list()

    def _arrange_views(self) -> None:
        """Distributes views across the sheet without overlapping."""
        start_x = 40.0
        start_y = 40.0
        cur_x = start_x
        cur_y = start_y
        row_max_h = 0.0
        sheet_w, _ = self.canvas.get_sheet_dimensions_mm()

        for v in self.canvas.views:
            if cur_x + v.width > sheet_w - 60.0:
                cur_x = start_x
                cur_y += row_max_h + 30.0
                row_max_h = 0.0

            v.origin_x = cur_x
            v.origin_y = cur_y
            cur_x += v.width + 30.0
            row_max_h = max(row_max_h, v.height)

        self.canvas.update()

    def _open_view_properties(self) -> None:
        dlg = DrawingViewPropertiesDialog(self)
        if dlg.exec():
            data = dlg.get_data()
            if self.canvas.selected_view_index >= 0 and self.canvas.selected_view_index < len(self.canvas.views):
                v = self.canvas.views[self.canvas.selected_view_index]
                v.name = data["view_name"]
                v.scale = data["scale"]
                self.canvas.update()

    def _add_sample_dimension(self, dim_type: str) -> None:
        if self.canvas.views:
            v = self.canvas.views[0]
            v.add_dimension((0.0, 0.0), (150.0, 0.0), "150", dim_type)
            self.canvas.update()

    def _on_paper_size_changed(self, size: str) -> None:
        self.canvas.set_paper_size(size)
        self._refresh_property_list()

    def _export_pdf(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "Export Vector PDF Sheet", "", "PDF Files (*.pdf)")
        if path:
            ok = self.canvas.export_to_pdf(path)
            if ok:
                QMessageBox.information(self, "Export Complete", f"Successfully exported PDF:\n{path}")
            else:
                QMessageBox.warning(self, "Export Failed", "Could not export PDF file.")

    def _export_dwg(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "Export Vector SVG/DWG Sheet", "", "SVG Files (*.svg)")
        if path:
            ok = self.canvas.export_to_svg(path)
            if ok:
                QMessageBox.information(self, "Export Complete", f"Successfully exported vector drawing:\n{path}")
            else:
                QMessageBox.warning(self, "Export Failed", "Could not export SVG file.")

    def _close_drawing(self) -> None:
        self.drawing_closed.emit()
        self.close()

    def load_drawing_data(self, data: Dict[str, Any]) -> None:
        """Populates drawing views from external model generator data."""
        if "project_name" in data:
            self.canvas.title_block.project_name = str(data["project_name"])
        if "drawing_number" in data:
            self.canvas.title_block.drawing_number = str(data["drawing_number"])
        if "title" in data:
            self.canvas.title_block.drawing_title = str(data["title"])
        elif "drawing_title" in data:
            self.canvas.title_block.drawing_title = str(data["drawing_title"])
        if "designer" in data:
            self.canvas.title_block.drawn_by = str(data["designer"])
        elif "drawn_by" in data:
            self.canvas.title_block.drawn_by = str(data["drawn_by"])
        if "date" in data:
            self.canvas.title_block.date_str = str(data["date"])
        elif "date_str" in data:
            self.canvas.title_block.date_str = str(data["date_str"])
        if "revision" in data:
            self.canvas.title_block.revision = str(data["revision"])
        if "scale" in data:
            self._scale = str(data["scale"])
        if "sheet_size" in data:
            self.canvas.set_paper_size(str(data["sheet_size"]))

        self.canvas.clear_views()
        views_data = data.get("views", [])
        if not views_data:
            # Create a default elevation view
            self._create_elevation_view()
        else:
            for vd in views_data:
                v = DrawingView2D3D(
                    name=vd.get("name", "VIEW"),
                    view_type=vd.get("view_type", "Elevation"),
                    scale=vd.get("scale", 20.0),
                    origin_x=vd.get("origin_x", 50.0),
                    origin_y=vd.get("origin_y", 50.0),
                    width=vd.get("width", 250.0),
                    height=vd.get("height", 200.0)
                )
                self.canvas.add_view(v)
        self._refresh_property_list()
        self.canvas.zoom_fit()
