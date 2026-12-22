"""
gui/dialogs/clip_angle_properties_dialog.py

Tekla Structures 2022 Component 141 Two-Sided Clip Angle Properties Dialog.
Enables parametric configuration of double angle shear connections,
angle profiles, bolt patterns (rows, pitch, gauge), and welding.
"""

from __future__ import annotations
import os
from typing import Optional, Dict, Any

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QWidget, QGroupBox,
    QFormLayout, QDoubleSpinBox, QSpinBox, QComboBox, QPushButton, QLabel
)
from PySide6.QtCore import Qt, Signal


class ClipAnglePropertiesDialog(QDialog):
    """
    Tekla Structures Component 141 (Two-Sided Clip Angle) Properties Dialog.
    """
    clip_angle_modified = Signal(dict)

    def __init__(self, current_data: Optional[Dict[str, Any]] = None, parent=None, viewport=None):
        super().__init__(parent)
        self.viewport = viewport
        self.current_data = current_data or {}
        self.setWindowTitle("Tekla Two-Sided Clip Angle Properties (141)")
        self.resize(480, 520)
        self.setStyleSheet("""
            QDialog {
                background-color: #1e293b;
                color: #f1f5f9;
                font-family: 'Segoe UI', Arial, sans-serif;
            }
            QGroupBox {
                border: 1px solid #334155;
                border-radius: 6px;
                margin-top: 10px;
                padding-top: 14px;
                font-weight: bold;
                color: #38bdf8;
                font-size: 12px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                subcontrol-position: top left;
                left: 8px;
                padding: 0 4px;
            }
            QLabel {
                color: #cbd5e1;
                font-size: 12px;
            }
            QDoubleSpinBox, QSpinBox, QComboBox {
                background-color: #0f172a;
                border: 1px solid #334155;
                border-radius: 4px;
                color: #f1f5f9;
                padding: 4px 8px;
                min-height: 24px;
                font-size: 12px;
            }
            QDoubleSpinBox:focus, QSpinBox:focus, QComboBox:focus {
                border: 1px solid #0284c7;
            }
            QPushButton {
                background-color: #0284c7;
                color: white;
                border: none;
                border-radius: 4px;
                padding: 6px 16px;
                font-weight: 600;
                font-size: 12px;
            }
            QPushButton:hover {
                background-color: #0369a1;
            }
            QPushButton:pressed {
                background-color: #075985;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setSpacing(10)

        # 1. Angle Profiles & Material
        grp_angle = QGroupBox("Angle Geometry")
        f_angle = QFormLayout(grp_angle)
        f_angle.setSpacing(6)

        self.combo_angle = QComboBox()
        self.combo_angle.addItems(["L100*100*10", "L90*90*8", "L125*75*10", "L4X4X1/2", "L4X4X3/8", "L3X3X5/16"])
        ang_val = self.current_data.get("profile", "L100*100*10")
        idx_ang = self.combo_angle.findText(ang_val)
        if idx_ang >= 0:
            self.combo_angle.setCurrentIndex(idx_ang)
        f_angle.addRow("Angle Profile:", self.combo_angle)

        self.spin_length = QDoubleSpinBox()
        self.spin_length.setRange(50.0, 1000.0)
        self.spin_length.setValue(float(self.current_data.get("length", 230.0)))
        self.spin_length.setSuffix(" mm")
        f_angle.addRow("Angle Length:", self.spin_length)

        self.combo_material = QComboBox()
        self.combo_material.addItems(["A36", "S355JR", "A992"])
        mat_val = self.current_data.get("material", "A36")
        idx_mat = self.combo_material.findText(mat_val)
        if idx_mat >= 0:
            self.combo_material.setCurrentIndex(idx_mat)
        f_angle.addRow("Material:", self.combo_material)

        self.combo_class = QComboBox()
        self.combo_class.addItems(["3 (Green)", "1 (Silver)", "2 (Red)", "4 (Yellow)", "5 (Magenta)"])
        f_angle.addRow("Class:", self.combo_class)

        layout.addWidget(grp_angle)

        # 2. Bolt Group Parameters
        grp_bolts = QGroupBox("Bolt Patterns")
        f_bolts = QFormLayout(grp_bolts)
        f_bolts.setSpacing(6)

        self.combo_bolt_size = QComboBox()
        self.combo_bolt_size.addItems(["M20", "M16", "M24", "3/4\"", "7/8\""])
        bsize_val = self.current_data.get("bolt_size", "M20")
        idx_bs = self.combo_bolt_size.findText(bsize_val)
        if idx_bs >= 0:
            self.combo_bolt_size.setCurrentIndex(idx_bs)
        f_bolts.addRow("Bolt Size:", self.combo_bolt_size)

        self.spin_rows = QSpinBox()
        self.spin_rows.setRange(1, 10)
        self.spin_rows.setValue(int(self.current_data.get("bolt_rows", 3)))
        f_bolts.addRow("Bolt Rows:", self.spin_rows)

        self.spin_pitch = QDoubleSpinBox()
        self.spin_pitch.setRange(30.0, 200.0)
        self.spin_pitch.setValue(float(self.current_data.get("bolt_pitch", 75.0)))
        self.spin_pitch.setSuffix(" mm")
        f_bolts.addRow("Bolt Pitch:", self.spin_pitch)

        self.spin_gauge = QDoubleSpinBox()
        self.spin_gauge.setRange(50.0, 300.0)
        self.spin_gauge.setValue(float(self.current_data.get("support_gauge", self.current_data.get("bolt_gauge", 100.0))))
        self.spin_gauge.setSuffix(" mm")
        f_bolts.addRow("Support Gauge:", self.spin_gauge)

        layout.addWidget(grp_bolts)

        # 3. Connection Type & Welds
        grp_conn = QGroupBox("Primary Support Connection")
        f_conn = QFormLayout(grp_conn)
        f_conn.setSpacing(6)

        self.combo_primary_conn = QComboBox()
        self.combo_primary_conn.addItems(["Bolted to Support", "Welded to Support"])
        pconn_val = str(self.current_data.get("primary_joint", self.current_data.get("primary_connection", "Bolted to Support")))
        if "Weld" in pconn_val:
            self.combo_primary_conn.setCurrentIndex(1)
        else:
            self.combo_primary_conn.setCurrentIndex(0)
        self.combo_joint = self.combo_primary_conn
        f_conn.addRow("Primary Joint:", self.combo_primary_conn)

        self.spin_weld_size = QDoubleSpinBox()
        self.spin_weld_size.setRange(3.0, 20.0)
        self.spin_weld_size.setValue(float(self.current_data.get("weld_size", 6.0)))
        self.spin_weld_size.setSuffix(" mm")
        f_conn.addRow("Fillet Weld Size:", self.spin_weld_size)

        layout.addWidget(grp_conn)

        # Action Buttons
        btn_box = QHBoxLayout()
        self.btn_modify = QPushButton("Modify")
        self.btn_modify.clicked.connect(self._on_modify)
        btn_box.addWidget(self.btn_modify)

        self.btn_apply = QPushButton("Apply")
        self.btn_apply.clicked.connect(self._on_apply)
        btn_box.addWidget(self.btn_apply)

        self.btn_ok = QPushButton("OK")
        self.btn_ok.setStyleSheet("background-color: #10b981; color: white;")
        self.btn_ok.clicked.connect(self._on_ok)
        btn_box.addWidget(self.btn_ok)

        btn_box.addStretch()

        self.btn_cancel = QPushButton("Cancel")
        self.btn_cancel.setStyleSheet("background-color: #475569; color: white;")
        self.btn_cancel.clicked.connect(self.reject)
        btn_box.addWidget(self.btn_cancel)

        layout.addLayout(btn_box)

    def get_values(self) -> Dict[str, Any]:
        """Returns the dictionary of configured clip angle parameters."""
        p_joint = "Bolted" if "Bolt" in self.combo_primary_conn.currentText() else "Welded"
        return {
            "macro": "141",
            "name": "Two-sided clip angle (141)",
            "profile": self.combo_angle.currentText(),
            "length": self.spin_length.value(),
            "material": self.combo_material.currentText(),
            "class": "3",
            "bolt_size": self.combo_bolt_size.currentText(),
            "bolt_rows": self.spin_rows.value(),
            "bolt_pitch": self.spin_pitch.value(),
            "bolt_gauge": self.spin_gauge.value(),
            "support_gauge": self.spin_gauge.value(),
            "primary_connection": self.combo_primary_conn.currentText(),
            "primary_joint": p_joint,
            "weld_size": self.spin_weld_size.value()
        }

    def get_clip_angle_data(self) -> Dict[str, Any]:
        return self.get_values()

    def _on_modify(self):
        vals = self.get_values()
        self.clip_angle_modified.emit(vals)
        if self.current_data:
            self.current_data.update(vals)
        if self.viewport:
            self.viewport.update()

    def _on_apply(self):
        vals = self.get_values()
        self.clip_angle_modified.emit(vals)
        if self.current_data:
            self.current_data.update(vals)
        if self.viewport:
            self.viewport.update()

    def _on_ok(self):
        self._on_modify()
        self.accept()
