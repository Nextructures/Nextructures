"""
production_mis_dialog.py

Interactive Studio Dialog for:
- Fabrication MIS/ERP Packages (FabSuite, STRUMIS, KISS .kss)
- Plate Nesting Waste Optimization, Remnant Inventory & Guillotine Cut Analysis
- 2D CAD Nesting Sheet & Remnant Drop Canvas
- Shop Process Routing & Work Order Tracking

Strict Zero-Emoji Policy across all controls, canvases, tables, and dialog titles.
"""

from __future__ import annotations
import os
import uuid
from typing import Dict, List, Optional, Any, Tuple
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QTabWidget, QWidget,
    QLabel, QPushButton, QTableWidget, QTableWidgetItem, QHeaderView,
    QGroupBox, QComboBox, QDoubleSpinBox, QSpinBox, QCheckBox,
    QLineEdit, QTextEdit, QMessageBox, QFileDialog, QFrame, QSplitter,
    QProgressBar
)
from PySide6.QtCore import Qt, QRectF, QPointF
from PySide6.QtGui import QColor, QFont, QPainter, QPen, QBrush, QPolygonF

from core.production.mis_export_engine import (
    MisPartRecord, MisAssemblyRecord, MisProjectPackage, MisExportEngine
)
from core.production.nesting_optimization_engine import (
    RemnantClassification, PlateRemnant, GuillotineCut, NestingWasteAnalysis,
    RemnantInventoryManager, NestingOptimizationEngine
)
from core.plate_nesting import (
    PlatePart, StockSheet, NestedPart, SheetNestingResult
)


