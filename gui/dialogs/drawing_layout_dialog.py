"""
drawing_layout_dialog.py - Tekla Structures 2022 Drawing Sheet Layout & Plotting Dialog.

Integrates dynamic .lay layout ingestion, multi-sheet paper sizes (ISO A0-A4, ANSI A-E),
associative title blocks, revision tables, and 2D vector preview canvas:
- DrawingSheetPreviewWidget: Real-time rendering of drawing sheet canvas, margins, title blocks, and watermarks
- DrawingLayoutDialog: Full dialog controls for sheet configuration, .lay preset loading, and batch plotting
- 100% backward compatible with DrawingLayoutParameters and DrawingLayoutResult

Strict Zero-Emoji Policy Enforced.
"""

from __future__ import annotations
import math
from typing import List, Dict, Any, Optional

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QTabWidget, QWidget,
    QLabel, QLineEdit, QComboBox, QCheckBox, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView, QFileDialog, QGroupBox, QSplitter
)
from PySide6.QtCore import Qt, Signal, QPointF, QRectF
from PySide6.QtGui import QPainter, QColor, QPen, QBrush, QFont, QPolygonF

from core.drawing_layout_engine import (
    SheetSize, DrawingWatermark, RevisionEntry, TitleBlockData,
    DrawingLayoutParameters, DrawingLayoutResult, DrawingLayoutEngine
)
from export.tekla_lay_reader import TeklaLayReader, TeklaDrawingLayout, DrawingSheetFormat


