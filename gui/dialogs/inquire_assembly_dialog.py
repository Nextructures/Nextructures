"""
inquire_assembly_dialog.py

Tekla Structures Inquire Assembly Dialog (Shift+A) for NexTructures.
Provides structural engineers with a detailed engineering breakdown of any
fabricated steel assembly:
- Assembly Mark & Phase
- Main Part properties (Profile, Material, Length, Net Weight)
- Secondary Attached Parts (End plates, Stiffeners, Clip angles, Splices)
- Connected Bolt Groups & Fasteners
- Structural Welds & Shop/Site flags
- Total Assembly Net Weight (kg) and Center of Gravity (COG)
"""

import math
from typing import Dict, Any, List, Optional
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QTextEdit, QPushButton,
    QLabel, QWidget, QApplication
)
from PySide6.QtCore import Qt


from export.tekla_inquire_report_formatter import format_inquire_assembly_report


class InquireAssemblyDialog(QDialog):
    """
    Tekla Structures Inquire Assembly Dialog (Shift+A).
    """
    def __init__(
        self,
        assembly_data: Dict[str, Any],
        parent: Optional[QWidget] = None
    ) -> None:
        super().__init__(parent)
        self.assembly_data = assembly_data or {}
        mark = self.assembly_data.get("assembly_mark", self.assembly_data.get("name", "Assembly"))
        self.setWindowTitle(f"Inquire Assembly -- {mark}")
        self.resize(560, 540)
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
        lbl_title = QLabel("TEKLA STRUCTURES ASSEMBLY INQUIRY REPORT")
        lbl_title.setStyleSheet("font-size: 13px; font-weight: bold; color: #38bdf8;")
        layout.addWidget(lbl_title)

        # Monospace formatted report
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
        self.txt_report.setPlainText(format_inquire_assembly_report(self.assembly_data))

    def _copy_to_clipboard(self) -> None:
        clip = QApplication.clipboard()
        if clip:
            clip.setText(self.txt_report.toPlainText())
            self.btn_copy.setText("Copied!")
