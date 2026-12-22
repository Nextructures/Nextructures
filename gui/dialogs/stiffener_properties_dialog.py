"""
gui/dialogs/stiffener_properties_dialog.py

Tekla Structures 2022 Component 1003 Stiffener Properties Dialog.
Enables parametric configuration of column/beam web stiffeners,
corner weld access chamfers/clips, weld sizes, and arrangement.
"""

from __future__ import annotations
import os
from typing import Optional, Dict, Any

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QWidget, QGroupBox,
    QFormLayout, QDoubleSpinBox, QComboBox, QPushButton, QLabel
)
from PySide6.QtCore import Qt, Signal


class StiffenerPropertiesDialog(QDialog):
    """
    Tekla Structures Component 1003 (Stiffeners) Properties Dialog.
    """
    stiffener_modified = Signal(dict)

    def __init__(self, current_data: Optional[Dict[str, Any]] = None, parent=None, viewport=None):
        super().__init__(parent)
        self.viewport = viewport
        self.current_data = current_data or {}
        self.setWindowTitle("Tekla Stiffener Properties (1003)")
        self.resize(460, 480)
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
            QDoubleSpinBox, QComboBox {
                background-color: #0f172a;
                border: 1px solid #334155;
                border-radius: 4px;
                color: #f1f5f9;
                padding: 4px 8px;
                min-height: 24px;
                font-size: 12px;
            }
            QDoubleSpinBox:focus, QComboBox:focus {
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

        # 1. Plate Dimensions & Material
        grp_plate = QGroupBox("Stiffener Plate Geometry")
        f_plate = QFormLayout(grp_plate)
        f_plate.setSpacing(6)

        self.spin_thickness = QDoubleSpinBox()
        self.spin_thickness.setRange(4.0, 100.0)
        self.spin_thickness.setValue(float(self.current_data.get("plate_thickness", 12.0)))
        self.spin_thickness.setSuffix(" mm")
        f_plate.addRow("Plate Thickness:", self.spin_thickness)

        self.spin_width = QDoubleSpinBox()
        self.spin_width.setRange(20.0, 1000.0)
        self.spin_width.setValue(float(self.current_data.get("plate_width", 95.0)))
        self.spin_width.setSuffix(" mm")
        f_plate.addRow("Plate Width:", self.spin_width)

        self.spin_height = QDoubleSpinBox()
        self.spin_height.setRange(50.0, 2000.0)
        self.spin_height.setValue(float(self.current_data.get("plate_height", 270.0)))
        self.spin_height.setSuffix(" mm")
        f_plate.addRow("Plate Height:", self.spin_height)

        self.combo_arrangement = QComboBox()
        self.combo_arrangement.addItems(["Both Sides (Double)", "Single Side (Left)", "Single Side (Right)"])
        arr_val = str(self.current_data.get("arrangement", "Both Sides"))
        if "Both" in arr_val:
            self.combo_arrangement.setCurrentIndex(0)
        elif "Left" in arr_val:
            self.combo_arrangement.setCurrentIndex(1)
        elif "Right" in arr_val or "Single" in arr_val:
            self.combo_arrangement.setCurrentIndex(2)
        f_plate.addRow("Arrangement:", self.combo_arrangement)

        self.combo_coverage = QComboBox()
        self.combo_coverage.addItems(["Full Depth", "Partial Depth"])
        cov_val = self.current_data.get("coverage", "Full Depth")
        idx_cov = self.combo_coverage.findText(cov_val)
        if idx_cov >= 0:
            self.combo_coverage.setCurrentIndex(idx_cov)
        f_plate.addRow("Coverage:", self.combo_coverage)

        self.combo_material = QComboBox()
        self.combo_material.addItems(["A36", "S355JR", "A992", "Grade 50"])
        mat_val = self.current_data.get("material", "A36")
        idx_mat = self.combo_material.findText(mat_val)
        if idx_mat >= 0:
            self.combo_material.setCurrentIndex(idx_mat)
        f_plate.addRow("Material:", self.combo_material)

        self.combo_class = QComboBox()
        self.combo_class.addItems(["5 (Magenta)", "1 (Silver)", "2 (Red)", "3 (Green)", "4 (Yellow)", "7 (Orange)"])
        f_plate.addRow("Class:", self.combo_class)

        layout.addWidget(grp_plate)

        # 2. Corner Weld Access Clips (Chamfers)
        grp_clips = QGroupBox("Corner Weld Access Clips (Chamfers)")
        f_clips = QFormLayout(grp_clips)
        f_clips.setSpacing(6)

        self.spin_chamfer_x = QDoubleSpinBox()
        self.spin_chamfer_x.setRange(0.0, 100.0)
        self.spin_chamfer_x.setValue(float(self.current_data.get("chamfer_x", 25.0)))
        self.spin_chamfer_x.setSuffix(" mm")
        f_clips.addRow("Chamfer / Clip Dx:", self.spin_chamfer_x)

        self.spin_chamfer_y = QDoubleSpinBox()
        self.spin_chamfer_y.setRange(0.0, 100.0)
        self.spin_chamfer_y.setValue(float(self.current_data.get("chamfer_y", 25.0)))
        self.spin_chamfer_y.setSuffix(" mm")
        f_clips.addRow("Chamfer / Clip Dy:", self.spin_chamfer_y)

        layout.addWidget(grp_clips)

        # 3. Welding
        grp_weld = QGroupBox("Welding")
        f_weld = QFormLayout(grp_weld)
        f_weld.setSpacing(6)

        self.spin_weld_size = QDoubleSpinBox()
        self.spin_weld_size.setRange(3.0, 30.0)
        self.spin_weld_size.setValue(float(self.current_data.get("weld_size", 6.0)))
        self.spin_weld_size.setSuffix(" mm")
        f_weld.addRow("Fillet Weld Size:", self.spin_weld_size)

        layout.addWidget(grp_weld)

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
        """Returns the dictionary of configured stiffener parameters."""
        arr = "Both Sides" if "Both" in self.combo_arrangement.currentText() else "Single Side"
        return {
            "macro": "1003",
            "name": "Stiffeners (1003)",
            "plate_thickness": self.spin_thickness.value(),
            "plate_width": self.spin_width.value(),
            "plate_height": self.spin_height.value(),
            "arrangement": arr,
            "coverage": self.combo_coverage.currentText(),
            "material": self.combo_material.currentText(),
            "class": "5",
            "chamfer_x": self.spin_chamfer_x.value(),
            "chamfer_y": self.spin_chamfer_y.value(),
            "weld_size": self.spin_weld_size.value()
        }

    def get_stiffener_data(self) -> Dict[str, Any]:
        return self.get_values()

    def _on_modify(self):
        vals = self.get_values()
        self.stiffener_modified.emit(vals)
        if self.current_data:
            self.current_data.update(vals)
        if self.viewport:
            self.viewport.update()

    def _on_apply(self):
        vals = self.get_values()
        self.stiffener_modified.emit(vals)
        if self.current_data:
            self.current_data.update(vals)
        if self.viewport:
            self.viewport.update()

    def _on_ok(self):
        self._on_modify()
        self.accept()