class NestingRemnantCanvasWidget(QWidget):
    """
    Live 2D CAD canvas rendering raw stock sheet boundary, nested plate parts,
    guillotine cut lines, and reusable remnant plates with dimension tags.
    """
    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setMinimumSize(420, 260)
        self.setStyleSheet("background-color: #0f172a; border: 1px solid #334155; border-radius: 6px;")

        self.sheet_length: float = 6000.0
        self.sheet_width: float = 2000.0
        self.sheet_thickness: float = 20.0
        self.sheet_id: str = "SH-PL20-01"

        self.nested_parts: List[NestedPart] = []
        self.remnants: List[PlateRemnant] = []
        self.cuts: List[GuillotineCut] = []

    def update_layout(
        self,
        sheet_id: str,
        length: float,
        width: float,
        thickness: float,
        nested_parts: List[NestedPart],
        remnants: List[PlateRemnant],
        cuts: List[GuillotineCut]
    ) -> None:
        self.sheet_id = sheet_id
        self.sheet_length = max(1000.0, length)
        self.sheet_width = max(500.0, width)
        self.sheet_thickness = thickness
        self.nested_parts = list(nested_parts)
        self.remnants = list(remnants)
        self.cuts = list(cuts)
        self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()

        # Background grid
        painter.setPen(QPen(QColor("#1e293b"), 1, Qt.PenStyle.DotLine))
        for x in range(0, w, 40):
            painter.drawLine(x, 0, x, h)
        for y in range(0, h, 40):
            painter.drawLine(0, y, w, y)

        # Header Title
        painter.setPen(QPen(QColor("#94a3b8")))
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        header_text = f"NESTING SHEET: {self.sheet_id} | {self.sheet_length:.0f} x {self.sheet_width:.0f} x {self.sheet_thickness:.0f} mm"
        painter.drawText(15, 22, header_text)

        # Usable canvas box
        margin_x = 35.0
        margin_y = 45.0
        usable_w = w - (margin_x * 2.0)
        usable_h = h - margin_y - 45.0

        scale_x = usable_w / self.sheet_length
        scale_y = usable_h / self.sheet_width
        scale = min(scale_x, scale_y)

        draw_w = self.sheet_length * scale
        draw_h = self.sheet_width * scale
        sheet_x = margin_x + (usable_w - draw_w) / 2.0
        sheet_y = margin_y + (usable_h - draw_h) / 2.0

        # Draw Stock Sheet Background (Dark Steel Slate)
        painter.setPen(QPen(QColor("#475569"), 1.5))
        painter.setBrush(QBrush(QColor("#1e293b")))
        painter.drawRect(QRectF(sheet_x, sheet_y, draw_w, draw_h))

        # Draw Reusable Remnants (Amber hatched/tinted)
        for rem in self.remnants:
            if rem.classification == RemnantClassification.REUSABLE_REMNANT:
                rx = sheet_x + (rem.origin_x * scale)
                ry = sheet_y + (rem.origin_y * scale)
                rw = rem.length_mm * scale
                rh = rem.width_mm * scale

                painter.setPen(QPen(QColor("#f59e0b"), 1.5, Qt.PenStyle.DashLine))
                painter.setBrush(QBrush(QColor(245, 158, 11, 40)))
                painter.drawRect(QRectF(rx, ry, rw, rh))

                painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
                painter.setPen(QPen(QColor("#fbbf24")))
                painter.drawText(int(rx + 8), int(ry + 20), f"{rem.remnant_id}")
                painter.setFont(QFont("Segoe UI", 7))
                painter.drawText(int(rx + 8), int(ry + 34), f"{rem.length_mm:.0f} x {rem.width_mm:.0f} mm ({rem.weight_kg:.1f} kg)")

        # Draw Nested Parts
        for part in self.nested_parts:
            px = sheet_x + (part.x * scale)
            py = sheet_y + (part.y * scale)
            pw = part.placed_width * scale
            ph = part.placed_length * scale

            painter.setPen(QPen(QColor("#38bdf8"), 1.2))
            painter.setBrush(QBrush(QColor("#0369a1")))
            painter.drawRect(QRectF(px, py, pw, ph))

            # Part Mark label
            if pw > 25 and ph > 15:
                painter.setFont(QFont("Segoe UI", 7, QFont.Weight.Bold))
                painter.setPen(QPen(QColor("#ffffff")))
                painter.drawText(int(px + 4), int(py + (ph / 2.0) + 3), part.mark)

        # Draw Guillotine Cut Lines
        for cut in self.cuts:
            painter.setPen(QPen(QColor("#ef4444"), 1.5, Qt.PenStyle.DashDotLine))
            if cut.orientation == "VERTICAL":
                cx = sheet_x + (cut.coord_mm * scale)
                cy1 = sheet_y + (cut.start_mm * scale)
                cy2 = sheet_y + (cut.end_mm * scale)
                painter.drawLine(int(cx), int(cy1), int(cx), int(cy2))
                painter.setFont(QFont("Segoe UI", 7, QFont.Weight.Bold))
                painter.setPen(QPen(QColor("#ef4444")))
                painter.drawText(int(cx + 4), int(cy1 + 14), cut.cut_id)
            else:
                cy = sheet_y + (cut.coord_mm * scale)
                cx1 = sheet_x + (cut.start_mm * scale)
                cx2 = sheet_x + (cut.end_mm * scale)
                painter.drawLine(int(cx1), int(cy), int(cx2), int(cy))
                painter.setFont(QFont("Segoe UI", 7, QFont.Weight.Bold))
                painter.setPen(QPen(QColor("#ef4444")))
                painter.drawText(int(cx1 + 4), int(cy - 4), cut.cut_id)

        # Dimensions & Scale HUD (Bottom)
        hud_y = h - 30
        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QPen(QColor("#94a3b8")))
        hud_txt = f"Legend: Blue = Nested Parts ({len(self.nested_parts)}) | Amber = Reusable Remnants ({len(self.remnants)}) | Red Dashed = Guillotine Cuts ({len(self.cuts)})"
        painter.drawText(15, hud_y, hud_txt)


