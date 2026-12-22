"""
gui/dialogs/inquire_dialog.py

Tekla Structures 2022-grade Inquire Diagnostics Dialog.
Provides comprehensive engineering inspections:
- Inquire Part (Shift+I)
- Inquire Assembly (Shift+A)
- Inquire Cast Unit (Shift+C)
- Inquire Weld (Shift+W)
"""

from __future__ import annotations
import os
import math
from typing import Optional, Dict, Any, List

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QTabWidget, QWidget, QLabel,
    QTextEdit, QPushButton, QFormLayout, QTableWidget, QTableWidgetItem,
    QHeaderView, QMessageBox
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QColor

from export.tekla_inquire_report_formatter import (
    format_inquire_part_report,
    format_inquire_assembly_report,
    format_inquire_bolt_report,
    format_inquire_cast_unit_report,
    format_inquire_weld_report,
)


class InquireDialog(QDialog):
    """Tekla Structures Inquire Diagnostics Dialog (Shift+I, Shift+A, Shift+C, Shift+W)."""

    def __init__(self, target_obj: Optional[Dict[str, Any]] = None,
                 scene_objects: Optional[List[Dict[str, Any]]] = None,
                 mode: str = "PART", initial_tab: Optional[str] = None, parent=None) -> None:
        super().__init__(parent)
        self.target_obj = target_obj or {}
        self.scene_objects = scene_objects or []
        self.initial_mode = (initial_tab or mode).upper()

        obj_name = self.target_obj.get("name", "Object")
        self.setWindowTitle(f"Inquire Diagnostics -- {obj_name}")
        self.resize(720, 560)

        self._setup_dark_theme()
        self._init_ui()
        self._set_active_tab_by_mode()

    def _setup_dark_theme(self) -> None:
        self.setStyleSheet("""
            QDialog {
                background-color: #0f172a;
                color: #f1f5f9;
                font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
            }
            QTabWidget::pane {
                border: 1px solid #334155;
                background-color: #1e293b;
                border-radius: 4px;
                top: -1px;
            }
            QTabBar::tab {
                background-color: #0f172a;
                color: #94a3b8;
                padding: 8px 16px;
                border-top-left-radius: 4px;
                border-top-right-radius: 4px;
                border: 1px solid #334155;
                border-bottom: none;
                margin-right: 2px;
                font-size: 12px;
            }
            QTabBar::tab:selected {
                background-color: #1e293b;
                color: #38bdf8;
                font-weight: bold;
                border-color: #0284c7;
            }
            QLabel {
                color: #cbd5e1;
                font-size: 12px;
            }
            QTextEdit {
                background-color: #020617;
                border: 1px solid #334155;
                border-radius: 4px;
                color: #38bdf8;
                font-family: "Consolas", "Courier New", monospace;
                font-size: 12px;
                line-height: 1.4;
            }
            QPushButton {
                background-color: #1e293b;
                border: 1px solid #475569;
                border-radius: 4px;
                color: #f8fafc;
                padding: 6px 16px;
                font-size: 12px;
                font-weight: 500;
            }
            QPushButton:hover {
                background-color: #334155;
                border-color: #0284c7;
            }
            QPushButton#btnPrimary {
                background-color: #0284c7;
                border-color: #0369a1;
                font-weight: 600;
            }
            QPushButton#btnPrimary:hover {
                background-color: #0369a1;
            }
        """)

    def _init_ui(self) -> None:
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(16, 16, 16, 16)
        main_layout.setSpacing(12)

        self.tabs = QTabWidget()

        # Tab 1: Part Diagnostics
        self.txt_part = QTextEdit()
        self.txt_part.setReadOnly(True)
        self.txt_part.setPlainText(self._format_part_report())
        self.tabs.addTab(self.txt_part, "Part Diagnostics (Shift+I)")

        # Tab 2: Assembly Diagnostics
        self.txt_assembly = QTextEdit()
        self.txt_assembly.setReadOnly(True)
        self.txt_assembly.setPlainText(self._format_assembly_report())
        self.tabs.addTab(self.txt_assembly, "Assembly Diagnostics (Shift+A)")

        # Tab 3: Cast Unit Diagnostics
        self.txt_cast_unit = QTextEdit()
        self.txt_cast = self.txt_cast_unit
        self.txt_cast_unit.setReadOnly(True)
        self.txt_cast_unit.setPlainText(self._format_cast_unit_report())
        self.tabs.addTab(self.txt_cast_unit, "Cast Unit (Shift+C)")

        # Tab 4: Weld Diagnostics
        self.txt_weld = QTextEdit()
        self.txt_weld.setReadOnly(True)
        self.txt_weld.setPlainText(self._format_weld_report())
        self.tabs.addTab(self.txt_weld, "Weld (Shift+W)")

        # Dynamic Fastener / Bolt Tab
        self.txt_bolt = QTextEdit()
        self.txt_bolt.setReadOnly(True)
        self.txt_bolt.setPlainText(self._format_bolt_report())
        if self.initial_mode in ("BOLT", "BOLT_GROUP", "FASTENER"):
            self.tabs.addTab(self.txt_bolt, "Bolt (Shift+B)")

        main_layout.addWidget(self.tabs)

        # Bottom Buttons
        btn_row = QHBoxLayout()
        self.btn_copy = QPushButton("Copy Monospace Report")
        self.btn_copy.setObjectName("btnPrimary")
        self.btn_copy.clicked.connect(self._copy_current_tab)
        btn_row.addWidget(self.btn_copy)

        btn_row.addStretch()

        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.accept)
        btn_row.addWidget(self.btn_close)

        main_layout.addLayout(btn_row)

    def switch_tab(self, mode: str) -> None:
        """Switches active diagnostics tab by mode name (part, assembly, cast_unit, bolt, weld)."""
        self.initial_mode = mode.upper()
        if self.initial_mode in ("BOLT", "BOLT_GROUP", "FASTENER"):
            if self.tabs.indexOf(self.txt_bolt) < 0:
                self.tabs.addTab(self.txt_bolt, "Bolt (Shift+B)")
        self._set_active_tab_by_mode()

    def _set_active_tab_by_mode(self) -> None:
        if self.initial_mode in ("ASSEMBLY", "ASS"):
            self.tabs.setCurrentIndex(1)
        elif self.initial_mode in ("CAST_UNIT", "CONCRETE", "POUR"):
            self.tabs.setCurrentIndex(2)
        elif self.initial_mode in ("BOLT", "BOLT_GROUP", "FASTENER"):
            idx = self.tabs.indexOf(self.txt_bolt)
            if idx >= 0:
                self.tabs.setCurrentIndex(idx)
        elif self.initial_mode == "WELD":
            idx = self.tabs.indexOf(self.txt_weld)
            if idx >= 0:
                self.tabs.setCurrentIndex(idx)
        else:
            self.tabs.setCurrentIndex(0)

    def _format_bolt_report(self) -> str:
        return format_inquire_bolt_report(self.target_obj)

    def _format_part_report(self) -> str:
        return format_inquire_part_report(self.target_obj)

    def _format_assembly_report(self) -> str:
        o = self.target_obj
        if not o:
            return "No assembly selected."
        asm_mark = o.get("assembly_mark", f"A/{o.get('part_mark', '1')}")
        asm_members = [x for x in self.scene_objects if x.get("assembly_mark") == asm_mark] or [o]
        
        # Build comprehensive assembly structure for formatter
        secondaries = [m for m in asm_members if m != o]
        ass_data = {
            "assembly_mark": asm_mark,
            "guid": o.get("guid", f"ASM-{o.get('id', 1)}"),
            "main_part": o,
            "secondaries": secondaries,
            "bolts": o.get("bolts", []),
            "welds": o.get("welds", []),
        }
        return format_inquire_assembly_report(ass_data)

    def _format_cast_unit_report(self) -> str:
        return format_inquire_cast_unit_report(self.target_obj)

    def _format_weld_report(self) -> str:
        return format_inquire_weld_report(self.target_obj)

    def _copy_current_tab(self) -> None:
        from PySide6.QtWidgets import QApplication
        app = QApplication.instance()
        if app:
            cur_widget = self.tabs.currentWidget()
            if isinstance(cur_widget, QTextEdit):
                app.clipboard().setText(cur_widget.toPlainText())
                if not os.environ.get("PYTEST_CURRENT_TEST"):
                    QMessageBox.information(self, "Copied", "Inquire report copied to clipboard.")

    def copy_to_clipboard(self) -> None:
        self._copy_current_tab()


# Backward-compatibility alias
InquireObjectDialog = InquireDialog
