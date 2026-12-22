"""
Interactive Plate Nesting & Cutting Optimization Dialog.
Provides 2D graphical CAD preview of nested plates on stock sheets,
kerf adjustments, parts extraction from model, and DXF/SVG export.
"""

import os
from typing import List, Optional, Dict, Any
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QComboBox,
    QTableWidget, QTableWidgetItem, QSpinBox, QDoubleSpinBox, QCheckBox,
    QGroupBox, QHeaderView, QSplitter, QWidget, QFileDialog, QMessageBox
)
from PySide6.QtCore import Qt, QPointF, QRectF, Signal
from PySide6.QtGui import (
    QPainter, QPen, QBrush, QColor, QFont, QWheelEvent, QMouseEvent,
    QPolygonF
)

from core.plate_nesting import (
    PlatePart, StockSheet, NestedPart, SheetNestingResult,
    NestingJobResult, PlateNestingEngine
)


class NestingPreviewWidget(QWidget):
    """Interactive 2D graphical CAD canvas rendering nested stock sheets and plates."""

    part_selected = Signal(object)

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setMinimumSize(500, 350)
        self.sheet_result: Optional[SheetNestingResult] = None
        self.zoom: float = 1.0
        self.pan_offset = QPointF(50.0, 50.0)
        self._last_mouse_pos = QPointF()
        self._is_panning = False
        self.setMouseTracking(True)

    def set_sheet_result(self, result: Optional[SheetNestingResult]):
        self.sheet_result = result
        self.reset_view()
        self.update()

    def reset_view(self):
        if not self.sheet_result:
            self.zoom = 1.0
            self.pan_offset = QPointF(50.0, 50.0)
            return
        sh = self.sheet_result.sheet
        w = max(100, self.width() - 100)
        h = max(100, self.height() - 100)
        scale_x = w / max(1.0, sh.length)
        scale_y = h / max(1.0, sh.width)
        self.zoom = min(scale_x, scale_y) * 0.9
        self.pan_offset = QPointF(50.0, 50.0)

    def wheelEvent(self, event: QWheelEvent):
        delta = event.angleDelta().y()
        factor = 1.15 if delta > 0 else 0.85
        self.zoom = max(0.01, min(50.0, self.zoom * factor))
        self.update()

    def mousePressEvent(self, event: QMouseEvent):
        if event.button() in (Qt.MouseButton.MiddleButton, Qt.MouseButton.RightButton):
            self._is_panning = True
            self._last_mouse_pos = event.position()
        elif event.button() == Qt.MouseButton.LeftButton and self.sheet_result:
            # Hit-test nested parts
            click_pt = event.position()
            # Convert screen to sheet coords
            sh = self.sheet_result.sheet
            sx = (click_pt.x() - self.pan_offset.x()) / self.zoom
            # Y is inverted (0 at bottom of sheet)
            sy = sh.width - ((click_pt.y() - self.pan_offset.y()) / self.zoom)

            found = None
            for np in self.sheet_result.nested_parts:
                if np.x <= sx <= np.x + np.placed_width and np.y <= sy <= np.y + np.placed_length:
                    found = np
                    break
            self.part_selected.emit(found)
            self.update()

    def mouseMoveEvent(self, event: QMouseEvent):
        if self._is_panning:
            delta = event.position() - self._last_mouse_pos
            self.pan_offset += delta
            self._last_mouse_pos = event.position()
            self.update()

    def mouseReleaseEvent(self, event: QMouseEvent):
        if event.button() in (Qt.MouseButton.MiddleButton, Qt.MouseButton.RightButton):
            self._is_panning = False

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Background
        painter.fillRect(self.rect(), QColor("#1e1e1e"))

        if not self.sheet_result:
            painter.setPen(QColor("#808080"))
            painter.setFont(QFont("Segoe UI", 12))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "No nesting results available.\nClick 'Run Auto-Nest' to compute plate layout.")
            return

        sh = self.sheet_result.sheet
        painter.save()
        painter.translate(self.pan_offset)
        painter.scale(self.zoom, self.zoom)

        # Draw Stock Sheet Border (X along width, Y along height)
        sheet_rect = QRectF(0.0, 0.0, sh.length, sh.width)
        painter.setBrush(QBrush(QColor("#252526")))
        painter.setPen(QPen(QColor("#4ec9b0"), 3.0 / self.zoom))
        painter.drawRect(sheet_rect)

        # Edge safety margin
        if sh.edge_margin > 0:
            m = sh.edge_margin
            margin_rect = QRectF(m, m, max(0.0, sh.length - 2.0 * m), max(0.0, sh.width - 2.0 * m))
            margin_pen = QPen(QColor("#555555"), 1.0 / self.zoom, Qt.PenStyle.DashLine)
            painter.setPen(margin_pen)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRect(margin_rect)

        # Draw Nested Parts
        palette = [
            QColor(56, 139, 253, 180),   # Blue
            QColor(46, 160, 67, 180),    # Green
            QColor(210, 153, 34, 180),   # Gold
            QColor(219, 97, 162, 180),   # Pink
            QColor(163, 113, 247, 180),  # Purple
            QColor(63, 185, 80, 180)     # Emerald
        ]

        for idx, np in enumerate(self.sheet_result.nested_parts):
            col = palette[idx % len(palette)]
            painter.setBrush(QBrush(col))
            painter.setPen(QPen(QColor("#ffffff"), 1.5 / self.zoom))

            # Transform coords: sheet Y=0 is bottom, screen Y=0 is top
            poly = QPolygonF()
            for px, py in np.polygon:
                poly.append(QPointF(px, sh.width - py))
            painter.drawPolygon(poly)

            # Draw Kerf outline (dashed)
            if sh.kerf_width > 0:
                kpen = QPen(QColor(255, 165, 0, 120), 1.0 / self.zoom, Qt.PenStyle.DotLine)
                painter.setPen(kpen)
                painter.setBrush(Qt.BrushStyle.NoBrush)
                ky = sh.width - (np.y + np.placed_length)
                painter.drawRect(QRectF(np.x, ky, np.placed_width, np.placed_length))

            # Part Mark Text
            cx = np.x + np.placed_width * 0.5
            cy = sh.width - (np.y + np.placed_length * 0.5)

            # Font scaled to fit part
            font_size = max(8.0, min(24.0, min(np.placed_width, np.placed_length) * 0.25))
            painter.setFont(QFont("Segoe UI", int(font_size), QFont.Weight.Bold))
            painter.setPen(QColor("#ffffff"))

            text_rect = QRectF(np.x, sh.width - (np.y + np.placed_length), np.placed_width, np.placed_length)
            painter.drawText(text_rect, Qt.AlignmentFlag.AlignCenter, np.mark)

        painter.restore()

        # Canvas overlay info
        painter.setPen(QColor("#00bfff"))
        painter.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        info_txt = (
            f"Sheet {sh.sheet_id}: {sh.length:.0f} x {sh.width:.0f} x {sh.thickness:.0f} mm | "
            f"Utilization: {self.sheet_result.utilization_pct:.1f}% | "
            f"Parts: {len(self.sheet_result.nested_parts)} | "
            f"Net Wt: {self.sheet_result.total_weight_kg:.1f} kg"
        )
        painter.drawText(15, 25, info_txt)


