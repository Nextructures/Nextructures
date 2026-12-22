"""
gui/dialogs/model_search_dialog.py

Tekla Structures 2022-grade Model Quick Find & Search Dialog (Ctrl+F).
Provides real-time interactive search across model objects by:
- Part mark / pos (e.g. B/1, C/2, PL1)
- Assembly mark (e.g. A1, C1, B2)
- Object ID (integer ID)
- Profile name (e.g. W14X90, UB457x191x67, PL20*300)
- Material (e.g. A992, S355JR, C30/37)
- Phase number / name
- Object type / category
- Name / comment
"""

from __future__ import annotations
import os
from typing import Optional, Dict, Any, List

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QTableWidget, QTableWidgetItem, QHeaderView,
    QComboBox, QAbstractItemView
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QFont, QKeyEvent


class ModelSearchDialog(QDialog):
    """Tekla Structures Model Quick Find Dialog (Ctrl+F)."""

    object_selected = Signal(int)       # Emits object ID when single selected/zoomed
    objects_selected = Signal(list)     # Emits list of IDs for multi-select
    zoom_requested = Signal(int)        # Emits object ID to center camera on

    def __init__(self, scene_objects: Optional[List[Dict[str, Any]]] = None,
                 parent=None) -> None:
        super().__init__(parent)
        self.scene_objects = scene_objects or []
        self.filtered_objects: List[Dict[str, Any]] = []

        self.setWindowTitle("Find in Model -- Ctrl+F")
        self.resize(780, 520)

        self._setup_dark_theme()
        self._init_ui()
        self._populate_results()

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
            QLineEdit, QComboBox {
                background-color: #1e293b;
                border: 1px solid #334155;
                border-radius: 4px;
                color: #f8fafc;
                padding: 6px 10px;
                font-size: 13px;
            }
            QLineEdit:focus, QComboBox:focus {
                border-color: #38bdf8;
            }
            QTableWidget {
                background-color: #1e293b;
                border: 1px solid #334155;
                gridline-color: #334155;
                color: #f1f5f9;
                selection-background-color: #0284c7;
                selection-color: #ffffff;
                font-size: 12px;
            }
            QHeaderView::section {
                background-color: #0f172a;
                color: #94a3b8;
                padding: 5px;
                border: 1px solid #334155;
                font-weight: bold;
                font-size: 11px;
            }
            QPushButton {
                background-color: #1e293b;
                border: 1px solid #334155;
                border-radius: 4px;
                color: #e2e8f0;
                padding: 6px 14px;
                font-weight: 500;
                font-size: 12px;
            }
            QPushButton:hover {
                background-color: #334155;
                border-color: #475569;
            }
            QPushButton#primaryBtn {
                background-color: #0284c7;
                border-color: #0369a1;
                color: #ffffff;
            }
            QPushButton#primaryBtn:hover {
                background-color: #0369a1;
            }
        """)

    def _init_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        layout.setContentsMargins(14, 14, 14, 14)

        # Header bar: Search input + Category filter
        top_bar = QHBoxLayout()
        top_bar.setSpacing(10)

        lbl_search = QLabel("Find:")
        lbl_search.setFont(QFont("Segoe UI", 10, QFont.Bold))
        top_bar.addWidget(lbl_search)

        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("Search mark, assembly, profile, material, phase, ID...")
        self.search_edit.textChanged.connect(self._on_search_changed)
        top_bar.addWidget(self.search_edit, stretch=3)

        lbl_type = QLabel("Type:")
        top_bar.addWidget(lbl_type)

        self.category_combo = QComboBox()
        self.category_combo.addItems([
            "All Objects",
            "Steel Parts",
            "Concrete Parts",
            "Bolts",
            "Welds",
            "Rebar",
            "Components / Macros",
            "Plates"
        ])
        self.category_combo.currentIndexChanged.connect(self._on_search_changed)
        top_bar.addWidget(self.category_combo, stretch=1)

        layout.addLayout(top_bar)

        # Count & Status label
        self.status_label = QLabel("0 objects found")
        self.status_label.setStyleSheet("color: #38bdf8; font-size: 11px; font-weight: 500;")
        layout.addWidget(self.status_label)

        # Results Table
        self.table = QTableWidget()
        self.table.setColumnCount(8)
        self.table.setHorizontalHeaderLabels([
            "ID", "Mark", "Assembly", "Type", "Profile", "Material", "Phase", "Name"
        ])
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(5, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(6, QHeaderView.ResizeToContents)
        self.table.itemDoubleClicked.connect(self._on_item_double_clicked)
        layout.addWidget(self.table)

        # Bottom Action Bar
        bottom_bar = QHBoxLayout()
        bottom_bar.setSpacing(10)

        self.btn_zoom = QPushButton("Zoom & Select")
        self.btn_zoom.setObjectName("primaryBtn")
        self.btn_zoom.setToolTip("Zoom camera to selected object and select it in viewport (Enter)")
        self.btn_zoom.clicked.connect(self._on_zoom_clicked)
        bottom_bar.addWidget(self.btn_zoom)

        self.btn_select_all = QPushButton("Select All Matches")
        self.btn_select_all.setToolTip("Select all currently filtered objects in the 3D model")
        self.btn_select_all.clicked.connect(self._on_select_all_clicked)
        bottom_bar.addWidget(self.btn_select_all)

        self.btn_clear = QPushButton("Clear")
        self.btn_clear.clicked.connect(self._on_clear_clicked)
        bottom_bar.addWidget(self.btn_clear)

        bottom_bar.addStretch()

        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.accept)
        bottom_bar.addWidget(self.btn_close)

        layout.addLayout(bottom_bar)

    def set_scene_objects(self, scene_objects: List[Dict[str, Any]]) -> None:
        """Update scene objects and refresh the search results."""
        self.scene_objects = scene_objects or []
        self._populate_results()

    def _matches_category(self, obj: Dict[str, Any], category: str) -> bool:
        if category == "All Objects":
            return True
        otype = str(obj.get("type", "")).upper()
        name = str(obj.get("name", "")).upper()
        mat = str(obj.get("material", "")).upper()

        if category == "Steel Parts":
            return otype in ("BEAM", "COLUMN", "PLATE", "CONTOUR_PLATE", "POLYBEAM") and "CONCRETE" not in mat
        elif category == "Concrete Parts":
            return otype in ("CONCRETE_COLUMN", "CONCRETE_BEAM", "SLAB", "PAD_FOOTING", "STRIP_FOOTING") or "CONCRETE" in mat or "C30" in mat or "C25" in mat
        elif category == "Bolts":
            return otype in ("BOLT_GROUP", "BOLT") or "BOLT" in otype
        elif category == "Welds":
            return otype in ("WELD", "WELD_SEAM") or "WELD" in otype
        elif category == "Rebar":
            return otype in ("REBAR_GROUP", "SINGLE_REBAR", "REBAR") or "REBAR" in otype
        elif category == "Components / Macros":
            return otype in ("COMPONENT", "COMPONENT_SYMBOL", "CONNECTION", "MACRO") or "COMPONENT" in otype
        elif category == "Plates":
            return "PLATE" in otype or "PL" in str(obj.get("profile", "")).upper()
        return True

    def _matches_query(self, obj: Dict[str, Any], query: str) -> bool:
        if not query:
            return True
        tokens = query.lower().split()
        
        # Build searchable string representation
        oid = str(obj.get("id", ""))
        mark = str(obj.get("part_mark", obj.get("pos", ""))).lower()
        asmb = str(obj.get("assembly_mark", obj.get("assembly_pos", ""))).lower()
        otype = str(obj.get("type", "")).lower()
        prof = str(obj.get("profile", "")).lower()
        mat = str(obj.get("material", "")).lower()
        phase = str(obj.get("phase", "")).lower()
        name = str(obj.get("name", "")).lower()
        comment = str(obj.get("comment", "")).lower()

        search_blob = f"{oid} {mark} {asmb} {otype} {prof} {mat} {phase} {name} {comment}"

        for tok in tokens:
            if tok not in search_blob:
                return False
        return True

    def _populate_results(self) -> None:
        query = self.search_edit.text().strip()
        category = self.category_combo.currentText()

        self.filtered_objects = [
            obj for obj in self.scene_objects
            if self._matches_category(obj, category) and self._matches_query(obj, query)
        ]

        self.table.setRowCount(len(self.filtered_objects))
        for row, obj in enumerate(self.filtered_objects):
            oid = str(obj.get("id", row + 1))
            mark = str(obj.get("part_mark", obj.get("pos", "-")))
            asmb = str(obj.get("assembly_mark", obj.get("assembly_pos", "-")))
            otype = str(obj.get("type", "-"))
            prof = str(obj.get("profile", "-"))
            mat = str(obj.get("material", "-"))
            phase = str(obj.get("phase", "1"))
            name = str(obj.get("name", "-"))

            items = [oid, mark, asmb, otype, prof, mat, phase, name]
            for col, text in enumerate(items):
                item = QTableWidgetItem(text)
                if col in (0, 1, 2, 6):
                    item.setTextAlignment(Qt.AlignCenter)
                self.table.setItem(row, col, item)

        self.status_label.setText(f"{len(self.filtered_objects)} of {len(self.scene_objects)} objects found")
        if self.filtered_objects:
            self.table.selectRow(0)

    def _on_search_changed(self) -> None:
        self._populate_results()

    def _on_clear_clicked(self) -> None:
        self.search_edit.clear()
        self.category_combo.setCurrentIndex(0)
        self.search_edit.setFocus()

    def _get_selected_object_id(self) -> Optional[int]:
        selected_rows = self.table.selectionModel().selectedRows()
        if not selected_rows:
            return None
        row = selected_rows[0].row()
        if 0 <= row < len(self.filtered_objects):
            try:
                return int(self.filtered_objects[row].get("id", 0))
            except (ValueError, TypeError):
                return None
        return None

    def _on_zoom_clicked(self) -> None:
        obj_id = self._get_selected_object_id()
        if obj_id is not None:
            self.zoom_requested.emit(obj_id)
            self.object_selected.emit(obj_id)
            self.accept()

    def _on_select_all_clicked(self) -> None:
        ids = []
        for obj in self.filtered_objects:
            try:
                ids.append(int(obj.get("id", 0)))
            except (ValueError, TypeError):
                pass
        if ids:
            self.objects_selected.emit(ids)

    def _on_item_double_clicked(self, item: QTableWidgetItem) -> None:
        self._on_zoom_clicked()

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.key() in (Qt.Key_Return, Qt.Key_Enter):
            self._on_zoom_clicked()
        elif event.key() == Qt.Key_Escape:
            self.reject()
        else:
            super().keyPressEvent(event)
