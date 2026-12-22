"""gui/dialogs/filter_dialog.py
Tekla Structures 2022 Filter Dialog (Selection & View Filter).
Strictly adheres to Zero-Emoji Policy.
"""

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QTableWidget, QTableWidgetItem,
    QPushButton, QComboBox, QLineEdit, QLabel, QHeaderView
)
from PySide6.QtCore import Qt
from typing import List, Optional

from core.filter_engine import FilterRule, filter_engine

class FilterDialog(QDialog):
    """Tekla Structures 2022 Model Filter Dialog."""

    def __init__(self, parent=None, rules: Optional[List[FilterRule]] = None):
        super().__init__(parent)
        self.setWindowTitle("Tekla Structures - Object Filter")
        self.resize(650, 400)
        self.rules: List[FilterRule] = rules or [
            FilterRule(category="Part", property_name="Profile", operator="Equals", value="HEA300", logic="AND"),
            FilterRule(category="Part", property_name="Material", operator="Equals", value="S355JR", logic="AND"),
        ]
        self._init_ui()
        self._load_table_data()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)

        # Header controls
        top_layout = QHBoxLayout()
        top_layout.addWidget(QLabel("Filter Rules:"))
        top_layout.addStretch()
        
        self.btn_add = QPushButton("Add Row")
        self.btn_remove = QPushButton("Remove Row")
        self.btn_clear = QPushButton("Clear")
        
        self.btn_add.clicked.connect(self._on_add_row)
        self.btn_remove.clicked.connect(self._on_remove_row)
        self.btn_clear.clicked.connect(self._on_clear)
        
        top_layout.addWidget(self.btn_add)
        top_layout.addWidget(self.btn_remove)
        top_layout.addWidget(self.btn_clear)
        main_layout.addLayout(top_layout)

        # Table of rules
        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["Category", "Property", "Condition", "Value", "Logic"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        main_layout.addWidget(self.table)

        # Bottom buttons
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        
        self.btn_apply = QPushButton("Apply")
        self.btn_ok = QPushButton("OK")
        self.btn_cancel = QPushButton("Cancel")
        
        self.btn_apply.clicked.connect(self._save_table_data)
        self.btn_ok.clicked.connect(self.accept)
        self.btn_cancel.clicked.connect(self.reject)
        
        btn_layout.addWidget(self.btn_apply)
        btn_layout.addWidget(self.btn_ok)
        btn_layout.addWidget(self.btn_cancel)
        main_layout.addLayout(btn_layout)

    def _load_table_data(self):
        self.table.setRowCount(len(self.rules))
        for row, r in enumerate(self.rules):
            self.table.setItem(row, 0, QTableWidgetItem(r.category))
            self.table.setItem(row, 1, QTableWidgetItem(r.property_name))
            self.table.setItem(row, 2, QTableWidgetItem(r.operator))
            self.table.setItem(row, 3, QTableWidgetItem(str(r.value)))
            self.table.setItem(row, 4, QTableWidgetItem(r.logic))

    def _on_add_row(self):
        row = self.table.rowCount()
        self.table.insertRow(row)
        self.table.setItem(row, 0, QTableWidgetItem("Part"))
        self.table.setItem(row, 1, QTableWidgetItem("Profile"))
        self.table.setItem(row, 2, QTableWidgetItem("Equals"))
        self.table.setItem(row, 3, QTableWidgetItem(""))
        self.table.setItem(row, 4, QTableWidgetItem("AND"))

    def _on_remove_row(self):
        cur = self.table.currentRow()
        if cur >= 0:
            self.table.removeRow(cur)

    def _on_clear(self):
        self.table.setRowCount(0)

    def _save_table_data(self) -> List[FilterRule]:
        new_rules = []
        for row in range(self.table.rowCount()):
            cat = self.table.item(row, 0).text() if self.table.item(row, 0) else "Part"
            prop = self.table.item(row, 1).text() if self.table.item(row, 1) else "Name"
            op = self.table.item(row, 2).text() if self.table.item(row, 2) else "Equals"
            val = self.table.item(row, 3).text() if self.table.item(row, 3) else ""
            log = self.table.item(row, 4).text() if self.table.item(row, 4) else "AND"
            new_rules.append(FilterRule(category=cat, property_name=prop, operator=op, value=val, logic=log))
        self.rules = new_rules
        return self.rules

    def accept(self):
        self._save_table_data()
        super().accept()