class DrawingSheetPreviewWidget(QWidget):
    """
    Interactive 2D preview canvas rendering sheet boundaries, margins,
    title block, revision table, parts list, and engineering watermarks.
    """

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setMinimumSize(400, 260)
        self.params: Optional[DrawingLayoutParameters] = None
        self.result: Optional[DrawingLayoutResult] = None
        self.sheet_format: Optional[DrawingSheetFormat] = None

    def update_layout(
        self,
        params: DrawingLayoutParameters,
        result: Optional[DrawingLayoutResult] = None,
        sheet_format: Optional[DrawingSheetFormat] = None
    ) -> None:
        """Updates layout parameters and triggers canvas repaint."""
        self.params = params
        self.result = result or DrawingLayoutEngine.generate(params)
        self.sheet_format = sheet_format
        self.update()

    def paintEvent(self, event: Any) -> None:
        """Paints 2D sheet preview in canvas space with uniform scaling."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        w = float(self.width())
        h = float(self.height())

        # Dark background
        painter.fillRect(QRectF(0, 0, w, h), QColor("#0f172a"))

        sw = float(self.result.sheet_width_mm if self.result else 841.0)
        sh = float(self.result.sheet_height_mm if self.result else 594.0)

        # Calculate scale to fit canvas with padding
        padding = 24.0
        avail_w = max(10.0, w - padding * 2.0)
        avail_h = max(10.0, h - padding * 2.0)
        scale = min(avail_w / sw, avail_h / sh)

        sheet_px_w = sw * scale
        sheet_px_h = sh * scale
        offset_x = (w - sheet_px_w) / 2.0
        offset_y = (h - sheet_px_h) / 2.0

        # Sheet shadow
        shadow_rect = QRectF(offset_x + 4, offset_y + 4, sheet_px_w, sheet_px_h)
        painter.fillRect(shadow_rect, QColor("#020617"))

        # White sheet paper
        sheet_rect = QRectF(offset_x, offset_y, sheet_px_w, sheet_px_h)
        painter.fillRect(sheet_rect, QColor("#ffffff"))
        painter.setPen(QPen(QColor("#475569"), 1.0))
        painter.drawRect(sheet_rect)

        # Margins (15mm left, 10mm others)
        ml = (self.sheet_format.margin_left if self.sheet_format else 15.0) * scale
        mr = (self.sheet_format.margin_right if self.sheet_format else 10.0) * scale
        mt = (self.sheet_format.margin_top if self.sheet_format else 10.0) * scale
        mb = (self.sheet_format.margin_bottom if self.sheet_format else 10.0) * scale

        margin_rect = QRectF(
            offset_x + ml,
            offset_y + mt,
            max(1.0, sheet_px_w - ml - mr),
            max(1.0, sheet_px_h - mt - mb)
        )
        painter.setPen(QPen(QColor("#0284c7"), 1.0, Qt.PenStyle.DashLine))
        painter.drawRect(margin_rect)

        # Title Block (Bottom-Right)
        tb_w = 180.0 * scale
        tb_h = 55.0 * scale
        tb_x = offset_x + sheet_px_w - mr - tb_w
        tb_y = offset_y + sheet_px_h - mb - tb_h
        tb_rect = QRectF(tb_x, tb_y, tb_w, tb_h)
        painter.fillRect(tb_rect, QColor("#f8fafc"))
        painter.setPen(QPen(QColor("#0f172a"), 1.5))
        painter.drawRect(tb_rect)

        # Revision Table (Stacked above Title Block)
        rev_h = 35.0 * scale
        rev_rect = QRectF(tb_x, tb_y - rev_h, tb_w, rev_h)
        painter.fillRect(rev_rect, QColor("#f1f5f9"))
        painter.setPen(QPen(QColor("#475569"), 1.0))
        painter.drawRect(rev_rect)

        # Bill of Materials / Part List (Top-Right)
        bom_w = 180.0 * scale
        bom_h = 100.0 * scale
        bom_rect = QRectF(offset_x + sheet_px_w - mr - bom_w, offset_y + mt, bom_w, bom_h)
        painter.fillRect(bom_rect, QColor("#f8fafc"))
        painter.setPen(QPen(QColor("#475569"), 1.0))
        painter.drawRect(bom_rect)

        # Engineering Approval Watermark
        if self.params and self.params.watermark != DrawingWatermark.NONE:
            painter.save()
            painter.translate(offset_x + sheet_px_w / 2.0, offset_y + sheet_px_h / 2.0)
            painter.rotate(-30.0)
            painter.setPen(QColor(220, 38, 38, 70))  # Semi-transparent red
            painter.setFont(QFont("Segoe UI", int(max(10, 24 * scale * 15)), QFont.Weight.Bold))
            wmark_text = self.params.watermark.value
            painter.drawText(QRectF(-sheet_px_w / 2.0, -30, sheet_px_w, 60), Qt.AlignmentFlag.AlignCenter, wmark_text)
            painter.restore()

        # Sheet Size Badge in Top-Left
        badge_text = f"{self.params.sheet_size.name if self.params else 'A1'} ({int(sw)} x {int(sh)} mm)"
        painter.setPen(QColor("#38bdf8"))
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.drawText(QRectF(offset_x + ml + 5, offset_y + mt + 5, 250, 20), Qt.AlignmentFlag.AlignLeft, badge_text)

        painter.end()


class DrawingLayoutDialog(QDialog):
    """
    Tekla Structures 2022 Drawing Sheet Layout & Plotting Dialog.
    Supports dynamic .lay layouts, ISO/ANSI formats, and batch plotting.
    """

    layout_applied = Signal(object)

    def __init__(
        self,
        parent: Optional[QWidget] = None,
        params: Optional[DrawingLayoutParameters] = None,
        drawing_list: Optional[List[Dict[str, Any]]] = None
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("Tekla Structures - Drawing Layout & Plotting")
        self.resize(850, 560)

        self.params: DrawingLayoutParameters = params or DrawingLayoutParameters()
        self.result: DrawingLayoutResult = DrawingLayoutEngine.generate(self.params)
        self.drawing_list = drawing_list or [
            {"id": 1, "mark": "[B101]", "type": "A", "sheet": "A1", "scale": "1:20"},
            {"id": 2, "mark": "[C201]", "type": "A", "sheet": "A1", "scale": "1:20"},
            {"id": 3, "mark": "[w-1]", "type": "W", "sheet": "A3", "scale": "1:10"},
        ]

        # Scan available .lay layouts
        self.environment_layouts: Dict[str, TeklaDrawingLayout] = TeklaLayReader.scan_all_environment_layouts()
        self.active_layout: Optional[TeklaDrawingLayout] = self.environment_layouts.get("assembly")

        self._init_ui()
        self.preview_canvas.update_layout(self.params, self.result)

    def _init_ui(self) -> None:
        main_layout = QVBoxLayout(self)

        self.tab_widget = QTabWidget()
        main_layout.addWidget(self.tab_widget)

        # ---------------------------------------------------------------------
        # Tab 1: Layout & Sheet Settings
        # ---------------------------------------------------------------------
        layout_tab = QWidget()
        tab1_layout = QHBoxLayout(layout_tab)

        # Left Controls Column
        ctrl_widget = QWidget()
        ctrl_layout = QVBoxLayout(ctrl_widget)

        # Layout File Group (.lay)
        grp_lay = QGroupBox("Tekla Drawing Layout (.lay)")
        lay_form = QVBoxLayout(grp_lay)
        row_lay = QHBoxLayout()
        row_lay.addWidget(QLabel("Layout Preset:"))
        self.combo_layout = QComboBox()
        for lay_name in sorted(self.environment_layouts.keys()):
            self.combo_layout.addItem(f"{lay_name}.lay", lay_name)
        self.combo_layout.setCurrentText("assembly.lay")
        self.combo_layout.currentIndexChanged.connect(self._on_layout_preset_changed)
        row_lay.addWidget(self.combo_layout)
        lay_form.addLayout(row_lay)
        ctrl_layout.addWidget(grp_lay)

        # Sheet Size & Format Group
        grp_sheet = QGroupBox("Sheet Size & Margins")
        sheet_form = QVBoxLayout(grp_sheet)

        row_size = QHBoxLayout()
        row_size.addWidget(QLabel("Sheet Size:"))
        self.combo_size = QComboBox()
        self.combo_sheet = self.combo_size  # Backward compatibility alias
        for s in SheetSize:
            self.combo_size.addItem(s.value, s)
        self.combo_size.setCurrentText(self.params.sheet_size.value)
        self.combo_size.currentIndexChanged.connect(self._on_sheet_size_changed)
        row_size.addWidget(self.combo_size)
        sheet_form.addLayout(row_size)

        row_scale = QHBoxLayout()
        row_scale.addWidget(QLabel("Scale String:"))
        self.txt_scale = QLineEdit(self.params.title_block.scale_str)
        self.txt_scale.textChanged.connect(self._on_field_changed)
        row_scale.addWidget(self.txt_scale)
        sheet_form.addLayout(row_scale)
        ctrl_layout.addWidget(grp_sheet)

        # Title Block Metadata Group
        grp_tb = QGroupBox("Title Block Metadata")
        tb_form = QVBoxLayout(grp_tb)

        row_proj = QHBoxLayout()
        row_proj.addWidget(QLabel("Project:"))
        self.txt_project = QLineEdit(self.params.title_block.project_name)
        self.txt_project.textChanged.connect(self._on_field_changed)
        row_proj.addWidget(self.txt_project)
        tb_form.addLayout(row_proj)

        row_title = QHBoxLayout()
        row_title.addWidget(QLabel("Drawing Title:"))
        self.txt_title = QLineEdit(self.params.title_block.drawing_title)
        self.txt_title.textChanged.connect(self._on_field_changed)
        row_title.addWidget(self.txt_title)
        tb_form.addLayout(row_title)

        row_dwg_no = QHBoxLayout()
        row_dwg_no.addWidget(QLabel("Drawing No:"))
        self.txt_dwg_no = QLineEdit(self.params.title_block.drawing_number)
        self.txt_dwg_no.textChanged.connect(self._on_field_changed)
        row_dwg_no.addWidget(self.txt_dwg_no)
        tb_form.addLayout(row_dwg_no)

        row_wm = QHBoxLayout()
        row_wm.addWidget(QLabel("Watermark:"))
        self.combo_watermark = QComboBox()
        for wm in DrawingWatermark:
            self.combo_watermark.addItem(wm.value, wm)
        self.combo_watermark.setCurrentText(self.params.watermark.value)
        self.combo_watermark.currentIndexChanged.connect(self._on_field_changed)
        row_wm.addWidget(self.combo_watermark)
        tb_form.addLayout(row_wm)

        row_tb_style = QHBoxLayout()
        row_tb_style.addWidget(QLabel("Title Block Style:"))
        self.combo_title_block = QComboBox()
        self.combo_title_block.addItems(["Tekla Standard EN", "Tekla Standard US", "AISC Metric", "Fabricator Minimal"])
        row_tb_style.addWidget(self.combo_title_block)
        tb_form.addLayout(row_tb_style)

        ctrl_layout.addWidget(grp_tb)

        self.chk_auto_arrange = QCheckBox("Auto-Arrange Views to Avoid Overlaps")
        self.chk_auto_arrange.setChecked(True)
        ctrl_layout.addWidget(self.chk_auto_arrange)
        ctrl_layout.addStretch()

        tab1_layout.addWidget(ctrl_widget, stretch=1)

        # Right Live Preview Canvas
        self.preview_canvas = DrawingSheetPreviewWidget()
        tab1_layout.addWidget(self.preview_canvas, stretch=2)

        self.tab_widget.addTab(layout_tab, "Sheet Layout & Live Preview")

        # ---------------------------------------------------------------------
        # Tab 2: Batch Export
        # ---------------------------------------------------------------------
        batch_tab = QWidget()
        batch_layout = QVBoxLayout(batch_tab)

        self.table_drawings = QTableWidget(0, 5)
        self.table_drawings.setHorizontalHeaderLabels(["ID", "Mark", "Type", "Sheet Size", "Scale"])
        self.table_drawings.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        batch_layout.addWidget(self.table_drawings)
        self.tab_widget.addTab(batch_tab, "Batch Export")
        self._populate_drawings()

        # ---------------------------------------------------------------------
        # Bottom Buttons
        # ---------------------------------------------------------------------
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        self.btn_export_pdf = QPushButton("Export PDF")
        self.btn_export_dxf = QPushButton("Export DXF")
        self.btn_apply = QPushButton("Apply")
        self.btn_ok = QPushButton("OK")
        self.btn_cancel = QPushButton("Cancel")

        self.btn_apply.clicked.connect(self._on_apply)
        self.btn_ok.clicked.connect(self._on_ok)
        self.btn_cancel.clicked.connect(self.reject)

        btn_layout.addWidget(self.btn_export_pdf)
        btn_layout.addWidget(self.btn_export_dxf)
        btn_layout.addWidget(self.btn_apply)
        btn_layout.addWidget(self.btn_ok)
        btn_layout.addWidget(self.btn_cancel)
        main_layout.addLayout(btn_layout)

    def _populate_drawings(self) -> None:
        """Populates batch drawings table."""
        self.table_drawings.setRowCount(len(self.drawing_list))
        for row, d in enumerate(self.drawing_list):
            self.table_drawings.setItem(row, 0, QTableWidgetItem(str(d.get("id"))))
            self.table_drawings.setItem(row, 1, QTableWidgetItem(d.get("mark", "")))
            self.table_drawings.setItem(row, 2, QTableWidgetItem(d.get("type", "")))
            self.table_drawings.setItem(row, 3, QTableWidgetItem(d.get("sheet", "A1")))
            self.table_drawings.setItem(row, 4, QTableWidgetItem(d.get("scale", "1:20")))

    def _on_layout_preset_changed(self) -> None:
        """Loads and applies selected .lay layout format."""
        lay_key = self.combo_layout.currentData()
        if lay_key and lay_key in self.environment_layouts:
            self.active_layout = self.environment_layouts[lay_key]
            # Match default sheet
            def_sheet = self.active_layout.default_sheet
            for idx in range(self.combo_size.count()):
                val = self.combo_size.itemText(idx)
                if def_sheet in val:
                    self.combo_size.setCurrentIndex(idx)
                    break
        self._on_field_changed()

    def _on_sheet_size_changed(self) -> None:
        """Updates sheet size in parameters."""
        selected_enum = self.combo_size.currentData()
        if selected_enum:
            self.params.sheet_size = selected_enum
        self._on_field_changed()

    def _on_field_changed(self) -> None:
        """Updates parameter fields from controls and refreshes preview."""
        self.params.title_block.project_name = self.txt_project.text()
        self.params.title_block.drawing_title = self.txt_title.text()
        self.params.title_block.drawing_number = self.txt_dwg_no.text()
        self.params.title_block.scale_str = self.txt_scale.text()
        wm_enum = self.combo_watermark.currentData()
        if wm_enum:
            self.params.watermark = wm_enum

        sheet_fmt = None
        if self.active_layout:
            s_name = self.params.sheet_size.name.replace("ISO_", "").replace("ANSI_", "ANSI_")
            sheet_fmt = self.active_layout.sheets.get(s_name)

        self.result = DrawingLayoutEngine.generate(self.params)
        self.preview_canvas.update_layout(self.params, self.result, sheet_format=sheet_fmt)

    def _on_apply(self) -> None:
        """Commits layout settings, generates vector result, and emits signal."""
        self._on_field_changed()
        self.layout_applied.emit(self.result)

    def _on_ok(self) -> None:
        """Applies changes and closes dialog."""
        self._on_apply()
        self.accept()
