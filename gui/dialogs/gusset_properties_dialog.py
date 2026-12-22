"""
gui/dialogs/gusset_properties_dialog.py

Tekla Structures 2022 Component 11 (Bracing Gusset Plate) Properties Dialog.
Enables parametric configuration of diagonal brace connection plates,
corner chamfers, bolt patterns along the brace axis, and boundary welds.
"""

from __future__ import annotations
import os
from typing import Optional, Dict, Any

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QWidget, QGroupBox,
    QFormLayout, QDoubleSpinBox, QSpinBox, QComboBox, QPushButton, QLabel
)
from PySide6.QtCore import Qt, Signal


class GussetPropertiesDialog(QDialog):
    """
    Tekla Structures Component 11 (Bracing Gusset Plate) Properties Dialog.
    """
    gusset_modified = Signal(dict)

    def __init__(self, current_data: Optional[Dict[str, Any]] = None, parent=None, viewport=None):
        super().__init__(parent)
        self.viewport = viewport
        self.current_data = current_data or {}
        self.setWindowTitle("Tekla Bracing Gusset Properties (11)")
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

        # 1. Gusset Plate Geometry
        grp_plate = QGroupBox("Gusset Plate Geometry")
        f_plate = QFormLayout(grp_plate)
        f_plate.setSpacing(6)

        self.spin_thickness = QDoubleSpinBox()
        self.spin_thickness.setRange(4.0, 100.0)
        self.spin_thickness.setValue(float(self.current_data.get("plate_thickness", 12.0)))
        self.spin_thickness.setSuffix(" mm")
        f_plate.addRow("Plate Thickness:", self.spin_thickness)

        self.spin_width = QDoubleSpinBox()
        self.spin_width.setRange(100.0, 2000.0)
        self.spin_width.setValue(float(self.current_data.get("plate_width", 350.0)))
        self.spin_width.setSuffix(" mm")
        f_plate.addRow("Plate Width (along beam):", self.spin_width)

        self.spin_height = QDoubleSpinBox()
        self.spin_height.setRange(100.0, 2000.0)
        self.spin_height.setValue(float(self.current_data.get("plate_height", 350.0)))
        self.spin_height.setSuffix(" mm")
        f_plate.addRow("Plate Height (along column):", self.spin_height)

        self.spin_chamfer = QDoubleSpinBox()
        self.spin_chamfer.setRange(0.0, 200.0)
        self.spin_chamfer.setValue(float(self.current_data.get("chamfer_size", 50.0)))
        self.spin_chamfer.setSuffix(" mm")
        f_plate.addRow("Corner Chamfer:", self.spin_chamfer)

        self.combo_material = QComboBox()
        self.combo_material.addItems(["A36", "S355JR", "A992", "Grade 50"])
        mat_val = self.current_data.get("material", "A36")
        idx_mat = self.combo_material.findText(mat_val)
        if idx_mat >= 0:
            self.combo_material.setCurrentIndex(idx_mat)
        f_plate.addRow("Material:", self.combo_material)

        self.combo_class = QComboBox()
        self.combo_class.addItems(["4 (Yellow)", "1 (Silver)", "2 (Red)", "3 (Green)", "5 (Magenta)"])
        f_plate.addRow("Class:", self.combo_class)

        layout.addWidget(grp_plate)

        # 2. Brace Fasteners (Bolts)
        grp_bolts = QGroupBox("Brace Fastener Group")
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
        f_bolts.addRow("Bolt Rows (along brace):", self.spin_rows)

        self.spin_pitch = QDoubleSpinBox()
        self.spin_pitch.setRange(30.0, 200.0)
        self.spin_pitch.setValue(float(self.current_data.get("bolt_pitch", 75.0)))
        self.spin_pitch.setSuffix(" mm")
        f_bolts.addRow("Bolt Pitch:", self.spin_pitch)

        self.spin_edge_dist = QDoubleSpinBox()
        self.spin_edge_dist.setRange(20.0, 150.0)
        self.spin_edge_dist.setValue(float(self.current_data.get("edge_distance", 40.0)))
        self.spin_edge_dist.setSuffix(" mm")
        f_bolts.addRow("Edge Distance:", self.spin_edge_dist)

        layout.addWidget(grp_bolts)

        # 3. Welds (to Beam and Column)
        grp_weld = QGroupBox("Boundary Welds")
        f_weld = QFormLayout(grp_weld)
        f_weld.setSpacing(6)

        self.spin_weld_beam = QDoubleSpinBox()
        self.spin_weld_beam.setRange(3.0, 30.0)
        self.spin_weld_beam.setValue(float(self.current_data.get("weld_size_beam", 8.0)))
        self.spin_weld_beam.setSuffix(" mm")
        f_weld.addRow("Weld to Beam (Fillet):", self.spin_weld_beam)

        self.spin_weld_col = QDoubleSpinBox()
        self.spin_weld_col.setRange(3.0, 30.0)
        self.spin_weld_col.setValue(float(self.current_data.get("weld_size_column", 8.0)))
        self.spin_weld_col.setSuffix(" mm")
        f_weld.addRow("Weld to Column (Fillet):", self.spin_weld_col)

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
        """Returns the dictionary of configured gusset plate parameters."""
        return {
            "macro": "11",
            "name": "Bracing gusset (11)",
            "plate_thickness": self.spin_thickness.value(),
            "plate_width": self.spin_width.value(),
            "plate_height": self.spin_height.value(),
            "chamfer_size": self.spin_chamfer.value(),
            "material": self.combo_material.currentText(),
            "class": "4",
            "bolt_size": self.combo_bolt_size.currentText(),
            "bolt_rows": self.spin_rows.value(),
            "bolt_pitch": self.spin_pitch.value(),
            "edge_distance": self.spin_edge_dist.value(),
            "weld_size_beam": self.spin_weld_beam.value(),
            "weld_size_column": self.spin_weld_col.value(),
            "weld_size": max(self.spin_weld_beam.value(), self.spin_weld_col.value()),
        }

    def get_gusset_data(self) -> Dict[str, Any]:
        return self.get_values()

    def _on_modify(self):
        vals = self.get_values()
        self.gusset_modified.emit(vals)
        if self.current_data:
            self.current_data.update(vals)
        if self.viewport:
            self.viewport.update()

    def _on_apply(self):
        vals = self.get_values()
        self.gusset_modified.emit(vals)
        if self.current_data:
            self.current_data.update(vals)
        if self.viewport:
            self.viewport.update()

    def _on_ok(self):
        self._on_modify()
        self.accept()
