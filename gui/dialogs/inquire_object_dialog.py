"""
inquire_object_dialog.py

Tekla Structures Inquire Object Dialog (Shift+I) for NexTructures.
Provides structural engineers with a detailed engineering breakdown of any
selected member, plate, bolt group, or assembly:
- Geometric coordinates and dimensions
- Profile, Material, and Class
- Part and Assembly marks
- Estimated weight (kg) and surface area
- Center of gravity (COG)
"""

import math
from typing import Dict, Any, Optional
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QTextEdit, QPushButton,
    QLabel, QWidget, QApplication
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont


from export.tekla_inquire_report_formatter import format_inquire_part_report


from .inquire_dialog import InquireObjectDialog as EnhancedInquireObjectDialog

class InquireObjectDialog(EnhancedInquireObjectDialog):
    """
    Tekla Structures Inquire Object Dialog (Shift+I).
    """
    def __init__(self, obj_data: Dict[str, Any], parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.obj_data = obj_data or {}
        name = self.obj_data.get("name", f"Element #{self.obj_data.get('id', '')}")
        self.setWindowTitle(f"Inquire Object -- {name}")
        self.resize(520, 500)
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowContextHelpButtonHint)

        self._setup_ui()
        self._populate_inquire_report()

    def _setup_ui(self) -> None:
        self.setStyleSheet("""
            QDialog {
                background-color: #0f172a;
                color: #f8fafc;
                font-family: 'Segoe UI', -apple-system, sans-serif;
                font-size: 12px;
            }
            QTextEdit {
                background-color: #1e293b;
                color: #e2e8f0;
                border: 1px solid #334155;
                border-radius: 6px;
                padding: 10px;
                font-family: 'Consolas', monospace;
                font-size: 11.5px;
            }
            QPushButton {
                background-color: #334155;
                color: #ffffff;
                border: 1px solid #475569;
                border-radius: 4px;
                padding: 6px 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #475569;
            }
            QPushButton#btn_copy {
                background-color: #0284c7;
                border: none;
            }
            QPushButton#btn_copy:hover {
                background-color: #0369a1;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        layout.setContentsMargins(14, 14, 14, 14)

        # Header title
        lbl_title = QLabel("TEKLA STRUCTURES INQUIRE OBJECT REPORT")
        lbl_title.setStyleSheet("font-size: 13px; font-weight: bold; color: #38bdf8;")
        layout.addWidget(lbl_title)

        # Text area with formatted monospace report
        self.txt_report = QTextEdit()
        self.txt_report.setReadOnly(True)
        layout.addWidget(self.txt_report)

        # Bottom buttons
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        self.btn_copy = QPushButton("Copy to Clipboard")
        self.btn_copy.setObjectName("btn_copy")
        self.btn_copy.clicked.connect(self._copy_to_clipboard)
        btn_layout.addWidget(self.btn_copy)

        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.accept)
        btn_layout.addWidget(self.btn_close)

        layout.addLayout(btn_layout)

    def _populate_inquire_report(self) -> None:
        self.txt_report.setPlainText(format_inquire_part_report(
            self.obj_data,
            title="TEKLA STRUCTURES INQUIRE OBJECT REPORT"
        ))

    def _copy_to_clipboard(self) -> None:
        clipboard = QApplication.clipboard()
        if clipboard:
            clipboard.setText(self.txt_report.toPlainText())
            self.btn_copy.setText("Copied!")
