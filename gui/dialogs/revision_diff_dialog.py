"""
gui/dialogs/revision_diff_dialog.py

Tekla Structures 3D Model Revision Comparison & Deviation Visualizer Dialog.
Lists Added, Deleted, and Modified structural elements between baseline and current revisions,
shows exact 3D displacement vectors (dx, dy, dz), and exports BCF issues.
"""

from __future__ import annotations
import os
import json
from typing import Optional, Dict, Any, List
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QComboBox,
    QTableWidget, QTableWidgetItem, QHeaderView, QGroupBox, QLineEdit,
    QFileDialog, QMessageBox
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QFont

from core.revision_comparator import (
    RevisionDiffStatus, RevisionItemDiff, RevisionComparisonResult, RevisionComparator
)


class RevisionDiffDialog(QDialog):
    """Tekla Structures Modal Dialog for 3D Model Revision Comparison & Deviation Analyzer."""

    isolate_element_requested = Signal(str)

    def __init__(
        self,
        diff_result: RevisionComparisonResult,
        parent: Optional[Any] = None
    ):
        super().__init__(parent)
        self.setWindowTitle("3D Model Revision Comparison & Deviation Visualizer (Ctrl+Alt+V)")
        self.resize(920, 600)
        self.setStyleSheet("""
            QDialog {
                background-color: #0f172a;
                color: #f8fafc;
                font-family: 'Segoe UI', sans-serif;
            }
            QGroupBox {
                border: 1px solid #334155;
                border-radius: 6px;
                margin-top: 8px;
                padding-top: 12px;
                font-weight: bold;
                color: #38bdf8;
            }
            QLabel {
                color: #cbd5e1;
                font-size: 11px;
            }
            QLineEdit, QComboBox {
                background-color: #1e293b;
                color: #ffffff;
                border: 1px solid #475569;
                border-radius: 4px;
                padding: 5px;
                font-size: 11px;
            }
            QTableWidget {
                background-color: #1e293b;
                color: #f8fafc;
                gridline-color: #334155;
                border: 1px solid #334155;
                border-radius: 4px;
                font-size: 11px;
            }
            QHeaderView::section {
                background-color: #0f172a;
                color: #94a3b8;
                border: 1px solid #334155;
                padding: 4px;
                font-weight: bold;
                font-size: 11px;
            }
            QPushButton {
                background-color: #0284c7;
                color: #ffffff;
                border: none;
                border-radius: 4px;
                padding: 6px 14px;
                font-weight: bold;
                font-size: 11px;
            }
            QPushButton:hover {
                background-color: #0369a1;
            }
        """)

        self.diff_result = diff_result
        self.active_filter: str = "ALL"
        self._setup_ui()
        self._populate_table()

    def _setup_ui(self) -> None:
        main_layout = QVBoxLayout(self)

        # 1. Summary Cards Row
        cards_layout = QHBoxLayout()

        def _make_card(title: str, val: int, bg_col: str, fg_col: str) -> QLabel:
            lbl = QLabel(f"<b>{title}</b><br><span style='font-size:16px;'>{val}</span>")
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lbl.setStyleSheet(f"""
                background-color: {bg_col};
                color: {fg_col};
                border-radius: 6px;
                padding: 8px 16px;
                font-size: 11px;
            """)
            return lbl

        cards_layout.addWidget(_make_card("TOTAL ELEMENTS", self.diff_result.total_elements_compared, "#1e293b", "#38bdf8"))
        cards_layout.addWidget(_make_card("ADDED (+)", self.diff_result.num_added, "#064e3b", "#34d399"))
        cards_layout.addWidget(_make_card("DELETED (-)", self.diff_result.num_deleted, "#7f1d1d", "#f87171"))
        cards_layout.addWidget(_make_card("MODIFIED (~)", self.diff_result.num_modified, "#78350f", "#fbbf24"))
        cards_layout.addWidget(_make_card("UNCHANGED", self.diff_result.num_unchanged, "#1e293b", "#94a3b8"))

        main_layout.addLayout(cards_layout)

        # 2. Filter & Search Controls
        filter_bar = QHBoxLayout()

        btn_all = QPushButton("All", self)
        btn_all.clicked.connect(lambda: self._set_filter("ALL"))
        filter_bar.addWidget(btn_all)

        btn_add = QPushButton("Added", self)
        btn_add.setStyleSheet("background-color: #065f46;")
        btn_add.clicked.connect(lambda: self._set_filter("ADDED"))
        filter_bar.addWidget(btn_add)

        btn_del = QPushButton("Deleted", self)
        btn_del.setStyleSheet("background-color: #991b1b;")
        btn_del.clicked.connect(lambda: self._set_filter("DELETED"))
        filter_bar.addWidget(btn_del)

        btn_mod = QPushButton("Modified", self)
        btn_mod.setStyleSheet("background-color: #b45309;")
        btn_mod.clicked.connect(lambda: self._set_filter("MODIFIED"))
        filter_bar.addWidget(btn_mod)

        filter_bar.addSpacing(15)
        filter_bar.addWidget(QLabel("Search:"))
        self.edit_search = QLineEdit(self)
        self.edit_search.setPlaceholderText("Filter by element ID or name...")
        self.edit_search.textChanged.connect(self._populate_table)
        filter_bar.addWidget(self.edit_search)

        main_layout.addLayout(filter_bar)

        # 3. Discrepancy Table
        self.table = QTableWidget(self)
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels([
            "Status", "Element ID", "Name", "Type", "Displacement (mm)", "Deviation Description"
        ])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(5, QHeaderView.ResizeMode.Stretch)
        self.table.itemDoubleClicked.connect(self._on_table_double_clicked)
        main_layout.addWidget(self.table)

        # 4. Bottom Action Bar
        bottom_bar = QHBoxLayout()

        btn_bcf = QPushButton("Export BCF Topics (.json)", self)
        btn_bcf.setStyleSheet("background-color: #334155;")
        btn_bcf.clicked.connect(self._on_export_bcf)
        bottom_bar.addWidget(btn_bcf)

        bottom_bar.addStretch()

        btn_close = QPushButton("Close", self)
        btn_close.setStyleSheet("background-color: #475569;")
        btn_close.clicked.connect(self.accept)
        bottom_bar.addWidget(btn_close)

        main_layout.addLayout(bottom_bar)

    def _set_filter(self, flt: str) -> None:
        self.active_filter = flt
        self._populate_table()

    def _populate_table(self) -> None:
        query = self.edit_search.text().strip().lower()
        items = self.diff_result.items

        filtered: List[RevisionItemDiff] = []
        for it in items:
            if self.active_filter != "ALL" and it.status.value != self.active_filter:
                continue
            if query and (query not in it.element_id.lower() and query not in it.name.lower()):
                continue
            filtered.append(it)

        self.table.setRowCount(len(filtered))
        for row, it in enumerate(filtered):
            # Status item with color badge
            item_status = QTableWidgetItem(it.status.value)
            item_status.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            if it.status == RevisionDiffStatus.ADDED:
                item_status.setForeground(QColor("#34d399"))
            elif it.status == RevisionDiffStatus.DELETED:
                item_status.setForeground(QColor("#f87171"))
            elif it.status == RevisionDiffStatus.MODIFIED:
                item_status.setForeground(QColor("#fbbf24"))
            else:
                item_status.setForeground(QColor("#94a3b8"))

            item_id = QTableWidgetItem(it.element_id)
            item_name = QTableWidgetItem(it.name)
            item_type = QTableWidgetItem(it.element_type)
            disp_str = f"{it.displacement_mm:.1f}" if it.displacement_mm > 0 else "-"
            item_disp = QTableWidgetItem(disp_str)
            item_disp.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            item_desc = QTableWidgetItem(it.deviation_summary)

            self.table.setItem(row, 0, item_status)
            self.table.setItem(row, 1, item_id)
            self.table.setItem(row, 2, item_name)
            self.table.setItem(row, 3, item_type)
            self.table.setItem(row, 4, item_disp)
            self.table.setItem(row, 5, item_desc)

    def _on_table_double_clicked(self, item: QTableWidgetItem) -> None:
        row = item.row()
        eid_item = self.table.item(row, 1)
        if eid_item:
            eid = eid_item.text()
            self.isolate_element_requested.emit(eid)

    def _on_export_bcf(self) -> None:
        topics = self.diff_result.bcf_topics
        if not topics:
            QMessageBox.information(self, "BCF Export", "No discrepancy topics to export.")
            return

        path, _ = QFileDialog.getSaveFileName(self, "Export BCF Topics", "Revision_Diff_BCF.json", "JSON Files (*.json)")
        if path:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(topics, f, indent=2)
            QMessageBox.information(self, "BCF Export", f"Exported {len(topics)} BCF topics to:\n{path}")
