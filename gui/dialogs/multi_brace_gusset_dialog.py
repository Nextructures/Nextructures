"""
gui/dialogs/multi_brace_gusset_dialog.py

Tekla Structures Component 20 (Tube Gusset / Multi-Brace Connection) Properties Dialog.
Allows structural detailers to configure central gusset plates connecting multiple
diagonal bracing members to primary beams/columns with independent fastener groups and shop welds.
"""

from __future__ import annotations
import os
from typing import Optional, Dict, Any
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel,
    QDoubleSpinBox, QSpinBox, QComboBox, QCheckBox, QPushButton,
    QTabWidget, QWidget
)
from PySide6.QtCore import Qt, Signal


class MultiBraceGussetDialog(QDialog):
    """Tekla Structures Component 20 (Multi-Brace Gusset) Properties Dialog."""

    multi_brace_applied = Signal(dict)

    def __init__(self, gusset_data: Optional[Dict[str, Any]] = None, parent=None) -> None:
        super().__init__(parent)
        self.gusset_data = gusset_data or {}
        self.setWindowTitle("Multi-Brace Gusset (20) -- Tekla Structures 2022 Parity")
        self.resize(550, 480)

        self._setup_dark_theme()
        self._init_ui()
        self._populate_fields()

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
            QTabWidget::pane {
                border: 1px solid #334155;
                background-color: #1e293b;
                border-radius: 4px;
            }
            QTabBar::tab {
                background-color: #0f172a;
                color: #94a3b8;
                padding: 8px 14px;
                border: 1px solid #334155;
                border-bottom: none;
                border-top-left-radius: 4px;
                border-top-right-radius: 4px;
                font-size: 12px;
                font-weight: 500;
            }
            QTabBar::tab:selected {
                background-color: #1e293b;
                color: #38bdf8;
                font-weight: 600;
                border-bottom: 2px solid #0284c7;
            }
            QDoubleSpinBox, QSpinBox, QComboBox {
                background-color: #0f172a;
                border: 1px solid #334155;
                border-radius: 4px;
                color: #f8fafc;
                padding: 6px 10px;
                font-size: 12px;
            }
            QDoubleSpinBox:focus, QSpinBox:focus, QComboBox:focus {
                border-color: #0284c7;
            }
            QPushButton {
                background-color: #1e293b;
                border: 1px solid #475569;
                border-radius: 4px;
                color: #f8fafc;
                padding: 8px 16px;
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
        """)

    def _init_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        header = QLabel("Tekla Component 20: Multi-Brace Chevron Gusset Plate")
        header.setStyleSheet("font-size: 14px; font-weight: bold; color: #38bdf8; margin-bottom: 4px;")
        layout.addWidget(header)

        self.tabs = QTabWidget()

        # Tab 1: Gusset Plate
        tab_plate = QWidget()
        grid_pl = QGridLayout(tab_plate)
        grid_pl.setContentsMargins(16, 16, 16, 16)
        grid_pl.setSpacing(10)

        grid_pl.addWidget(QLabel("Plate Thickness (mm):"), 0, 0)
        self.spn_thickness = QDoubleSpinBox()
        self.spn_thickness.setRange(8.0, 50.0)
        self.spn_thickness.setValue(16.0)
        grid_pl.addWidget(self.spn_thickness, 0, 1)

        grid_pl.addWidget(QLabel("Plate Width (mm):"), 1, 0)
        self.spn_width = QDoubleSpinBox()
        self.spn_width.setRange(200.0, 1500.0)
        self.spn_width.setValue(650.0)
        grid_pl.addWidget(self.spn_width, 1, 1)

        grid_pl.addWidget(QLabel("Plate Height (mm):"), 2, 0)
        self.spn_height = QDoubleSpinBox()
        self.spn_height.setRange(150.0, 1200.0)
        self.spn_height.setValue(450.0)
        grid_pl.addWidget(self.spn_height, 2, 1)

        grid_pl.addWidget(QLabel("Corner Chamfer (mm):"), 3, 0)
        self.spn_chamfer = QDoubleSpinBox()
        self.spn_chamfer.setRange(0.0, 200.0)
        self.spn_chamfer.setValue(60.0)
        grid_pl.addWidget(self.spn_chamfer, 3, 1)

        grid_pl.addWidget(QLabel("Material:"), 4, 0)
        self.cmb_mat = QComboBox()
        self.cmb_mat.addItems(["A36", "S275", "S355", "Grade 50"])
        grid_pl.addWidget(self.cmb_mat, 4, 1)

        self.tabs.addTab(tab_plate, "Gusset Plate")

        # Tab 2: Brace 1 Fasteners
        tab_b1 = QWidget()
        grid_b1 = QGridLayout(tab_b1)
        grid_b1.setContentsMargins(16, 16, 16, 16)
        grid_b1.setSpacing(10)

        grid_b1.addWidget(QLabel("Brace 1 Bolt Diameter:"), 0, 0)
        self.cmb_b1_dia = QComboBox()
        self.cmb_b1_dia.addItems(["M16", "M20", "M24", "M27"])
        self.cmb_b1_dia.setCurrentText("M20")
        grid_b1.addWidget(self.cmb_b1_dia, 0, 1)

        grid_b1.addWidget(QLabel("Brace 1 Bolt Rows:"), 1, 0)
        self.spn_b1_rows = QSpinBox()
        self.spn_b1_rows.setRange(1, 8)
        self.spn_b1_rows.setValue(3)
        grid_b1.addWidget(self.spn_b1_rows, 1, 1)

        grid_b1.addWidget(QLabel("Brace 1 Pitch (mm):"), 2, 0)
        self.spn_b1_pitch = QDoubleSpinBox()
        self.spn_b1_pitch.setRange(40.0, 150.0)
        self.spn_b1_pitch.setValue(75.0)
        grid_b1.addWidget(self.spn_b1_pitch, 2, 1)

        grid_b1.addWidget(QLabel("Brace 1 Angle (\u00b0):"), 3, 0)
        self.spn_b1_angle = QDoubleSpinBox()
        self.spn_b1_angle.setRange(10.0, 80.0)
        self.spn_b1_angle.setValue(45.0)
        self.spn_b1_angle.setSuffix("\u00b0")
        grid_b1.addWidget(self.spn_b1_angle, 3, 1)

        self.tabs.addTab(tab_b1, "Brace 1 Bolts")

        # Tab 3: Brace 2 Fasteners
        tab_b2 = QWidget()
        grid_b2 = QGridLayout(tab_b2)
        grid_b2.setContentsMargins(16, 16, 16, 16)
        grid_b2.setSpacing(10)

        grid_b2.addWidget(QLabel("Brace 2 Bolt Diameter:"), 0, 0)
        self.cmb_b2_dia = QComboBox()
        self.cmb_b2_dia.addItems(["M16", "M20", "M24", "M27"])
        self.cmb_b2_dia.setCurrentText("M20")
        grid_b2.addWidget(self.cmb_b2_dia, 0, 1)

        grid_b2.addWidget(QLabel("Brace 2 Bolt Rows:"), 1, 0)
        self.spn_b2_rows = QSpinBox()
        self.spn_b2_rows.setRange(1, 8)
        self.spn_b2_rows.setValue(3)
        grid_b2.addWidget(self.spn_b2_rows, 1, 1)

        grid_b2.addWidget(QLabel("Brace 2 Pitch (mm):"), 2, 0)
        self.spn_b2_pitch = QDoubleSpinBox()
        self.spn_b2_pitch.setRange(40.0, 150.0)
        self.spn_b2_pitch.setValue(75.0)
        grid_b2.addWidget(self.spn_b2_pitch, 2, 1)

        grid_b2.addWidget(QLabel("Brace 2 Angle (\u00b0):"), 3, 0)
        self.spn_b2_angle = QDoubleSpinBox()
        self.spn_b2_angle.setRange(100.0, 170.0)
        self.spn_b2_angle.setValue(135.0)
        self.spn_b2_angle.setSuffix("\u00b0")
        grid_b2.addWidget(self.spn_b2_angle, 3, 1)

        self.tabs.addTab(tab_b2, "Brace 2 Bolts")

        # Tab 4: Boundary Connection
        tab_weld = QWidget()
        grid_weld = QGridLayout(tab_weld)
        grid_weld.setContentsMargins(16, 16, 16, 16)
        grid_weld.setSpacing(10)

        grid_weld.addWidget(QLabel("Boundary Fillet Weld (mm):"), 0, 0)
        self.spn_weld_size = QDoubleSpinBox()
        self.spn_weld_size.setRange(4.0, 25.0)
        self.spn_weld_size.setValue(8.0)
        grid_weld.addWidget(self.spn_weld_size, 0, 1)

        self.chk_stiffener = QCheckBox("Add Beam Web Backing Stiffeners")
        self.chk_stiffener.setChecked(False)
        grid_weld.addWidget(self.chk_stiffener, 1, 0, 1, 2)

        self.tabs.addTab(tab_weld, "Boundary Welds")

        layout.addWidget(self.tabs)

        # Action Buttons
        btn_bar = QHBoxLayout()
        self.btn_modify = QPushButton("Modify")
        self.btn_modify.setObjectName("btnPrimary")
        self.btn_modify.clicked.connect(self._on_apply)
        btn_bar.addWidget(self.btn_modify)

        self.btn_apply = QPushButton("Apply")
        self.btn_apply.clicked.connect(self._on_apply)
        btn_bar.addWidget(self.btn_apply)

        btn_bar.addStretch()

        self.btn_cancel = QPushButton("Cancel")
        self.btn_cancel.clicked.connect(self.reject)
        btn_bar.addWidget(self.btn_cancel)

        layout.addLayout(btn_bar)

    def _populate_fields(self) -> None:
        if not self.gusset_data:
            return
        if "plate_thickness" in self.gusset_data:
            self.spn_thickness.setValue(float(self.gusset_data["plate_thickness"]))
        if "plate_width" in self.gusset_data:
            self.spn_width.setValue(float(self.gusset_data["plate_width"]))
        if "plate_height" in self.gusset_data:
            self.spn_height.setValue(float(self.gusset_data["plate_height"]))
        if "chamfer_size" in self.gusset_data:
            self.spn_chamfer.setValue(float(self.gusset_data["chamfer_size"]))
        if "brace1_bolt_rows" in self.gusset_data:
            self.spn_b1_rows.setValue(int(self.gusset_data["brace1_bolt_rows"]))
        if "brace1_bolt_pitch" in self.gusset_data:
            self.spn_b1_pitch.setValue(float(self.gusset_data["brace1_bolt_pitch"]))
        if "brace2_bolt_rows" in self.gusset_data:
            self.spn_b2_rows.setValue(int(self.gusset_data["brace2_bolt_rows"]))
        if "brace2_bolt_pitch" in self.gusset_data:
            self.spn_b2_pitch.setValue(float(self.gusset_data["brace2_bolt_pitch"]))
        if "weld_size" in self.gusset_data:
            self.spn_weld_size.setValue(float(self.gusset_data["weld_size"]))

    def get_data(self) -> Dict[str, Any]:
        dia1 = 20.0
        if "16" in self.cmb_b1_dia.currentText(): dia1 = 16.0
        elif "24" in self.cmb_b1_dia.currentText(): dia1 = 24.0
        elif "27" in self.cmb_b1_dia.currentText(): dia1 = 27.0

        dia2 = 20.0
        if "16" in self.cmb_b2_dia.currentText(): dia2 = 16.0
        elif "24" in self.cmb_b2_dia.currentText(): dia2 = 24.0
        elif "27" in self.cmb_b2_dia.currentText(): dia2 = 27.0

        return {
            "macro": "20",
            "plate_thickness": self.spn_thickness.value(),
            "plate_width": self.spn_width.value(),
            "plate_height": self.spn_height.value(),
            "chamfer_size": self.spn_chamfer.value(),
            "brace1_bolt_dia": dia1,
            "brace1_bolt_rows": self.spn_b1_rows.value(),
            "brace1_bolt_pitch": self.spn_b1_pitch.value(),
            "brace1_angle_deg": self.spn_b1_angle.value(),
            "brace2_bolt_dia": dia2,
            "brace2_bolt_rows": self.spn_b2_rows.value(),
            "brace2_bolt_pitch": self.spn_b2_pitch.value(),
            "brace2_angle_deg": self.spn_b2_angle.value(),
            "weld_size": self.spn_weld_size.value(),
            "has_stiffeners": self.chk_stiffener.isChecked(),
            "material": self.cmb_mat.currentText(),
            "class": "4",
        }

    def _on_apply(self) -> None:
        data = self.get_data()
        self.gusset_data.update(data)
        self.multi_brace_applied.emit(self.gusset_data)
        self.accept()
