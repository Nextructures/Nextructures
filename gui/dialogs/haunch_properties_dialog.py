"""
gui/dialogs/haunch_properties_dialog.py

Tekla Structures Component 40 (Beam to Column Haunch) & Component 106 (Apex Haunch) Properties Dialog.
Allows structural engineers and fabricators to adjust haunch geometry, tapered flange/web plates,
endplate dimensions, and tension/shear bolt patterns for portal frame eaves and apex joints.
"""

from __future__ import annotations
import os
from typing import Optional, Dict, Any
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel,
    QDoubleSpinBox, QSpinBox, QComboBox, QPushButton, QFrame,
    QTabWidget, QWidget
)
from PySide6.QtCore import Qt, Signal


class HaunchPropertiesDialog(QDialog):
    """Tekla Structures Component 40 (Haunch) Properties Dialog."""

    haunch_applied = Signal(dict)

    def __init__(self, haunch_data: Optional[Dict[str, Any]] = None, parent=None) -> None:
        super().__init__(parent)
        self.haunch_data = haunch_data or {}
        macro_num = self.haunch_data.get("macro", "40")
        self.setWindowTitle(f"Haunch Connection ({macro_num}) -- Tekla Structures 2022 Parity")
        self.resize(540, 480)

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

        # Header Title
        header = QHBoxLayout()
        macro_num = self.haunch_data.get("macro", "40")
        title_lbl = QLabel(f"Beam to Column Haunch (Component {macro_num})")
        title_lbl.setStyleSheet("font-size: 14px; font-weight: bold; color: #38bdf8;")
        header.addWidget(title_lbl)
        header.addStretch()
        comp_tag = QLabel(f"Macro ID: {macro_num}")
        comp_tag.setStyleSheet("color: #22c55e; font-weight: bold; font-size: 11px;")
        header.addWidget(comp_tag)
        layout.addLayout(header)

        # Tabs: Haunch Geometry, Endplate & Stiffeners, Bolts
        self.tabs = QTabWidget()

        # Tab 1: Haunch Geometry
        tab_geom = QWidget()
        l_geom = QGridLayout(tab_geom)
        l_geom.setContentsMargins(12, 12, 12, 12)
        l_geom.setSpacing(8)

        l_geom.addWidget(QLabel("Haunch Length Lh (mm):"), 0, 0)
        self.spn_length = QDoubleSpinBox()
        self.spn_length.setRange(200.0, 5000.0)
        self.spn_length.setValue(float(self.haunch_data.get("haunch_length", 1200.0)))
        l_geom.addWidget(self.spn_length, 0, 1)

        l_geom.addWidget(QLabel("Haunch Depth Dh (mm):"), 1, 0)
        self.spn_depth = QDoubleSpinBox()
        self.spn_depth.setRange(50.0, 2000.0)
        self.spn_depth.setValue(float(self.haunch_data.get("haunch_depth", 350.0)))
        l_geom.addWidget(self.spn_depth, 1, 1)

        l_geom.addWidget(QLabel("Haunch Flange Thickness tf (mm):"), 2, 0)
        self.spn_flg_th = QDoubleSpinBox()
        self.spn_flg_th.setRange(6.0, 60.0)
        self.spn_flg_th.setValue(float(self.haunch_data.get("haunch_flange_tf", 16.0)))
        l_geom.addWidget(self.spn_flg_th, 2, 1)

        l_geom.addWidget(QLabel("Haunch Flange Width bf (mm):"), 3, 0)
        self.spn_flg_w = QDoubleSpinBox()
        self.spn_flg_w.setRange(50.0, 600.0)
        self.spn_flg_w.setValue(float(self.haunch_data.get("haunch_flange_bf", 180.0)))
        l_geom.addWidget(self.spn_flg_w, 3, 1)

        l_geom.addWidget(QLabel("Haunch Web Thickness tw (mm):"), 4, 0)
        self.spn_web_th = QDoubleSpinBox()
        self.spn_web_th.setRange(5.0, 40.0)
        self.spn_web_th.setValue(float(self.haunch_data.get("haunch_web_tw", 10.0)))
        l_geom.addWidget(self.spn_web_th, 4, 1)

        self.tabs.addTab(tab_geom, "Haunch Geometry")

        # Tab 2: Endplate
        tab_ep = QWidget()
        l_ep = QGridLayout(tab_ep)
        l_ep.setContentsMargins(12, 12, 12, 12)
        l_ep.setSpacing(8)

        l_ep.addWidget(QLabel("Endplate Thickness tp (mm):"), 0, 0)
        self.spn_ep_th = QDoubleSpinBox()
        self.spn_ep_th.setRange(10.0, 60.0)
        self.spn_ep_th.setValue(float(self.haunch_data.get("endplate_thickness", 25.0)))
        l_ep.addWidget(self.spn_ep_th, 0, 1)

        l_ep.addWidget(QLabel("Endplate Width Wp (mm):"), 1, 0)
        self.spn_ep_w = QDoubleSpinBox()
        self.spn_ep_w.setRange(100.0, 800.0)
        self.spn_ep_w.setValue(float(self.haunch_data.get("endplate_width", 220.0)))
        l_ep.addWidget(self.spn_ep_w, 1, 1)

        l_ep.addWidget(QLabel("Plate Grade / Steel Spec:"), 2, 0)
        self.cmb_grade = QComboBox()
        self.cmb_grade.addItems(["A36 (Fy=250 MPa)", "A992 / S355 (Fy=355 MPa)", "S275JR", "Grade 50"])
        l_ep.addWidget(self.cmb_grade, 2, 1)

        self.tabs.addTab(tab_ep, "End Plate")

        # Tab 3: Bolts
        tab_bolt = QWidget()
        l_b = QGridLayout(tab_bolt)
        l_b.setContentsMargins(12, 12, 12, 12)
        l_b.setSpacing(8)

        l_b.addWidget(QLabel("Bolt Standard Size:"), 0, 0)
        self.cmb_bolt_dia = QComboBox()
        self.cmb_bolt_dia.addItems(["M16", "M20", "M24", "M27", "M30", "M36"])
        curr_dia = int(self.haunch_data.get("bolt_diameter", 24))
        idx_b = self.cmb_bolt_dia.findText(f"M{curr_dia}")
        if idx_b >= 0:
            self.cmb_bolt_dia.setCurrentIndex(idx_b)
        l_b.addWidget(self.cmb_bolt_dia, 0, 1)

        l_b.addWidget(QLabel("Number of Bolt Rows:"), 1, 0)
        self.spn_rows = QSpinBox()
        self.spn_rows.setRange(2, 12)
        self.spn_rows.setValue(int(self.haunch_data.get("bolt_rows", 4)))
        l_b.addWidget(self.spn_rows, 1, 1)

        l_b.addWidget(QLabel("Bolt Pitch Spacing (mm):"), 2, 0)
        self.spn_pitch = QDoubleSpinBox()
        self.spn_pitch.setRange(40.0, 200.0)
        self.spn_pitch.setValue(float(self.haunch_data.get("bolt_pitch", 90.0)))
        l_b.addWidget(self.spn_pitch, 2, 1)

        l_b.addWidget(QLabel("Transverse Gauge (mm):"), 3, 0)
        self.spn_gauge = QDoubleSpinBox()
        self.spn_gauge.setRange(60.0, 300.0)
        self.spn_gauge.setValue(float(self.haunch_data.get("bolt_gauge", 120.0)))
        l_b.addWidget(self.spn_gauge, 3, 1)

        self.tabs.addTab(tab_bolt, "Bolts")

        layout.addWidget(self.tabs)

        # Bottom Buttons
        btn_bar = QHBoxLayout()
        self.btn_modify = QPushButton("Modify")
        self.btn_modify.setObjectName("btnPrimary")
        self.btn_modify.clicked.connect(self._on_apply)
        btn_bar.addWidget(self.btn_modify)

        self.btn_apply = QPushButton("Apply")
        self.btn_apply.clicked.connect(self._on_apply)
        btn_bar.addWidget(self.btn_apply)

        btn_bar.addStretch()

        self.btn_close = QPushButton("Cancel")
        self.btn_close.clicked.connect(self.reject)
        btn_bar.addWidget(self.btn_close)

        layout.addLayout(btn_bar)

    def _populate_fields(self) -> None:
        pass

    def get_data(self) -> Dict[str, Any]:
        dia_txt = self.cmb_bolt_dia.currentText()
        dia_val = float(dia_txt.replace("M", ""))
        return {
            "haunch_length": self.spn_length.value(),
            "haunch_depth": self.spn_depth.value(),
            "haunch_flange_tf": self.spn_flg_th.value(),
            "haunch_flange_bf": self.spn_flg_w.value(),
            "haunch_web_tw": self.spn_web_th.value(),
            "endplate_thickness": self.spn_ep_th.value(),
            "endplate_width": self.spn_ep_w.value(),
            "bolt_diameter": dia_val,
            "bolt_rows": self.spn_rows.value(),
            "bolt_pitch": self.spn_pitch.value(),
            "bolt_gauge": self.spn_gauge.value(),
            "macro": self.haunch_data.get("macro", "40"),
        }

    def _on_apply(self) -> None:
        updated = self.get_data()
        self.haunch_data.update(updated)
        self.haunch_applied.emit(self.haunch_data)
        self.accept()
