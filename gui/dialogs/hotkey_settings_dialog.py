"""
hotkey_settings_dialog.py

Tekla Structures Style Keyboard Shortcut Customization Settings Dialog (Ctrl+Shift+K).
Features:
- Searchable table displaying all commands and assigned keybindings.
- Rebind hotkeys interactively.
- Reset to Tekla 2022 Default Hotkeys button.
"""

from typing import Optional, Dict, Any
from PySide6.QtWidgets import (
    QDialog, QWidget, QVBoxLayout, QHBoxLayout, QTableWidget, QTableWidgetItem,
    QLineEdit, QPushButton, QLabel, QHeaderView, QMessageBox
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont

from core.hotkey_manager import HotkeyManager


class HotkeySettingsDialog(QDialog):
    """
    Tekla Structures Keyboard Shortcut Customization Settings Dialog (Ctrl+Shift+K).
    """
    def __init__(self, hotkey_mgr: Optional[HotkeyManager] = None, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Tekla Hotkey Customization Manager (Ctrl+Shift+K)")
        self.resize(650, 480)

        self.hotkey_mgr = hotkey_mgr or HotkeyManager()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)

        # Header Info Label
        header_lbl = QLabel("\u2328 Customize Tekla Structures Keyboard Shortcuts", self)
        header_lbl.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        layout.addWidget(header_lbl)

        # Search Filter LineEdit
        self.search_edit = QLineEdit(self)
        self.search_edit.setPlaceholderText("[SEARCH] Filter commands (e.g. View, Catalog, Phase, Render)...")
        self.search_edit.textChanged.connect(self._filter_table)
        layout.addWidget(self.search_edit)

        # Table Widget
        self.table = QTableWidget(0, 2, self)
        self.table.setHorizontalHeaderLabels(["Tekla Command", "Assigned Hotkey Shortcut"])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Fixed)
        self.table.setColumnWidth(1, 200)
        self.table.itemChanged.connect(self._on_item_changed)
        layout.addWidget(self.table)

        # Bottom Buttons
        btn_layout = QHBoxLayout()
        self.btn_reset = QPushButton("\u21ba Reset to Tekla Defaults", self)
        self.btn_reset.clicked.connect(self._reset_defaults)
        btn_layout.addWidget(self.btn_reset)

        btn_layout.addStretch()

        self.btn_close = QPushButton("Close & Save Profiles", self)
        self.btn_close.setStyleSheet("background-color: #0284c7; color: #ffffff; font-weight: bold; padding: 6px 16px; border-radius: 4px;")
        self.btn_close.clicked.connect(self.accept)
        btn_layout.addWidget(self.btn_close)

        layout.addLayout(btn_layout)

        self._populate_table()
        self._apply_theme()

    def _populate_table(self) -> None:
        self.table.blockSignals(True)
        self.table.setRowCount(0)
        for action_name, shortcut in self.hotkey_mgr.hotkeys.items():
            row = self.table.rowCount()
            self.table.insertRow(row)

            name_item = QTableWidgetItem(action_name)
            name_item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
            self.table.setItem(row, 0, name_item)

            sc_item = QTableWidgetItem(shortcut)
            sc_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.table.setItem(row, 1, sc_item)

        self.table.blockSignals(False)

    def _filter_table(self, text: str) -> None:
        query = text.lower().strip()
        for row in range(self.table.rowCount()):
            item = self.table.item(row, 0)
            show = not query or (item and query in item.text().lower())
            self.table.setRowHidden(row, not show)

    def _on_item_changed(self, item: QTableWidgetItem) -> None:
        if item.column() == 1:
            row = item.row()
            cmd_item = self.table.item(row, 0)
            if cmd_item:
                cmd_name = cmd_item.text()
                new_sc = item.text().strip()
                self.hotkey_mgr.set_shortcut(cmd_name, new_sc)

    def _reset_defaults(self) -> None:
        self.hotkey_mgr.reset_to_defaults()
        self._populate_table()
        QMessageBox.information(self, "Tekla Hotkeys", "Successfully reset all keyboard shortcuts to official Tekla Structures defaults!")

    def _apply_theme(self) -> None:
        self.setStyleSheet("""
            QDialog {
                background-color: #0f172a;
                color: #f8fafc;
            }
            QLineEdit {
                background-color: #1e293b;
                color: #ffffff;
                border: 1px solid #38bdf8;
                border-radius: 4px;
                padding: 6px;
            }
            QTableWidget {
                background-color: #12141a;
                color: #e2e8f0;
                border: 1px solid rgba(255,255,255,0.1);
                gridline-color: rgba(255,255,255,0.1);
            }
            QHeaderView::section {
                background-color: #1e293b;
                color: #38bdf8;
                font-weight: bold;
                padding: 6px;
                border: 1px solid rgba(255,255,255,0.1);
            }
            QPushButton {
                background-color: #1e293b;
                color: #e2e8f0;
                border: 1px solid #cbd5e1;
                border-radius: 4px;
                padding: 6px 12px;
            }
        """)