class PlateNestingDialog(QDialog):
    """
    Tekla Structures Production Plate Nesting & Cutting Optimization Dialog.
    """

    def __init__(self, scene_objects: Optional[List[Dict[str, Any]]] = None, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setWindowTitle("Plate Nesting & Cutting Optimization (Tekla Parity)")
        self.resize(1100, 720)
        self.setStyleSheet("""
            QDialog {
                background-color: #2d2d30;
                color: #f1f1f1;
            }
            QGroupBox {
                border: 1px solid #3e3e42;
                border-radius: 4px;
                margin-top: 10px;
                padding-top: 10px;
                font-weight: bold;
                color: #00bfff;
            }
            QTableWidget {
                background-color: #1e1e1e;
                color: #ffffff;
                border: 1px solid #3e3e42;
                gridline-color: #2d2d30;
                selection-background-color: #007acc;
            }
            QHeaderView::section {
                background-color: #333337;
                color: #ffffff;
                padding: 4px;
                border: 1px solid #2d2d30;
                font-weight: bold;
            }
            QPushButton {
                background-color: #3e3e42;
                color: #ffffff;
                border: 1px solid #555555;
                border-radius: 3px;
                padding: 6px 12px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #007acc;
                border-color: #0098ff;
            }
            QPushButton#primaryBtn {
                background-color: #007acc;
                border-color: #0098ff;
            }
            QPushButton#primaryBtn:hover {
                background-color: #0098ff;
            }
            QComboBox, QSpinBox, QDoubleSpinBox {
                background-color: #1e1e1e;
                color: #ffffff;
                border: 1px solid #3e3e42;
                border-radius: 3px;
                padding: 4px;
            }
            QLabel {
                color: #e0e0e0;
            }
        """)

        self.scene_objects = scene_objects or []
        self.parts_list: List[PlatePart] = []
        self.nesting_job_result: Optional[NestingJobResult] = None
        self.current_sheet_idx: int = 0

        self._setup_ui()
        self._load_initial_parts()

    def _setup_ui(self):
        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(10, 10, 10, 10)
        root_layout.setSpacing(8)

        # Splitter: Left Controls / Table, Right Canvas
        splitter = QSplitter(Qt.Orientation.Horizontal)

        # ----------------- Left Panel -----------------
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(0, 0, 5, 0)
        left_layout.setSpacing(8)

        # Stock Sheet Configuration Group
        grp_stock = QGroupBox("Stock Raw Sheet Configuration")
        stock_layout = QVBoxLayout(grp_stock)

        h_stock_preset = QHBoxLayout()
        h_stock_preset.addWidget(QLabel("Preset Size:"))
        self.cb_preset = QComboBox()
        for _, _, desc in PlateNestingEngine.STANDARD_STOCK_SIZES:
            self.cb_preset.addItem(desc)
        self.cb_preset.currentIndexChanged.connect(self._on_preset_changed)
        h_stock_preset.addWidget(self.cb_preset)
        stock_layout.addLayout(h_stock_preset)

        h_dims = QHBoxLayout()
        h_dims.addWidget(QLabel("Length (X):"))
        self.spin_sheet_l = QDoubleSpinBox()
        self.spin_sheet_l.setRange(500.0, 24000.0)
        self.spin_sheet_l.setValue(6000.0)
        self.spin_sheet_l.setSuffix(" mm")
        h_dims.addWidget(self.spin_sheet_l)

        h_dims.addWidget(QLabel("Width (Y):"))
        self.spin_sheet_w = QDoubleSpinBox()
        self.spin_sheet_w.setRange(500.0, 5000.0)
        self.spin_sheet_w.setValue(2000.0)
        self.spin_sheet_w.setSuffix(" mm")
        h_dims.addWidget(self.spin_sheet_w)
        stock_layout.addLayout(h_dims)

        h_kerf = QHBoxLayout()
        h_kerf.addWidget(QLabel("Kerf Gap:"))
        self.spin_kerf = QDoubleSpinBox()
        self.spin_kerf.setRange(0.5, 20.0)
        self.spin_kerf.setValue(3.0)
        self.spin_kerf.setSuffix(" mm")
        h_kerf.addWidget(self.spin_kerf)

        h_kerf.addWidget(QLabel("Edge Margin:"))
        self.spin_margin = QDoubleSpinBox()
        self.spin_margin.setRange(0.0, 100.0)
        self.spin_margin.setValue(10.0)
        self.spin_margin.setSuffix(" mm")
        h_kerf.addWidget(self.spin_margin)
        stock_layout.addLayout(h_kerf)

        self.chk_rotation = QCheckBox("Allow 90\u00b0 Part Rotation (Ignore Rolling Grain)")
        self.chk_rotation.setChecked(True)
        stock_layout.addWidget(self.chk_rotation)

        left_layout.addWidget(grp_stock)

        # Parts Table Group
        grp_parts = QGroupBox("Plate Parts to Nest")
        parts_layout = QVBoxLayout(grp_parts)

        self.table_parts = QTableWidget(0, 6)
        self.table_parts.setHorizontalHeaderLabels(["Mark", "Width", "Length", "Thk", "Qty", "Weight"])
        self.table_parts.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        parts_layout.addWidget(self.table_parts)

        h_part_btns = QHBoxLayout()
        self.btn_extract = QPushButton("\U0001f4e5 Extract from 3D Model")
        self.btn_extract.clicked.connect(self._extract_from_model)
        h_part_btns.addWidget(self.btn_extract)

        self.btn_add_part = QPushButton("\u2795 Add Part")
        self.btn_add_part.clicked.connect(self._add_custom_part)
        h_part_btns.addWidget(self.btn_add_part)

        self.btn_del_part = QPushButton("[DELETE] Remove")
        self.btn_del_part.clicked.connect(self._remove_selected_part)
        h_part_btns.addWidget(self.btn_del_part)

        parts_layout.addLayout(h_part_btns)
        left_layout.addWidget(grp_parts)

        splitter.addWidget(left_widget)

        # ----------------- Right Panel (Preview & KPIs) -----------------
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        right_layout.setContentsMargins(5, 0, 0, 0)
        right_layout.setSpacing(6)

        # Sheet navigation bar
        h_nav = QHBoxLayout()
        self.btn_prev_sheet = QPushButton("\u25c0 Prev Sheet")
        self.btn_prev_sheet.clicked.connect(self._prev_sheet)
        h_nav.addWidget(self.btn_prev_sheet)

        self.lbl_sheet_num = QLabel("Sheet: 1 / 1")
        self.lbl_sheet_num.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_sheet_num.setStyleSheet("font-weight: bold; color: #4ec9b0;")
        h_nav.addWidget(self.lbl_sheet_num)

        self.btn_next_sheet = QPushButton("Next Sheet \u25b6")
        self.btn_next_sheet.clicked.connect(self._next_sheet)
        h_nav.addWidget(self.btn_next_sheet)

        self.btn_reset_zoom = QPushButton("[SEARCH] Reset View")
        self.btn_reset_zoom.clicked.connect(lambda: self.preview_widget.reset_view())
        h_nav.addWidget(self.btn_reset_zoom)

        right_layout.addLayout(h_nav)

        # Preview Widget
        self.preview_widget = NestingPreviewWidget()
        right_layout.addWidget(self.preview_widget, stretch=1)

        # KPI Badges Bar
        self.kpi_bar = QLabel("Run Auto-Nest to view utilization and scrap metrics.")
        self.kpi_bar.setStyleSheet("""
            background-color: #1e1e1e;
            color: #ffffff;
            border: 1px solid #3e3e42;
            border-radius: 4px;
            padding: 8px;
            font-size: 11px;
        """)
        right_layout.addWidget(self.kpi_bar)

        splitter.addWidget(right_widget)
        splitter.setStretchFactor(0, 4)
        splitter.setStretchFactor(1, 6)
        root_layout.addWidget(splitter, stretch=1)

        # Bottom Action Bar
        bottom_bar = QHBoxLayout()
        self.btn_run_nesting = QPushButton("[ACCEL] Run Auto-Nest")
        self.btn_run_nesting.setObjectName("primaryBtn")
        self.btn_run_nesting.setStyleSheet("padding: 8px 18px; font-size: 13px; font-weight: bold;")
        self.btn_run_nesting.clicked.connect(self.run_nesting)
        bottom_bar.addWidget(self.btn_run_nesting)

        self.btn_export_dxf = QPushButton("[MEASURE] Export DXF (CNC)")
        self.btn_export_dxf.clicked.connect(self.export_dxf)
        bottom_bar.addWidget(self.btn_export_dxf)

        self.btn_export_report = QPushButton("\U0001f4c4 Nesting Report")
        self.btn_export_report.clicked.connect(self.export_report)
        bottom_bar.addWidget(self.btn_export_report)

        bottom_bar.addStretch()

        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.accept)
        bottom_bar.addWidget(self.btn_close)

        root_layout.addLayout(bottom_bar)

    def _on_preset_changed(self, idx: int):
        if 0 <= idx < len(PlateNestingEngine.STANDARD_STOCK_SIZES):
            l, w, _ = PlateNestingEngine.STANDARD_STOCK_SIZES[idx]
            self.spin_sheet_l.setValue(l)
            self.spin_sheet_w.setValue(w)

    def _load_initial_parts(self):
        """Loads parts from scene or provides realistic default structural plates."""
        extracted = PlateNestingEngine.extract_plates_from_scene(self.scene_objects)
        if extracted:
            self.parts_list = extracted
        else:
            # Standard structural detailing parts list
            self.parts_list = [
                PlatePart("p1", "BP101", 450.0, 500.0, 25.0, "S355", quantity=4),
                PlatePart("p2", "BP102", 400.0, 450.0, 20.0, "S355", quantity=4),
                PlatePart("p3", "GP-1", 600.0, 750.0, 16.0, "S355", quantity=6),
                PlatePart("p4", "GP-2", 500.0, 600.0, 16.0, "S355", quantity=4),
                PlatePart("p5", "ST-1", 140.0, 320.0, 12.0, "S355", quantity=16),
                PlatePart("p6", "ST-2", 120.0, 280.0, 12.0, "S355", quantity=12),
                PlatePart("p7", "EP-1", 200.0, 550.0, 20.0, "S355", quantity=8),
                PlatePart("p8", "SPL-1", 180.0, 600.0, 16.0, "S355", quantity=8),
            ]
        self._refresh_table()

    def _refresh_table(self):
        self.table_parts.setRowCount(len(self.parts_list))
        for row, p in enumerate(self.parts_list):
            self.table_parts.setItem(row, 0, QTableWidgetItem(p.mark))
            self.table_parts.setItem(row, 1, QTableWidgetItem(f"{p.width:.0f}"))
            self.table_parts.setItem(row, 2, QTableWidgetItem(f"{p.length:.0f}"))
            self.table_parts.setItem(row, 3, QTableWidgetItem(f"{p.thickness:.0f}"))
            self.table_parts.setItem(row, 4, QTableWidgetItem(str(p.quantity)))
            self.table_parts.setItem(row, 5, QTableWidgetItem(f"{p.weight_kg * p.quantity:.1f} kg"))

    def _extract_from_model(self):
        extracted = PlateNestingEngine.extract_plates_from_scene(self.scene_objects)
        if extracted:
            self.parts_list = extracted
            self._refresh_table()
        else:
            QMessageBox.information(self, "Extract Plates", "No plate objects found in the active 3D model scene.")

    def _add_custom_part(self):
        new_id = f"custom_{len(self.parts_list) + 1}"
        new_mark = f"PL-{len(self.parts_list) + 1}"
        part = PlatePart(new_id, new_mark, 300.0, 400.0, 16.0, "S355", quantity=2)
        self.parts_list.append(part)
        self._refresh_table()

    def _remove_selected_part(self):
        row = self.table_parts.currentRow()
        if 0 <= row < len(self.parts_list):
            self.parts_list.pop(row)
            self._refresh_table()

    def run_nesting(self):
        """Executes the 2D MaxRects packing algorithm."""
        stock_l = self.spin_sheet_l.value()
        stock_w = self.spin_sheet_w.value()
        kerf = self.spin_kerf.value()
        margin = self.spin_margin.value()
        allow_rot = self.chk_rotation.isChecked()

        res = PlateNestingEngine.pack_parts_into_sheets(
            parts=self.parts_list,
            default_stock_size=(stock_l, stock_w),
            kerf_width=kerf,
            edge_margin=margin,
            allow_rotation=allow_rot
        )
        self.nesting_job_result = res
        self.current_sheet_idx = 0
        self._update_display()

    def _update_display(self):
        if not self.nesting_job_result or not self.nesting_job_result.sheets:
            self.preview_widget.set_sheet_result(None)
            self.lbl_sheet_num.setText("Sheet: 0 / 0")
            self.kpi_bar.setText("No sheets nested.")
            return

        total_sheets = len(self.nesting_job_result.sheets)
        idx = max(0, min(self.current_sheet_idx, total_sheets - 1))
        self.current_sheet_idx = idx

        sres = self.nesting_job_result.sheets[idx]
        self.preview_widget.set_sheet_result(sres)
        self.lbl_sheet_num.setText(f"Sheet: {idx + 1} / {total_sheets}")

        job = self.nesting_job_result
        util_color = "#32cd32" if job.overall_utilization_pct >= 80.0 else "#ffa500" if job.overall_utilization_pct >= 65.0 else "#ff4500"

        kpi_text = (
            f"<b>Total Sheets Used:</b> {total_sheets} | "
            f"<b>Overall Utilization:</b> <span style='color:{util_color};'>{job.overall_utilization_pct:.1f}%</span> | "
            f"<b>Finished Wt:</b> {job.total_nested_weight_kg:.1f} kg | "
            f"<b>Scrap:</b> {job.total_scrap_weight_kg:.1f} kg | "
            f"<b>Cutting Path:</b> {job.total_cut_length_m:.1f} m | "
            f"<b>Est CNC Time:</b> {job.total_cutting_time_min:.1f} min"
        )
        self.kpi_bar.setText(kpi_text)

    def _prev_sheet(self):
        if self.nesting_job_result and self.current_sheet_idx > 0:
            self.current_sheet_idx -= 1
            self._update_display()

    def _next_sheet(self):
        if self.nesting_job_result and self.current_sheet_idx < len(self.nesting_job_result.sheets) - 1:
            self.current_sheet_idx += 1
            self._update_display()

    def export_dxf(self):
        if not self.nesting_job_result:
            self.run_nesting()
        dxf_content = PlateNestingEngine.export_dxf(self.nesting_job_result)
        if os.environ.get("PYTEST_CURRENT_TEST"):
            return dxf_content

        path, _ = QFileDialog.getSaveFileName(self, "Export CNC DXF Layout", "Plate_Nesting_Layout.dxf", "AutoCAD DXF (*.dxf)")
        if path:
            with open(path, "w", encoding="ascii", errors="replace") as f:
                f.write(dxf_content)
            QMessageBox.information(self, "DXF Exported", f"Successfully saved DXF layout to:\n{path}")
        return dxf_content

    def export_report(self):
        if not self.nesting_job_result:
            self.run_nesting()
        report = PlateNestingEngine.export_nesting_report(self.nesting_job_result)
        if os.environ.get("PYTEST_CURRENT_TEST"):
            return report

        path, _ = QFileDialog.getSaveFileName(self, "Export Nesting Report", "Plate_Nesting_Report.txt", "Text Files (*.txt)")
        if path:
            with open(path, "w", encoding="utf-8") as f:
                f.write(report)
            QMessageBox.information(self, "Report Exported", f"Successfully saved nesting report to:\n{path}")
        return report