class ProductionMisDialog(QDialog):
    """
    Studio Dialog for Fabrication MIS/ERP Integration, Plate Nesting & Remnant Optimization.
    """
    def __init__(self, package: Optional[MisProjectPackage] = None, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setWindowTitle("Fabrication MIS/ERP Studio & Plate Nesting Optimization - OpenBIM")
        self.resize(1180, 780)
        self.setMinimumSize(980, 660)

        self.package: MisProjectPackage = package if package is not None else MisProjectPackage()
        self.remnant_mgr: RemnantInventoryManager = RemnantInventoryManager()

        # Active nesting demo data
        self.active_sheet_result: Optional[SheetNestingResult] = None
        self.active_waste_analysis: Optional[NestingWasteAnalysis] = None

        self._init_ui()

        # Populate demo models if empty
        if not self.package.assemblies:
            self._populate_demo_package()

        self._populate_demo_nesting_layout()
        self._refresh_mis_tables()
        self._refresh_nesting_dashboard()

    def _init_ui(self) -> None:
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(12, 12, 12, 12)
        main_layout.setSpacing(10)

        # Tab widget
        self.tab_widget = QTabWidget()
        self.tab_widget.setStyleSheet("""
            QTabWidget::pane {
                border: 1px solid #334155;
                background-color: #1e293b;
                border-radius: 6px;
            }
            QTabBar::tab {
                background-color: #0f172a;
                color: #94a3b8;
                padding: 8px 18px;
                border: 1px solid #334155;
                border-bottom: none;
                border-top-left-radius: 4px;
                border-top-right-radius: 4px;
                margin-right: 2px;
                font-weight: 500;
            }
            QTabBar::tab:selected {
                background-color: #1e293b;
                color: #38bdf8;
                font-weight: bold;
                border-color: #38bdf8;
            }
        """)

        # Tab 1: MIS/ERP Fabrication Exporters
        tab1 = self._create_tab1_mis()
        self.tab_widget.addTab(tab1, "MIS / ERP Fabrication Exporters")

        # Tab 2: Plate Nesting & Remnant Inventory
        tab2 = self._create_tab2_nesting()
        self.tab_widget.addTab(tab2, "Plate Nesting & Remnant Inventory")

        # Tab 3: Fabrication Routing & Work Orders
        tab3 = self._create_tab3_routing()
        self.tab_widget.addTab(tab3, "Shop Process Routing & Work Orders")

        main_layout.addWidget(self.tab_widget)

        # Bottom Bar
        bottom_bar = QHBoxLayout()
        bottom_bar.setSpacing(10)

        self.btn_close = QPushButton("Close")
        self.btn_close.setStyleSheet("""
            QPushButton {
                background-color: #334155;
                color: #f8fafc;
                border: 1px solid #475569;
                padding: 6px 20px;
                border-radius: 4px;
                font-weight: 500;
            }
            QPushButton:hover {
                background-color: #475569;
            }
        """)
        self.btn_close.clicked.connect(self.accept)

        bottom_bar.addStretch()
        bottom_bar.addWidget(self.btn_close)
        main_layout.addLayout(bottom_bar)

    # =========================================================================
    # TAB 1: MIS / ERP Exporters
    # =========================================================================
    def _create_tab1_mis(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)

        # Project Info Banner
        proj_group = QGroupBox("Contract & Fabrication Project Overview")
        proj_layout = QHBoxLayout(proj_group)

        self.lbl_proj_title = QLabel(f"Project: {self.package.project_name} ({self.package.project_number})")
        self.lbl_proj_title.setStyleSheet("font-weight: bold; color: #38bdf8; font-size: 13px;")

        self.lbl_proj_meta = QLabel(f"Fabricator: {self.package.fabricator_name} | Client: {self.package.client_name}")
        self.lbl_proj_meta.setStyleSheet("color: #94a3b8;")

        proj_layout.addWidget(self.lbl_proj_title)
        proj_layout.addWidget(self.lbl_proj_meta)
        proj_layout.addStretch()
        layout.addWidget(proj_group)

        # Assemblies & BOM Table
        layout.addWidget(QLabel("Fabrication Assemblies & Sub-Parts Hierarchy:"))
        self.table_assemblies = QTableWidget()
        headers = ["Assembly", "Qty", "Profile", "Length (mm)", "Weight (kg)", "Grade", "Drawing", "Phase", "Finish", "Sub-Parts"]
        self.table_assemblies.setColumnCount(len(headers))
        self.table_assemblies.setHorizontalHeaderLabels(headers)
        self.table_assemblies.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self.table_assemblies.horizontalHeader().setStretchLastSection(True)
        self.table_assemblies.setAlternatingRowColors(True)
        self.table_assemblies.setStyleSheet("""
            QTableWidget {
                background-color: #0f172a;
                alternate-background-color: #1e293b;
                gridline-color: #334155;
                color: #e2e8f0;
                border: 1px solid #334155;
            }
            QHeaderView::section {
                background-color: #1e293b;
                color: #94a3b8;
                padding: 4px;
                border: 1px solid #334155;
                font-weight: bold;
            }
        """)
        layout.addWidget(self.table_assemblies)

        # Export Action Buttons
        export_box = QGroupBox("1-Click MIS / ERP Package Exporters")
        export_layout = QHBoxLayout(export_box)
        export_layout.setSpacing(10)

        self.btn_export_fabsuite = QPushButton("Export FabSuite / Steel Projects (.xml)")
        self.btn_export_fabsuite.setStyleSheet("""
            QPushButton {
                background-color: #0284c7;
                color: white;
                font-weight: bold;
                padding: 6px 14px;
                border-radius: 4px;
            }
            QPushButton:hover {
                background-color: #0369a1;
            }
        """)
        self.btn_export_fabsuite.clicked.connect(self._export_fabsuite)

        self.btn_export_strumis = QPushButton("Export STRUMIS Package (.xml)")
        self.btn_export_strumis.setStyleSheet("""
            QPushButton {
                background-color: #2563eb;
                color: white;
                font-weight: bold;
                padding: 6px 14px;
                border-radius: 4px;
            }
            QPushButton:hover {
                background-color: #1d4ed8;
            }
        """)
        self.btn_export_strumis.clicked.connect(self._export_strumis)

        self.btn_export_kiss = QPushButton("Export AISC KISS (.kss)")
        self.btn_export_kiss.setStyleSheet("""
            QPushButton {
                background-color: #059669;
                color: white;
                font-weight: bold;
                padding: 6px 14px;
                border-radius: 4px;
            }
            QPushButton:hover {
                background-color: #047857;
            }
        """)
        self.btn_export_kiss.clicked.connect(self._export_kiss)

        self.btn_export_summary_html = QPushButton("Export BOM Summary (HTML)")
        self.btn_export_summary_html.clicked.connect(self._export_summary_html)

        export_layout.addWidget(self.btn_export_fabsuite)
        export_layout.addWidget(self.btn_export_strumis)
        export_layout.addWidget(self.btn_export_kiss)
        export_layout.addWidget(self.btn_export_summary_html)
        export_layout.addStretch()

        layout.addWidget(export_box)
        return widget

    # =========================================================================
    # TAB 2: Plate Nesting & Remnant Inventory
    # =========================================================================
    def _create_tab2_nesting(self) -> QWidget:
        widget = QWidget()
        layout = QHBoxLayout(widget)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(12)

        # Left Column: KPI cards, Remnants Table, and Actions
        left_pane = QWidget()
        left_layout = QVBoxLayout(left_pane)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(10)

        # KPI Dashboard Cards
        kpi_row = QHBoxLayout()
        self.card_gross_util = self._create_kpi_card("GROSS UTILIZATION", "0.0%")
        self.card_eff_util = self._create_kpi_card("EFF. WITH REMNANT", "0.0%")
        self.card_net_loss = self._create_kpi_card("SCRAP LOSS", "$0.00")
        kpi_row.addWidget(self.card_gross_util)
        kpi_row.addWidget(self.card_eff_util)
        kpi_row.addWidget(self.card_net_loss)
        left_layout.addLayout(kpi_row)

        # Remnants Inventory Table
        rem_group = QGroupBox("Shop Reusable Remnant Inventory (Drops >= 500x1000mm)")
        rem_layout = QVBoxLayout(rem_group)

        self.table_remnants = QTableWidget()
        r_headers = ["Remnant ID", "Parent Sheet", "Size (L x W mm)", "Thick", "Weight", "Classification", "Claimed"]
        self.table_remnants.setColumnCount(len(r_headers))
        self.table_remnants.setHorizontalHeaderLabels(r_headers)
        self.table_remnants.horizontalHeader().setStretchLastSection(True)
        self.table_remnants.setStyleSheet("""
            QTableWidget {
                background-color: #0f172a;
                gridline-color: #334155;
                color: #e2e8f0;
                border: 1px solid #334155;
            }
        """)
        rem_layout.addWidget(self.table_remnants)

        rem_btn_row = QHBoxLayout()
        self.btn_claim_remnant = QPushButton("Claim Selected Remnant")
        self.btn_claim_remnant.clicked.connect(self._claim_selected_remnant)

        self.btn_export_remnants_csv = QPushButton("Export Remnant Inventory (CSV)")
        self.btn_export_remnants_csv.clicked.connect(self._export_remnants_csv)

        rem_btn_row.addWidget(self.btn_claim_remnant)
        rem_btn_row.addWidget(self.btn_export_remnants_csv)
        rem_btn_row.addStretch()
        rem_layout.addLayout(rem_btn_row)

        left_layout.addWidget(rem_group)

        # Right Column: Live Nesting Canvas
        right_pane = QWidget()
        right_layout = QVBoxLayout(right_pane)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.addWidget(QLabel("2D CAD Nesting Sheet, Guillotine Cuts & Remnant Preview"))

        self.canvas_nesting = NestingRemnantCanvasWidget()
        right_layout.addWidget(self.canvas_nesting)

        split = QSplitter(Qt.Orientation.Horizontal)
        split.addWidget(left_pane)
        split.addWidget(right_pane)
        split.setStretchFactor(0, 5)
        split.setStretchFactor(1, 5)

        layout.addWidget(split)
        return widget

    # =========================================================================
    # TAB 3: Shop Process Routing & Work Orders
    # =========================================================================
    def _create_tab3_routing(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(12)

        layout.addWidget(QLabel("Structural Steel Fabrication Work Order Process Routing:"))

        self.table_routing = QTableWidget()
        route_headers = ["Process Stage", "Workstation Code", "Typical Equipment", "Progress (%)", "Quality Inspection"]
        self.table_routing.setColumnCount(len(route_headers))
        self.table_routing.setHorizontalHeaderLabels(route_headers)
        self.table_routing.horizontalHeader().setStretchLastSection(True)
        self.table_routing.setAlternatingRowColors(True)
        self.table_routing.setStyleSheet("""
            QTableWidget {
                background-color: #0f172a;
                gridline-color: #334155;
                color: #e2e8f0;
                border: 1px solid #334155;
            }
        """)

        # Standard fabrication stations
        stages = [
            ("1. Sawing & Material Prep", "WS-SAW-01", "CNC Band Saw 1200mm", 100, "Dimension length check (+/- 1mm)"),
            ("2. Beam Line Drilling & Coping", "WS-DRL-02", "3-Spindle CNC Drill / Robotic Plasma", 85, "Hole gauge & edge clearance"),
            ("3. Plate Cutting & Beveling", "WS-PLT-01", "CNC High-Def Plasma / Oxyfuel Table", 90, "Plate bevel angle check per WPS"),
            ("4. Fitting & Assembly Tacking", "WS-FIT-04", "Heavy Fabrication Fit-Up Bed", 60, "Squareness & root gap check"),
            ("5. Full Penetration & Fillet Welding", "WS-WLD-03", "Submerged Arc / FCAW Columns", 45, "VT 100% & UT Angle Beam per AWS D1.1"),
            ("6. Blast Cleaning (ISO 8501-1)", "WS-BLS-01", "Automated Roller Conveyor Shot Blaster", 30, "Sa 2.5 Surface Profile Check (50-75 um)"),
            ("7. Multi-Coat Painting (ISO 12944)", "WS-PNT-02", "Heated Enclosed Spray Booth", 15, "Dry Film Thickness (DFT) Gauge Audit"),
            ("8. Final Tagging & Shipping Dispatch", "WS-DSP-01", "Flatbed Container Loading Yard", 0, "QR Code Pipe-Delimited Stamp Check")
        ]

        self.table_routing.setRowCount(len(stages))
        for row, (st_name, ws_code, equip, prog, qa) in enumerate(stages):
            items = [
                QTableWidgetItem(st_name),
                QTableWidgetItem(ws_code),
                QTableWidgetItem(equip),
                QTableWidgetItem(f"{prog}%"),
                QTableWidgetItem(qa)
            ]
            items[3].setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            if prog == 100:
                items[3].setForeground(QBrush(QColor("#10b981")))
            elif prog > 0:
                items[3].setForeground(QBrush(QColor("#38bdf8")))
            else:
                items[3].setForeground(QBrush(QColor("#64748b")))
            items[3].setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))

            for col, it in enumerate(items):
                self.table_routing.setItem(row, col, it)

        layout.addWidget(self.table_routing)

        btn_row = QHBoxLayout()
        btn_print_wo = QPushButton("Generate Shop Floor Work Order Travelers")
        btn_print_wo.setStyleSheet("""
            QPushButton {
                background-color: #0284c7;
                color: white;
                font-weight: bold;
                padding: 6px 16px;
                border-radius: 4px;
            }
            QPushButton:hover {
                background-color: #0369a1;
            }
        """)
        btn_print_wo.clicked.connect(lambda: QMessageBox.information(self, "Work Orders Generated", "Shop travelers with QR code routing generated."))
        btn_row.addWidget(btn_print_wo)
        btn_row.addStretch()
        layout.addLayout(btn_row)

        return widget

    def _create_kpi_card(self, title: str, val: str) -> QFrame:
        card = QFrame()
        card.setStyleSheet("""
            QFrame {
                background-color: #0f172a;
                border: 1px solid #334155;
                border-radius: 6px;
                padding: 8px;
            }
        """)
        cl = QVBoxLayout(card)
        cl.setContentsMargins(4, 4, 4, 4)
        cl.setSpacing(2)

        lbl_t = QLabel(title)
        lbl_t.setStyleSheet("color: #94a3b8; font-size: 10px; font-weight: bold;")
        lbl_v = QLabel(val)
        lbl_v.setObjectName("val_label")
        lbl_v.setStyleSheet("color: #38bdf8; font-size: 17px; font-weight: bold;")

        cl.addWidget(lbl_t)
        cl.addWidget(lbl_v)
        return card

    def _set_card_val(self, card: QFrame, val: str) -> None:
        lbl = card.findChild(QLabel, "val_label")
        if lbl:
            lbl.setText(val)

    # =========================================================================
    # Data Population & Refresh
    # =========================================================================
    def _populate_demo_package(self) -> None:
        """Populate realistic fabrication assemblies and parts."""
        # Assembly 1: Column C101
        a1 = MisAssemblyRecord(
            assembly_mark="C101",
            quantity=2,
            profile="W14X120",
            length_mm=7500.0,
            weight_kg=1339.2,
            surface_area_m2=21.2,
            material="A992",
            drawing_number="A-101",
            phase=1
        )
        a1.add_part(MisPartRecord("c101_web", "C101", 1, "W14X120", 7500.0, 373.0, 15.0, "A992", 1339.2))
        a1.add_part(MisPartRecord("p101_base", "C101", 1, "PL30x450", 450.0, 450.0, 30.0, "A572-50", 47.7))
        a1.add_part(MisPartRecord("p102_stiff", "C101", 4, "PL12x150", 350.0, 150.0, 12.0, "A36", 4.9))

        # Assembly 2: Transfer Beam B501
        a2 = MisAssemblyRecord(
            assembly_mark="B501",
            quantity=4,
            profile="W24X68",
            length_mm=9000.0,
            weight_kg=912.4,
            surface_area_m2=18.5,
            material="A992",
            drawing_number="A-501",
            phase=1
        )
        a2.add_part(MisPartRecord("b501_web", "B501", 1, "W24X68", 9000.0, 603.0, 10.5, "A992", 912.4))
        a2.add_part(MisPartRecord("p501_shear", "B501", 2, "PL10x200", 400.0, 200.0, 10.0, "A36", 6.28))
        a2.add_part(MisPartRecord("p502_flgpl", "B501", 4, "PL16x180", 250.0, 180.0, 16.0, "A572-50", 5.65))

        # Assembly 3: Roof Truss Member TR10
        a3 = MisAssemblyRecord(
            assembly_mark="TR10",
            quantity=8,
            profile="HSS6X6X3/8",
            length_mm=6200.0,
            weight_kg=256.0,
            surface_area_m2=14.8,
            material="A500-B",
            drawing_number="A-701",
            phase=2
        )
        a3.add_part(MisPartRecord("tr10_tube", "TR10", 1, "HSS6X6X3/8", 6200.0, 152.0, 9.5, "A500-B", 256.0))
        a3.add_part(MisPartRecord("p701_gusset", "TR10", 2, "PL12x300", 450.0, 300.0, 12.0, "A36", 12.7))

        self.package.add_assembly(a1)
        self.package.add_assembly(a2)
        self.package.add_assembly(a3)

    def _populate_demo_nesting_layout(self) -> None:
        """Populate nested sheet with parts and calculate guillotine cuts & remnants."""
        sheet = StockSheet(
            sheet_id="SH-PL20-01",
            length=6000.0,
            width=2000.0,
            thickness=20.0,
            material="A992",
            kerf_width=3.0,
            edge_margin=15.0
        )

        parts = [
            NestedPart("p1", "PL-01", sheet.sheet_id, 20.0, 20.0, 1200.0, 800.0, False, [], 960000.0, 150.7, 20.0, "A992"),
            NestedPart("p2", "PL-02", sheet.sheet_id, 20.0, 850.0, 1200.0, 800.0, False, [], 960000.0, 150.7, 20.0, "A992"),
            NestedPart("p3", "PL-03", sheet.sheet_id, 1250.0, 20.0, 1400.0, 600.0, False, [], 840000.0, 131.8, 20.0, "A992"),
            NestedPart("p4", "PL-04", sheet.sheet_id, 1250.0, 650.0, 1400.0, 600.0, False, [], 840000.0, 131.8, 20.0, "A992"),
            NestedPart("p5", "PL-05", sheet.sheet_id, 1250.0, 1280.0, 1400.0, 600.0, False, [], 840000.0, 131.8, 20.0, "A992"),
        ]

        sheet_res = SheetNestingResult(sheet=sheet, nested_parts=parts)
        remnants, cuts, waste = NestingOptimizationEngine.analyze_sheet_waste(sheet_res)

        self.active_sheet_result = sheet_res
        self.active_waste_analysis = waste

        for r in remnants:
            self.remnant_mgr.add_remnant(r)

        self.canvas_nesting.update_layout(
            sheet_id=sheet.sheet_id,
            length=sheet.length,
            width=sheet.width,
            thickness=sheet.thickness,
            nested_parts=parts,
            remnants=remnants,
            cuts=cuts
        )

    def _refresh_mis_tables(self) -> None:
        self.table_assemblies.setRowCount(len(self.package.assemblies))
        for row, a in enumerate(self.package.assemblies):
            items = [
                QTableWidgetItem(a.assembly_mark),
                QTableWidgetItem(str(a.quantity)),
                QTableWidgetItem(a.profile),
                QTableWidgetItem(f"{a.length_mm:.0f}"),
                QTableWidgetItem(f"{a.weight_kg:.1f}"),
                QTableWidgetItem(a.material),
                QTableWidgetItem(a.drawing_number),
                QTableWidgetItem(str(a.phase)),
                QTableWidgetItem(a.paint_system),
                QTableWidgetItem(str(len(a.sub_parts)))
            ]
            items[1].setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            items[3].setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            items[4].setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            items[7].setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            items[9].setTextAlignment(Qt.AlignmentFlag.AlignCenter)

            for col, it in enumerate(items):
                self.table_assemblies.setItem(row, col, it)

    def _refresh_nesting_dashboard(self) -> None:
        if self.active_waste_analysis:
            w = self.active_waste_analysis
            self._set_card_val(self.card_gross_util, f"{w.gross_utilization_pct:.1f}%")
            self._set_card_val(self.card_eff_util, f"{w.effective_utilization_with_remnant_pct:.1f}%")
            self._set_card_val(self.card_net_loss, f"${w.net_material_loss_cost:.2f}")

        # Refresh remnants table
        rems = self.remnant_mgr.get_all_remnants()
        self.table_remnants.setRowCount(len(rems))
        for row, r in enumerate(rems):
            items = [
                QTableWidgetItem(r.remnant_id),
                QTableWidgetItem(r.parent_sheet_id),
                QTableWidgetItem(f"{r.length_mm:.0f} x {r.width_mm:.0f}"),
                QTableWidgetItem(f"{r.thickness_mm:.0f} mm"),
                QTableWidgetItem(f"{r.weight_kg:.1f} kg"),
                QTableWidgetItem(getattr(r.classification, "value", str(r.classification))),
                QTableWidgetItem("Claimed" if r.is_claimed else "Available")
            ]
            if not r.is_claimed:
                items[6].setForeground(QBrush(QColor("#10b981")))
                items[6].setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
            else:
                items[6].setForeground(QBrush(QColor("#ef4444")))

            items[0].setData(Qt.ItemDataRole.UserRole, r.remnant_id)
            for col, it in enumerate(items):
                self.table_remnants.setItem(row, col, it)

    def _claim_selected_remnant(self) -> None:
        selected_rows = self.table_remnants.selectionModel().selectedRows()
        if not selected_rows:
            QMessageBox.information(self, "No Selection", "Please select a remnant plate to claim.")
            return
        row = selected_rows[0].row()
        item = self.table_remnants.item(row, 0)
        rem_id = item.data(Qt.ItemDataRole.UserRole)
        self.remnant_mgr.claim_remnant(rem_id)
        self._refresh_nesting_dashboard()
        QMessageBox.information(self, "Remnant Claimed", f"Remnant {rem_id} has been reserved for cutting job.")

    # =========================================================================
    # Exporters
    # =========================================================================
    def _export_fabsuite(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Save FabSuite / Steel Projects XML",
            os.path.join(os.getcwd(), f"{self.package.project_number}_FabSuite.xml"),
            "XML Files (*.xml)"
        )
        if path:
            MisExportEngine.export_fabsuite_xml(self.package, path)
            QMessageBox.information(self, "Export Successful", f"FabSuite package saved to:\n{path}")

    def _export_strumis(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Save STRUMIS XML",
            os.path.join(os.getcwd(), f"{self.package.project_number}_STRUMIS.xml"),
            "XML Files (*.xml)"
        )
        if path:
            MisExportEngine.export_strumis_xml(self.package, path)
            QMessageBox.information(self, "Export Successful", f"STRUMIS package saved to:\n{path}")

    def _export_kiss(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Save AISC KISS File",
            os.path.join(os.getcwd(), f"{self.package.project_number}.kss"),
            "KISS Files (*.kss)"
        )
        if path:
            MisExportEngine.export_kiss_kss(self.package, path)
            QMessageBox.information(self, "Export Successful", f"KISS package saved to:\n{path}")

    def _export_summary_html(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Save BOM Summary HTML",
            os.path.join(os.getcwd(), f"{self.package.project_number}_BOM_Summary.html"),
            "HTML Files (*.html)"
        )
        if path:
            MisExportEngine.export_summary_html(self.package, path)
            QMessageBox.information(self, "Export Successful", f"BOM Summary saved to:\n{path}")

    def _export_remnants_csv(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Save Remnants CSV",
            os.path.join(os.getcwd(), "Plate_Remnants_Inventory.csv"),
            "CSV Files (*.csv)"
        )
        if path:
            self.remnant_mgr.export_csv(path)
            QMessageBox.information(self, "Export Successful", f"Remnant inventory saved to:\n{path}")
