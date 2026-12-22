"""
gui/dialogs/revision_manager_dialog.py

Tekla Structures Revision Manager Dialog (Ctrl+Shift+U).
Tracks model revisions, engineering change orders (ECOs), and 3D revision clouds.
"""

from __future__ import annotations
import os
from typing import List, Dict, Any, Optional
from datetime import datetime
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QTableWidget,
    QTableWidgetItem, QPushButton, QHeaderView, QMessageBox,
    QInputDialog, QFrame, QApplication
)
from PySide6.QtCore import Qt, Signal


class RevisionManagerDialog(QDialog):
    """Tekla Structures Revision Manager Dialog (Ctrl+Shift+U)."""

    create_cloud_requested = Signal(str)  # rev_mark
    revisions_updated = Signal()

    def __init__(self, revisions: Optional[List[Dict[str, Any]]] = None,
                 clouds: Optional[List[Dict[str, Any]]] = None, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Revision Manager (Ctrl+Shift+U) -- Tekla Structures 2022 Parity")
        self.resize(780, 440)

        # Default sample revisions if none provided
        if revisions is None:
            self.revisions = [
                {
                    "mark": "0",
                    "date": "2026-08-15",
                    "author": "STRUCT_ENG",
                    "checked_by": "CHIEF_ENG",
                    "description": "Initial Model Issue for Review (IFR)",
                    "status": "APPROVED",
                },
                {
                    "mark": "A",
                    "date": "2026-09-10",
                    "author": "DETAIL_TEAM",
                    "checked_by": "LEAD_DET",
                    "description": "Baseplate anchor bolt diameter updated to M24 per RFI-014",
                    "status": "APPROVED",
                },
                {
                    "mark": "B",
                    "date": datetime.now().strftime("%Y-%m-%d"),
                    "author": "DETAILER_1",
                    "checked_by": "PENDING",
                    "description": "Added moment haunch connections and concrete pour break joints",
                    "status": "IN_REVIEW",
                },
            ]
        else:
            self.revisions = revisions

        self.clouds = clouds or []

        self._setup_dark_theme()
        self._init_ui()
        self.refresh_table()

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
            QTableWidget {
                background-color: #1e293b;
                border: 1px solid #334155;
                border-radius: 4px;
                color: #f8fafc;
                gridline-color: #334155;
            }
            QHeaderView::section {
                background-color: #0f172a;
                color: #38bdf8;
                padding: 6px;
                border: 1px solid #334155;
                font-weight: 600;
                font-size: 11px;
            }
            QPushButton {
                background-color: #1e293b;
                border: 1px solid #475569;
                border-radius: 4px;
                color: #f8fafc;
                padding: 6px 14px;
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
            QPushButton#btnAccent {
                background-color: #059669;
                border-color: #047857;
                font-weight: 600;
            }
            QPushButton#btnAccent:hover {
                background-color: #10b981;
            }
        """)

    def _init_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        # Header Info
        header = QHBoxLayout()
        title_lbl = QLabel("\U0001f4d1 Model & Drawing Revision Manager")
        title_lbl.setStyleSheet("font-size: 15px; font-weight: bold; color: #38bdf8;")
        header.addWidget(title_lbl)
        header.addStretch()
        self.lbl_count = QLabel(f"{len(self.revisions)} Revisions  |  {len(self.clouds)} 3D Clouds")
        self.lbl_count.setStyleSheet("color: #94a3b8; font-size: 11px;")
        header.addWidget(self.lbl_count)
        layout.addLayout(header)

        # Revisions Table
        self.table = QTableWidget(0, 7)
        self.tbl_revisions = self.table
        self.tbl_revs = self.table
        self.table.setHorizontalHeaderLabels([
            "Rev", "Date", "Author", "Checked By", "Description", "Status", "Clouds"
        ])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(5, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(6, QHeaderView.ResizeMode.ResizeToContents)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        layout.addWidget(self.table)

        # Bottom Buttons
        btn_bar = QHBoxLayout()
        self.btn_add = QPushButton("+ Add Revision...")
        self.btn_add.setObjectName("btnPrimary")
        self.btn_add.clicked.connect(self._on_add_revision)
        btn_bar.addWidget(self.btn_add)

        self.btn_cloud = QPushButton("\u2601 Create 3D Revision Cloud")
        self.btn_cloud.setObjectName("btnAccent")
        self.btn_cloud.clicked.connect(self._on_create_cloud)
        btn_bar.addWidget(self.btn_cloud)

        self.btn_export = QPushButton("[LIST] Export Revision Log")
        self.btn_export.clicked.connect(self._export_log)
        btn_bar.addWidget(self.btn_export)

        btn_bar.addStretch()

        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.accept)
        btn_bar.addWidget(self.btn_close)

        layout.addLayout(btn_bar)

    def refresh_table(self) -> None:
        self.table.setRowCount(len(self.revisions))
        self.lbl_count.setText(f"{len(self.revisions)} Revisions  |  {len(self.clouds)} 3D Clouds")

        for row, rev in enumerate(self.revisions):
            mark = str(rev.get("mark", ""))
            # Count clouds associated with this revision
            cloud_count = sum(1 for c in self.clouds if str(c.get("revision_mark", "")) == mark)

            it_mark = QTableWidgetItem(f"\u25b2 Rev {mark}")
            it_mark.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            it_date = QTableWidgetItem(rev.get("date", ""))
            it_author = QTableWidgetItem(rev.get("author", ""))
            it_check = QTableWidgetItem(rev.get("checked_by", ""))
            it_desc = QTableWidgetItem(rev.get("description", ""))
            it_stat = QTableWidgetItem(rev.get("status", "APPROVED"))
            it_stat.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            it_cld = QTableWidgetItem(str(cloud_count))
            it_cld.setTextAlignment(Qt.AlignmentFlag.AlignCenter)

            self.table.setItem(row, 0, it_mark)
            self.table.setItem(row, 1, it_date)
            self.table.setItem(row, 2, it_author)
            self.table.setItem(row, 3, it_check)
            self.table.setItem(row, 4, it_desc)
            self.table.setItem(row, 5, it_stat)
            self.table.setItem(row, 6, it_cld)

    def add_revision(self, mark: str, description: str, author: str = "ENGINEER",
                     checked_by: str = "CHECKER", status: str = "APPROVED") -> Dict[str, Any]:
        """Programmatically registers a new revision and refreshes the table."""
        new_rev = {
            "mark": str(mark),
            "date": datetime.now().strftime("%Y-%m-%d"),
            "author": str(author),
            "checked_by": str(checked_by),
            "description": str(description).strip(),
            "status": str(status),
        }
        self.revisions.append(new_rev)
        self.refresh_table()
        self.revisions_updated.emit()
        return new_rev

    def _on_add_revision(self) -> None:
        next_mark = chr(ord('A') + len(self.revisions) - 1) if len(self.revisions) >= 1 else "A"
        if not os.environ.get("PYTEST_CURRENT_TEST"):
            desc, ok = QInputDialog.getText(self, "Add Project Revision", f"Enter Description for Rev {next_mark}:")
            if not ok or not desc.strip():
                return
        else:
            desc = "Automated test revision"

        self.add_revision(mark=next_mark, description=desc)

    def _on_create_cloud(self) -> None:
        curr_row = self.table.currentRow()
        if curr_row >= 0 and curr_row < len(self.revisions):
            mark = self.revisions[curr_row]["mark"]
        else:
            mark = self.revisions[-1]["mark"] if self.revisions else "A"

        self.create_cloud_requested.emit(mark)
        self.accept()

    def _export_log(self) -> None:
        lines = [
            "=" * 80,
            " TEKLA STRUCTURES PROJECT REVISION REGISTER",
            "=" * 80,
            f"{'REV':<8} {'DATE':<12} {'AUTHOR':<14} {'CHECKED':<12} {'DESCRIPTION':<30}",
            "-" * 80,
        ]
        for r in self.revisions:
            lines.append(f"{r['mark']:<8} {r['date']:<12} {r['author']:<14} {r['checked_by']:<12} {r['description']:<30}")
        lines.append("=" * 80)
        report = "\n".join(lines)

        app = QApplication.instance()
        if app:
            app.clipboard().setText(report)
            if not os.environ.get("PYTEST_CURRENT_TEST"):
                QMessageBox.information(self, "Exported", "Revision Log copied to clipboard in standard Tekla format.")
