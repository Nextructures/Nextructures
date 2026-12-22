"""
advanced_options_dialog.py

Tekla Structures Advanced Options Dialog (Ctrl+E).
Provides interactive browsing, search filtering, inline editing, category filtering,
and options.ini persistence for all XS_* variables in Tekla Structures.

Enforces strict zero-emoji policy and engineering elegance.
"""

from __future__ import annotations
import os
from typing import Optional, Dict, Any, List

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QSplitter, QListWidget, QListWidgetItem,
    QTableWidget, QTableWidgetItem, QHeaderView, QLineEdit, QLabel, QPushButton,
    QWidget, QFileDialog, QMessageBox, QAbstractItemView
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QFont

from core.tekla_advanced_options import AdvancedOptionsManager, AdvancedOption


class AdvancedOptionsDialog(QDialog):
    """Tekla Structures Advanced Options Dialog (Ctrl+E)."""

    options_changed = Signal()

    CATEGORIES = [
        "All",
        "System & General",
        "Modeling & Views",
        "Drawing Views",
        "Dimensioning",
        "Marking",
        "Numbering",
        "Connections",
        "Import & Export",
    ]

    def __init__(self, model_dir: Optional[str] = None, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.model_dir = model_dir
        self.manager = AdvancedOptionsManager.instance()
        self.active_category = "All"
        self._displayed_options: List[AdvancedOption] = []

        self.setWindowTitle("Advanced Options -- Tekla Structures 2022 Parity (Ctrl+E)")
        self.resize(920, 640)

        self._setup_dark_theme()
        self._init_ui()
        self._populate_categories()
        self._refresh_table()

    def _setup_dark_theme(self) -> None:
        self.setStyleSheet("""
            QDialog {
                background-color: #0f172a;
                color: #f1f5f9;
                font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
            }
            QLabel {
                color: #cbd5e1;
                font-size: 12px;
            }
            QLineEdit {
                background-color: #1e293b;
                border: 1px solid #334155;
                border-radius: 4px;
                color: #f8fafc;
                padding: 6px 10px;
                font-size: 12px;
            }
            QLineEdit:focus {
                border-color: #0284c7;
            }
            QListWidget {
                background-color: #1e293b;
                border: 1px solid #334155;
                border-radius: 4px;
                color: #cbd5e1;
                font-size: 12px;
            }
            QListWidget::item {
                padding: 8px 12px;
                border-bottom: 1px solid #0f172a;
            }
            QListWidget::item:selected {
                background-color: #0284c7;
                color: #ffffff;
                font-weight: 600;
            }
            QTableWidget {
                background-color: #1e293b;
                border: 1px solid #334155;
                border-radius: 4px;
                gridline-color: #334155;
                color: #f8fafc;
                font-family: "Consolas", monospace;
                font-size: 11.5px;
            }
            QHeaderView::section {
                background-color: #0f172a;
                color: #94a3b8;
                padding: 6px;
                border: 1px solid #334155;
                font-weight: 600;
                font-size: 11.5px;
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
        main_layout.setSpacing(10)

        # Top search bar
        top_bar = QHBoxLayout()
        top_bar.addWidget(QLabel("Search Variable:"))
        self.txt_search = QLineEdit()
        self.txt_search.setPlaceholderText("Filter by name or value (e.g. XS_BOLT_*, TRUE, PlotFiles)...")
        self.txt_search.textChanged.connect(self._on_search_changed)
        top_bar.addWidget(self.txt_search, 1)

        self.btn_clear_search = QPushButton("Clear")
        self.btn_clear_search.clicked.connect(lambda: self.txt_search.clear())
        top_bar.addWidget(self.btn_clear_search)
        main_layout.addLayout(top_bar)

        # Splitter: Categories on left, Table on right
        splitter = QSplitter(Qt.Horizontal)

        # Left: Category List
        self.list_categories = QListWidget()
        self.list_categories.setFixedWidth(200)
        self.list_categories.currentRowChanged.connect(self._on_category_changed)
        splitter.addWidget(self.list_categories)

        # Right: Options Table
        self.table_options = QTableWidget()
        self.table_options.setColumnCount(5)
        self.table_options.setHorizontalHeaderLabels(["Variable Name", "Value", "Default", "Type", "Category"])
        self.table_options.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.table_options.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.table_options.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.table_options.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.table_options.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeToContents)
        self.table_options.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table_options.cellChanged.connect(self._on_cell_changed)
        splitter.addWidget(self.table_options)

        splitter.setStretchFactor(1, 1)
        main_layout.addWidget(splitter, 1)

        # Bottom status and actions
        bottom_bar = QHBoxLayout()
        self.lbl_status = QLabel("Options loaded.")
        bottom_bar.addWidget(self.lbl_status)

        bottom_bar.addStretch()

        self.btn_reset = QPushButton("Reset Selected")
        self.btn_reset.clicked.connect(self._reset_selected_option)
        bottom_bar.addWidget(self.btn_reset)

        self.btn_export = QPushButton("Export options.ini...")
        self.btn_export.clicked.connect(self._export_options_ini)
        bottom_bar.addWidget(self.btn_export)

        self.btn_apply = QPushButton("Apply")
        self.btn_apply.setObjectName("btnPrimary")
        self.btn_apply.clicked.connect(self._on_apply)
        bottom_bar.addWidget(self.btn_apply)

        self.btn_ok = QPushButton("OK")
        self.btn_ok.setObjectName("btnPrimary")
        self.btn_ok.clicked.connect(self._on_ok)
        bottom_bar.addWidget(self.btn_ok)

        self.btn_cancel = QPushButton("Cancel")
        self.btn_cancel.clicked.connect(self.reject)
        bottom_bar.addWidget(self.btn_cancel)

        main_layout.addLayout(bottom_bar)

    def _populate_categories(self) -> None:
        self.list_categories.clear()
        for cat in self.CATEGORIES:
            item = QListWidgetItem(cat)
            self.list_categories.addItem(item)
        self.list_categories.setCurrentRow(0)

    def _on_category_changed(self, row: int) -> None:
        if 0 <= row < len(self.CATEGORIES):
            self.active_category = self.CATEGORIES[row]
            self._refresh_table()

    def _on_search_changed(self, text: str) -> None:
        self._refresh_table()

    def _refresh_table(self) -> None:
        q = self.txt_search.text().strip()
        self._displayed_options = self.manager.search(query=q, category=self.active_category)

        self.table_options.blockSignals(True)
        self.table_options.setRowCount(len(self._displayed_options))

        for row, opt in enumerate(self._displayed_options):
            # 0: Name (Read only)
            item_name = QTableWidgetItem(opt.name)
            item_name.setFlags(item_name.flags() & ~Qt.ItemIsEditable)
            if opt.is_modified:
                item_name.setForeground(QColor("#38bdf8"))  # light blue for modified
            self.table_options.setItem(row, 0, item_name)

            # 1: Value (Editable)
            val_str = str(opt.value)
            item_val = QTableWidgetItem(val_str)
            item_val.setFlags(item_val.flags() | Qt.ItemIsEditable)
            if opt.is_modified:
                item_val.setForeground(QColor("#4ade80"))  # light green for changed
            self.table_options.setItem(row, 1, item_val)

            # 2: Default (Read only)
            item_def = QTableWidgetItem(str(opt.default_value))
            item_def.setFlags(item_def.flags() & ~Qt.ItemIsEditable)
            item_def.setForeground(QColor("#94a3b8"))
            self.table_options.setItem(row, 2, item_def)

            # 3: Type (Read only)
            item_type = QTableWidgetItem(opt.val_type)
            item_type.setFlags(item_type.flags() & ~Qt.ItemIsEditable)
            item_type.setForeground(QColor("#94a3b8"))
            self.table_options.setItem(row, 3, item_type)

            # 4: Category (Read only)
            item_cat = QTableWidgetItem(opt.category)
            item_cat.setFlags(item_cat.flags() & ~Qt.ItemIsEditable)
            item_cat.setForeground(QColor("#94a3b8"))
            self.table_options.setItem(row, 4, item_cat)

        self.table_options.blockSignals(False)

        mod_count = sum(1 for o in self.manager.options.values() if o.is_modified)
        self.lbl_status.setText(
            f"Showing {len(self._displayed_options)} variable(s) in category '{self.active_category}' "
            f"({mod_count} modified)."
        )

    def _on_cell_changed(self, row: int, column: int) -> None:
        if column == 1 and 0 <= row < len(self._displayed_options):
            opt = self._displayed_options[row]
            item = self.table_options.item(row, column)
            if item:
                new_text = item.text().strip()
                opt.set_value(new_text)
                self._refresh_table()

    def _reset_selected_option(self) -> None:
        row = self.table_options.currentRow()
        if 0 <= row < len(self._displayed_options):
            opt = self._displayed_options[row]
            opt.reset_to_default()
            self._refresh_table()

    def _export_options_ini(self) -> None:
        default_dir = os.path.join(self.model_dir, "options.ini") if self.model_dir else "options.ini"
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Export Advanced Options to INI",
            default_dir,
            "Tekla INI Files (*.ini);;All Files (*.*)"
        )
        if file_path:
            self.manager.save_options_ini(file_path, only_modified=False)
            QMessageBox.information(self, "Export Complete", f"Advanced options successfully exported to:\n{file_path}")

    def _on_apply(self) -> None:
        if self.model_dir:
            out_file = os.path.join(self.model_dir, "options.ini")
            self.manager.save_options_ini(out_file, only_modified=True)
        self.options_changed.emit()

    def _on_ok(self) -> None:
        self._on_apply()
        self.accept()
