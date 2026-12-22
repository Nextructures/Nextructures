"""
gui/dialogs/apex_haunch_dialog.py

Tekla Structures Component 106 (Portal Frame Rafter Apex Haunch) Properties Dialog.
Allows structural detailers to configure symmetrical/single haunches, ridge cap plates,
apex endplates, and tension/shear bolt rows connecting pitched rafters at portal frame apexes.
"""

from __future__ import annotations
import os
from typing import Optional, Dict, Any
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel,
    QDoubleSpinBox, QSpinBox, QComboBox, QCheckBox, QPushButton, QFrame,
    QTabWidget, QWidget
)
from PySide6.QtCore import Qt, Signal


class ApexHaunchDialog(QDialog):
    """Tekla Structures Component 106 (Apex Haunch) Properties Dialog."""

    apex_haunch_applied = Signal(dict)

    def __init__(self, apex_data: Optional[Dict[str, Any]] = None, parent=None) -> None:
        super().__init__(parent)
        self.apex_data = apex_data or {}
        self.setWindowTitle("Apex Haunch Connection (106) -- Tekla Structures 2022 Parity")
        self.resize(550, 500)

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
                padding: 8px 16px;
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
            QCheckBox {
                color: #cbd5e1;
                font-size: 12px;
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

        # Header Info Banner
        header = QLabel("Tekla Component 106: Portal Frame Rafter Apex Haunch")
        header.setStyleSheet("font-size: 14px; font-weight: bold; color: #38bdf8; margin-bottom: 4px;")
        layout.addWidget(header)

        # Tabs
        self.tabs = QTabWidget()

        # Tab 1: Haunch Geometry
        tab_geom = QWidget()
        grid_geom = QGridLayout(tab_geom)
        grid_geom.setContentsMargins(16, 16, 16, 16)
        grid_geom.setSpacing(10)

        grid_geom.addWidget(QLabel("Haunch Length (mm):"), 0, 0)
        self.spn_length = QDoubleSpinBox()
        self.spn_length.setRange(300.0, 5000.0)
        self.spn_length.setValue(1200.0)
        grid_geom.addWidget(self.spn_length, 0, 1)

        grid_geom.addWidget(QLabel("Haunch Depth at Apex (mm):"), 1, 0)
        self.spn_depth = QDoubleSpinBox()
        self.spn_depth.setRange(100.0, 2000.0)
        self.spn_depth.setValue(350.0)
        grid_geom.addWidget(self.spn_depth, 1, 1)

        grid_geom.addWidget(QLabel("Haunch Flange Width (mm):"), 2, 0)
        self.spn_flange_bf = QDoubleSpinBox()
        self.spn_flange_bf.setRange(80.0, 600.0)
        self.spn_flange_bf.setValue(180.0)
        grid_geom.addWidget(self.spn_flange_bf, 2, 1)

        grid_geom.addWidget(QLabel("Haunch Flange Thickness (mm):"), 3, 0)
        self.spn_flange_tf = QDoubleSpinBox()
        self.spn_flange_tf.setRange(6.0, 60.0)
        self.spn_flange_tf.setValue(15.0)
        grid_geom.addWidget(self.spn_flange_tf, 3, 1)

        grid_geom.addWidget(QLabel("Haunch Web Thickness (mm):"), 4, 0)
        self.spn_web_tw = QDoubleSpinBox()
        self.spn_web_tw.setRange(5.0, 40.0)
        self.spn_web_tw.setValue(10.0)
        grid_geom.addWidget(self.spn_web_tw, 4, 1)

        self.chk_symmetrical = QCheckBox("Symmetrical Haunches (Both Rafters)")
        self.chk_symmetrical.setChecked(True)
        grid_geom.addWidget(self.chk_symmetrical, 5, 0, 1, 2)

        grid_geom.addWidget(QLabel("Roof Pitch Angle (\u00b0):"), 6, 0)
        self.spn_roof_pitch = QDoubleSpinBox()
        self.spn_roof_pitch.setRange(1.0, 60.0)
        self.spn_roof_pitch.setValue(10.0)
        self.spn_roof_pitch.setSuffix("\u00b0")
        grid_geom.addWidget(self.spn_roof_pitch, 6, 1)

        self.tabs.addTab(tab_geom, "Haunch Geometry")

        # Tab 2: Endplate & Bolts
        tab_ep = QWidget()
        grid_ep = QGridLayout(tab_ep)
        grid_ep.setContentsMargins(16, 16, 16, 16)
        grid_ep.setSpacing(10)

        grid_ep.addWidget(QLabel("Endplate Thickness (mm):"), 0, 0)
        self.spn_ep_th = QDoubleSpinBox()
        self.spn_ep_th.setRange(10.0, 80.0)
        self.spn_ep_th.setValue(25.0)
        grid_ep.addWidget(self.spn_ep_th, 0, 1)

        grid_ep.addWidget(QLabel("Endplate Width (mm):"), 1, 0)
        self.spn_ep_w = QDoubleSpinBox()
        self.spn_ep_w.setRange(100.0, 600.0)
        self.spn_ep_w.setValue(220.0)
        grid_ep.addWidget(self.spn_ep_w, 1, 1)

        grid_ep.addWidget(QLabel("Bolt Diameter:"), 2, 0)
        self.cmb_bolt_dia = QComboBox()
        self.cmb_bolt_dia.addItems(["M20", "M24", "M27", "M30"])
        self.cmb_bolt_dia.setCurrentText("M24")
        grid_ep.addWidget(self.cmb_bolt_dia, 2, 1)

        grid_ep.addWidget(QLabel("Bolt Rows:"), 3, 0)
        self.spn_bolt_rows = QSpinBox()
        self.spn_bolt_rows.setRange(2, 10)
        self.spn_bolt_rows.setValue(4)
        grid_ep.addWidget(self.spn_bolt_rows, 3, 1)

        grid_ep.addWidget(QLabel("Bolt Vertical Pitch (mm):"), 4, 0)
        self.spn_bolt_pitch = QDoubleSpinBox()
        self.spn_bolt_pitch.setRange(50.0, 200.0)
        self.spn_bolt_pitch.setValue(90.0)
        grid_ep.addWidget(self.spn_bolt_pitch, 4, 1)

        grid_ep.addWidget(QLabel("Bolt Transverse Gauge (mm):"), 5, 0)
        self.spn_bolt_gauge = QDoubleSpinBox()
        self.spn_bolt_gauge.setRange(60.0, 300.0)
        self.spn_bolt_gauge.setValue(120.0)
        grid_ep.addWidget(self.spn_bolt_gauge, 5, 1)

        self.tabs.addTab(tab_ep, "Endplate & Bolts")

        # Tab 3: Cap Plate & Stiffeners
        tab_stiff = QWidget()
        grid_stiff = QGridLayout(tab_stiff)
        grid_stiff.setContentsMargins(16, 16, 16, 16)
        grid_stiff.setSpacing(10)

        self.chk_cap_plate = QCheckBox("Add Ridge Cap Plate")
        self.chk_cap_plate.setChecked(True)
        grid_stiff.addWidget(self.chk_cap_plate, 0, 0, 1, 2)

        grid_stiff.addWidget(QLabel("Cap Plate Thickness (mm):"), 1, 0)
        self.spn_cap_th = QDoubleSpinBox()
        self.spn_cap_th.setRange(6.0, 30.0)
        self.spn_cap_th.setValue(10.0)
        grid_stiff.addWidget(self.spn_cap_th, 1, 1)

        grid_stiff.addWidget(QLabel("Material:"), 2, 0)
        self.cmb_mat = QComboBox()
        self.cmb_mat.addItems(["A36", "S275", "S355", "Grade 50"])
        grid_stiff.addWidget(self.cmb_mat, 2, 1)

        grid_stiff.addWidget(QLabel("Fillet Weld Size (mm):"), 3, 0)
        self.spn_weld_size = QDoubleSpinBox()
        self.spn_weld_size.setRange(4.0, 25.0)
        self.spn_weld_size.setValue(8.0)
        grid_stiff.addWidget(self.spn_weld_size, 3, 1)

        self.tabs.addTab(tab_stiff, "Cap Plate & Welds")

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
        if not self.apex_data:
            return
        if "haunch_length" in self.apex_data:
            self.spn_length.setValue(float(self.apex_data["haunch_length"]))
        if "haunch_depth" in self.apex_data:
            self.spn_depth.setValue(float(self.apex_data["haunch_depth"]))
        if "haunch_flange_bf" in self.apex_data:
            self.spn_flange_bf.setValue(float(self.apex_data["haunch_flange_bf"]))
        if "haunch_flange_tf" in self.apex_data:
            self.spn_flange_tf.setValue(float(self.apex_data["haunch_flange_tf"]))
        if "haunch_web_tw" in self.apex_data:
            self.spn_web_tw.setValue(float(self.apex_data["haunch_web_tw"]))
        if "is_symmetrical" in self.apex_data:
            self.chk_symmetrical.setChecked(bool(self.apex_data["is_symmetrical"]))
        if "roof_pitch_deg" in self.apex_data:
            self.spn_roof_pitch.setValue(float(self.apex_data["roof_pitch_deg"]))
        if "endplate_thickness" in self.apex_data:
            self.spn_ep_th.setValue(float(self.apex_data["endplate_thickness"]))
        if "endplate_width" in self.apex_data:
            self.spn_ep_w.setValue(float(self.apex_data["endplate_width"]))
        if "bolt_rows" in self.apex_data:
            self.spn_bolt_rows.setValue(int(self.apex_data["bolt_rows"]))
        if "bolt_pitch" in self.apex_data:
            self.spn_bolt_pitch.setValue(float(self.apex_data["bolt_pitch"]))
        if "bolt_gauge" in self.apex_data:
            self.spn_bolt_gauge.setValue(float(self.apex_data["bolt_gauge"]))
        if "has_cap_plate" in self.apex_data:
            self.chk_cap_plate.setChecked(bool(self.apex_data["has_cap_plate"]))

    def get_data(self) -> Dict[str, Any]:
        dia_str = self.cmb_bolt_dia.currentText()
        dia = 24.0
        if "20" in dia_str: dia = 20.0
        elif "24" in dia_str: dia = 24.0
        elif "27" in dia_str: dia = 27.0
        elif "30" in dia_str: dia = 30.0

        return {
            "macro": "106",
            "haunch_length": self.spn_length.value(),
            "haunch_depth": self.spn_depth.value(),
            "haunch_flange_bf": self.spn_flange_bf.value(),
            "haunch_flange_tf": self.spn_flange_tf.value(),
            "haunch_web_tw": self.spn_web_tw.value(),
            "is_symmetrical": self.chk_symmetrical.isChecked(),
            "roof_pitch_deg": self.spn_roof_pitch.value(),
            "endplate_thickness": self.spn_ep_th.value(),
            "endplate_width": self.spn_ep_w.value(),
            "bolt_diameter": dia,
            "bolt_rows": self.spn_bolt_rows.value(),
            "bolt_pitch": self.spn_bolt_pitch.value(),
            "bolt_gauge": self.spn_bolt_gauge.value(),
            "has_cap_plate": self.chk_cap_plate.isChecked(),
            "cap_plate_thickness": self.spn_cap_th.value(),
            "material": self.cmb_mat.currentText(),
            "weld_size": self.spn_weld_size.value(),
        }

    def _on_apply(self) -> None:
        data = self.get_data()
        self.apex_data.update(data)
        self.apex_haunch_applied.emit(self.apex_data)
        self.accept()
