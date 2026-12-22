"""
quick_launch_dialog.py

Tekla Structures 2022 Quick Launch Command Palette (Ctrl+Q).
Features:
- Instant popup search bar to search and execute any command or tool in NexTructures.
- Displays hotkey hints beside command names.
"""

from typing import Optional, List, Dict, Any, Callable
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QLineEdit, QListWidget, QListWidgetItem, QLabel, QWidget
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont, QColor


class QuickLaunchDialog(QDialog):
    """
    Tekla Quick Launch Command Palette (Ctrl+Q).
    """
    command_triggered = Signal(str)

    def __init__(self, commands_map: Optional[Dict[str, Callable]] = None, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Tekla Quick Launch Command Palette (Ctrl+Q)")
        self.resize(500, 350)
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Popup)

        self.commands_map = commands_map or {}

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(6)

        # Header Search Edit
        self.search_edit = QLineEdit(self)
        self.search_edit.setPlaceholderText("[SEARCH] Quick Launch -- Type command name or hotkey...")
        self.search_edit.setFont(QFont("Segoe UI", 11))
        self.search_edit.textChanged.connect(self._filter_commands)
        self.search_edit.returnPressed.connect(self._execute_selected)
        layout.addWidget(self.search_edit)

        # Command List
        self.cmd_list = QListWidget(self)
        self.cmd_list.itemDoubleClicked.connect(self._execute_item)
        layout.addWidget(self.cmd_list)

        self._populate_list()
        self._apply_theme()

    def _populate_list(self) -> None:
        self.cmd_list.clear()
        for cmd_name in sorted(self.commands_map.keys()):
            item = QListWidgetItem(cmd_name)
            self.cmd_list.addItem(item)
        if self.cmd_list.count() > 0:
            self.cmd_list.setCurrentRow(0)

    def _filter_commands(self, text: str) -> None:
        query = text.lower().strip()
        for i in range(self.cmd_list.count()):
            item = self.cmd_list.item(i)
            item.setHidden(bool(query and query not in item.text().lower()))
        
        # Select first visible item
        for i in range(self.cmd_list.count()):
            item = self.cmd_list.item(i)
            if not item.isHidden():
                self.cmd_list.setCurrentItem(item)
                break

    def _execute_selected(self) -> None:
        item = self.cmd_list.currentItem()
        if item and not item.isHidden():
            self._execute_item(item)

    def _execute_item(self, item: QListWidgetItem) -> None:
        cmd_name = item.text()
        self.command_triggered.emit(cmd_name)
        if cmd_name in self.commands_map and callable(self.commands_map[cmd_name]):
            self.commands_map[cmd_name]()
        self.accept()

    def _apply_theme(self) -> None:
        self.setStyleSheet("""
            QDialog {
                background-color: #0f172a;
                border: 2px solid #06b6d4;
                border-radius: 8px;
            }
            QLineEdit {
                background-color: #1e293b;
                color: #ffffff;
                border: 1px solid #38bdf8;
                border-radius: 4px;
                padding: 6px 10px;
            }
            QListWidget {
                background-color: #12141a;
                color: #e2e8f0;
                border: 1px solid rgba(255,255,255,0.1);
                border-radius: 4px;
            }
            QListWidget::item {
                padding: 6px 10px;
            }
            QListWidget::item:selected {
                background-color: #0284c7;
                color: #ffffff;
                font-weight: bold;
            }
        """)
