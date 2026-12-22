"""
Tekla Structures Concrete Formwork & Shuttering Area Calculation Dialog.
Provides detailed BOQ formwork contact area breakdowns, beam-column junction deductions,
face diagrams, and material estimates (plywood sheets, ties, walers, props).
"""

import os
from typing import Optional, List, Dict, Any
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTableWidget, QTableWidgetItem, QGroupBox, QHeaderView,
    QSplitter, QWidget, QFileDialog, QMessageBox
)
from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import (
    QPainter, QPen, QBrush, QColor, QFont
)

from core.formwork_engine import (
    ElementFormworkItem, FormworkScheduleResult,
    FormworkCalculationEngine
)


class FormworkPreviewWidget(QWidget):
    """2D Schematic visualization canvas for concrete formwork contact faces."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setMinimumSize(320, 260)
        self.item: Optional[ElementFormworkItem] = None

    def set_element_item(self, item: Optional[ElementFormworkItem]):
        self.item = item
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        painter.fillRect(self.rect(), QColor("#1e1e1e"))

        if not self.item:
            painter.setPen(QColor("#808080"))
            painter.setFont(QFont("Segoe UI", 11))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "Select an element to view formwork contact faces.")
            return

        it = self.item
        cx = self.width() / 2.0
        cy = self.height() / 2.0

        painter.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        painter.setPen(QColor("#00bfff"))
        painter.drawText(15, 25, f"{it.name} [{it.category}] - Net Shuttering: {it.net_area_m2:.2f} m\u00b2")

        # Shuttering amber plywood color
        form_brush = QBrush(QColor(217, 119, 6, 190))
        conc_brush = QBrush(QColor(100, 116, 139, 140))
        border_pen = QPen(QColor("#ffffff"), 2.0)
        dim_pen = QPen(QColor("#4ec9b0"), 1.5)

        if it.category == "COLUMN":
            # 2D cross section showing 4 formwork perimeter planks around concrete core
            core_sz = 100.0
            rx = cx - core_sz / 2.0
            ry = cy - core_sz / 2.0

            # Concrete core
            painter.setBrush(conc_brush)
            painter.setPen(border_pen)
            painter.drawRect(QRectF(rx, ry, core_sz, core_sz))

            # 4 formwork panels
            painter.setBrush(form_brush)
            thk = 12.0
            painter.drawRect(QRectF(rx - thk, ry - thk, core_sz + 2*thk, thk)) # Top
            painter.drawRect(QRectF(rx - thk, ry + core_sz, core_sz + 2*thk, thk)) # Bottom
            painter.drawRect(QRectF(rx - thk, ry, thk, core_sz)) # Left
            painter.drawRect(QRectF(rx + core_sz, ry, thk, core_sz)) # Right

            # Tie bolts indicators
            painter.setBrush(QBrush(QColor("#ef4444")))
            painter.drawEllipse(QRectF(rx - thk - 4, ry - thk - 4, 8, 8))
            painter.drawEllipse(QRectF(rx + core_sz + thk - 4, ry - thk - 4, 8, 8))
            painter.drawEllipse(QRectF(rx - thk - 4, ry + core_sz + thk - 4, 8, 8))
            painter.drawEllipse(QRectF(rx + core_sz + thk - 4, ry + core_sz + thk - 4, 8, 8))

            painter.setFont(QFont("Segoe UI", 9))
            painter.setPen(QColor("#ffffff"))
            painter.drawText(QRectF(rx, ry, core_sz, core_sz), Qt.AlignmentFlag.AlignCenter, "CONCRETE\nCORE")

        elif it.category == "BEAM":
            # Beam U-shaped shuttering: bottom soffit + 2 sides
            bw, bh = 80.0, 120.0
            rx = cx - bw / 2.0
            ry = cy - bh / 2.0

            painter.setBrush(conc_brush)
            painter.setPen(border_pen)
            painter.drawRect(QRectF(rx, ry, bw, bh))

            # Formwork: bottom soffit + sides
            painter.setBrush(form_brush)
            thk = 12.0
            painter.drawRect(QRectF(rx - thk, ry + bh, bw + 2*thk, thk)) # Soffit
            painter.drawRect(QRectF(rx - thk, ry, thk, bh)) # Left side
            painter.drawRect(QRectF(rx + bw, ry, thk, bh)) # Right side

            # Shoring prop arrow
            painter.setPen(dim_pen)
            painter.drawLine(int(cx), int(ry + bh + thk), int(cx), int(ry + bh + thk + 40))
            painter.drawText(int(cx + 10), int(ry + bh + thk + 25), f"Shoring Props: {it.props_count} pcs")

        elif it.category == "WALL":
            # Double-faced vertical formwork
            wl, wt = 180.0, 30.0
            rx = cx - wl / 2.0
            ry = cy - wt / 2.0

            painter.setBrush(conc_brush)
            painter.setPen(border_pen)
            painter.drawRect(QRectF(rx, ry, wl, wt))

            # 2 long shutters
            painter.setBrush(form_brush)
            thk = 10.0
            painter.drawRect(QRectF(rx, ry - thk, wl, thk)) # Face 1
            painter.drawRect(QRectF(rx, ry + wt, wl, thk)) # Face 2

            # Formwork tie rod line through thickness
            painter.setPen(QPen(QColor("#ef4444"), 2.0, Qt.PenStyle.DashLine))
            painter.drawLine(int(rx + 40), int(ry - thk - 5), int(rx + 40), int(ry + wt + thk + 5))
            painter.drawLine(int(rx + wl - 40), int(ry - thk - 5), int(rx + wl - 40), int(ry + wt + thk + 5))

            painter.setFont(QFont("Segoe UI", 9))
            painter.setPen(QColor("#ffffff"))
            painter.drawText(QRectF(rx, ry, wl, wt), Qt.AlignmentFlag.AlignCenter, "CONCRETE WALL")

        else:
            # Generic flat slab or footing formwork
            fl, fw = 160.0, 90.0
            rx = cx - fl / 2.0
            ry = cy - fw / 2.0
            painter.setBrush(conc_brush)
            painter.setPen(border_pen)
            painter.drawRect(QRectF(rx, ry, fl, fw))

            painter.setBrush(form_brush)
            painter.drawRect(QRectF(rx, ry + fw, fl, 12.0))
            painter.setFont(QFont("Segoe UI", 9))
            painter.setPen(QColor("#ffffff"))
            painter.drawText(QRectF(rx, ry, fl, fw), Qt.AlignmentFlag.AlignCenter, f"{it.category}\nFORMWORK")


class FormworkQuantityDialog(QDialog):
    """
    Tekla Structures Concrete Formwork & Shuttering Area Dialog.
    """

    def __init__(self, scene_objects: Optional[List[Dict[str, Any]]] = None, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setWindowTitle("Concrete Formwork & Shuttering Area Schedule (Tekla Parity)")
        self.resize(1100, 700)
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
            QLabel {
                color: #e0e0e0;
            }
        """)

        self.scene_objects = scene_objects or []
        self.schedule_result: Optional[FormworkScheduleResult] = None
        self.active_item: Optional[ElementFormworkItem] = None

        self._calculate_schedule()
        self._setup_ui()
        self._populate_tables()

    def _calculate_schedule(self):
        if not self.scene_objects:
            # Seed standard concrete building elements if scene is empty
            self.scene_objects = [
                {"id": "C1", "name": "Col 400x400", "type": "CONCRETE_COLUMN", "width": 400, "depth": 400, "height": 3500},
                {"id": "C2", "name": "Col 400x400", "type": "CONCRETE_COLUMN", "width": 400, "depth": 400, "height": 3500},
                {"id": "C3", "name": "Col 500x500", "type": "CONCRETE_COLUMN", "width": 500, "depth": 500, "height": 3500},
                {"id": "C4", "name": "Col 500x500", "type": "CONCRETE_COLUMN", "width": 500, "depth": 500, "height": 3500},
                {"id": "B1", "name": "Beam 300x600", "type": "CONCRETE_BEAM", "width": 300, "depth": 600, "length": 6000},
                {"id": "B2", "name": "Beam 300x600", "type": "CONCRETE_BEAM", "width": 300, "depth": 600, "length": 6000},
                {"id": "W1", "name": "Core Wall 200", "type": "WALL", "length": 6000, "height": 3200, "thickness": 200, "openings": [{"width": 1200, "height": 2100}]},
                {"id": "S1", "name": "Slab Bay 1", "type": "SLAB", "length": 8000, "width": 6000, "thickness": 200},
                {"id": "F1", "name": "Pad Footing F1", "type": "PAD_FOOTING", "length": 2200, "width": 2200, "depth": 650},
                {"id": "F2", "name": "Pad Footing F2", "type": "PAD_FOOTING", "length": 2200, "width": 2200, "depth": 650},
            ]

        self.schedule_result = FormworkCalculationEngine.calculate_formwork_from_scene(self.scene_objects)

    def _setup_ui(self):
        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(10, 10, 10, 10)
        root_layout.setSpacing(8)

        # Top KPI Summary Cards Banner
        self.kpi_banner = QLabel()
        self.kpi_banner.setStyleSheet("""
            background-color: #1e1e1e;
            color: #ffffff;
            border: 1px solid #3e3e42;
            border-radius: 4px;
            padding: 10px;
            font-size: 12px;
        """)
        res = self.schedule_result
        html = (
            f"<b>Total Net Shuttering:</b> <span style='color:#32cd32; font-size:14px;'>{res.total_net_m2:.1f} m\u00b2</span> &nbsp;|&nbsp; "
            f"<b>Walls:</b> {res.wall_formwork_m2:.1f} m\u00b2 &nbsp;|&nbsp; "
            f"<b>Columns:</b> {res.column_formwork_m2:.1f} m\u00b2 &nbsp;|&nbsp; "
            f"<b>Beams:</b> {res.beam_formwork_m2:.1f} m\u00b2 &nbsp;|&nbsp; "
            f"<b>Slabs:</b> {res.slab_formwork_m2:.1f} m\u00b2 &nbsp;|&nbsp; "
            f"<b>Plywood (8x4):</b> <span style='color:#ffa500;'>{res.total_plywood_sheets} pcs</span> &nbsp;|&nbsp; "
            f"<b>Shoring Props:</b> <span style='color:#00bfff;'>{res.total_props_count} pcs</span>"
        )
        self.kpi_banner.setText(html)
        root_layout.addWidget(self.kpi_banner)

        # Splitter: Left Tables, Right Canvas & Details
        splitter = QSplitter(Qt.Orientation.Horizontal)

        # ----------------- Left Panel (Elements Table) -----------------
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(0, 0, 5, 0)
        left_layout.setSpacing(6)

        grp_elements = QGroupBox("Concrete Elements Formwork Schedule")
        elem_layout = QVBoxLayout(grp_elements)

        self.table_elements = QTableWidget(0, 7)
        self.table_elements.setHorizontalHeaderLabels([
            "ID", "Name", "Category", "Gross (m\u00b2)", "Deduct (m\u00b2)", "Net (m\u00b2)", "Props"
        ])
        self.table_elements.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table_elements.itemSelectionChanged.connect(self._on_element_selected)
        elem_layout.addWidget(self.table_elements)
        left_layout.addWidget(grp_elements)

        splitter.addWidget(left_widget)

        # ----------------- Right Panel (Preview & Face Details) -----------------
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        right_layout.setContentsMargins(5, 0, 0, 0)
        right_layout.setSpacing(6)

        grp_preview = QGroupBox("Formwork Contact Face Schematic")
        prev_layout = QVBoxLayout(grp_preview)
        self.preview_widget = FormworkPreviewWidget()
        prev_layout.addWidget(self.preview_widget)
        right_layout.addWidget(grp_preview)

        grp_faces = QGroupBox("Contact Surface Face Breakdown")
        faces_layout = QVBoxLayout(grp_faces)
        self.table_faces = QTableWidget(0, 4)
        self.table_faces.setHorizontalHeaderLabels(["Face Name", "Gross (m\u00b2)", "Deductions", "Net (m\u00b2)"])
        self.table_faces.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        faces_layout.addWidget(self.table_faces)
        right_layout.addWidget(grp_faces)

        splitter.addWidget(right_widget)
        splitter.setStretchFactor(0, 6)
        splitter.setStretchFactor(1, 4)
        root_layout.addWidget(splitter, stretch=1)

        # Bottom Bar
        bottom_bar = QHBoxLayout()
        self.btn_export_csv = QPushButton("\U0001f4ca Export Formwork CSV")
        self.btn_export_csv.clicked.connect(self.export_csv)
        bottom_bar.addWidget(self.btn_export_csv)

        self.btn_export_report = QPushButton("\U0001f4c4 Tekla Formwork Report (Ctrl+B)")
        self.btn_export_report.clicked.connect(self.export_report)
        bottom_bar.addWidget(self.btn_export_report)

        bottom_bar.addStretch()

        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.accept)
        bottom_bar.addWidget(self.btn_close)

        root_layout.addLayout(bottom_bar)

    def _populate_tables(self):
        if not self.schedule_result:
            return

        items = self.schedule_result.items
        self.table_elements.setRowCount(len(items))

        for row, it in enumerate(items):
            item_id = QTableWidgetItem(it.element_id)
            item_id.setData(Qt.ItemDataRole.UserRole, it.element_id)
            self.table_elements.setItem(row, 0, item_id)
            self.table_elements.setItem(row, 1, QTableWidgetItem(it.name))
            self.table_elements.setItem(row, 2, QTableWidgetItem(it.category))
            self.table_elements.setItem(row, 3, QTableWidgetItem(f"{it.gross_area_m2:.2f}"))
            self.table_elements.setItem(row, 4, QTableWidgetItem(f"{it.deductions_m2:.2f}"))

            item_net = QTableWidgetItem(f"{it.net_area_m2:.2f}")
            item_net.setForeground(QColor("#32cd32"))
            item_net.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
            self.table_elements.setItem(row, 5, item_net)

            self.table_elements.setItem(row, 6, QTableWidgetItem(str(it.props_count)))

        if items:
            self.table_elements.selectRow(0)

    def _on_element_selected(self):
        row = self.table_elements.currentRow()
        if row >= 0 and self.schedule_result:
            it = self.schedule_result.items[row]
            self.active_item = it
            self.preview_widget.set_element_item(it)

            # Populate face breakdown table
            self.table_faces.setRowCount(len(it.faces))
            for f_idx, f in enumerate(it.faces):
                self.table_faces.setItem(f_idx, 0, QTableWidgetItem(f.face_name))
                self.table_faces.setItem(f_idx, 1, QTableWidgetItem(f"{f.gross_area_m2:.2f}"))
                self.table_faces.setItem(f_idx, 2, QTableWidgetItem(f"{f.deductions_m2:.2f}"))
                self.table_faces.setItem(f_idx, 3, QTableWidgetItem(f"{f.net_area_m2:.2f}"))

    def export_csv(self):
        if not self.schedule_result:
            return ""
        csv = FormworkCalculationEngine.export_csv(self.schedule_result)
        if os.environ.get("PYTEST_CURRENT_TEST"):
            return csv

        path, _ = QFileDialog.getSaveFileName(self, "Export Formwork Schedule", "Formwork_Schedule.csv", "CSV Files (*.csv)")
        if path:
            with open(path, "w", encoding="utf-8") as f:
                f.write(csv)
            QMessageBox.information(self, "Export Successful", f"Saved formwork CSV to:\n{path}")
        return csv

    def export_report(self):
        if not self.schedule_result:
            return ""
        report = FormworkCalculationEngine.export_report(self.schedule_result)
        if os.environ.get("PYTEST_CURRENT_TEST"):
            return report

        path, _ = QFileDialog.getSaveFileName(self, "Export Formwork Report", "Formwork_Report.txt", "Text Files (*.txt)")
        if path:
            with open(path, "w", encoding="utf-8") as f:
                f.write(report)
            QMessageBox.information(self, "Export Successful", f"Saved formwork report to:\n{path}")
        return report
