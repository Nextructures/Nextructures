"""
gui/dialogs/selection_filter_dialog.py

Tekla Structures Object Group Selection Filter Dialog (Ctrl+G Parity).
Allows the user to define multi-row selection rules with wildcards.
"""

from typing import Optional, List
from PySide6.QtWidgets import (
    QDialog, QWidget, QVBoxLayout, QHBoxLayout, QTableWidget,
    QTableWidgetItem, QPushButton, QComboBox, QLineEdit, QCheckBox,
    QHeaderView, QLabel, QDialogButtonBox
)
from PySide6.QtCore import Qt
from core.selection_filter import SelectionFilter, SelectionFilterRule


class SelectionFilterDialog(QDialog):
    """
    Dialog for configuring selection filters matching Tekla 'Object Group - Selection Filter' (Ctrl+G).
    """

    CATEGORIES = ["Part", "Bolt", "Weld", "Assembly", "Component"]
    PROPERTIES = ["Profile", "Material", "Class", "Phase", "Name", "Type"]
    CONDITIONS = ["Equals", "Does Not Equal", "Contains", "Starts With"]

    def __init__(self, current_filter: Optional[SelectionFilter] = None, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Object Group - Selection Filter (Ctrl+G)")
        self.resize(560, 360)
        self.setMinimumSize(480, 280)

        self._filter = current_filter or SelectionFilter.standard_filter()

        self._create_ui()
        self._apply_stylesheet()
        self._load_filter(self._filter)

    def _create_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(10)

        # Top bar: Presets & Filter Name
        top_layout = QHBoxLayout()
        top_layout.setSpacing(8)

        lbl_preset = QLabel("Preset Filter:")
        lbl_preset.setStyleSheet("color: #38bdf8; font-weight: bold;")
        top_layout.addWidget(lbl_preset)

        self.cb_presets = QComboBox()
        self.cb_presets.addItems(["Standard (All)", "Columns Only", "Beams Only", "Plates Only"])
        self.cb_presets.currentIndexChanged.connect(self._on_preset_selected)
        top_layout.addWidget(self.cb_presets)

        top_layout.addStretch()

        self.btn_add_row = QPushButton("+ Add Rule")
        self.btn_add_row.clicked.connect(self._add_empty_row)
        top_layout.addWidget(self.btn_add_row)

        self.btn_del_row = QPushButton("- Delete Rule")
        self.btn_del_row.clicked.connect(self._delete_selected_row)
        top_layout.addWidget(self.btn_del_row)

        layout.addLayout(top_layout)

        # Table of rules
        self.table = QTableWidget()
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels(["Active", "Category", "Property", "Condition", "Value (Wildcard *)"])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.Stretch)
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        layout.addWidget(self.table)

        # Hint
        lbl_hint = QLabel("Wildcards: * matches any string (e.g. HEA*, W14*, S355*). Multiple rows combine with AND.")
        lbl_hint.setStyleSheet("color: #94a3b8; font-size: 11px; font-style: italic;")
        layout.addWidget(lbl_hint)

        # Dialog buttons
        btn_box = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        btn_box.accepted.connect(self.accept)
        btn_box.rejected.connect(self.reject)
        layout.addWidget(btn_box)

    def _apply_stylesheet(self) -> None:
        self.setStyleSheet("""
            QDialog {
                background-color: #1e1e2e;
                color: #e2e8f0;
                font-family: 'Segoe UI', sans-serif;
            }
            QTableWidget {
                background-color: #242438;
                color: #f8fafc;
                border: 1px solid #3e3e52;
                border-radius: 6px;
                gridline-color: #3e3e52;
            }
            QHeaderView::section {
                background-color: #1e1e2e;
                color: #94a3b8;
                padding: 6px;
                font-weight: bold;
                border: 1px solid #3e3e52;
            }
            QComboBox, QLineEdit {
                background-color: #2a2a3e;
                color: #f8fafc;
                border: 1px solid #3e3e52;
                border-radius: 4px;
                padding: 4px 6px;
                font-size: 11px;
            }
            QPushButton {
                background-color: #2a2a3e;
                color: #e2e8f0;
                border: 1px solid #3e3e52;
                border-radius: 4px;
                padding: 5px 12px;
                font-weight: 600;
                font-size: 11px;
            }
            QPushButton:hover {
                background-color: #0284c7;
                color: #ffffff;
            }
        """)

    def _load_filter(self, flt: SelectionFilter) -> None:
        self.table.setRowCount(0)
        for rule in flt.rules:
            self._add_rule_row(rule)

    def _add_rule_row(self, rule: SelectionFilterRule) -> None:
        row = self.table.rowCount()
        self.table.insertRow(row)

        chk = QCheckBox()
        chk.setChecked(rule.enabled)
        chk_widget = QWidget()
        chk_layout = QHBoxLayout(chk_widget)
        chk_layout.setContentsMargins(4, 0, 4, 0)
        chk_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        chk_layout.addWidget(chk)
        self.table.setCellWidget(row, 0, chk_widget)

        cb_cat = QComboBox()
        cb_cat.addItems(self.CATEGORIES)
        cb_cat.setCurrentText(rule.category)
        self.table.setCellWidget(row, 1, cb_cat)

        cb_prop = QComboBox()
        cb_prop.addItems(self.PROPERTIES)
        cb_prop.setCurrentText(rule.prop)
        self.table.setCellWidget(row, 2, cb_prop)

        cb_cond = QComboBox()
        cb_cond.addItems(self.CONDITIONS)
        cb_cond.setCurrentText(rule.condition)
        self.table.setCellWidget(row, 3, cb_cond)

        le_val = QLineEdit()
        le_val.setText(rule.value)
        self.table.setCellWidget(row, 4, le_val)

    def _add_empty_row(self) -> None:
        self._add_rule_row(SelectionFilterRule("Part", "Profile", "Equals", "*", enabled=True))

    def _delete_selected_row(self) -> None:
        row = self.table.currentRow()
        if row >= 0:
            self.table.removeRow(row)

    def _on_preset_selected(self, idx: int) -> None:
        presets = [
            SelectionFilter.standard_filter(),
            SelectionFilter.columns_only(),
            SelectionFilter.beams_only(),
            SelectionFilter.plates_only(),
        ]
        if 0 <= idx < len(presets):
            self._load_filter(presets[idx])

    def get_filter(self) -> SelectionFilter:
        rules = []
        for row in range(self.table.rowCount()):
            chk_widget = self.table.cellWidget(row, 0)
            chk = chk_widget.findChild(QCheckBox) if chk_widget else None
            enabled = chk.isChecked() if chk else True

            cat_widget = self.table.cellWidget(row, 1)
            cat = cat_widget.currentText() if isinstance(cat_widget, QComboBox) else "Part"

            prop_widget = self.table.cellWidget(row, 2)
            prop = prop_widget.currentText() if isinstance(prop_widget, QComboBox) else "Profile"

            cond_widget = self.table.cellWidget(row, 3)
            cond = cond_widget.currentText() if isinstance(cond_widget, QComboBox) else "Equals"

            val_widget = self.table.cellWidget(row, 4)
            val = val_widget.text().strip() if isinstance(val_widget, QLineEdit) else "*"

            rules.append(SelectionFilterRule(cat, prop, cond, val, enabled))

        name = self.cb_presets.currentText()
        return SelectionFilter(name, rules)
