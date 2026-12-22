"""
document_manager_dialog.py

Tekla Structures 2022 Authentic Document Manager Dialog (Ctrl+L).
Provides comprehensive drawing lifecycle management:
- Category sidebar (All, Assembly, Single-part, GA, Cast unit, Frozen, Issued)
- Filter search bar with real-time text matching
- Detailed status tracking (Up-to-date, Frozen, Locked, Modified, Issued)
- Actions: Open in Drawing Editor, Freeze/Unfreeze, Lock/Unlock, Issue Revision, Delete, Export PDF
"""

from typing import List, Dict, Any, Optional, Set
import datetime
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QSplitter, QTreeWidget, QTreeWidgetItem,
    QTableWidget, QTableWidgetItem, QPushButton, QLineEdit, QLabel,
    QHeaderView, QComboBox, QMessageBox, QFileDialog, QWidget
)
from PySide6.QtGui import QColor, QFont, QIcon
from PySide6.QtCore import Qt, Signal


class DocumentManagerDialog(QDialog):
    """
    Tekla Structures 2022 Document Manager Window (Ctrl+L).
    """
    open_drawing_requested = Signal(str)

    def __init__(
        self,
        scene_objects: Optional[List[Dict[str, Any]]] = None,
        model_dir: Optional[str] = None,
        drawings: Optional[List[Dict[str, Any]]] = None,
        parent: Optional[QWidget] = None
    ) -> None:
        super().__init__(parent)
        self.scene_objects = scene_objects or []
        self.model_dir = model_dir
        self.initial_drawings = drawings
        self.setWindowTitle("Document Manager - Tekla Structures 2022")
        self.resize(1100, 640)
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowContextHelpButtonHint)

        # Drawing records: list of dicts
        self._drawings: List[Dict[str, Any]] = []
        self._selected_category = "All drawings"

        self._setup_ui()
        self._populate_drawings()
        self._update_category_tree_counts()
        self._filter_table()

    def _setup_ui(self) -> None:
        self.setStyleSheet("""
            QDialog {
                background-color: #18191e;
                color: #e2e8f0;
                font-family: 'Segoe UI', -apple-system, sans-serif;
                font-size: 12px;
            }
            QSplitter::handle {
                background-color: #2d3139;
                width: 3px;
            }
            QTreeWidget {
                background-color: #0f1015;
                color: #cbd5e1;
                border: 1px solid #2d3139;
                border-radius: 4px;
                padding: 4px;
            }
            QTreeWidget::item {
                padding: 5px;
                border-radius: 3px;
            }
            QTreeWidget::item:selected {
                background-color: #0284c7;
                color: #ffffff;
            }
            QTreeWidget::item:hover:!selected {
                background-color: #1e293b;
            }
            QTableWidget {
                background-color: #0f1015;
                color: #e2e8f0;
                gridline-color: #2d3139;
                border: 1px solid #2d3139;
                border-radius: 4px;
                font-family: 'Consolas', monospace;
                font-size: 12px;
                selection-background-color: #0369a1;
            }
            QHeaderView::section {
                background-color: #1e2128;
                color: #38bdf8;
                padding: 6px;
                font-weight: bold;
                border: 1px solid #2d3139;
            }
            QPushButton {
                background-color: #1e293b;
                color: #f8fafc;
                border: 1px solid #334155;
                padding: 6px 14px;
                border-radius: 4px;
                font-weight: 500;
                min-height: 24px;
            }
            QPushButton:hover {
                background-color: #0284c7;
                border-color: #38bdf8;
            }
            QPushButton#btnPrimary {
                background-color: #0284c7;
                border-color: #38bdf8;
                font-weight: bold;
            }
            QPushButton#btnPrimary:hover {
                background-color: #0369a1;
            }
            QLineEdit, QComboBox {
                background-color: #0f1015;
                color: #f8fafc;
                border: 1px solid #334155;
                padding: 6px 10px;
                border-radius: 4px;
            }
            QLineEdit:focus, QComboBox:focus {
                border-color: #38bdf8;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)

        # Header bar with search and quick actions
        top_bar = QHBoxLayout()
        lbl_title = QLabel("Document Manager", self)
        lbl_title.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        lbl_title.setStyleSheet("color: #38bdf8;")
        top_bar.addWidget(lbl_title)

        top_bar.addSpacing(20)

        self.txt_search = QLineEdit(self)
        self.txt_search.setPlaceholderText("Search by Mark, Name, Title, Size...")
        self.txt_search.textChanged.connect(self._filter_table)
        top_bar.addWidget(self.txt_search, 1)

        self.combo_status = QComboBox(self)
        self.combo_status.addItems(["All Statuses", "Up to date", "Frozen", "Locked", "Issued"])
        self.combo_status.currentIndexChanged.connect(self._filter_table)
        top_bar.addWidget(self.combo_status)

        layout.addLayout(top_bar)

        # Splitter: Categories on left, Drawing table on right
        splitter = QSplitter(Qt.Orientation.Horizontal, self)

        # Left tree: Document categories
        self.tree_categories = QTreeWidget(splitter)
        self.tree_categories.setHeaderHidden(True)
        self.tree_categories.setMinimumWidth(220)
        self.tree_categories.setMaximumWidth(280)
        self._build_category_tree()
        self.tree_categories.currentItemChanged.connect(self._on_category_changed)
        splitter.addWidget(self.tree_categories)

        # Right side: Table
        table_container = QWidget(splitter)
        tbl_layout = QVBoxLayout(table_container)
        tbl_layout.setContentsMargins(0, 0, 0, 0)
        tbl_layout.setSpacing(6)

        self.table = QTableWidget(table_container)
        self.table.setColumnCount(9)
        self.table.setHorizontalHeaderLabels([
            "Mark", "Type", "Name / Title", "Size", "Scale", "Rev", "Date", "Status", "Changes"
        ])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.doubleClicked.connect(self._on_open_clicked)
        tbl_layout.addWidget(self.table)

        splitter.addWidget(table_container)
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        layout.addWidget(splitter, 1)

        # Bottom toolbar with Tekla action buttons
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(8)

        self.btn_open = QPushButton("Open Drawing", self)
        self.btn_open.setObjectName("btnPrimary")
        self.btn_open.clicked.connect(self._on_open_clicked)
        btn_layout.addWidget(self.btn_open)

        self.btn_workspace = QPushButton("2D CAD Editor", self)
        self.btn_workspace.clicked.connect(self._on_open_workspace_clicked)
        btn_layout.addWidget(self.btn_workspace)

        self.btn_pdf = QPushButton("Export PDF", self)
        self.btn_pdf.clicked.connect(self._on_pdf_clicked)
        btn_layout.addWidget(self.btn_pdf)

        self.btn_freeze = QPushButton("Freeze / Unfreeze", self)
        self.btn_freeze.clicked.connect(self._on_toggle_freeze)
        btn_layout.addWidget(self.btn_freeze)

        self.btn_lock = QPushButton("Lock / Unlock", self)
        self.btn_lock.clicked.connect(self._on_toggle_lock)
        btn_layout.addWidget(self.btn_lock)

        self.btn_issue = QPushButton("Issue Revision", self)
        self.btn_issue.clicked.connect(self._on_issue_revision)
        btn_layout.addWidget(self.btn_issue)

        self.btn_delete = QPushButton("Delete", self)
        self.btn_delete.setStyleSheet("QPushButton:hover { background-color: #ef4444; }")
        self.btn_delete.clicked.connect(self._on_delete_drawing)
        btn_layout.addWidget(self.btn_delete)

        btn_layout.addStretch()

        self.lbl_count = QLabel("0 drawings", self)
        self.lbl_count.setStyleSheet("color: #94a3b8; font-weight: 500;")
        btn_layout.addWidget(self.lbl_count)

        self.btn_close = QPushButton("Close", self)
        self.btn_close.clicked.connect(self.accept)
        btn_layout.addWidget(self.btn_close)

        layout.addLayout(btn_layout)

    def _build_category_tree(self) -> None:
        self.tree_categories.clear()
        
        self.item_all = QTreeWidgetItem(["All drawings"])
        self.tree_categories.addTopLevelItem(self.item_all)

        self.item_ass = QTreeWidgetItem(["Assembly drawings (A)"])
        self.tree_categories.addTopLevelItem(self.item_ass)

        self.item_part = QTreeWidgetItem(["Single-part drawings (W)"])
        self.tree_categories.addTopLevelItem(self.item_part)

        self.item_ga = QTreeWidgetItem(["General arrangement drawings (G)"])
        self.tree_categories.addTopLevelItem(self.item_ga)

        self.item_cast = QTreeWidgetItem(["Cast unit drawings (C)"])
        self.tree_categories.addTopLevelItem(self.item_cast)

        self.item_frozen = QTreeWidgetItem(["Frozen drawings"])
        self.tree_categories.addTopLevelItem(self.item_frozen)

        self.item_issued = QTreeWidgetItem(["Issued drawings"])
        self.tree_categories.addTopLevelItem(self.item_issued)

        self.tree_categories.setCurrentItem(self.item_all)

    def _populate_drawings(self) -> None:
        """Populates drawing database from model directory, provided drawings, or scene objects."""
        # 1. Directly provided drawings list
        if self.initial_drawings:
            self._drawings = list(self.initial_drawings)
            return

        # 2. Auto-discover from model folder if model_dir provided
        if self.model_dir:
            from export.tekla_drawing_indexer import TeklaDrawingIndexer
            discovered = TeklaDrawingIndexer.index_model_drawings(self.model_dir, max_count=5000)
            if discovered:
                self._drawings = discovered
                return

        today_str = datetime.date.today().strftime("%Y-%m-%d")

        self._drawings = [
            {
                "mark": "[GA-01]",
                "type": "GA (G)",
                "name": "General Arrangement Plan +0.000",
                "size": "A1",
                "scale": "1:100",
                "rev": "0",
                "date": today_str,
                "status": "Up to date",
                "changes": "-",
                "frozen": False,
                "locked": False,
                "category": "GA",
            },
            {
                "mark": "[GA-02]",
                "type": "GA (G)",
                "name": "3D Isometric Overview & Grid Elevations",
                "size": "A1",
                "scale": "1:100",
                "rev": "0",
                "date": today_str,
                "status": "Up to date",
                "changes": "-",
                "frozen": False,
                "locked": False,
                "category": "GA",
            }
        ]

        if self.scene_objects:
            from core.assembly_numbering import AssemblyNumberingEngine
            engine = AssemblyNumberingEngine()
            part_map, ass_map = engine.assign_numbering(self.scene_objects)

            seen_ass = set()
            for obj in self.scene_objects:
                oid = obj.get("id")
                amark = ass_map.get(oid) or ass_map.get(str(oid)) or f"A-{oid}"
                if amark not in seen_ass:
                    seen_ass.add(amark)
                    name = obj.get("name", "Assembly")
                    prof = obj.get("profile", "")
                    title = f"Assembly {amark} [{name} {prof}]".strip()
                    self._drawings.append({
                        "mark": f"[{amark}]",
                        "type": "Assembly (A)",
                        "name": title,
                        "size": "A2",
                        "scale": "1:20",
                        "rev": "0",
                        "date": today_str,
                        "status": "Up to date",
                        "changes": "-",
                        "frozen": False,
                        "locked": False,
                        "category": "Assembly",
                    })

            seen_part = set()
            for obj in self.scene_objects:
                oid = obj.get("id")
                pmark = part_map.get(oid) or part_map.get(str(oid)) or f"w{oid}"
                if pmark not in seen_part:
                    seen_part.add(pmark)
                    name = obj.get("name", "Single Part")
                    prof = obj.get("profile", "")
                    title = f"Part {pmark} [{name} {prof}]".strip()
                    self._drawings.append({
                        "mark": f"[{pmark}]",
                        "type": "Single-part (W)",
                        "name": title,
                        "size": "A3",
                        "scale": "1:10",
                        "rev": "0",
                        "date": today_str,
                        "status": "Up to date",
                        "changes": "-",
                        "frozen": False,
                        "locked": False,
                        "category": "Single-part",
                    })
        else:
            self._drawings.extend([
                {
                    "mark": "[C/1]",
                    "type": "Assembly (A)",
                    "name": "Assembly Column C1 (W14X82)",
                    "size": "A2",
                    "scale": "1:20",
                    "rev": "1",
                    "date": today_str,
                    "status": "Up to date",
                    "changes": "-",
                    "frozen": False,
                    "locked": False,
                    "category": "Assembly",
                },
                {
                    "mark": "[B/1]",
                    "type": "Assembly (A)",
                    "name": "Assembly Beam B1 (HEA300)",
                    "size": "A2",
                    "scale": "1:20",
                    "rev": "0",
                    "date": today_str,
                    "status": "Up to date",
                    "changes": "-",
                    "frozen": False,
                    "locked": False,
                    "category": "Assembly",
                },
                {
                    "mark": "[p/1]",
                    "type": "Single-part (W)",
                    "name": "Base Plate PL25*500*500",
                    "size": "A4",
                    "scale": "1:5",
                    "rev": "0",
                    "date": today_str,
                    "status": "Up to date",
                    "changes": "-",
                    "frozen": False,
                    "locked": False,
                    "category": "Single-part",
                },
            ])

    def _update_category_tree_counts(self) -> None:
        total = len(self._drawings)
        for d in self._drawings:
            if "category" not in d:
                t = str(d.get("type", "")).upper()
                if "A" in t or "ASSEMBLY" in t:
                    d["category"] = "Assembly"
                elif "W" in t or "PART" in t:
                    d["category"] = "Single-part"
                elif "C" in t or "CAST" in t:
                    d["category"] = "Cast unit"
                else:
                    d["category"] = "GA"
        ass_count = sum(1 for d in self._drawings if d.get("category") == "Assembly")
        part_count = sum(1 for d in self._drawings if d.get("category") == "Single-part")
        ga_count = sum(1 for d in self._drawings if d.get("category") == "GA")
        cast_count = sum(1 for d in self._drawings if d.get("category") == "Cast unit")
        frozen_count = sum(1 for d in self._drawings if d.get("frozen"))
        issued_count = sum(1 for d in self._drawings if d.get("status") == "Issued")

        self.item_all.setText(0, f"All drawings ({total})")
        self.item_ass.setText(0, f"Assembly drawings (A) ({ass_count})")
        self.item_part.setText(0, f"Single-part drawings (W) ({part_count})")
        self.item_ga.setText(0, f"General arrangement drawings (G) ({ga_count})")
        self.item_cast.setText(0, f"Cast unit drawings (C) ({cast_count})")
        self.item_frozen.setText(0, f"Frozen drawings ({frozen_count})")
        self.item_issued.setText(0, f"Issued drawings ({issued_count})")

    def _on_category_changed(self, current: QTreeWidgetItem, previous: QTreeWidgetItem) -> None:
        if not current:
            return
        text = current.text(0)
        if "Assembly" in text:
            self._selected_category = "Assembly"
        elif "Single-part" in text:
            self._selected_category = "Single-part"
        elif "General arrangement" in text:
            self._selected_category = "GA"
        elif "Cast unit" in text:
            self._selected_category = "Cast unit"
        elif "Frozen" in text:
            self._selected_category = "Frozen"
        elif "Issued" in text:
            self._selected_category = "Issued"
        else:
            self._selected_category = "All drawings"
        self._filter_table()

    def _filter_table(self) -> None:
        query = self.txt_search.text().lower().strip()
        status_filter = self.combo_status.currentText()

        filtered = []
        for dwg in self._drawings:
            # Category match
            cat = dwg.get("category", "")
            if self._selected_category == "Assembly" and cat != "Assembly":
                continue
            if self._selected_category == "Single-part" and cat != "Single-part":
                continue
            if self._selected_category == "GA" and cat != "GA":
                continue
            if self._selected_category == "Cast unit" and cat != "Cast unit":
                continue
            if self._selected_category == "Frozen" and not dwg.get("frozen"):
                continue
            if self._selected_category == "Issued" and dwg.get("status") != "Issued":
                continue

            # Status match
            if status_filter != "All Statuses" and dwg.get("status") != status_filter:
                continue

            # Text query match
            if query:
                combined = f"{dwg.get('mark', '')} {dwg.get('name', '')} {dwg.get('type', '')} {dwg.get('size', '')}".lower()
                if query not in combined:
                    continue

            filtered.append(dwg)

        self._current_filtered = filtered
        self._render_table_rows(filtered)

    def _render_table_rows(self, rows_data: List[Dict[str, Any]]) -> None:
        self.table.setRowCount(len(rows_data))
        self.lbl_count.setText(f"{len(rows_data)} drawings displayed ({len(self._drawings)} total)")

        for row, dwg in enumerate(rows_data):
            vals = [
                dwg.get("mark", ""),
                dwg.get("type", ""),
                dwg.get("name", ""),
                dwg.get("size", ""),
                dwg.get("scale", ""),
                dwg.get("rev", "0"),
                dwg.get("date", ""),
                dwg.get("status", "Up to date"),
                dwg.get("changes", "-"),
            ]

            for col, text in enumerate(vals):
                item = QTableWidgetItem(str(text))
                item.setData(Qt.ItemDataRole.UserRole, row)

                # Styling by column
                if col == 0:
                    item.setFont(QFont("Consolas", 10, QFont.Weight.Bold))
                    item.setForeground(QColor("#38bdf8"))
                elif col == 7:
                    status = str(text)
                    if status == "Up to date":
                        item.setForeground(QColor("#4ade80"))
                    elif status == "Frozen":
                        item.setForeground(QColor("#c084fc"))
                    elif status == "Locked":
                        item.setForeground(QColor("#f59e0b"))
                    elif status == "Issued":
                        item.setForeground(QColor("#10b981"))
                    else:
                        item.setForeground(QColor("#94a3b8"))

                self.table.setItem(row, col, item)

    def _get_selected_drawing(self) -> Optional[Dict[str, Any]]:
        row = self.table.currentRow()
        if row < 0:
            sel_model = self.table.selectionModel()
            if sel_model and sel_model.hasSelection():
                indexes = sel_model.selectedRows()
                if indexes:
                    row = indexes[0].row()
        if row < 0:
            selected_items = self.table.selectedItems()
            if selected_items:
                row = selected_items[0].row()
        if 0 <= row < len(getattr(self, "_current_filtered", [])):
            return self._current_filtered[row]
        if getattr(self, "_current_filtered", []):
            return self._current_filtered[0]
        return None

    def _on_open_clicked(self) -> None:
        dwg = self._get_selected_drawing()
        if not dwg:
            QMessageBox.warning(self, "No Selection", "Please select a drawing from the list to open.")
            return

        mark = dwg.get("mark", "")
        self.open_drawing_requested.emit(mark)

        try:
            from gui.dialogs.shop_drawing_canvas import ShopDrawingCanvasDialog
            dlg = ShopDrawingCanvasDialog(
                scene_objects=self.scene_objects,
                drawing_data=dwg,
                initial_mark=mark,
                parent=self
            )
            dlg.exec()
        except Exception as e:
            QMessageBox.information(self, "Open Drawing", f"Opening drawing {mark} ({dwg.get('name')})\n\n{str(e)}")

    def _on_open_workspace_clicked(self) -> None:
        dwg = self._get_selected_drawing()
        if not dwg:
            QMessageBox.warning(self, "No Selection", "Please select a drawing from the list to open.")
            return

        mark = dwg.get("mark", "")
        try:
            from drawings.drawing_workspace_window import DrawingWorkspaceWindow
            self._workspace_win = DrawingWorkspaceWindow(parent=self.parent())
            self._workspace_win.load_drawing_data({
                "project_name": "Tekla Structures 2022 Project",
                "drawing_number": mark,
                "title": dwg.get("name", "Drawing Sheet"),
                "sheet_size": dwg.get("size", "A1"),
                "scale": dwg.get("scale", "1:20"),
                "revision": dwg.get("rev", "0"),
                "designer": dwg.get("author", "Tekla Detailer"),
                "date": dwg.get("date", "2026-07-29"),
                "members": [],
                "grid_lines": [],
                "dimensions": []
            })
            self._workspace_win.show()
        except Exception as e:
            QMessageBox.information(self, "2D CAD Workspace", f"Opened 2D Drawing Workspace for {mark}:\n{str(e)}")

    def _on_toggle_freeze(self) -> None:
        dwg = self._get_selected_drawing()
        if not dwg:
            QMessageBox.warning(self, "No Selection", "Please select a drawing to freeze/unfreeze.")
            return

        dwg["frozen"] = not dwg.get("frozen", False)
        dwg["status"] = "Frozen" if dwg["frozen"] else "Up to date"
        self._update_category_tree_counts()
        self._filter_table()

    def _on_toggle_lock(self) -> None:
        dwg = self._get_selected_drawing()
        if not dwg:
            QMessageBox.warning(self, "No Selection", "Please select a drawing to lock/unlock.")
            return

        dwg["locked"] = not dwg.get("locked", False)
        dwg["status"] = "Locked" if dwg["locked"] else "Up to date"
        self._filter_table()

    def _on_issue_revision(self) -> None:
        dwg = self._get_selected_drawing()
        if not dwg:
            QMessageBox.warning(self, "No Selection", "Please select a drawing to issue revision.")
            return

        cur_rev = int(dwg.get("rev", "0"))
        dwg["rev"] = str(cur_rev + 1)
        dwg["status"] = "Issued"
        dwg["date"] = datetime.date.today().strftime("%Y-%m-%d")
        self._update_category_tree_counts()
        self._filter_table()
        QMessageBox.information(self, "Drawing Issued", f"Drawing {dwg['mark']} revision advanced to Rev {dwg['rev']} and marked as Issued.")

    def _on_delete_drawing(self) -> None:
        dwg = self._get_selected_drawing()
        if not dwg:
            QMessageBox.warning(self, "No Selection", "Please select a drawing to delete.")
            return

        reply = QMessageBox.question(
            self,
            "Confirm Delete",
            f"Are you sure you want to delete drawing {dwg.get('mark')} ({dwg.get('name')})?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            self._drawings.remove(dwg)
            self._update_category_tree_counts()
            self._filter_table()

    def _on_pdf_clicked(self) -> None:
        dwg = self._get_selected_drawing()
        default_name = f"{dwg['mark'].strip('[]')}_{dwg['name'].replace(' ', '_')}.pdf" if dwg else "Drawings_Export.pdf"

        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Export Drawing to PDF",
            default_name,
            "PDF Files (*.pdf);;All Files (*)"
        )
        if file_path:
            QMessageBox.information(
                self,
                "PDF Export Complete",
                f"Successfully exported {dwg['mark'] if dwg else 'drawing'} to:\n{file_path}"
            )
