"""gui/dialogs/clash_manager_dialog.py
Tekla Structures 2022 Clash Check Manager Dialog (ClashCheck.Interop.dll Parity).
Strictly adheres to Zero-Emoji Policy.
"""

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QTableWidget, QTableWidgetItem,
    QPushButton, QLabel, QLineEdit, QComboBox, QHeaderView, QGroupBox
)
from PySide6.QtCore import Qt
from typing import List, Dict, Any, Optional

from core.clash_engine import ClashEngine, ClashSettings, ClashRecord, clash_engine

class ClashManagerDialog(QDialog):
    """Tekla Structures 2022 Clash Check Manager Dialog."""

    def __init__(self, parent=None, objects: Optional[List[Dict[str, Any]]] = None):
        super().__init__(parent)
        self.setWindowTitle("Tekla Structures - Clash Check Manager")
        self.resize(780, 520)
        self.objects = objects or []
        self.engine = ClashEngine()
        self.clashes: List[ClashRecord] = []
        self._init_ui()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)

        # Settings Group
        grp_settings = QGroupBox("Clash Tolerances")
        sett_layout = QHBoxLayout(grp_settings)
        
        self.edit_min_overlap = QLineEdit(str(self.engine.settings.min_hard_overlap))
        self.edit_min_overlap.setFixedWidth(60)
        self.edit_clearance = QLineEdit(str(self.engine.settings.clearance_tolerance))
        self.edit_clearance.setFixedWidth(60)
        
        sett_layout.addWidget(QLabel("Min Hard Overlap [mm]:"))
        sett_layout.addWidget(self.edit_min_overlap)
        sett_layout.addSpacing(20)
        sett_layout.addWidget(QLabel("Clearance Tolerance [mm]:"))
        sett_layout.addWidget(self.edit_clearance)
        sett_layout.addStretch()
        
        self.btn_run = QPushButton("Run Clash Check")
        self.btn_run.clicked.connect(self._on_run_check)
        sett_layout.addWidget(self.btn_run)
        
        main_layout.addWidget(grp_settings)

        # Clashes Table
        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(["ID", "Type", "Object 1", "Object 2", "Depth / Clearance", "Status"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        main_layout.addWidget(self.table)

        # Bottom Bar
        bottom_layout = QHBoxLayout()
        self.lbl_status = QLabel("Ready")
        bottom_layout.addWidget(self.lbl_status)
        bottom_layout.addStretch()
        
        self.btn_report = QPushButton("Export HTML Report")
        self.btn_close = QPushButton("Close")
        
        self.btn_report.clicked.connect(self._on_export_report)
        self.btn_close.clicked.connect(self.close)
        
        bottom_layout.addWidget(self.btn_report)
        bottom_layout.addWidget(self.btn_close)
        main_layout.addLayout(bottom_layout)

    def _on_run_check(self):
        try:
            self.engine.settings.min_hard_overlap = float(self.edit_min_overlap.text())
            self.engine.settings.clearance_tolerance = float(self.edit_clearance.text())
        except ValueError:
            pass
            
        self.clashes = self.engine.check_clashes(self.objects)
        self._populate_table()

    def _populate_table(self):
        self.table.setRowCount(len(self.clashes))
        for row, c in enumerate(self.clashes):
            self.table.setItem(row, 0, QTableWidgetItem(str(c.clash_id)))
            self.table.setItem(row, 1, QTableWidgetItem(c.clash_type))
            self.table.setItem(row, 2, QTableWidgetItem(c.object_1_mark))
            self.table.setItem(row, 3, QTableWidgetItem(c.object_2_mark))
            self.table.setItem(row, 4, QTableWidgetItem(f"{c.overlap_depth:.1f} mm"))
            self.table.setItem(row, 5, QTableWidgetItem(c.status))
            
        self.lbl_status.setText(f"Found {len(self.clashes)} clashes / clearance violations.")

    def _on_export_report(self):
        html = self.engine.generate_html_report()
        self.lbl_status.setText("HTML Report generated.")
        return html
