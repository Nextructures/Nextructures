"""
weld_inspection_dialog.py

Interactive Studio Dialog for:
- Joint-by-Joint Site Weld Quality Inspection & NDT Traceability Ledger
- Automated Defect Acceptance Evaluation (AWS D1.1 / ISO 5817 Quality Levels B, C, D)
- 2D Weld Seam & NDT Defect Scan Visualization Canvas
- Welder Performance Qualification & Defect Rate Tracking
- Multi-Format QA/QC Certification Exporters (CSV, Styled HTML, JSON)

Strict Zero-Emoji Policy across all controls, canvases, tables, and dialog titles.
"""

from __future__ import annotations
import os
from typing import Dict, List, Optional, Any, Tuple
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QTabWidget, QWidget,
    QLabel, QPushButton, QTableWidget, QTableWidgetItem, QHeaderView,
    QGroupBox, QComboBox, QDoubleSpinBox, QSpinBox, QCheckBox,
    QLineEdit, QTextEdit, QMessageBox, QFileDialog, QFrame, QSplitter
)
from PySide6.QtCore import Qt, QRectF, QPointF
from PySide6.QtGui import QColor, QFont, QPainter, QPen, QBrush, QPolygonF

from core.welding.ndt_engine import (
    NdtMethod, ExecutionClass, Iso5817QualityLevel, WeldDefectType,
    InspectionDecision, WeldDefectIndication, NdtEvaluationResult, NdtAcceptanceEngine
)
from core.welding.weld_inspection_ledger import (
    InspectionStatus, WeldRepairRecord, WeldInspectionRecord, WeldInspectionLedger
)


class WeldDefectScanWidget(QWidget):
    """
    Live 2D CAD canvas rendering weld longitudinal seam, defect indications,
    throat section profile, and station dimension markers.
    """
    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setMinimumSize(420, 240)
        self.setStyleSheet("background-color: #0f172a; border: 1px solid #334155; border-radius: 6px;")

        self.weld_id: str = "W-101"
        self.throat_size_mm: float = 8.0
        self.weld_length_mm: float = 300.0
        self.ndt_method: NdtMethod = NdtMethod.VT
        self.defects: List[WeldDefectIndication] = []
        self.status: InspectionStatus = InspectionStatus.PENDING

    def update_weld(
        self,
        weld_id: str,
        throat_size_mm: float,
        weld_length_mm: float,
        ndt_method: NdtMethod,
        defects: List[WeldDefectIndication],
        status: InspectionStatus
    ) -> None:
        self.weld_id = weld_id
        self.throat_size_mm = max(2.0, throat_size_mm)
        self.weld_length_mm = max(50.0, weld_length_mm)
        self.ndt_method = ndt_method
        self.defects = list(defects)
        self.status = status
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
        method_str = getattr(self.ndt_method, "value", str(self.ndt_method))
        status_str = getattr(self.status, "value", str(self.status))
        header_text = f"NDT SCAN: {self.weld_id} | METHOD: {method_str} | STATUS: {status_str}"
        painter.drawText(15, 22, header_text)

        # Longitudinal seam coordinates
        margin_x = 40.0
        margin_y = 60.0
        usable_w = w - (margin_x * 2.0)
        seam_h = 42.0

        scale_x = usable_w / self.weld_length_mm

        # Draw Base Metal Plates (Top and Bottom)
        painter.setPen(QPen(QColor("#475569"), 1))
        painter.setBrush(QBrush(QColor("#1e293b")))
        painter.drawRect(QRectF(margin_x, margin_y - 14, usable_w, 14))
        painter.drawRect(QRectF(margin_x, margin_y + seam_h, usable_w, 14))

        # Base metal labels
        painter.setPen(QPen(QColor("#64748b")))
        painter.setFont(QFont("Segoe UI", 8))
        painter.drawText(int(margin_x + 5), int(margin_y - 3), "Base Metal (Flange / Plate A)")
        painter.drawText(int(margin_x + 5), int(margin_y + seam_h + 11), "Base Metal (Web / Plate B)")

        # Draw Weld Seam
        weld_brush_color = QColor("#334155")
        if self.status in (InspectionStatus.PASSED, InspectionStatus.RE_INSPECTED_PASSED):
            weld_brush_color = QColor("#064e3b") # dark green
        elif self.status == InspectionStatus.REPAIR_REQUIRED:
            weld_brush_color = QColor("#7f1d1d") # dark red
        elif self.status == InspectionStatus.REJECTED:
            weld_brush_color = QColor("#450a0a") # dark maroon

        painter.setPen(QPen(QColor("#38bdf8"), 1.5))
        painter.setBrush(QBrush(weld_brush_color))
        painter.drawRect(QRectF(margin_x, margin_y, usable_w, seam_h))

        # Centerline
        painter.setPen(QPen(QColor("#0284c7"), 1, Qt.PenStyle.DashLine))
        center_y = margin_y + (seam_h / 2.0)
        painter.drawLine(int(margin_x), int(center_y), int(margin_x + usable_w), int(center_y))

        # Dimension Axis & Station Ticks
        axis_y = margin_y + seam_h + 36.0
        painter.setPen(QPen(QColor("#94a3b8"), 1))
        painter.drawLine(int(margin_x), int(axis_y), int(margin_x + usable_w), int(axis_y))

        num_ticks = 6
        step_mm = self.weld_length_mm / (num_ticks - 1)
        for i in range(num_ticks):
            station_mm = i * step_mm
            tx = margin_x + (station_mm * scale_x)
            painter.drawLine(int(tx), int(axis_y - 4), int(tx), int(axis_y + 4))
            painter.setFont(QFont("Segoe UI", 7))
            painter.drawText(int(tx - 15), int(axis_y + 16), f"{int(station_mm)}mm")

        # Draw Defects on Seam
        for idx, defect in enumerate(self.defects):
            dx = margin_x + (defect.location_station_mm * scale_x)
            d_len = max(8.0, defect.length_mm * scale_x)

            # Defect marker in weld
            dy = center_y - 8.0
            def_type_str = getattr(defect.defect_type, "value", str(defect.defect_type))

            # Red for cracks, orange for lack of fusion, yellow for porosity/undercut
            if "CRACK" in def_type_str:
                d_color = QColor("#ef4444")
            elif "LACK_OF_FUSION" in def_type_str or "INCOMPLETE" in def_type_str:
                d_color = QColor("#f97316")
            else:
                d_color = QColor("#eab308")

            painter.setPen(QPen(d_color.lighter(130), 1.5))
            painter.setBrush(QBrush(d_color))
            painter.drawRoundedRect(QRectF(dx, dy, d_len, 16.0), 3.0, 3.0)

            # Defect tag callout line
            callout_y = margin_y - 28.0 - (idx % 2) * 16.0
            painter.setPen(QPen(d_color, 1, Qt.PenStyle.DotLine))
            painter.drawLine(int(dx + (d_len / 2.0)), int(dy), int(dx + (d_len / 2.0)), int(callout_y + 12))

            painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
            painter.setPen(QPen(d_color))
            callout_txt = f"{def_type_str} ({defect.length_mm:.1f}mm)"
            painter.drawText(int(dx - 10), int(callout_y + 8), callout_txt)

        # Cross Section Cutout (Bottom Left corner)
        cs_box_x = 15.0
        cs_box_y = h - 65.0
        painter.setPen(QPen(QColor("#334155"), 1))
        painter.setBrush(QBrush(QColor("#090d16")))
        painter.drawRoundedRect(QRectF(cs_box_x, cs_box_y, 160.0, 52.0), 4.0, 4.0)

        painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        painter.setPen(QPen(QColor("#38bdf8")))
        painter.drawText(int(cs_box_x + 8), int(cs_box_y + 16), "Joint Cross Section")

        painter.setFont(QFont("Segoe UI", 7))
        painter.setPen(QPen(QColor("#94a3b8")))
        painter.drawText(int(cs_box_x + 8), int(cs_box_y + 32), f"Effective Throat a = {self.throat_size_mm:.1f} mm")
        painter.drawText(int(cs_box_x + 8), int(cs_box_y + 46), f"Length L = {self.weld_length_mm:.0f} mm")

        # NDT Probe Scanning Track indicator (Right side)
        pr_box_x = w - 195.0
        pr_box_y = h - 65.0
        painter.setPen(QPen(QColor("#334155"), 1))
        painter.setBrush(QBrush(QColor("#090d16")))
        painter.drawRoundedRect(QRectF(pr_box_x, pr_box_y, 180.0, 52.0), 4.0, 4.0)

        painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        painter.setPen(QPen(QColor("#22c55e")))
        painter.drawText(int(pr_box_x + 8), int(pr_box_y + 16), f"NDT Technique: {method_str}")

        painter.setFont(QFont("Segoe UI", 7))
        painter.setPen(QPen(QColor("#cbd5e1")))
        if method_str in ("UT", "PAUT", "TOFD"):
            tech_desc = "Volumetric Angle Beam Ultrasonic"
        elif method_str == "RT":
            tech_desc = "Volumetric Radiographic Film / DR"
        elif method_str in ("MT", "PT"):
            tech_desc = "Surface / Near-Surface Examination"
        else:
            tech_desc = "Direct Visual Inspection (VT 100%)"
        painter.drawText(int(pr_box_x + 8), int(pr_box_y + 32), tech_desc)
        defect_count_str = f"Logged Defects: {len(self.defects)}"
        painter.drawText(int(pr_box_x + 8), int(pr_box_y + 46), defect_count_str)


