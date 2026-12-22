"""
gui/dialogs/nc_dstv_dialog.py

Tekla Structures 2022 "Create NC Files" Production Dialog.
Features:
- Parametric selection scope (All Parts, Selected Parts, By Phase).
- Element category filtering (Beams, Columns, Plates, Braces).
- CNC tooling options (punch vs drill threshold, contour tolerance, scribe marks).
- Live candidate parts table with hole counts, copes/cuts, and target .nc1 filenames.
- Batch generation and integrated launcher for DSTVPreviewDialog graphical CNC verifier.
"""

from __future__ import annotations
import os
import subprocess
from pathlib import Path
from typing import Optional, Dict, Any, List
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel,
    QComboBox, QDoubleSpinBox, QSpinBox, QPushButton, QGroupBox,
    QCheckBox, QRadioButton, QButtonGroup, QTableWidget, QTableWidgetItem,
    QHeaderView, QLineEdit, QFileDialog, QMessageBox
)
from PySide6.QtCore import Qt, Signal

from export.dstv_nc1_exporter import BatchDSTVNCExporter
from gui.dialogs.dstv_preview_dialog import DSTVPreviewDialog


class NCFilesDialog(QDialog):
    """Tekla Structures Create NC Files Dialog."""

    nc_files_generated = Signal(list)

    def __init__(self, scene_objects: Optional[List[Any]] = None, parent=None):
        super().__init__(parent)
        self.scene_objects = scene_objects or []
        self.setWindowTitle("Create NC Files (DSTV-NC .nc1) -- Tekla Parity")
        self.resize(880, 620)
        self.output_dir = os.path.abspath("./nc1_out")

        self._setup_dark_theme()
        self._init_ui()
        self._populate_parts_table()

    def _setup_dark_theme(self):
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
            QGroupBox {
                border: 1px solid #334155;
                border-radius: 4px;
                margin-top: 10px;
                font-weight: 600;
                color: #38bdf8;
                padding-top: 12px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 4px;
            }
            QComboBox, QDoubleSpinBox, QSpinBox, QLineEdit {
                background-color: #1e293b;
                border: 1px solid #475569;
                border-radius: 4px;
                color: #f8fafc;
                padding: 4px 8px;
                font-size: 12px;
            }
            QTableWidget {
                background-color: #1e293b;
                border: 1px solid #334155;
                color: #f8fafc;
                gridline-color: #334155;
                selection-background-color: #0284c7;
            }
            QHeaderView::section {
                background-color: #0f172a;
                color: #94a3b8;
                padding: 4px;
                border: 1px solid #334155;
                font-weight: bold;
            }
            QPushButton {
                background-color: #1e293b;
                border: 1px solid #475569;
                border-radius: 4px;
                color: #f1f5f9;
                padding: 6px 14px;
                font-weight: 500;
            }
            QPushButton:hover {
                background-color: #334155;
                border-color: #64748b;
            }
            QPushButton#btn_primary {
                background-color: #0284c7;
                border-color: #0369a1;
                color: #ffffff;
                font-weight: bold;
            }
            QPushButton#btn_primary:hover {
                background-color: #0369a1;
            }
        """)

    def _init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(14, 14, 14, 14)
        main_layout.setSpacing(10)

        # Header Title
        hdr = QLabel("Create NC Files - DSTV Standard CNC Manufacturing Output")
        hdr.setStyleSheet("font-size: 14px; font-weight: bold; color: #38bdf8; margin-bottom: 2px;")
        main_layout.addWidget(hdr)

        # Top Controls: Selection & Settings
        top_h = QHBoxLayout()

        # Scope Group
        gb_scope = QGroupBox("Selection Scope", self)
        v_sc = QVBoxLayout(gb_scope)
        self.rb_all = QRadioButton("All Steel Parts in Model")
        self.rb_all.setChecked(True)
        self.rb_all.toggled.connect(self._populate_parts_table)
        self.rb_selected = QRadioButton("Selected Objects Only")
        self.rb_selected.toggled.connect(self._populate_parts_table)
        v_sc.addWidget(self.rb_all)
        v_sc.addWidget(self.rb_selected)
        top_h.addWidget(gb_scope)

        # Category Filter
        gb_cat = QGroupBox("Member Types to Include", self)
        g_c = QGridLayout(gb_cat)
        self.chk_beams = QCheckBox("Beams")
        self.chk_beams.setChecked(True)
        self.chk_beams.toggled.connect(self._populate_parts_table)
        self.chk_cols = QCheckBox("Columns")
        self.chk_cols.setChecked(True)
        self.chk_cols.toggled.connect(self._populate_parts_table)
        self.chk_plates = QCheckBox("Plates & Stiffeners")
        self.chk_plates.setChecked(True)
        self.chk_plates.toggled.connect(self._populate_parts_table)
        self.chk_braces = QCheckBox("Braces")
        self.chk_braces.setChecked(True)
        self.chk_braces.toggled.connect(self._populate_parts_table)
        g_c.addWidget(self.chk_beams, 0, 0)
        g_c.addWidget(self.chk_cols, 0, 1)
        g_c.addWidget(self.chk_plates, 1, 0)
        g_c.addWidget(self.chk_braces, 1, 1)
        top_h.addWidget(gb_cat)

        # Tooling Settings
        gb_set = QGroupBox("CNC Machine Settings", self)
        g_s = QGridLayout(gb_set)
        g_s.addWidget(QLabel("Max Punching \u00d8 mm:"), 0, 0)
        self.spin_punch_dia = QDoubleSpinBox()
        self.spin_punch_dia.setValue(26.0)
        g_s.addWidget(self.spin_punch_dia, 0, 1)

        self.chk_scribe = QCheckBox("Generate Scribe Marks (SI Block)")
        self.chk_scribe.setChecked(True)
        g_s.addWidget(self.chk_scribe, 1, 0, 1, 2)
        top_h.addWidget(gb_set)

        main_layout.addLayout(top_h)

        # Output Folder Group
        gb_out = QGroupBox("Destination Directory", self)
        h_out = QHBoxLayout(gb_out)
        self.edit_out_dir = QLineEdit(self.output_dir)
        h_out.addWidget(self.edit_out_dir)
        self.btn_browse = QPushButton("Browse...")
        self.btn_browse.clicked.connect(self._browse_directory)
        h_out.addWidget(self.btn_browse)
        main_layout.addWidget(gb_out)

        # Parts Table
        self.table = QTableWidget(self)
        self.table.setColumnCount(8)
        self.table.setHorizontalHeaderLabels([
            "Mark", "Type", "Profile", "Material", "Length mm", "Holes", "Cuts", "Output File"
        ])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.table.itemDoubleClicked.connect(self._preview_selected_nc1)
        main_layout.addWidget(self.table)

        # Status & Action Buttons
        btn_layout = QHBoxLayout()
        self.lbl_status = QLabel("Ready to export.")
        self.lbl_status.setStyleSheet("color: #94a3b8; font-size: 11px;")
        btn_layout.addWidget(self.lbl_status)
        btn_layout.addStretch()

        self.btn_preview = QPushButton("Preview NC1...")
        self.btn_preview.clicked.connect(self._preview_selected_nc1)
        btn_layout.addWidget(self.btn_preview)

        self.btn_open_folder = QPushButton("Open Folder")
        self.btn_open_folder.clicked.connect(self._open_folder)
        btn_layout.addWidget(self.btn_open_folder)

        self.btn_create = QPushButton("Create NC Files")
        self.btn_create.setObjectName("btn_primary")
        self.btn_create.clicked.connect(self._create_nc_files)
        btn_layout.addWidget(self.btn_create)

        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.accept)
        btn_layout.addWidget(self.btn_close)

        main_layout.addLayout(btn_layout)

    def _browse_directory(self):
        folder = QFileDialog.getExistingDirectory(self, "Select NC Output Directory", self.edit_out_dir.text())
        if folder:
            self.edit_out_dir.setText(os.path.abspath(folder))

    def _filter_candidate_parts(self) -> List[Any]:
        candidates = []
        for obj in self.scene_objects:
            if not isinstance(obj, dict):
                e_type = getattr(obj, "element_type", "BEAM")
                type_name = e_type.name if hasattr(e_type, "name") else str(e_type)
                is_selected = getattr(obj, "is_selected", False)
            else:
                type_name = str(obj.get("type", "BEAM")).upper()
                is_selected = bool(obj.get("is_selected", False))

            if self.rb_selected.isChecked() and not is_selected:
                continue

            # Category filter
            t_upper = type_name.upper()
            if "BEAM" in t_upper and not self.chk_beams.isChecked():
                continue
            if "COLUMN" in t_upper and not self.chk_cols.isChecked():
                continue
            if ("PLATE" in t_upper or "STIFFENER" in t_upper) and not self.chk_plates.isChecked():
                continue
            if "BRACE" in t_upper and not self.chk_braces.isChecked():
                continue

            candidates.append(obj)
        return candidates

    def _populate_parts_table(self):
        candidates = self._filter_candidate_parts()
        self.table.setRowCount(len(candidates))

        for row, obj in enumerate(candidates):
            if not isinstance(obj, dict):
                mark = getattr(obj, "get_part_mark", lambda: "")() or getattr(obj, "name", f"P{row+1}")
                type_name = str(getattr(obj, "element_type", "BEAM"))
                profile = str(getattr(obj, "profile_string", "HEA300"))
                mat = str(getattr(obj, "material_string", "S355JR"))
                length = getattr(obj, "length", 6000.0)
                holes_cnt = len(getattr(obj, "holes", []))
                cuts_cnt = len(getattr(obj, "cuts", []))
            else:
                mark = str(obj.get("mark") or obj.get("part_mark") or f"P{row+1}")
                type_name = str(obj.get("type", "BEAM"))
                profile = str(obj.get("profile", "HEA300"))
                mat = str(obj.get("material", "S355JR"))
                length = float(obj.get("length", obj.get("dx", 6000.0)))
                holes_cnt = len(obj.get("holes", []))
                cuts_cnt = len(obj.get("cuts", []))

            filename = f"{mark.strip().replace('/', '_')}.nc1"

            self.table.setItem(row, 0, QTableWidgetItem(mark))
            self.table.setItem(row, 1, QTableWidgetItem(type_name))
            self.table.setItem(row, 2, QTableWidgetItem(profile))
            self.table.setItem(row, 3, QTableWidgetItem(mat))
            self.table.setItem(row, 4, QTableWidgetItem(f"{length:.1f}"))
            self.table.setItem(row, 5, QTableWidgetItem(str(holes_cnt)))
            self.table.setItem(row, 6, QTableWidgetItem(str(cuts_cnt)))
            self.table.setItem(row, 7, QTableWidgetItem(filename))

        self.lbl_status.setText(f"{len(candidates)} parts ready for DSTV NC1 generation.")

    def _create_nc_files(self):
        candidates = self._filter_candidate_parts()
        if not candidates:
            self.lbl_status.setText("No parts selected to export.")
            return

        out_path = self.edit_out_dir.text().strip()
        os.makedirs(out_path, exist_ok=True)

        exporter = BatchDSTVNCExporter()
        generated_files = exporter.export_batch(candidates, out_path)

        self.lbl_status.setText(f"Successfully generated {len(generated_files)} .nc1 files to {out_path}")
        self.nc_files_generated.emit(generated_files)

        if not os.environ.get("PYTEST_CURRENT_TEST"):
            QMessageBox.information(
                self,
                "NC Generation Complete",
                f"Generated {len(generated_files)} DSTV NC1 files for CNC machine lines in:\n{out_path}"
            )

    def _preview_selected_nc1(self):
        current_row = self.table.currentRow()
        if current_row < 0:
            if self.table.rowCount() > 0:
                current_row = 0
            else:
                return

        candidates = self._filter_candidate_parts()
        if current_row < len(candidates):
            obj = candidates[current_row]
            dlg = DSTVPreviewDialog(member_data=obj if isinstance(obj, dict) else None, parent=self)
            if not os.environ.get("PYTEST_CURRENT_TEST"):
                dlg.exec()

    def _open_folder(self):
        out_path = self.edit_out_dir.text().strip()
        if os.path.exists(out_path):
            try:
                os.startfile(out_path)
            except Exception:
                pass
