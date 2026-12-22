"""
Tekla Structures Assembly Barcode & QR Code Production Tracker Dialog.
Provides real-time shop-floor fabrication and site erection tracking,
Code 128 / QR label previews, barcode scanning simulation, and CSV audit exports.
"""

import os
from typing import Optional, List, Dict, Any
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QComboBox,
    QTableWidget, QTableWidgetItem, QLineEdit, QGroupBox, QHeaderView,
    QSplitter, QWidget, QFileDialog, QMessageBox
)
from PySide6.QtCore import Qt, QRectF, Signal
from PySide6.QtGui import (
    QPainter, QPen, QBrush, QColor, QFont
)

from core.barcode_tracker import (
    TrackingStatus, STATUS_COLORS, STATUS_SEQUENCE,
    AssemblyTrackingRecord, AssemblyTrackerEngine,
    Code128Generator, QRCodeGenerator
)


class LabelPreviewWidget(QWidget):
    """Live 2D graphical preview canvas for the 100x60mm adhesive shop floor label."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setMinimumSize(400, 240)
        self.record: Optional[AssemblyTrackingRecord] = None
        self.project_name: str = "Tekla Structures Model"

    def set_record(self, record: Optional[AssemblyTrackingRecord], project_name: str = "NexTructures Fabrication"):
        self.record = record
        self.project_name = project_name
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Outer canvas
        painter.fillRect(self.rect(), QColor("#1e1e1e"))

        if not self.record:
            painter.setPen(QColor("#808080"))
            painter.setFont(QFont("Segoe UI", 11))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "Select an assembly to preview fabrication label.")
            return

        rec = self.record

        # Centered 100x60mm aspect ratio card (400x240 px)
        card_w, card_h = 390.0, 230.0
        card_x = (self.width() - card_w) / 2.0
        card_y = (self.height() - card_h) / 2.0
        card_rect = QRectF(card_x, card_y, card_w, card_h)

        # White sticker background
        painter.setBrush(QBrush(QColor("#ffffff")))
        painter.setPen(QPen(QColor("#111111"), 2.0))
        painter.drawRoundedRect(card_rect, 4.0, 4.0)

        # Header bar
        header_rect = QRectF(card_x, card_y, card_w, 30.0)
        painter.fillRect(header_rect, QColor("#2d2d30"))

        painter.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        painter.setPen(QColor("#ffffff"))
        painter.drawText(int(card_x + 10), int(card_y + 20), self.project_name)

        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QColor("#4ec9b0"))
        painter.drawText(int(card_x + card_w - 75), int(card_y + 20), f"PHASE {rec.phase}")

        # Big bold Assembly Mark
        painter.setFont(QFont("Arial Black", 24, QFont.Weight.Black))
        painter.setPen(QColor("#000000"))
        painter.drawText(int(card_x + 12), int(card_y + 65), rec.assembly_id)

        # Technical Specifications
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QColor("#222222"))
        painter.drawText(int(card_x + 12), int(card_y + 85), f"Profile: {rec.main_part_profile}")

        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#444444"))
        painter.drawText(int(card_x + 12), int(card_y + 100), f"Length: {rec.length_mm:.0f} mm | Weight: {rec.total_weight_kg:.1f} kg")
        painter.drawText(int(card_x + 12), int(card_y + 114), f"Location: {rec.grid_location} | Paint: {rec.coating_system[:24]}")

        # Render 2D QR Code Matrix (Right side)
        qr_matrix = QRCodeGenerator.generate_matrix(rec.qr_text)
        qr_size = len(qr_matrix)
        qr_px = 75.0
        mod_sz = qr_px / qr_size
        qr_origin_x = card_x + card_w - qr_px - 15.0
        qr_origin_y = card_y + 38.0

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(QColor("#000000")))
        for r in range(qr_size):
            for c in range(qr_size):
                if qr_matrix[r][c]:
                    painter.drawRect(QRectF(qr_origin_x + c * mod_sz, qr_origin_y + r * mod_sz, mod_sz + 0.3, mod_sz + 0.3))

        # Thin divider line
        painter.setPen(QPen(QColor("#cccccc"), 1.0))
        painter.drawLine(int(card_x + 10), int(card_y + 124), int(card_x + card_w - 10), int(card_y + 124))

        # Render Code 128 Barcode (Bottom)
        bits = Code128Generator.encode_text_to_bits(rec.barcode_text)
        bc_w = card_w - 130.0
        bc_h = 42.0
        mod_w = bc_w / len(bits)
        bc_x = card_x + 12.0
        bc_y = card_y + 130.0

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(QColor("#000000")))
        for idx, bit in enumerate(bits):
            if bit == '1':
                painter.drawRect(QRectF(bc_x + idx * mod_w, bc_y, mod_w + 0.2, bc_h))

        # Barcode text below bars
        painter.setFont(QFont("Consolas", 8, QFont.Weight.Bold))
        painter.setPen(QColor("#000000"))
        painter.drawText(int(bc_x), int(bc_y + bc_h + 12), rec.barcode_text)

        # Status Badge (Bottom right)
        st_col = QColor(STATUS_COLORS.get(rec.current_status, "#333333"))
        badge_w, badge_h = 105.0, 24.0
        badge_x = card_x + card_w - badge_w - 12.0
        badge_y = card_y + card_h - badge_h - 10.0

        painter.setBrush(QBrush(st_col))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(QRectF(badge_x, badge_y, badge_w, badge_h), 4.0, 4.0)

        painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        painter.setPen(QColor("#ffffff"))
        painter.drawText(QRectF(badge_x, badge_y, badge_w, badge_h), Qt.AlignmentFlag.AlignCenter, rec.current_status.value)


class BarcodeTrackingDialog(QDialog):
    """
    Automated Assembly Barcode & QR Code Production Tracker Dialog.
    """

    def __init__(self, scene_objects: Optional[List[Dict[str, Any]]] = None, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setWindowTitle("Assembly Barcode & QR Production Tracker (Tekla Parity)")
        self.resize(1150, 720)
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
            QComboBox, QLineEdit {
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
        self.tracker = AssemblyTrackerEngine(self.scene_objects)
        if not self.tracker.assemblies:
            self._load_default_assemblies()

        self.active_record: Optional[AssemblyTrackingRecord] = None
        self._setup_ui()
        self._refresh_kpis()
        self._populate_table()

    def _load_default_assemblies(self):
        """Seed realistic assemblies if empty scene."""
        demo_items = [
            ("C101", 1, "UC 305x305x97", 8500.0, 824.5, "Grid A-1"),
            ("C102", 1, "UC 305x305x97", 8500.0, 824.5, "Grid A-2"),
            ("C103", 1, "UC 305x305x97", 8500.0, 824.5, "Grid B-1"),
            ("C104", 1, "UC 305x305x97", 8500.0, 824.5, "Grid B-2"),
            ("B201", 1, "UB 457x191x82", 7200.0, 590.4, "Bay 1 / Flr 1"),
            ("B202", 1, "UB 457x191x82", 7200.0, 590.4, "Bay 1 / Flr 1"),
            ("B203", 2, "UB 406x178x60", 6000.0, 360.0, "Bay 2 / Flr 1"),
            ("B204", 2, "UB 406x178x60", 6000.0, 360.0, "Bay 2 / Flr 1"),
            ("BR301", 2, "SHS 120x120x8", 5400.0, 145.0, "Vertical Bracing"),
            ("BR302", 2, "SHS 120x120x8", 5400.0, 145.0, "Vertical Bracing"),
        ]
        for aid, ph, prof, l, wt, loc in demo_items:
            rec = AssemblyTrackingRecord(
                assembly_id=aid,
                guid=f"guid_{aid}",
                phase=ph,
                main_part_profile=prof,
                length_mm=l,
                total_weight_kg=wt,
                grid_location=loc,
                current_status=TrackingStatus.PLANNED,
                history=[{
                    "status": TrackingStatus.PLANNED.value,
                    "timestamp": "2026-09-24 08:00:00",
                    "operator": "TeklaModeler",
                    "notes": "Assembly released for production detailing."
                }]
            )
            self.tracker.assemblies[aid] = rec

    def _setup_ui(self):
        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(10, 10, 10, 10)
        root_layout.setSpacing(8)

        # Top KPI Card Banner
        self.kpi_banner = QLabel()
        self.kpi_banner.setStyleSheet("""
            background-color: #1e1e1e;
            color: #ffffff;
            border: 1px solid #3e3e42;
            border-radius: 4px;
            padding: 10px;
            font-size: 12px;
        """)
        root_layout.addWidget(self.kpi_banner)

        # Splitter: Left Table & Filters, Right Label Preview & Scanner
        splitter = QSplitter(Qt.Orientation.Horizontal)

        # ----------------- Left Widget -----------------
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(0, 0, 5, 0)
        left_layout.setSpacing(6)

        # Filter bar
        h_filters = QHBoxLayout()
        h_filters.addWidget(QLabel("Phase:"))
        self.cb_filter_phase = QComboBox()
        self.cb_filter_phase.addItem("All Phases")
        self.cb_filter_phase.addItem("Phase 1")
        self.cb_filter_phase.addItem("Phase 2")
        self.cb_filter_phase.addItem("Phase 3")
        self.cb_filter_phase.currentIndexChanged.connect(self._populate_table)
        h_filters.addWidget(self.cb_filter_phase)

        h_filters.addWidget(QLabel("Status:"))
        self.cb_filter_status = QComboBox()
        self.cb_filter_status.addItem("All Statuses")
        for st in TrackingStatus:
            self.cb_filter_status.addItem(st.value)
        self.cb_filter_status.currentIndexChanged.connect(self._populate_table)
        h_filters.addWidget(self.cb_filter_status)

        h_filters.addWidget(QLabel("Search:"))
        self.txt_search = QLineEdit()
        self.txt_search.setPlaceholderText("Mark, profile, location...")
        self.txt_search.textChanged.connect(self._populate_table)
        h_filters.addWidget(self.txt_search)
        left_layout.addLayout(h_filters)

        # Assembly Table
        self.table_assemblies = QTableWidget(0, 6)
        self.table_assemblies.setHorizontalHeaderLabels(["Mark", "Phase", "Profile", "Weight", "Status", "Location"])
        self.table_assemblies.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table_assemblies.itemSelectionChanged.connect(self._on_assembly_selected)
        left_layout.addWidget(self.table_assemblies)

        # Status advance quick buttons
        h_adv = QHBoxLayout()
        self.btn_next_stage = QPushButton("\u23e9 Advance Next Stage")
        self.btn_next_stage.setObjectName("primaryBtn")
        self.btn_next_stage.clicked.connect(self._advance_selected_stage)
        h_adv.addWidget(self.btn_next_stage)

        self.btn_set_fab = QPushButton("\U0001f3ed Fabricated")
        self.btn_set_fab.clicked.connect(lambda: self._set_selected_status(TrackingStatus.FABRICATED))
        h_adv.addWidget(self.btn_set_fab)

        self.btn_set_disp = QPushButton("\U0001f69a Dispatched")
        self.btn_set_disp.clicked.connect(lambda: self._set_selected_status(TrackingStatus.DISPATCHED))
        h_adv.addWidget(self.btn_set_disp)

        self.btn_set_erect = QPushButton("[BIM] Erected")
        self.btn_set_erect.clicked.connect(lambda: self._set_selected_status(TrackingStatus.ERECTED))
        h_adv.addWidget(self.btn_set_erect)

        left_layout.addLayout(h_adv)
        splitter.addWidget(left_widget)

        # ----------------- Right Widget -----------------
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        right_layout.setContentsMargins(5, 0, 0, 0)
        right_layout.setSpacing(6)

        # Label Preview
        grp_label = QGroupBox("Printable Shop-Floor Adhesive Label (100 x 60 mm)")
        label_layout = QVBoxLayout(grp_label)
        self.label_preview = LabelPreviewWidget()
        label_layout.addWidget(self.label_preview)
        right_layout.addWidget(grp_label)

        # Scanner Simulator Group
        grp_scan = QGroupBox("Barcode / QR Scanner Simulator")
        scan_layout = QVBoxLayout(grp_scan)

        h_scan = QHBoxLayout()
        self.txt_scan_input = QLineEdit()
        self.txt_scan_input.setPlaceholderText("Scan barcode / QR text (e.g. TK:B201:PH1 or B201)...")
        self.txt_scan_input.returnPressed.connect(self._simulate_scan)
        h_scan.addWidget(self.txt_scan_input)

        self.btn_scan = QPushButton("\U0001f4f7 Scan Code")
        self.btn_scan.setObjectName("primaryBtn")
        self.btn_scan.clicked.connect(self._simulate_scan)
        h_scan.addWidget(self.btn_scan)
        scan_layout.addLayout(h_scan)

        self.lbl_scan_feedback = QLabel("Ready for barcode scanning.")
        self.lbl_scan_feedback.setStyleSheet("color: #4ec9b0; font-size: 11px;")
        scan_layout.addWidget(self.lbl_scan_feedback)

        right_layout.addWidget(grp_scan)

        # Audit Trail History Table
        grp_history = QGroupBox("Status Transition Audit Log")
        hist_layout = QVBoxLayout(grp_history)
        self.table_history = QTableWidget(0, 4)
        self.table_history.setHorizontalHeaderLabels(["Timestamp", "Status", "Operator", "Notes"])
        self.table_history.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        hist_layout.addWidget(self.table_history)
        right_layout.addWidget(grp_history)

        splitter.addWidget(right_widget)
        splitter.setStretchFactor(0, 5)
        splitter.setStretchFactor(1, 5)
        root_layout.addWidget(splitter, stretch=1)

        # Bottom Actions
        bottom_bar = QHBoxLayout()
        self.btn_export_label = QPushButton("\U0001f3f7 Export Label (SVG)")
        self.btn_export_label.clicked.connect(self.export_label_svg)
        bottom_bar.addWidget(self.btn_export_label)

        self.btn_export_csv = QPushButton("\U0001f4ca Export Tracking Ledger (CSV)")
        self.btn_export_csv.clicked.connect(self.export_csv)
        bottom_bar.addWidget(self.btn_export_csv)

        bottom_bar.addStretch()

        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.accept)
        bottom_bar.addWidget(self.btn_close)

        root_layout.addLayout(bottom_bar)

    def _refresh_kpis(self):
        kpis = self.tracker.get_tracking_kpis()
        html = (
            f"<b>Total Assemblies:</b> {kpis['total_assemblies']} &nbsp;|&nbsp; "
            f"<b>Fabricated:</b> <span style='color:#ffa500;'>{kpis['pct_fabricated']}%</span> &nbsp;|&nbsp; "
            f"<b>Dispatched:</b> <span style='color:#ffd700;'>{kpis['pct_dispatched']}%</span> &nbsp;|&nbsp; "
            f"<b>Erected on Site:</b> <span style='color:#32cd32;'>{kpis['pct_erected']}%</span> &nbsp;|&nbsp; "
            f"<b>Total Tonnage:</b> {kpis['total_tonnage']} t &nbsp;|&nbsp; "
            f"<b>Erected Tonnage:</b> {kpis['erected_tonnage']} t"
        )
        self.kpi_banner.setText(html)

    def _populate_table(self):
        phase_filter = self.cb_filter_phase.currentText()
        status_filter = self.cb_filter_status.currentText()
        search_txt = self.txt_search.text().strip().lower()

        filtered: List[AssemblyTrackingRecord] = []
        for rec in self.tracker.assemblies.values():
            if phase_filter != "All Phases" and f"Phase {rec.phase}" != phase_filter:
                continue
            if status_filter != "All Statuses" and rec.current_status.value != status_filter:
                continue
            if search_txt:
                match = (
                    search_txt in rec.assembly_id.lower() or
                    search_txt in rec.main_part_profile.lower() or
                    search_txt in rec.grid_location.lower()
                )
                if not match:
                    continue
            filtered.append(rec)

        self.table_assemblies.setRowCount(len(filtered))
        for row, rec in enumerate(filtered):
            item_mark = QTableWidgetItem(rec.assembly_id)
            item_mark.setData(Qt.ItemDataRole.UserRole, rec.assembly_id)

            self.table_assemblies.setItem(row, 0, item_mark)
            self.table_assemblies.setItem(row, 1, QTableWidgetItem(f"Phase {rec.phase}"))
            self.table_assemblies.setItem(row, 2, QTableWidgetItem(rec.main_part_profile))
            self.table_assemblies.setItem(row, 3, QTableWidgetItem(f"{rec.total_weight_kg:.1f} kg"))

            # Status colored tag
            item_status = QTableWidgetItem(rec.current_status.value)
            st_color = QColor(STATUS_COLORS.get(rec.current_status, "#ffffff"))
            item_status.setForeground(st_color)
            item_status.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
            self.table_assemblies.setItem(row, 4, item_status)

            self.table_assemblies.setItem(row, 5, QTableWidgetItem(rec.grid_location))

        if filtered and (not self.active_record or self.active_record.assembly_id not in [r.assembly_id for r in filtered]):
            self.table_assemblies.selectRow(0)

    def _on_assembly_selected(self):
        row = self.table_assemblies.currentRow()
        if row >= 0:
            item = self.table_assemblies.item(row, 0)
            if item:
                aid = item.data(Qt.ItemDataRole.UserRole)
                if aid in self.tracker.assemblies:
                    self.active_record = self.tracker.assemblies[aid]
                    self.label_preview.set_record(self.active_record)
                    self._populate_history()

    def _populate_history(self):
        if not self.active_record:
            self.table_history.setRowCount(0)
            return
        hist = self.active_record.history
        self.table_history.setRowCount(len(hist))
        for row, entry in enumerate(hist):
            self.table_history.setItem(row, 0, QTableWidgetItem(entry.get("timestamp", "")))
            item_st = QTableWidgetItem(entry.get("status", ""))
            st_enum = TrackingStatus(entry.get("status", "PLANNED"))
            item_st.setForeground(QColor(STATUS_COLORS.get(st_enum, "#ffffff")))
            self.table_history.setItem(row, 1, item_st)
            self.table_history.setItem(row, 2, QTableWidgetItem(entry.get("operator", "")))
            self.table_history.setItem(row, 3, QTableWidgetItem(entry.get("notes", "")))

    def _advance_selected_stage(self):
        if not self.active_record:
            return
        aid = self.active_record.assembly_id
        _, msg, rec = self.tracker.scan_code(aid, operator="User")
        self.lbl_scan_feedback.setText(msg)
        self._refresh_kpis()
        self._populate_table()
        if rec:
            self.label_preview.set_record(rec)
            self._populate_history()

    def _set_selected_status(self, status: TrackingStatus):
        if not self.active_record:
            return
        aid = self.active_record.assembly_id
        self.tracker.set_status(aid, status, operator="User")
        self.lbl_scan_feedback.setText(f"Set {aid} status to {status.value}")
        self._refresh_kpis()
        self._populate_table()
        self.label_preview.set_record(self.active_record)
        self._populate_history()

    def _simulate_scan(self):
        txt = self.txt_scan_input.text().strip()
        if not txt:
            return
        success, msg, rec = self.tracker.scan_code(txt, operator="MobileScanner")
        self.lbl_scan_feedback.setText(msg)
        self.lbl_scan_feedback.setStyleSheet(f"color: {'#32cd32' if success else '#ff4500'}; font-weight: bold;")
        self.txt_scan_input.clear()
        if success and rec:
            self.active_record = rec
            self._refresh_kpis()
            self._populate_table()
            self.label_preview.set_record(rec)
            self._populate_history()

    def export_label_svg(self):
        if not self.active_record:
            return ""
        svg = AssemblyTrackerEngine.generate_printable_label_svg(self.active_record)
        if os.environ.get("PYTEST_CURRENT_TEST"):
            return svg

        path, _ = QFileDialog.getSaveFileName(self, "Export Adhesive Label", f"Label_{self.active_record.assembly_id}.svg", "SVG Files (*.svg)")
        if path:
            with open(path, "w", encoding="utf-8") as f:
                f.write(svg)
            QMessageBox.information(self, "Label Exported", f"Successfully exported label to:\n{path}")
        return svg

    def export_csv(self):
        lines = [
            "AssemblyMark,Phase,Profile,Length_mm,Weight_kg,Status,Location,Coating,LastUpdate"
        ]
        for rec in self.tracker.assemblies.values():
            last_ts = rec.history[-1]["timestamp"] if rec.history else ""
            lines.append(
                f"{rec.assembly_id},{rec.phase},{rec.main_part_profile},{rec.length_mm:.0f},"
                f"{rec.total_weight_kg:.1f},{rec.current_status.value},{rec.grid_location},"
                f'"{rec.coating_system}",{last_ts}'
            )
        csv_data = "\n".join(lines)
        if os.environ.get("PYTEST_CURRENT_TEST"):
            return csv_data

        path, _ = QFileDialog.getSaveFileName(self, "Export Tracking Ledger", "Assembly_Tracking_Ledger.csv", "CSV Files (*.csv)")
        if path:
            with open(path, "w", encoding="utf-8") as f:
                f.write(csv_data)
            QMessageBox.information(self, "Ledger Exported", f"Successfully saved tracking ledger to:\n{path}")
        return csv_data
