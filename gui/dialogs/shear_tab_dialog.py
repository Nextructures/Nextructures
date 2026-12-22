"""
gui/dialogs/shear_tab_dialog.py

Tekla Structures 2022 Component 146 Shear Plate Simple (Fin Plate / Shear Tab) Properties Dialog.
Enables parametric configuration of:
- Fin plate dimensions (thickness, width, length)
- Fastener array (bolt diameter, rows, pitch, edge distance)
- Slotted holes for thermal/erection tolerance (standard round, short slot, long slot)
- Top and bottom beam flange copes (notches, snips, depths, lengths)
- Boundary shop fillet welds to primary member.

Strict zero-emoji compliance.
"""

from __future__ import annotations
import os
from typing import Optional, Dict, Any

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QWidget, QGroupBox,
    QFormLayout, QGridLayout, QDoubleSpinBox, QSpinBox, QComboBox,
    QCheckBox, QPushButton, QLabel, QTabWidget
)
from PySide6.QtCore import Qt, Signal


class ShearTabDialog(QDialog):
    """Tekla Structures Component 146 Shear Plate Simple Properties Dialog."""

    shear_tab_modified = Signal(dict)

    def __init__(self, current_data: Optional[Dict[str, Any]] = None, parent=None, viewport=None) -> None:
        super().__init__(parent)
        self.viewport = viewport
        self.current_data = current_data or {}
        self.setWindowTitle("Tekla Shear Plate Simple (146) Properties")
        self.resize(500, 500)

        self._setup_style()
        self._init_ui()
        self._populate_fields()

    def _setup_style(self) -> None:
        self.setStyleSheet("""
            QDialog {
                background-color: #0f172a;
                color: #f1f5f9;
                font-family: 'Segoe UI', Arial, sans-serif;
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
                padding: 5px 8px;
                min-height: 22px;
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
                padding: 6px 16px;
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
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(10)

        header = QLabel("Tekla Component 146: Shear Plate Simple (Fin Plate)")
        header.setStyleSheet("font-size: 13px; font-weight: bold; color: #38bdf8; margin-bottom: 2px;")
        layout.addWidget(header)

        self.tabs = QTabWidget()

        # Tab 1: Plate
        tab_plate = QWidget()
        f_plate = QFormLayout(tab_plate)
        f_plate.setContentsMargins(14, 14, 14, 14)
        f_plate.setSpacing(8)

        self.spn_thickness = QDoubleSpinBox()
        self.spn_thickness.setRange(6.0, 50.0)
        self.spn_thickness.setValue(10.0)
        self.spn_thickness.setSuffix(" mm")
        f_plate.addRow("Plate Thickness:", self.spn_thickness)

        self.spn_width = QDoubleSpinBox()
        self.spn_width.setRange(50.0, 500.0)
        self.spn_width.setValue(100.0)
        self.spn_width.setSuffix(" mm")
        f_plate.addRow("Plate Width:", self.spn_width)

        self.spn_height = QDoubleSpinBox()
        self.spn_height.setRange(100.0, 1500.0)
        self.spn_height.setValue(230.0)
        self.spn_height.setSuffix(" mm")
        f_plate.addRow("Plate Height:", self.spn_height)

        self.cmb_mat = QComboBox()
        self.cmb_mat.addItems(["A36", "S275", "S355", "Grade 50"])
        f_plate.addRow("Material:", self.cmb_mat)

        self.tabs.addTab(tab_plate, "Plate")

        # Tab 2: Bolts
        tab_bolts = QWidget()
        f_bolts = QFormLayout(tab_bolts)
        f_bolts.setContentsMargins(14, 14, 14, 14)
        f_bolts.setSpacing(8)

        self.cmb_bolt_size = QComboBox()
        self.cmb_bolt_size.addItems(["M16", "M20", "M24", "M27"])
        self.cmb_bolt_size.setCurrentText("M20")
        f_bolts.addRow("Bolt Size:", self.cmb_bolt_size)

        self.spn_rows = QSpinBox()
        self.spn_rows.setRange(1, 12)
        self.spn_rows.setValue(3)
        f_bolts.addRow("Bolt Rows:", self.spn_rows)

        self.spn_pitch = QDoubleSpinBox()
        self.spn_pitch.setRange(40.0, 200.0)
        self.spn_pitch.setValue(75.0)
        self.spn_pitch.setSuffix(" mm")
        f_bolts.addRow("Bolt Pitch:", self.spn_pitch)

        self.spn_edge = QDoubleSpinBox()
        self.spn_edge.setRange(25.0, 150.0)
        self.spn_edge.setValue(40.0)
        self.spn_edge.setSuffix(" mm")
        f_bolts.addRow("Edge Distance:", self.spn_edge)

        self.cmb_hole_type = QComboBox()
        self.cmb_hole_type.addItems(["Standard Round", "Slotted", "Oversized"])
        f_bolts.addRow("Hole Type:", self.cmb_hole_type)

        self.spn_slot_len = QDoubleSpinBox()
        self.spn_slot_len.setRange(0.0, 60.0)
        self.spn_slot_len.setValue(26.0)
        self.spn_slot_len.setSuffix(" mm")
        f_bolts.addRow("Slot Length:", self.spn_slot_len)

        self.tabs.addTab(tab_bolts, "Bolts")

        # Tab 3: Copes / Notches
        tab_copes = QWidget()
        f_copes = QFormLayout(tab_copes)
        f_copes.setContentsMargins(14, 14, 14, 14)
        f_copes.setSpacing(8)

        self.chk_top_cope = QCheckBox("Top Flange Cope")
        self.chk_top_cope.setChecked(False)
        f_copes.addRow("", self.chk_top_cope)

        self.chk_bot_cope = QCheckBox("Bottom Flange Cope")
        self.chk_bot_cope.setChecked(False)
        f_copes.addRow("", self.chk_bot_cope)

        self.spn_cope_depth = QDoubleSpinBox()
        self.spn_cope_depth.setRange(20.0, 200.0)
        self.spn_cope_depth.setValue(45.0)
        self.spn_cope_depth.setSuffix(" mm")
        f_copes.addRow("Cope Depth:", self.spn_cope_depth)

        self.spn_cope_length = QDoubleSpinBox()
        self.spn_cope_length.setRange(30.0, 300.0)
        self.spn_cope_length.setValue(100.0)
        self.spn_cope_length.setSuffix(" mm")
        f_copes.addRow("Cope Length:", self.spn_cope_length)

        self.tabs.addTab(tab_copes, "Copes")

        # Tab 4: Welds
        tab_weld = QWidget()
        f_weld = QFormLayout(tab_weld)
        f_weld.setContentsMargins(14, 14, 14, 14)
        f_weld.setSpacing(8)

        self.spn_weld_sz = QDoubleSpinBox()
        self.spn_weld_sz.setRange(3.0, 25.0)
        self.spn_weld_sz.setValue(6.0)
        self.spn_weld_sz.setSuffix(" mm")
        f_weld.addRow("Fillet Weld Size:", self.spn_weld_sz)

        self.tabs.addTab(tab_weld, "Welds")

        layout.addWidget(self.tabs)

        # Action Buttons
        btn_bar = QHBoxLayout()
        self.btn_modify = QPushButton("Modify")
        self.btn_modify.setObjectName("btnPrimary")
        self.btn_modify.clicked.connect(self._on_modify)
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
        if not self.current_data:
            return
        d = self.current_data
        if "plate_thickness" in d:
            self.spn_thickness.setValue(float(d["plate_thickness"]))
        if "plate_width" in d:
            self.spn_width.setValue(float(d["plate_width"]))
        if "plate_height" in d:
            self.spn_height.setValue(float(d["plate_height"]))
        if "bolt_rows" in d:
            self.spn_rows.setValue(int(d["bolt_rows"]))
        if "bolt_pitch" in d:
            self.spn_pitch.setValue(float(d["bolt_pitch"]))
        if "edge_distance" in d:
            self.spn_edge.setValue(float(d["edge_distance"]))
        if "has_top_cope" in d:
            self.chk_top_cope.setChecked(bool(d["has_top_cope"]))
        if "has_bot_cope" in d:
            self.chk_bot_cope.setChecked(bool(d["has_bot_cope"]))
        if "cope_depth" in d:
            self.spn_cope_depth.setValue(float(d["cope_depth"]))
        if "cope_length" in d:
            self.spn_cope_length.setValue(float(d["cope_length"]))
        if "weld_size" in d:
            self.spn_weld_sz.setValue(float(d["weld_size"]))

    def get_values(self) -> Dict[str, Any]:
        """Returns parameter dictionary for Shear Tab Macro 146."""
        return {
            "macro": "146",
            "name": "Shear plate simple (146)",
            "plate_thickness": self.spn_thickness.value(),
            "plate_width": self.spn_width.value(),
            "plate_height": self.spn_height.value(),
            "material": self.cmb_mat.currentText(),
            "bolt_size": self.cmb_bolt_size.currentText(),
            "bolt_rows": self.spn_rows.value(),
            "bolt_pitch": self.spn_pitch.value(),
            "edge_distance": self.spn_edge.value(),
            "hole_type": self.cmb_hole_type.currentText(),
            "slot_length": self.spn_slot_len.value(),
            "has_top_cope": self.chk_top_cope.isChecked(),
            "has_bot_cope": self.chk_bot_cope.isChecked(),
            "cope_depth": self.spn_cope_depth.value(),
            "cope_length": self.spn_cope_length.value(),
            "weld_size": self.spn_weld_sz.value(),
            "class": "4",
        }

    def _on_modify(self) -> None:
        vals = self.get_values()
        self.shear_tab_modified.emit(vals)
        if self.current_data:
            self.current_data.update(vals)
        if self.viewport:
            self.viewport.update()

    def _on_apply(self) -> None:
        self._on_modify()

    def _on_ok(self) -> None:
        self._on_modify()
        self.accept()
