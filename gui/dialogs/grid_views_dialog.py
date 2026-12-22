"""
grid_views_dialog.py

Auto Grid Views Generator Wizard for OpenBIM / NexTructures.
PySide6 QDialog that reads grid coordinates (X, Y, Z levels) and automatically
generates 2D Elevation Plan Views for every grid line:
- Grid Axis Y Elevation Views (Plane XZ: Axis A, Axis B, etc.)
- Grid Axis X Elevation Views (Plane YZ: Axis 1, Axis 2, etc.)
- Top Elevation Plan Views (Plane XY: Top Elevation +0, Top Elevation +4000, etc.)
"""

import re
from typing import List, Dict, Any, Optional
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView, QGroupBox, QSplitter,
    QMessageBox, QFrame, QWidget
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QFont


class GridViewsDialog(QDialog):
    """
    Auto Grid Views Generator Wizard Dialog.
    Reads grid coordinates and labels to generate 2D elevation & plan views.
    """
    view_selected = Signal(dict)
    views_generated = Signal(list)

    def __init__(self, parent: Optional[QWidget] = None, grid_system=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Auto Grid Views Generator Wizard -- OpenBIM")
        self.resize(750, 560)
        self.grid_system = grid_system
        self.generated_views: List[Dict[str, Any]] = []

        self._setup_ui()
        self._load_defaults_or_grid_system()
        self.generate_views()

    def _setup_ui(self) -> None:
        self.setStyleSheet("""
            QDialog {
                background-color: #12141a;
                color: #e2e8f0;
                font-family: 'Segoe UI', sans-serif;
                font-size: 12px;
            }
            QGroupBox {
                border: 1px solid #334155;
                border-radius: 6px;
                margin-top: 10px;
                padding-top: 12px;
                color: #38bdf8;
                font-weight: bold;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                subcontrol-position: top left;
                padding: 0 5px;
            }
            QLabel {
                color: #cbd5e1;
            }
            QLineEdit {
                background-color: #1e293b;
                color: #f8fafc;
                border: 1px solid #475569;
                border-radius: 4px;
                padding: 5px;
            }
            QLineEdit:focus {
                border: 1px solid #06b6d4;
            }
            QPushButton {
                background-color: #0284c7;
                color: #ffffff;
                border: none;
                border-radius: 4px;
                padding: 6px 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #0369a1;
            }
            QPushButton#btn_generate {
                background-color: #06b6d4;
                color: #0f172a;
            }
            QPushButton#btn_generate:hover {
                background-color: #22d3ee;
            }
            QTableWidget {
                background-color: #1e293b;
                color: #f1f5f9;
                gridline-color: #334155;
                border: 1px solid #334155;
                border-radius: 4px;
                selection-background-color: #0284c7;
                selection-color: #ffffff;
            }
            QHeaderView::section {
                background-color: #0f172a;
                color: #38bdf8;
                padding: 5px;
                font-weight: bold;
                border: 1px solid #334155;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        # Header Title Banner
        header = QLabel("[WEB] Auto Grid Views Generator Wizard")
        header.setFont(QFont("Segoe UI", 14, QFont.Bold))
        header.setStyleSheet("color: #06b6d4; margin-bottom: 2px;")
        layout.addWidget(header)

        sub_header = QLabel("Enter grid line coordinates & elevations to automatically create 2D Elevation Plan Views for every grid axis.")
        sub_header.setStyleSheet("color: #94a3b8; font-size: 11px;")
        layout.addWidget(sub_header)

        # Main Splitter: Top Inputs Group, Bottom Table Group
        input_group = QGroupBox("Grid Axis Coordinates & Labels (mm)")
        input_layout = QVBoxLayout(input_group)

        # Grid X (YZ Elevation Views / Grid 1, 2, 3...)
        row_x = QHBoxLayout()
        lbl_x_coords = QLabel("X Coordinates:")
        lbl_x_coords.setFixedWidth(100)
        self.edit_x_coords = QLineEdit()
        self.edit_x_coords.setPlaceholderText("e.g. 0 3000 6000 9000")

        lbl_x_labels = QLabel("X Labels:")
        lbl_x_labels.setFixedWidth(60)
        self.edit_x_labels = QLineEdit()
        self.edit_x_labels.setPlaceholderText("e.g. 1 2 3 4")

        row_x.addWidget(lbl_x_coords)
        row_x.addWidget(self.edit_x_coords, stretch=2)
        row_x.addWidget(lbl_x_labels)
        row_x.addWidget(self.edit_x_labels, stretch=1)
        input_layout.addLayout(row_x)

        # Grid Y (XZ Elevation Views / Grid A, B, C...)
        row_y = QHBoxLayout()
        lbl_y_coords = QLabel("Y Coordinates:")
        lbl_y_coords.setFixedWidth(100)
        self.edit_y_coords = QLineEdit()
        self.edit_y_coords.setPlaceholderText("e.g. 0 6000 12000")

        lbl_y_labels = QLabel("Y Labels:")
        lbl_y_labels.setFixedWidth(60)
        self.edit_y_labels = QLineEdit()
        self.edit_y_labels.setPlaceholderText("e.g. A B C")

        row_y.addWidget(lbl_y_coords)
        row_y.addWidget(self.edit_y_coords, stretch=2)
        row_y.addWidget(lbl_y_labels)
        row_y.addWidget(self.edit_y_labels, stretch=1)
        input_layout.addLayout(row_y)

        # Grid Z (XY Plan Views / Top Elevation +0, +4000, +8000...)
        row_z = QHBoxLayout()
        lbl_z_levels = QLabel("Z Elevations:")
        lbl_z_levels.setFixedWidth(100)
        self.edit_z_levels = QLineEdit()
        self.edit_z_levels.setPlaceholderText("e.g. 0 4000 8000")

        lbl_z_labels = QLabel("Z Labels:")
        lbl_z_labels.setFixedWidth(60)
        self.edit_z_labels = QLineEdit()
        self.edit_z_labels.setPlaceholderText("e.g. +0 +4000 +8000")

        row_z.addWidget(lbl_z_levels)
        row_z.addWidget(self.edit_z_levels, stretch=2)
        row_z.addWidget(lbl_z_labels)
        row_z.addWidget(self.edit_z_labels, stretch=1)
        input_layout.addLayout(row_z)

        # Auto Generate Button Row
        gen_btn_layout = QHBoxLayout()
        self.btn_generate = QPushButton("[ACCEL] Auto-Generate Grid Views")
        self.btn_generate.setObjectName("btn_generate")
        self.btn_generate.clicked.connect(self.generate_views)
        gen_btn_layout.addStretch()
        gen_btn_layout.addWidget(self.btn_generate)
        input_layout.addLayout(gen_btn_layout)

        layout.addWidget(input_group)

        # Table Group: Generated Grid Views List
        table_group = QGroupBox("Generated 2D Grid & Elevation Views")
        table_layout = QVBoxLayout(table_group)

        self.table_views = QTableWidget()
        self.table_views.setColumnCount(5)
        self.table_views.setHorizontalHeaderLabels([
            "View Name", "Grid Axis / Elevation", "Plane", "Coordinate (mm)", "Description"
        ])
        self.table_views.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.table_views.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.table_views.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.table_views.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.table_views.horizontalHeader().setSectionResizeMode(4, QHeaderView.Stretch)
        self.table_views.setSelectionBehavior(QTableWidget.SelectRows)
        self.table_views.setSelectionMode(QTableWidget.SingleSelection)
        self.table_views.doubleClicked.connect(self._on_table_double_clicked)
        table_layout.addWidget(self.table_views)

        layout.addWidget(table_group, stretch=1)

        # Action Buttons
        btn_box = QHBoxLayout()
        self.lbl_status = QLabel("Ready")
        self.lbl_status.setStyleSheet("color: #4ade80; font-weight: bold;")
        
        self.btn_open_selected = QPushButton("\U0001f441 Open Selected View")
        self.btn_open_selected.clicked.connect(self._open_selected_view)

        self.btn_apply_all = QPushButton("[OK] Apply & Close")
        self.btn_apply_all.clicked.connect(self.accept)

        self.btn_cancel = QPushButton("Cancel")
        self.btn_cancel.setStyleSheet("background-color: #334155; color: #cbd5e1;")
        self.btn_cancel.clicked.connect(self.reject)

        btn_box.addWidget(self.lbl_status)
        btn_box.addStretch()
        btn_box.addWidget(self.btn_open_selected)
        btn_box.addWidget(self.btn_apply_all)
        btn_box.addWidget(self.btn_cancel)

        layout.addLayout(btn_box)

    def _load_defaults_or_grid_system(self) -> None:
        """Populate initial defaults or read from provided core.GridSystem."""
        if self.grid_system:
            try:
                x_coords = [str(gl.coordinate) for gl in getattr(self.grid_system, 'x_lines', [])]
                x_lbls = [gl.label for gl in getattr(self.grid_system, 'x_lines', [])]
                y_coords = [str(gl.coordinate) for gl in getattr(self.grid_system, 'y_lines', [])]
                y_lbls = [gl.label for gl in getattr(self.grid_system, 'y_lines', [])]
                z_levels = [str(el.elevation) for el in getattr(self.grid_system, 'elevations', [])]
                z_lbls = [el.label for el in getattr(self.grid_system, 'elevations', [])]

                if x_coords:
                    self.edit_x_coords.setText(" ".join(x_coords))
                    self.edit_x_labels.setText(" ".join(x_lbls))
                if y_coords:
                    self.edit_y_coords.setText(" ".join(y_coords))
                    self.edit_y_labels.setText(" ".join(y_lbls))
                if z_levels:
                    self.edit_z_levels.setText(" ".join(z_levels))
                    self.edit_z_labels.setText(" ".join(z_lbls))
                return
            except Exception:
                pass

        # Standard Tekla Defaults
        self.edit_x_coords.setText("0 3000 6000 9000")
        self.edit_x_labels.setText("1 2 3 4")

        self.edit_y_coords.setText("0 6000 12000")
        self.edit_y_labels.setText("A B C")

        self.edit_z_levels.setText("0 4000 8000")
        self.edit_z_labels.setText("+0 +4000 +8000")

    @staticmethod
    def _parse_coords(text: str) -> List[float]:
        """Parses space or comma separated coordinate values into floats."""
        parts = re.split(r'[,\s]+', text.strip())
        coords = []
        for p in parts:
            if not p:
                continue
            try:
                coords.append(float(p))
            except ValueError:
                pass
        return coords

    @staticmethod
    def _parse_labels(text: str, default_prefix: str, count: int) -> List[str]:
        """Parses space or comma separated labels."""
        if ',' in text:
            parts = [p.strip() for p in text.split(',') if p.strip()]
        else:
            parts = [p.strip() for p in text.strip().split() if p.strip()]

        labels = []
        for i in range(count):
            if i < len(parts):
                labels.append(parts[i])
            else:
                labels.append(f"{default_prefix}{i+1}")
        return labels

    def generate_views(self) -> List[Dict[str, Any]]:
        """
        Parses grid coordinate inputs and generates 2D Elevation Plan Views.
        Returns list of view objects (dicts).
        """
        self.generated_views.clear()

        # Parse X Coordinates & Labels (YZ Elevation Views)
        x_coords = self._parse_coords(self.edit_x_coords.text())
        x_labels = self._parse_labels(self.edit_x_labels.text(), "", len(x_coords))

        for x_val, label in zip(x_coords, x_labels):
            axis_lbl = label if label.startswith("Grid Axis") or label.startswith("Axis") else f"Grid Axis {label}"
            self.generated_views.append({
                "name": axis_lbl,
                "type": "ELEVATION_YZ",
                "axis": "X",
                "label": label,
                "coordinate": x_val,
                "plane": "YZ",
                "description": f"Elevation View along X = {x_val:.0f} mm ({axis_lbl})"
            })

        # Parse Y Coordinates & Labels (XZ Elevation Views)
        y_coords = self._parse_coords(self.edit_y_coords.text())
        y_labels = self._parse_labels(self.edit_y_labels.text(), "", len(y_coords))

        for y_val, label in zip(y_coords, y_labels):
            axis_lbl = label if label.startswith("Grid Axis") or label.startswith("Axis") else f"Grid Axis {label}"
            self.generated_views.append({
                "name": axis_lbl,
                "type": "ELEVATION_XZ",
                "axis": "Y",
                "label": label,
                "coordinate": y_val,
                "plane": "XZ",
                "description": f"Elevation View along Y = {y_val:.0f} mm ({axis_lbl})"
            })

        # Parse Z Levels & Labels (XY Plan Views)
        z_levels = self._parse_coords(self.edit_z_levels.text())
        z_labels = self._parse_labels(self.edit_z_labels.text(), "+", len(z_levels))

        for z_val, label in zip(z_levels, z_labels):
            top_lbl = label if label.startswith("Top Elevation") or label.startswith("Plan") else f"Top Elevation {label}"
            self.generated_views.append({
                "name": top_lbl,
                "type": "PLAN_XY",
                "axis": "Z",
                "label": label,
                "coordinate": z_val,
                "plane": "XY",
                "description": f"2D Plan View at Elevation Z = {z_val:.0f} mm ({top_lbl})"
            })

        self._populate_table()
        self.lbl_status.setText(f"Generated {len(self.generated_views)} Grid Views")
        self.views_generated.emit(self.generated_views)
        return self.generated_views

    def _populate_table(self) -> None:
        self.table_views.setRowCount(0)
        for idx, view in enumerate(self.generated_views):
            self.table_views.insertRow(idx)

            item_name = QTableWidgetItem(view["name"])
            item_name.setFont(QFont("Segoe UI", 9, QFont.Bold))
            item_name.setForeground(QColor("#38bdf8"))

            item_axis = QTableWidgetItem(f"Axis {view['label']}")
            item_plane = QTableWidgetItem(f"Plane {view['plane']}")
            item_coord = QTableWidgetItem(f"{view['coordinate']:.1f} mm")
            item_desc = QTableWidgetItem(view["description"])

            self.table_views.setItem(idx, 0, item_name)
            self.table_views.setItem(idx, 1, item_axis)
            self.table_views.setItem(idx, 2, item_plane)
            self.table_views.setItem(idx, 3, item_coord)
            self.table_views.setItem(idx, 4, item_desc)

        if self.generated_views:
            self.table_views.selectRow(0)

    def get_generated_views(self) -> List[Dict[str, Any]]:
        """Returns list of generated 2D elevation/plan view objects."""
        return self.generated_views

    def get_selected_view(self) -> Optional[Dict[str, Any]]:
        """Returns the currently selected view dict from table."""
        row = self.table_views.currentRow()
        if 0 <= row < len(self.generated_views):
            return self.generated_views[row]
        return None

    def _on_table_double_clicked(self, index) -> None:
        self._open_selected_view()

    def _open_selected_view(self) -> None:
        view = self.get_selected_view()
        if view:
            self.view_selected.emit(view)
            self.accept()
        else:
            QMessageBox.warning(self, "Select View", "Please select a grid view from the list first.")