class WeldInspectionDialog(QDialog):
    """
    Studio Dialog for Site Weld Inspection, Non-Destructive Testing (NDT) & Quality Assurance.
    """
    def __init__(self, ledger: Optional[WeldInspectionLedger] = None, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setWindowTitle("Weld Quality Inspection & Non-Destructive Testing (NDT) Ledger - OpenBIM")
        self.resize(1150, 750)
        self.setMinimumSize(950, 650)

        # Active ledger instance
        self.ledger: WeldInspectionLedger = ledger if ledger is not None else WeldInspectionLedger()
        self.active_weld: Optional[WeldInspectionRecord] = None

        # Build UI
        self._init_ui()

        # If ledger is empty, populate demo model welds
        if not self.ledger.get_all_welds():
            self._populate_demo_welds()

        self._refresh_weld_table()
        self._refresh_kpi_dashboard()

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

        # Tab 1: Weld Inspection Queue & Ledger
        tab1_widget = self._create_tab1_queue()
        self.tab_widget.addTab(tab1_widget, "Weld Inspection Queue & Ledger")

        # Tab 2: Defect Logging & Acceptance Evaluator
        tab2_widget = self._create_tab2_evaluator()
        self.tab_widget.addTab(tab2_widget, "Defect Logging & Acceptance Evaluator")

        # Tab 3: NDT Quality Reports & Certificates
        tab3_widget = self._create_tab3_reports()
        self.tab_widget.addTab(tab3_widget, "NDT Quality Reports & Certificates")

        main_layout.addWidget(self.tab_widget)

        # Bottom Dialog Actions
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
    # TAB 1: Weld Inspection Queue & Ledger
    # =========================================================================
    def _create_tab1_queue(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)

        # Filter bar
        filter_group = QGroupBox("Filter Ledger & Production Queue")
        filter_group.setStyleSheet("""
            QGroupBox {
                border: 1px solid #334155;
                border-radius: 6px;
                margin-top: 10px;
                font-weight: bold;
                color: #e2e8f0;
                padding-top: 15px;
            }
        """)
        filter_layout = QHBoxLayout(filter_group)
        filter_layout.setContentsMargins(10, 10, 10, 10)
        filter_layout.setSpacing(10)

        # Status filter
        filter_layout.addWidget(QLabel("Status:"))
        self.cb_filter_status = QComboBox()
        self.cb_filter_status.addItem("ALL", None)
        for s in InspectionStatus:
            self.cb_filter_status.addItem(s.value, s)
        self.cb_filter_status.currentIndexChanged.connect(self._refresh_weld_table)
        filter_layout.addWidget(self.cb_filter_status)

        # NDT Method filter
        filter_layout.addWidget(QLabel("NDT Method:"))
        self.cb_filter_method = QComboBox()
        self.cb_filter_method.addItem("ALL", None)
        for m in NdtMethod:
            self.cb_filter_method.addItem(m.value, m)
        self.cb_filter_method.currentIndexChanged.connect(self._refresh_weld_table)
        filter_layout.addWidget(self.cb_filter_method)

        # Welder filter
        filter_layout.addWidget(QLabel("Welder:"))
        self.txt_filter_welder = QLineEdit()
        self.txt_filter_welder.setPlaceholderText("Filter Welder ID...")
        self.txt_filter_welder.textChanged.connect(self._refresh_weld_table)
        filter_layout.addWidget(self.txt_filter_welder)

        # Assembly filter
        filter_layout.addWidget(QLabel("Assembly:"))
        self.txt_filter_assembly = QLineEdit()
        self.txt_filter_assembly.setPlaceholderText("Filter Assembly Mark...")
        self.txt_filter_assembly.textChanged.connect(self._refresh_weld_table)
        filter_layout.addWidget(self.txt_filter_assembly)

        filter_layout.addStretch()

        btn_reset_filters = QPushButton("Reset Filters")
        btn_reset_filters.clicked.connect(self._reset_filters)
        filter_layout.addWidget(btn_reset_filters)

        layout.addWidget(filter_group)

        # Welds Table
        self.table_welds = QTableWidget()
        headers = [
            "Weld ID", "Assembly", "Joint Type", "Weld Type", "Throat (mm)",
            "Length (mm)", "WPS #", "Welder Stencil", "Execution Class",
            "NDT Method", "Inspection Date", "Status", "Defects", "Repairs"
        ]
        self.table_welds.setColumnCount(len(headers))
        self.table_welds.setHorizontalHeaderLabels(headers)
        self.table_welds.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self.table_welds.horizontalHeader().setStretchLastSection(True)
        self.table_welds.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table_welds.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.table_welds.setStyleSheet("""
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
        self.table_welds.setAlternatingRowColors(True)
        self.table_welds.itemSelectionChanged.connect(self._on_weld_selected)
        layout.addWidget(self.table_welds)

        # Action Buttons
        actions_bar = QHBoxLayout()
        actions_bar.setSpacing(10)

        self.btn_inspect_selected = QPushButton("Inspect Selected Joint")
        self.btn_inspect_selected.setStyleSheet("""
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
        self.btn_inspect_selected.clicked.connect(self._inspect_selected_weld)

        self.btn_quick_pass = QPushButton("Quick Pass (VT Sound)")
        self.btn_quick_pass.clicked.connect(self._quick_pass_selected)

        self.btn_add_weld = QPushButton("Add New Weld Joint")
        self.btn_add_weld.clicked.connect(self._add_new_weld_dialog)

        self.btn_delete_weld = QPushButton("Delete Selected")
        self.btn_delete_weld.clicked.connect(self._delete_selected_weld)

        self.btn_populate_demo = QPushButton("Reset Demo Welds")
        self.btn_populate_demo.clicked.connect(self._populate_demo_welds)

        actions_bar.addWidget(self.btn_inspect_selected)
        actions_bar.addWidget(self.btn_quick_pass)
        actions_bar.addWidget(self.btn_add_weld)
        actions_bar.addWidget(self.btn_delete_weld)
        actions_bar.addStretch()
        actions_bar.addWidget(self.btn_populate_demo)

        layout.addLayout(actions_bar)
        return widget

    # =========================================================================
    # TAB 2: Defect Logging & Acceptance Evaluator
    # =========================================================================
    def _create_tab2_evaluator(self) -> QWidget:
        widget = QWidget()
        layout = QHBoxLayout(widget)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(12)

        # Left Column: Forms & Controls
        left_pane = QWidget()
        left_layout = QVBoxLayout(left_pane)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(10)

        # Selected Joint Info Header
        joint_info_group = QGroupBox("Selected Joint Specifications")
        joint_info_layout = QHBoxLayout(joint_info_group)
        self.lbl_selected_weld_id = QLabel("No Joint Selected")
        self.lbl_selected_weld_id.setStyleSheet("font-weight: bold; color: #38bdf8; font-size: 13px;")
        self.lbl_selected_props = QLabel("Select a weld from the queue to evaluate defects.")
        self.lbl_selected_props.setStyleSheet("color: #94a3b8;")
        joint_info_layout.addWidget(self.lbl_selected_weld_id)
        joint_info_layout.addWidget(self.lbl_selected_props)
        joint_info_layout.addStretch()
        left_layout.addWidget(joint_info_group)

        # Defect Indication Logging Box
        defect_group = QGroupBox("Log NDT Defect Indication")
        defect_layout = QVBoxLayout(defect_group)
        defect_layout.setSpacing(6)

        form_row1 = QHBoxLayout()
        form_row1.addWidget(QLabel("Defect Type:"))
        self.cb_defect_type = QComboBox()
        for dt in WeldDefectType:
            self.cb_defect_type.addItem(dt.value, dt)
        form_row1.addWidget(self.cb_defect_type)

        form_row1.addWidget(QLabel("Station (mm):"))
        self.sp_defect_station = QDoubleSpinBox()
        self.sp_defect_station.setRange(0.0, 50000.0)
        self.sp_defect_station.setValue(50.0)
        form_row1.addWidget(self.sp_defect_station)

        form_row1.addWidget(QLabel("Length (mm):"))
        self.sp_defect_length = QDoubleSpinBox()
        self.sp_defect_length.setRange(0.1, 5000.0)
        self.sp_defect_length.setValue(12.0)
        form_row1.addWidget(self.sp_defect_length)
        defect_layout.addLayout(form_row1)

        form_row2 = QHBoxLayout()
        form_row2.addWidget(QLabel("Depth (mm):"))
        self.sp_defect_depth = QDoubleSpinBox()
        self.sp_defect_depth.setRange(0.0, 100.0)
        self.sp_defect_depth.setValue(1.5)
        form_row2.addWidget(self.sp_defect_depth)

        form_row2.addWidget(QLabel("Width (mm):"))
        self.sp_defect_width = QDoubleSpinBox()
        self.sp_defect_width.setRange(0.0, 50.0)
        self.sp_defect_width.setValue(2.0)
        form_row2.addWidget(self.sp_defect_width)

        form_row2.addWidget(QLabel("Description:"))
        self.txt_defect_desc = QLineEdit()
        self.txt_defect_desc.setPlaceholderText("Defect notes / location context...")
        form_row2.addWidget(self.txt_defect_desc)
        defect_layout.addLayout(form_row2)

        defect_btn_bar = QHBoxLayout()
        self.btn_add_defect = QPushButton("Add Defect Indication")
        self.btn_add_defect.setStyleSheet("""
            QPushButton {
                background-color: #dc2626;
                color: white;
                font-weight: bold;
                padding: 4px 12px;
                border-radius: 4px;
            }
            QPushButton:hover {
                background-color: #b91c1c;
            }
        """)
        self.btn_add_defect.clicked.connect(self._add_defect_indication)

        self.btn_remove_defect = QPushButton("Remove Selected Defect")
        self.btn_remove_defect.clicked.connect(self._remove_defect_indication)

        self.btn_clear_defects = QPushButton("Clear All Defects")
        self.btn_clear_defects.clicked.connect(self._clear_defects)

        defect_btn_bar.addWidget(self.btn_add_defect)
        defect_btn_bar.addWidget(self.btn_remove_defect)
        defect_btn_bar.addWidget(self.btn_clear_defects)
        defect_btn_bar.addStretch()
        defect_layout.addLayout(defect_btn_bar)

        # Defect Table
        self.table_defects = QTableWidget()
        def_headers = ["Type", "Station (mm)", "Length (mm)", "Depth (mm)", "Width (mm)", "Description"]
        self.table_defects.setColumnCount(len(def_headers))
        self.table_defects.setHorizontalHeaderLabels(def_headers)
        self.table_defects.horizontalHeader().setStretchLastSection(True)
        self.table_defects.setFixedHeight(110)
        defect_layout.addWidget(self.table_defects)

        left_layout.addWidget(defect_group)

        # Acceptance Evaluation Box
        eval_group = QGroupBox("AWS D1.1 / ISO 5817 Acceptance Evaluation")
        eval_layout = QVBoxLayout(eval_group)
        eval_layout.setSpacing(6)

        eval_ctrl_row = QHBoxLayout()
        self.chk_cyclically_loaded = QCheckBox("Cyclically Loaded Structure (Bridge / Fatigue / Critical)")
        self.btn_run_eval = QPushButton("Evaluate Joint Acceptance")
        self.btn_run_eval.setStyleSheet("""
            QPushButton {
                background-color: #2563eb;
                color: white;
                font-weight: bold;
                padding: 6px 16px;
                border-radius: 4px;
            }
            QPushButton:hover {
                background-color: #1d4ed8;
            }
        """)
        self.btn_run_eval.clicked.connect(self._evaluate_joint_acceptance)
        eval_ctrl_row.addWidget(self.chk_cyclically_loaded)
        eval_ctrl_row.addStretch()
        eval_ctrl_row.addWidget(self.btn_run_eval)
        eval_layout.addLayout(eval_ctrl_row)

        # Decision Banner
        self.lbl_decision_banner = QLabel("STATUS: PENDING EVALUATION")
        self.lbl_decision_banner.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_decision_banner.setStyleSheet("""
            QLabel {
                background-color: #334155;
                color: #f8fafc;
                font-size: 13px;
                font-weight: bold;
                padding: 6px;
                border-radius: 4px;
            }
        """)
        eval_layout.addWidget(self.lbl_decision_banner)

        # Findings & Limits text
        self.txt_eval_findings = QTextEdit()
        self.txt_eval_findings.setReadOnly(True)
        self.txt_eval_findings.setFixedHeight(75)
        self.txt_eval_findings.setPlaceholderText("Evaluation findings, code references and allowable limits will appear here.")
        eval_layout.addWidget(self.txt_eval_findings)

        left_layout.addWidget(eval_group)

        # Defect Rectification & Repair Sign-Off
        repair_group = QGroupBox("Defect Rectification & Repair Sign-Off")
        repair_layout = QVBoxLayout(repair_group)
        repair_layout.setSpacing(6)

        rep_row1 = QHBoxLayout()
        rep_row1.addWidget(QLabel("Repair Welder ID:"))
        self.txt_repair_welder = QLineEdit()
        self.txt_repair_welder.setText("W-104")
        rep_row1.addWidget(self.txt_repair_welder)

        rep_row1.addWidget(QLabel("Procedure:"))
        self.txt_repair_proc = QLineEdit()
        self.txt_repair_proc.setText("Carbon-arc gouge to sound metal, PT check, re-weld FCAW")
        rep_row1.addWidget(self.txt_repair_proc)
        repair_layout.addLayout(rep_row1)

        rep_row2 = QHBoxLayout()
        rep_row2.addWidget(QLabel("Re-NDT Method:"))
        self.cb_repair_ndt = QComboBox()
        for m in NdtMethod:
            self.cb_repair_ndt.addItem(m.value, m)
        rep_row2.addWidget(self.cb_repair_ndt)

        self.chk_repair_passed = QCheckBox("Re-NDT Passed Sound")
        self.chk_repair_passed.setChecked(True)
        rep_row2.addWidget(self.chk_repair_passed)

        rep_row2.addWidget(QLabel("Inspector:"))
        self.txt_repair_inspector = QLineEdit()
        self.txt_repair_inspector.setText("J. Smith (CWI #14092)")
        rep_row2.addWidget(self.txt_repair_inspector)

        self.btn_sign_repair = QPushButton("Sign-Off Repair")
        self.btn_sign_repair.setStyleSheet("""
            QPushButton {
                background-color: #059669;
                color: white;
                font-weight: bold;
                padding: 4px 12px;
                border-radius: 4px;
            }
            QPushButton:hover {
                background-color: #047857;
            }
        """)
        self.btn_sign_repair.clicked.connect(self._sign_off_repair)
        rep_row2.addWidget(self.btn_sign_repair)
        repair_layout.addLayout(rep_row2)

        left_layout.addWidget(repair_group)

        # Right Column: Live 2D NDT Scan Canvas
        right_pane = QWidget()
        right_layout = QVBoxLayout(right_pane)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(6)

        right_layout.addWidget(QLabel("2D NDT Scan & Longitudinal Seam Visualization"))
        self.scan_canvas = WeldDefectScanWidget()
        right_layout.addWidget(self.scan_canvas)

        # Splitter between left controls and right canvas
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.addWidget(left_pane)
        splitter.addWidget(right_pane)
        splitter.setStretchFactor(0, 5)
        splitter.setStretchFactor(1, 5)

        layout.addWidget(splitter)
        return widget

    # =========================================================================
    # TAB 3: NDT Quality Reports & Certificates
    # =========================================================================
    def _create_tab3_reports(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(12)

        # KPI Dashboard Cards
        kpi_row = QHBoxLayout()
        kpi_row.setSpacing(10)

        self.card_total_welds = self._create_kpi_card("TOTAL JOINTS", "0")
        self.card_total_length = self._create_kpi_card("TOTAL LENGTH", "0.0 m")
        self.card_inspected_pct = self._create_kpi_card("INSPECTED", "0.0%")
        self.card_pass_rate = self._create_kpi_card("FIRST-PASS RATE", "0.0%")
        self.card_repair_rate = self._create_kpi_card("REPAIR RATE", "0.0%")

        kpi_row.addWidget(self.card_total_welds)
        kpi_row.addWidget(self.card_total_length)
        kpi_row.addWidget(self.card_inspected_pct)
        kpi_row.addWidget(self.card_pass_rate)
        kpi_row.addWidget(self.card_repair_rate)
        layout.addLayout(kpi_row)

        # Middle Tables Split: Welder Audit & NDT Method Distribution
        mid_row = QHBoxLayout()
        mid_row.setSpacing(12)

        # Welder Performance Table
        welder_box = QGroupBox("Welder Performance & Qualification Audit")
        welder_layout = QVBoxLayout(welder_box)
        self.table_welder_audit = QTableWidget()
        w_headers = ["Welder Stencil", "Total Welds", "Passed Sound", "Repairs Required", "Repair Rate (%)"]
        self.table_welder_audit.setColumnCount(len(w_headers))
        self.table_welder_audit.setHorizontalHeaderLabels(w_headers)
        self.table_welder_audit.horizontalHeader().setStretchLastSection(True)
        welder_layout.addWidget(self.table_welder_audit)
        mid_row.addWidget(welder_box, 6)

        # NDT Distribution Table
        ndt_box = QGroupBox("NDT Method Coverage Distribution")
        ndt_layout = QVBoxLayout(ndt_box)
        self.table_ndt_dist = QTableWidget()
        n_headers = ["Method", "Description", "Joints Inspected"]
        self.table_ndt_dist.setColumnCount(len(n_headers))
        self.table_ndt_dist.setHorizontalHeaderLabels(n_headers)
        self.table_ndt_dist.horizontalHeader().setStretchLastSection(True)
        ndt_layout.addWidget(self.table_ndt_dist)
        mid_row.addWidget(ndt_box, 4)

        layout.addLayout(mid_row)

        # Report Export Buttons
        export_group = QGroupBox("Export QA/QC Documentation & Inspection Certificates")
        export_layout = QHBoxLayout(export_group)

        self.btn_export_html = QPushButton("Export HTML Inspection Certificate")
        self.btn_export_html.setStyleSheet("""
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
        self.btn_export_html.clicked.connect(self._export_html_certificate)

        self.btn_export_csv = QPushButton("Export Weld QA/QC Log (CSV)")
        self.btn_export_csv.clicked.connect(self._export_csv_log)

        self.btn_export_json = QPushButton("Export Quality Ledger (JSON)")
        self.btn_export_json.clicked.connect(self._export_json_ledger)

        export_layout.addWidget(self.btn_export_html)
        export_layout.addWidget(self.btn_export_csv)
        export_layout.addWidget(self.btn_export_json)
        export_layout.addStretch()

        layout.addWidget(export_group)
        return widget

    def _create_kpi_card(self, title: str, val: str) -> QFrame:
        card = QFrame()
        card.setStyleSheet("""
            QFrame {
                background-color: #0f172a;
                border: 1px solid #334155;
                border-radius: 6px;
                padding: 10px;
            }
        """)
        cl = QVBoxLayout(card)
        cl.setContentsMargins(4, 4, 4, 4)
        cl.setSpacing(2)

        lbl_t = QLabel(title)
        lbl_t.setStyleSheet("color: #94a3b8; font-size: 10px; font-weight: bold;")
        lbl_v = QLabel(val)
        lbl_v.setObjectName("val_label")
        lbl_v.setStyleSheet("color: #38bdf8; font-size: 18px; font-weight: bold;")

        cl.addWidget(lbl_t)
        cl.addWidget(lbl_v)
        return card

    # =========================================================================
    # Data Population & Table Refresh
    # =========================================================================
    def _populate_demo_welds(self) -> None:
        """Populate realistic Tekla Structures structural steel weld joints."""
        self.ledger.clear()

        # Joint 1: Moment connection CJP groove weld (EXC3, UT, sound)
        w1 = WeldInspectionRecord(
            weld_id="W-C101-FLG-01",
            assembly_mark="C101",
            joint_type="BUTT_JOINT",
            weld_type="CJP_GROOVE",
            throat_size_mm=18.0,
            weld_length_mm=260.0,
            wps_number="WPS-AISC-FCAW-04",
            welder_stencil_id="W-104",
            execution_class=ExecutionClass.EXC3,
            ndt_method=NdtMethod.UT,
            status=InspectionStatus.PASSED
        )

        # Joint 2: Column base plate fillet weld (EXC2, VT, has undercut)
        w2 = WeldInspectionRecord(
            weld_id="W-C101-BASE-02",
            assembly_mark="C101",
            joint_type="T_JOINT",
            weld_type="FILLET",
            throat_size_mm=10.0,
            weld_length_mm=450.0,
            wps_number="WPS-AISC-FCAW-01",
            welder_stencil_id="W-101",
            execution_class=ExecutionClass.EXC2,
            ndt_method=NdtMethod.VT,
            status=InspectionStatus.REPAIR_REQUIRED
        )
        w2.add_defect(
            defect_type=WeldDefectType.UNDERCUT,
            station_mm=120.0,
            length_mm=25.0,
            depth_mm=1.8,
            description="Toe undercut exceeding allowable 1.0mm"
        )

        # Joint 3: Beam splice web fillet weld (EXC2, MT, sound)
        w3 = WeldInspectionRecord(
            weld_id="W-B501-SPL-01",
            assembly_mark="B501",
            joint_type="LAP_JOINT",
            weld_type="FILLET",
            throat_size_mm=6.0,
            weld_length_mm=320.0,
            wps_number="WPS-AISC-SMAW-02",
            welder_stencil_id="W-108",
            execution_class=ExecutionClass.EXC2,
            ndt_method=NdtMethod.MT,
            status=InspectionStatus.PASSED
        )

        # Joint 4: Roof truss gusset weld (EXC2, VT, pending)
        w4 = WeldInspectionRecord(
            weld_id="W-TR10-GUS-01",
            assembly_mark="TR10",
            joint_type="T_JOINT",
            weld_type="FILLET",
            throat_size_mm=8.0,
            weld_length_mm=550.0,
            wps_number="WPS-AISC-FCAW-01",
            welder_stencil_id="W-104",
            execution_class=ExecutionClass.EXC2,
            ndt_method=NdtMethod.VT,
            status=InspectionStatus.PENDING
        )

        # Joint 5: Crane girder flange weld (EXC4, PAUT, crack defect rectified)
        w5 = WeldInspectionRecord(
            weld_id="W-CG01-FLG-01",
            assembly_mark="CG01",
            joint_type="BUTT_JOINT",
            weld_type="CJP_GROOVE",
            throat_size_mm=25.0,
            weld_length_mm=350.0,
            wps_number="WPS-AISC-SAW-01",
            welder_stencil_id="W-101",
            execution_class=ExecutionClass.EXC4,
            ndt_method=NdtMethod.PAUT,
            status=InspectionStatus.RE_INSPECTED_PASSED
        )
        w5.record_repair(
            repair_id="REP-CG01-01",
            repair_welder_id="W-104",
            procedure="Excavate transverse crack by gouging, PT check, preheat 150C, re-weld FCAW",
            re_ndt_method=NdtMethod.PAUT,
            re_ndt_passed=True,
            inspector_signature="J. Smith (CWI #14092)"
        )

        # Joint 6: Seismic brace gusset CJP (EXC3, RT, sound)
        w6 = WeldInspectionRecord(
            weld_id="W-BR101-GUS-01",
            assembly_mark="BR101",
            joint_type="T_JOINT",
            weld_type="CJP_GROOVE",
            throat_size_mm=12.0,
            weld_length_mm=280.0,
            wps_number="WPS-AISC-FCAW-04",
            welder_stencil_id="W-108",
            execution_class=ExecutionClass.EXC3,
            ndt_method=NdtMethod.RT,
            status=InspectionStatus.PASSED
        )

        self.ledger.add_welds([w1, w2, w3, w4, w5, w6])
        self._refresh_weld_table()
        self._refresh_kpi_dashboard()

    def _refresh_weld_table(self) -> None:
        st_filter = self.cb_filter_status.currentData()
        method_filter = self.cb_filter_method.currentData()
        welder_filter = self.txt_filter_welder.text().strip().upper()
        assy_filter = self.txt_filter_assembly.text().strip().upper()

        welds = self.ledger.get_all_welds()

        # Apply filtering
        if st_filter is not None:
            welds = [w for w in welds if w.status == st_filter]
        if method_filter is not None:
            welds = [w for w in welds if w.ndt_method == method_filter]
        if welder_filter:
            welds = [w for w in welds if welder_filter in w.welder_stencil_id.upper()]
        if assy_filter:
            welds = [w for w in welds if assy_filter in w.assembly_mark.upper()]

        self.table_welds.setRowCount(len(welds))

        status_colors = {
            InspectionStatus.PASSED: QColor("#10b981"),
            InspectionStatus.RE_INSPECTED_PASSED: QColor("#059669"),
            InspectionStatus.PENDING: QColor("#f59e0b"),
            InspectionStatus.REPAIR_REQUIRED: QColor("#ef4444"),
            InspectionStatus.REJECTED: QColor("#991b1b")
        }

        for row, w in enumerate(welds):
            items = [
                QTableWidgetItem(w.weld_id),
                QTableWidgetItem(w.assembly_mark),
                QTableWidgetItem(w.joint_type),
                QTableWidgetItem(w.weld_type),
                QTableWidgetItem(f"{w.throat_size_mm:.1f}"),
                QTableWidgetItem(f"{w.weld_length_mm:.0f}"),
                QTableWidgetItem(w.wps_number),
                QTableWidgetItem(w.welder_stencil_id),
                QTableWidgetItem(getattr(w.execution_class, "value", str(w.execution_class))),
                QTableWidgetItem(getattr(w.ndt_method, "value", str(w.ndt_method))),
                QTableWidgetItem(w.inspection_date),
                QTableWidgetItem(getattr(w.status, "value", str(w.status))),
                QTableWidgetItem(str(len(w.defects))),
                QTableWidgetItem(str(len(w.repairs)))
            ]

            # Right align numerical items
            items[4].setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            items[5].setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            items[12].setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            items[13].setTextAlignment(Qt.AlignmentFlag.AlignCenter)

            # Style status column
            st_color = status_colors.get(w.status, QColor("#94a3b8"))
            items[11].setForeground(QBrush(st_color))
            items[11].setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))

            # Store weld_id in user data
            items[0].setData(Qt.ItemDataRole.UserRole, w.weld_id)

            for col, it in enumerate(items):
                self.table_welds.setItem(row, col, it)

    def _reset_filters(self) -> None:
        self.cb_filter_status.setCurrentIndex(0)
        self.cb_filter_method.setCurrentIndex(0)
        self.txt_filter_welder.clear()
        self.txt_filter_assembly.clear()
        self._refresh_weld_table()

    def _on_weld_selected(self) -> None:
        selected_rows = self.table_welds.selectionModel().selectedRows()
        if not selected_rows:
            return
        row = selected_rows[0].row()
        item = self.table_welds.item(row, 0)
        if item is None:
            return
        weld_id = item.data(Qt.ItemDataRole.UserRole)
        weld = self.ledger.get_weld(weld_id)
        if weld:
            self._load_weld_into_evaluator(weld)

    def _inspect_selected_weld(self) -> None:
        selected_rows = self.table_welds.selectionModel().selectedRows()
        if not selected_rows:
            QMessageBox.information(self, "No Selection", "Please select a weld from the queue to inspect.")
            return
        self._on_weld_selected()
        self.tab_widget.setCurrentIndex(1)

    def _quick_pass_selected(self) -> None:
        selected_rows = self.table_welds.selectionModel().selectedRows()
        if not selected_rows:
            QMessageBox.information(self, "No Selection", "Please select a weld to pass.")
            return
        row = selected_rows[0].row()
        item = self.table_welds.item(row, 0)
        weld_id = item.data(Qt.ItemDataRole.UserRole)
        weld = self.ledger.get_weld(weld_id)
        if weld:
            weld.status = InspectionStatus.PASSED
            weld.defects.clear()
            self._refresh_weld_table()
            self._refresh_kpi_dashboard()
            if self.active_weld and self.active_weld.weld_id == weld_id:
                self._load_weld_into_evaluator(weld)

    def _add_new_weld_dialog(self) -> None:
        new_id = f"W-{len(self.ledger.get_all_welds()) + 1:03d}"
        new_weld = WeldInspectionRecord(
            weld_id=new_id,
            assembly_mark="B500",
            joint_type="T_JOINT",
            weld_type="FILLET",
            throat_size_mm=8.0,
            weld_length_mm=300.0,
            wps_number="WPS-AISC-FCAW-01",
            welder_stencil_id="W-104",
            execution_class=ExecutionClass.EXC2,
            ndt_method=NdtMethod.VT,
            status=InspectionStatus.PENDING
        )
        self.ledger.add_weld(new_weld)
        self._refresh_weld_table()
        self._refresh_kpi_dashboard()
        self._load_weld_into_evaluator(new_weld)

    def _delete_selected_weld(self) -> None:
        selected_rows = self.table_welds.selectionModel().selectedRows()
        if not selected_rows:
            return
        row = selected_rows[0].row()
        item = self.table_welds.item(row, 0)
        weld_id = item.data(Qt.ItemDataRole.UserRole)
        if weld_id in self.ledger._welds:
            del self.ledger._welds[weld_id]
            self._refresh_weld_table()
            self._refresh_kpi_dashboard()

    # =========================================================================
    # Evaluator Tab Methods
    # =========================================================================
    def _load_weld_into_evaluator(self, weld: WeldInspectionRecord) -> None:
        self.active_weld = weld
        self.lbl_selected_weld_id.setText(f"Joint: {weld.weld_id} ({weld.assembly_mark})")
        m_str = getattr(weld.ndt_method, "value", str(weld.ndt_method))
        exc_str = getattr(weld.execution_class, "value", str(weld.execution_class))
        self.lbl_selected_props.setText(
            f"Type: {weld.joint_type} {weld.weld_type} | Throat: {weld.throat_size_mm:.1f} mm | "
            f"Length: {weld.weld_length_mm:.0f} mm | EXC: {exc_str} | Welder: {weld.welder_stencil_id} | NDT: {m_str}"
        )

        self._refresh_defects_table()
        self._update_eval_ui()
        self.scan_canvas.update_weld(
            weld_id=weld.weld_id,
            throat_size_mm=weld.throat_size_mm,
            weld_length_mm=weld.weld_length_mm,
            ndt_method=weld.ndt_method,
            defects=weld.defects,
            status=weld.status
        )

    def _refresh_defects_table(self) -> None:
        if not self.active_weld:
            self.table_defects.setRowCount(0)
            return

        defects = self.active_weld.defects
        self.table_defects.setRowCount(len(defects))

        for row, d in enumerate(defects):
            t_str = getattr(d.defect_type, "value", str(d.defect_type))
            items = [
                QTableWidgetItem(t_str),
                QTableWidgetItem(f"{d.location_station_mm:.1f}"),
                QTableWidgetItem(f"{d.length_mm:.1f}"),
                QTableWidgetItem(f"{d.depth_mm:.1f}"),
                QTableWidgetItem(f"{d.width_mm:.1f}"),
                QTableWidgetItem(d.description)
            ]
            for col, it in enumerate(items):
                self.table_defects.setItem(row, col, it)

    def _add_defect_indication(self) -> None:
        if not self.active_weld:
            QMessageBox.warning(self, "No Weld Selected", "Please select a weld from Tab 1 first.")
            return

        def_type = self.cb_defect_type.currentData()
        if def_type is None:
            def_type = WeldDefectType[self.cb_defect_type.currentText()]

        station = self.sp_defect_station.value()
        length = self.sp_defect_length.value()
        depth = self.sp_defect_depth.value()
        width = self.sp_defect_width.value()
        desc = self.txt_defect_desc.text().strip()

        self.active_weld.add_defect(
            defect_type=def_type,
            station_mm=station,
            length_mm=length,
            depth_mm=depth,
            width_mm=width,
            description=desc
        )

        self._refresh_defects_table()
        self._evaluate_joint_acceptance()
        self.scan_canvas.update_weld(
            weld_id=self.active_weld.weld_id,
            throat_size_mm=self.active_weld.throat_size_mm,
            weld_length_mm=self.active_weld.weld_length_mm,
            ndt_method=self.active_weld.ndt_method,
            defects=self.active_weld.defects,
            status=self.active_weld.status
        )
        self._refresh_weld_table()
        self._refresh_kpi_dashboard()

    def _remove_defect_indication(self) -> None:
        if not self.active_weld:
            return
        selected_rows = self.table_defects.selectionModel().selectedRows()
        if not selected_rows:
            return
        row = selected_rows[0].row()
        if 0 <= row < len(self.active_weld.defects):
            self.active_weld.defects.pop(row)
            self._refresh_defects_table()
            self._evaluate_joint_acceptance()
            self.scan_canvas.update_weld(
                weld_id=self.active_weld.weld_id,
                throat_size_mm=self.active_weld.throat_size_mm,
                weld_length_mm=self.active_weld.weld_length_mm,
                ndt_method=self.active_weld.ndt_method,
                defects=self.active_weld.defects,
                status=self.active_weld.status
            )
            self._refresh_weld_table()
            self._refresh_kpi_dashboard()

    def _clear_defects(self) -> None:
        if not self.active_weld:
            return
        self.active_weld.defects.clear()
        self._refresh_defects_table()
        self._evaluate_joint_acceptance()
        self.scan_canvas.update_weld(
            weld_id=self.active_weld.weld_id,
            throat_size_mm=self.active_weld.throat_size_mm,
            weld_length_mm=self.active_weld.weld_length_mm,
            ndt_method=self.active_weld.ndt_method,
            defects=self.active_weld.defects,
            status=self.active_weld.status
        )
        self._refresh_weld_table()
        self._refresh_kpi_dashboard()

    def _evaluate_joint_acceptance(self) -> None:
        if not self.active_weld:
            return
        is_cyclic = self.chk_cyclically_loaded.isChecked()
        res = self.active_weld.evaluate_acceptance(is_cyclically_loaded=is_cyclic)
        self._update_eval_ui()
        self._refresh_weld_table()
        self._refresh_kpi_dashboard()

    def _update_eval_ui(self) -> None:
        if not self.active_weld:
            self.lbl_decision_banner.setText("STATUS: NO JOINT SELECTED")
            self.lbl_decision_banner.setStyleSheet("background-color: #334155; color: #94a3b8;")
            self.txt_eval_findings.clear()
            return

        status = self.active_weld.status
        if status in (InspectionStatus.PASSED, InspectionStatus.RE_INSPECTED_PASSED):
            self.lbl_decision_banner.setText(f"DECISION: {status.value} (SOUND WELD)")
            self.lbl_decision_banner.setStyleSheet("background-color: #065f46; color: #a7f3d0; font-weight: bold;")
        elif status == InspectionStatus.REPAIR_REQUIRED:
            self.lbl_decision_banner.setText("DECISION: REPAIR REQUIRED (DEFECT EXCEEDS CODE ALLOWABLE)")
            self.lbl_decision_banner.setStyleSheet("background-color: #991b1b; color: #fecaca; font-weight: bold;")
        elif status == InspectionStatus.REJECTED:
            self.lbl_decision_banner.setText("DECISION: REJECTED (NON-CONFORMING JOINT)")
            self.lbl_decision_banner.setStyleSheet("background-color: #7f1d1d; color: #fee2e2; font-weight: bold;")
        else:
            self.lbl_decision_banner.setText("STATUS: PENDING NDT EXAMINATION")
            self.lbl_decision_banner.setStyleSheet("background-color: #b45309; color: #fef3c7; font-weight: bold;")

        # Detail text
        res = self.active_weld.evaluation_result
        if res:
            ql_val = getattr(res.quality_level, "value", str(res.quality_level))
            findings_str = "\n".join(f"- {f}" for f in res.defect_findings)
            rec_str = f"Repair Action: {res.repair_recommendation}" if res.repair_recommendation else "No repair required."
            limits_str = ", ".join(f"{k}: {v}mm" for k, v in res.allowable_limits.items())

            report_txt = (
                f"Standard Code: {res.standard_code} | Quality Level: {ql_val}\n"
                f"Findings:\n{findings_str}\n"
                f"Allowable Limits: {limits_str}\n"
                f"{rec_str}"
            )
            self.txt_eval_findings.setPlainText(report_txt)
        else:
            self.txt_eval_findings.setPlainText("No defects logged. Weld seam meets code baseline.")

    def _sign_off_repair(self) -> None:
        if not self.active_weld:
            return

        welder_id = self.txt_repair_welder.text().strip()
        proc = self.txt_repair_proc.text().strip()
        re_method = self.cb_repair_ndt.currentData()
        if re_method is None:
            re_method = NdtMethod[self.cb_repair_ndt.currentText()]
        passed = self.chk_repair_passed.isChecked()
        inspector = self.txt_repair_inspector.text().strip()

        rep_id = f"REP-{self.active_weld.weld_id}-{len(self.active_weld.repairs)+1}"
        self.active_weld.record_repair(
            repair_id=rep_id,
            repair_welder_id=welder_id,
            procedure=proc,
            re_ndt_method=re_method,
            re_ndt_passed=passed,
            inspector_signature=inspector
        )

        self._refresh_defects_table()
        self._update_eval_ui()
        self.scan_canvas.update_weld(
            weld_id=self.active_weld.weld_id,
            throat_size_mm=self.active_weld.throat_size_mm,
            weld_length_mm=self.active_weld.weld_length_mm,
            ndt_method=self.active_weld.ndt_method,
            defects=self.active_weld.defects,
            status=self.active_weld.status
        )
        self._refresh_weld_table()
        self._refresh_kpi_dashboard()
        QMessageBox.information(self, "Repair Signed Off", f"Repair {rep_id} recorded successfully. Status: {self.active_weld.status.value}")

    # =========================================================================
    # Dashboard & Reporting Tab Methods
    # =========================================================================
    def _refresh_kpi_dashboard(self) -> None:
        metrics = self.ledger.compute_qa_metrics()

        # Update KPI cards
        self._set_card_val(self.card_total_welds, str(metrics["total_welds"]))
        self._set_card_val(self.card_total_length, f"{metrics['total_weld_length_m']} m")
        self._set_card_val(self.card_inspected_pct, f"{metrics['inspected_pct']}%")
        self._set_card_val(self.card_pass_rate, f"{metrics['first_time_pass_rate_pct']}%")
        self._set_card_val(self.card_repair_rate, f"{metrics['repair_rate_pct']}%")

        # Update Welder Audit Table
        welders = metrics["welder_performance"]
        self.table_welder_audit.setRowCount(len(welders))
        for row, (wid, data) in enumerate(welders.items()):
            items = [
                QTableWidgetItem(wid),
                QTableWidgetItem(str(data["total_welds"])),
                QTableWidgetItem(str(data["passed"])),
                QTableWidgetItem(str(data["repairs"])),
                QTableWidgetItem(f"{data['repair_rate_pct']:.1f}%")
            ]
            for col, it in enumerate(items):
                if col > 0:
                    it.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                self.table_welder_audit.setItem(row, col, it)

        # Update NDT Distribution Table
        ndt_dist = metrics["ndt_distribution"]
        method_descs = {
            "VT": "Visual Testing (100% baseline)",
            "MT": "Magnetic Particle Testing",
            "PT": "Dye Penetrant Testing",
            "UT": "Ultrasonic Testing",
            "RT": "Radiographic Testing",
            "PAUT": "Phased Array Ultrasonic",
            "TOFD": "Time of Flight Diffraction"
        }
        self.table_ndt_dist.setRowCount(len(ndt_dist))
        for row, (m_code, cnt) in enumerate(ndt_dist.items()):
            items = [
                QTableWidgetItem(m_code),
                QTableWidgetItem(method_descs.get(m_code, "")),
                QTableWidgetItem(str(cnt))
            ]
            items[2].setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            for col, it in enumerate(items):
                self.table_ndt_dist.setItem(row, col, it)

    def _set_card_val(self, card: QFrame, val: str) -> None:
        lbl = card.findChild(QLabel, "val_label")
        if lbl:
            lbl.setText(val)

    def _export_html_certificate(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Save NDT Inspection Certificate",
            os.path.join(os.getcwd(), "Weld_Inspection_Certificate.html"),
            "HTML Files (*.html)"
        )
        if path:
            self.ledger.export_html_report(path)
            QMessageBox.information(self, "Export Successful", f"Inspection certificate saved to:\n{path}")

    def _export_csv_log(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Save Weld QA/QC Log",
            os.path.join(os.getcwd(), "Weld_QAQC_Log.csv"),
            "CSV Files (*.csv)"
        )
        if path:
            self.ledger.export_csv(path)
            QMessageBox.information(self, "Export Successful", f"Weld QA/QC log saved to:\n{path}")

    def _export_json_ledger(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Save Quality Ledger JSON",
            os.path.join(os.getcwd(), "Weld_Quality_Ledger.json"),
            "JSON Files (*.json)"
        )
        if path:
            self.ledger.export_json(path)
            QMessageBox.information(self, "Export Successful", f"Quality ledger saved to:\n{path}")
