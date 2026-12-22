"""
gui/dialogs/survey_sop_dialog.py

Tekla Structures Survey Setting Out Points (SOP) Manager Dialog (Ctrl+Shift+S).
Allows structural detailers and surveyors to manage 3D setting out benchmark points,
configure geodetic coordinate transformations (UTM / State Plane), jump the camera to survey points,
and export survey schedules for site erection teams.
"""

from __future__ import annotations
import os
from typing import Optional, Dict, Any
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel,
    QLineEdit, QDoubleSpinBox, QPushButton, QGroupBox,
    QTableWidget, QTableWidgetItem, QHeaderView, QMessageBox,
    QFileDialog, QApplication
)
from PySide6.QtCore import Qt, Signal

from core.survey_sop import (
    SettingOutPointManager,
    SettingOutPoint,
    SurveyCoordinateSystem
)


class SurveySopDialog(QDialog):
    """Tekla Structures Survey Setting Out Points (SOP) Manager Dialog (Ctrl+Shift+S)."""

    jump_to_sop_requested = Signal(str)  # point_id
    sop_modified = Signal()

    def __init__(self, sop_manager: SettingOutPointManager, parent=None):
        super().__init__(parent)
        self.sop_manager = sop_manager
        self.setWindowTitle("Setting Out Points (SOP) Manager (Ctrl+Shift+S) -- Tekla Parity")
        self.resize(750, 580)

        self._setup_dark_theme()
        self._init_ui()
        self._refresh_table()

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
            QLineEdit, QDoubleSpinBox {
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
                border-radius: 4px;
                color: #f8fafc;
                gridline-color: #334155;
                font-size: 12px;
                selection-background-color: #0284c7;
            }
            QHeaderView::section {
                background-color: #0f172a;
                color: #94a3b8;
                border: 1px solid #334155;
                padding: 4px 8px;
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
                border-color: #64748b;
            }
            QPushButton#btn_primary {
                background-color: #0284c7;
                border-color: #0284c7;
                font-weight: 600;
            }
            QPushButton#btn_primary:hover {
                background-color: #0369a1;
            }
        """)

    def _init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(16, 16, 16, 16)
        main_layout.setSpacing(12)

        # Header Title
        header_layout = QHBoxLayout()
        icon_lbl = QLabel("\U0001f3af")
        icon_lbl.setStyleSheet("font-size: 24px;")
        header_layout.addWidget(icon_lbl)
        
        title_vbox = QVBoxLayout()
        title_lbl = QLabel("Survey Setting Out Points (SOP) & Benchmark Datums")
        title_lbl.setStyleSheet("font-size: 15px; font-weight: bold; color: #f8fafc;")
        desc_lbl = QLabel("Geodetic coordinates (Easting, Northing, Elevation) for site surveying and robotic total stations.")
        desc_lbl.setStyleSheet("font-size: 11px; color: #94a3b8;")
        title_vbox.addWidget(title_lbl)
        title_vbox.addWidget(desc_lbl)
        header_layout.addLayout(title_vbox)
        header_layout.addStretch()
        main_layout.addLayout(header_layout)

        # Geodetic Datum Group
        grp_datum = QGroupBox("Project Survey Datum & Origin Offset")
        g1 = QGridLayout(grp_datum)
        
        g1.addWidget(QLabel("Datum Name:"), 0, 0)
        self.edit_datum = QLineEdit(self.sop_manager.coord_sys.datum_name)
        g1.addWidget(self.edit_datum, 0, 1)

        g1.addWidget(QLabel("Grid North Angle:"), 0, 2)
        self.spin_north = QDoubleSpinBox()
        self.spin_north.setRange(-360.0, 360.0)
        self.spin_north.setValue(self.sop_manager.coord_sys.grid_north_rotation_deg)
        self.spin_north.setSuffix(" \u00b0")
        self.spin_north.valueChanged.connect(self._on_datum_changed)
        g1.addWidget(self.spin_north, 0, 3)

        g1.addWidget(QLabel("Origin Easting (CAD X=0):"), 1, 0)
        self.spin_origin_e = QDoubleSpinBox()
        self.spin_origin_e.setRange(-10000000.0, 10000000.0)
        self.spin_origin_e.setValue(self.sop_manager.coord_sys.origin_easting_m)
        self.spin_origin_e.setSuffix(" m")
        self.spin_origin_e.valueChanged.connect(self._on_datum_changed)
        g1.addWidget(self.spin_origin_e, 1, 1)

        g1.addWidget(QLabel("Origin Northing (CAD Y=0):"), 1, 2)
        self.spin_origin_n = QDoubleSpinBox()
        self.spin_origin_n.setRange(-10000000.0, 10000000.0)
        self.spin_origin_n.setValue(self.sop_manager.coord_sys.origin_northing_m)
        self.spin_origin_n.setSuffix(" m")
        self.spin_origin_n.valueChanged.connect(self._on_datum_changed)
        g1.addWidget(self.spin_origin_n, 1, 3)

        g1.addWidget(QLabel("Origin Elevation (CAD Z=0):"), 2, 0)
        self.spin_origin_el = QDoubleSpinBox()
        self.spin_origin_el.setRange(-10000.0, 10000.0)
        self.spin_origin_el.setValue(self.sop_manager.coord_sys.origin_elevation_m)
        self.spin_origin_el.setSuffix(" m")
        self.spin_origin_el.valueChanged.connect(self._on_datum_changed)
        g1.addWidget(self.spin_origin_el, 2, 1)

        main_layout.addWidget(grp_datum)

        # Points Table
        self.table = QTableWidget()
        self.table.setColumnCount(8)
        self.table.setHorizontalHeaderLabels([
            "Mark", "Easting (m)", "Northing (m)", "Elevation (m)",
            "Local X (mm)", "Local Y (mm)", "Local Z (mm)", "Type"
        ])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setSelectionMode(QTableWidget.SingleSelection)
        self.table.doubleClicked.connect(self._on_table_double_clicked)
        main_layout.addWidget(self.table)

        # Table Control Buttons
        ctrl_layout = QHBoxLayout()
        self.btn_add = QPushButton("\u2795 Add Point...")
        self.btn_add.clicked.connect(self._on_add_point)
        ctrl_layout.addWidget(self.btn_add)

        self.btn_del = QPushButton("[DELETE] Delete Selected")
        self.btn_del.clicked.connect(self._on_delete_point)
        ctrl_layout.addWidget(self.btn_del)

        self.btn_jump = QPushButton("[SEARCH] Jump Camera")
        self.btn_jump.clicked.connect(self._on_jump_camera)
        ctrl_layout.addWidget(self.btn_jump)

        ctrl_layout.addStretch()

        self.btn_copy = QPushButton("[LIST] Copy Table (ASCII)")
        self.btn_copy.clicked.connect(self._on_copy_ascii)
        ctrl_layout.addWidget(self.btn_copy)

        self.btn_csv = QPushButton("\U0001f4be Export CSV")
        self.btn_csv.clicked.connect(self._on_export_csv)
        ctrl_layout.addWidget(self.btn_csv)

        main_layout.addLayout(ctrl_layout)

        # Dialog Bottom Row
        bottom_layout = QHBoxLayout()
        bottom_layout.addStretch()
        self.btn_close = QPushButton("Close")
        self.btn_close.setObjectName("btn_primary")
        self.btn_close.clicked.connect(self.accept)
        bottom_layout.addWidget(self.btn_close)
        main_layout.addLayout(bottom_layout)

    def _on_datum_changed(self):
        self.sop_manager.coord_sys.datum_name = self.edit_datum.text()
        self.sop_manager.coord_sys.grid_north_rotation_deg = self.spin_north.value()
        self.sop_manager.coord_sys.origin_easting_m = self.spin_origin_e.value()
        self.sop_manager.coord_sys.origin_northing_m = self.spin_origin_n.value()
        self.sop_manager.coord_sys.origin_elevation_m = self.spin_origin_el.value()
        
        # Recalculate survey coords for all points
        for p in self.sop_manager.points:
            p.easting, p.northing, p.elevation = self.sop_manager.local_to_survey(p.local_x, p.local_y, p.local_z)
        self._refresh_table()
        self.sop_modified.emit()

    def _refresh_table(self):
        self.table.setRowCount(0)
        for i, p in enumerate(self.sop_manager.points):
            self.table.insertRow(i)
            self.table.setItem(i, 0, QTableWidgetItem(p.name))
            self.table.setItem(i, 1, QTableWidgetItem(f"{p.easting:.4f}"))
            self.table.setItem(i, 2, QTableWidgetItem(f"{p.northing:.4f}"))
            self.table.setItem(i, 3, QTableWidgetItem(f"{p.elevation:.4f}"))
            self.table.setItem(i, 4, QTableWidgetItem(f"{p.local_x:.1f}"))
            self.table.setItem(i, 5, QTableWidgetItem(f"{p.local_y:.1f}"))
            self.table.setItem(i, 6, QTableWidgetItem(f"{p.local_z:.1f}"))
            pt_type = "BENCHMARK" if p.is_benchmark else "SETTING OUT"
            self.table.setItem(i, 7, QTableWidgetItem(pt_type))

    def _on_add_point(self):
        sop = self.sop_manager.add_point(0.0, 0.0, 0.0, description="Base origin point")
        self._refresh_table()
        self.sop_modified.emit()

    def _on_delete_point(self):
        row = self.table.currentRow()
        if 0 <= row < len(self.sop_manager.points):
            p = self.sop_manager.points[row]
            self.sop_manager.remove_point(p.id)
            self._refresh_table()
            self.sop_modified.emit()

    def _on_jump_camera(self):
        row = self.table.currentRow()
        if 0 <= row < len(self.sop_manager.points):
            p = self.sop_manager.points[row]
            self.jump_to_sop_requested.emit(p.id)

    def _on_table_double_clicked(self, index):
        self._on_jump_camera()

    def _on_copy_ascii(self):
        rep = self.sop_manager.export_survey_report_text()
        cb = QApplication.clipboard()
        if cb:
            cb.setText(rep)
        if not os.environ.get("PYTEST_CURRENT_TEST"):
            QMessageBox.information(self, "Copied", "Survey SOP Schedule copied to clipboard.")

    def _on_export_csv(self):
        csv = self.sop_manager.export_survey_report_csv()
        cb = QApplication.clipboard()
        if cb:
            cb.setText(csv)
        if not os.environ.get("PYTEST_CURRENT_TEST"):
            QMessageBox.information(self, "Exported", "Survey CSV copied to clipboard.")
