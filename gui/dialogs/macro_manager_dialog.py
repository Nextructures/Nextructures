"""
gui.dialogs.macro_manager_dialog

Tekla Structures 2022 Macro Manager dialog (Ctrl+M).
Provides listing, filtering, recording, editing, and execution of Akit macros.
Strict Zero-Emoji Policy.
"""

from __future__ import annotations
import os
from typing import Optional, List

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QWidget,
    QLabel,
    QLineEdit,
    QPushButton,
    QListWidget,
    QListWidgetItem,
    QComboBox,
    QTextEdit,
    QSplitter,
    QGroupBox,
    QMessageBox,
)

from core.akit_macro_engine import (
    MacroManager,
    MacroRecord,
    MacroScope,
    MacroState,
)


class MacroManagerDialog(QDialog):
    """Dialog for managing and executing Akit macros (Ctrl+M)."""

    macro_executed = Signal(str)
    macro_recorded = Signal(str)

    def __init__(self, manager: Optional[MacroManager] = None, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Applications & Macros (Ctrl+M)")
        self.resize(780, 520)

        self.manager = manager or MacroManager()
        self._init_ui()
        self.refresh_macro_list()

    def _init_ui(self) -> None:
        layout = QVBoxLayout(self)

        # Top Filter Bar
        top_bar = QHBoxLayout()
        top_bar.addWidget(QLabel("Scope:"))
        self.cmb_scope = QComboBox()
        self.cmb_scope.addItems(["ALL", "MODELING", "DRAWINGS", "GENERAL"])
        self.cmb_scope.currentTextChanged.connect(self._on_filter_changed)
        top_bar.addWidget(self.cmb_scope)

        top_bar.addWidget(QLabel("Search:"))
        self.txt_search = QLineEdit()
        self.txt_search.setPlaceholderText("Filter macros by name...")
        self.txt_search.textChanged.connect(self._on_filter_changed)
        top_bar.addWidget(self.txt_search)

        layout.addLayout(top_bar)

        # Splitter: List on left, Code/Details on right
        splitter = QSplitter(Qt.Orientation.Horizontal)

        # Left list
        left_widget = QWidget()
        left_lay = QVBoxLayout(left_widget)
        left_lay.addWidget(QLabel("Available Macros:"))
        self.lst_macros = QListWidget()
        self.lst_macros.currentItemChanged.connect(self._on_macro_selected)
        left_lay.addWidget(self.lst_macros)
        splitter.addWidget(left_widget)

        # Right code preview
        right_widget = QWidget()
        right_lay = QVBoxLayout(right_widget)
        right_lay.addWidget(QLabel("Macro Source Script:"))
        self.txt_code = QTextEdit()
        self.txt_code.setReadOnly(True)
        right_lay.addWidget(self.txt_code)
        splitter.addWidget(right_widget)

        splitter.setSizes([320, 460])
        layout.addWidget(splitter)

        # Bottom Controls
        bottom_bar = QHBoxLayout()

        self.btn_run = QPushButton("Run")
        self.btn_run.clicked.connect(self._on_run_macro)
        bottom_bar.addWidget(self.btn_run)

        self.btn_record = QPushButton("Record...")
        self.btn_record.clicked.connect(self._on_record_toggle)
        bottom_bar.addWidget(self.btn_record)

        self.lbl_status = QLabel("Ready")
        bottom_bar.addWidget(self.lbl_status)

        bottom_bar.addStretch()

        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.accept)
        bottom_bar.addWidget(self.btn_close)

        layout.addLayout(bottom_bar)

    def refresh_macro_list(self) -> None:
        """Reloads macro list from the manager directory."""
        self.lst_macros.clear()
        macros = self.manager.directory.scan_macros()

        filter_scope = self.cmb_scope.currentText()
        filter_text = self.txt_search.text().lower()

        for m in macros:
            if filter_scope != "ALL" and m.scope.value != filter_scope:
                continue
            if filter_text and filter_text not in m.name.lower():
                continue
            item = QListWidgetItem(f"{m.name} [{m.scope.value}]")
            item.setData(Qt.ItemDataRole.UserRole, m.name)
            self.lst_macros.addItem(item)

        if self.lst_macros.count() > 0:
            self.lst_macros.setCurrentRow(0)

    def _on_filter_changed(self) -> None:
        self.refresh_macro_list()

    def _on_macro_selected(self, current: Optional[QListWidgetItem], previous: Optional[QListWidgetItem]) -> None:
        if not current:
            self.txt_code.clear()
            return
        m_name = current.data(Qt.ItemDataRole.UserRole)
        rec = self.manager.directory.get_macro(m_name)
        if rec:
            self.txt_code.setPlainText(rec.code)
        else:
            self.txt_code.clear()

    def _on_run_macro(self) -> None:
        item = self.lst_macros.currentItem()
        if not item:
            return
        m_name = item.data(Qt.ItemDataRole.UserRole)
        ok = self.manager.play_macro_by_name(m_name)
        if ok:
            self.lbl_status.setText(f"Executed: {m_name}")
            self.macro_executed.emit(m_name)
        else:
            self.lbl_status.setText(f"Error executing: {m_name}")

    def _on_record_toggle(self) -> None:
        if self.manager.state == MacroState.RECORDING:
            rec = self.manager.stop_recording()
            self.btn_record.setText("Record...")
            self.lbl_status.setText("Recording stopped.")
        else:
            self.manager.start_recording()
            self.btn_record.setText("Stop Recording")
            self.lbl_status.setText("Recording Akit commands...")
