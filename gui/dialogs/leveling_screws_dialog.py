"""
gui/dialogs/leveling_screws_dialog.py

Tekla Structures Column Base Plate Leveling Screws & Shims Dialog.
Allows structural detailers to configure leveling screws, nuts, and slotted horseshoe
shim packs for column erection prior to non-shrink cementitious grouting.
"""

from __future__ import annotations
import os
from typing import Optional, Dict, Any
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel,
    QComboBox, QDoubleSpinBox, QPushButton, QGroupBox
)
from PySide6.QtCore import Qt, Signal

from core.survey_sop import (
    LevelingScrewSpec,
    LevelingArrangement,
    LevelingShimSpec,
    ShimType,
    calculate_shim_stack
)


class LevelingScrewsDialog(QDialog):
    """Tekla Structures Base Plate Leveling Screws & Shims Dialog."""

    screws_applied = Signal(dict)

    def __init__(self, screw_data: Optional[Dict[str, Any]] = None, parent=None):
        super().__init__(parent)
        self.screw_data = screw_data or {}
        self.setWindowTitle("Base Plate Leveling Screws & Shims -- Tekla Parity")
        self.resize(500, 480)

        self._setup_dark_theme()
        self._init_ui()
        self._populate_fields()
        self._update_shim_preview()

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
            QComboBox, QDoubleSpinBox {
                background-color: #1e293b;
                border: 1px solid #475569;
                border-radius: 4px;
                color: #f8fafc;
                padding: 4px 8px;
                font-size: 12px;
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
                border-color: #64748b;
            }
            QPushButton#btn_apply {
                background-color: #0284c7;
                border-color: #0284c7;
                font-weight: 600;
            }
            QPushButton#btn_apply:hover {
                background-color: #0369a1;
            }
        """)

    def _init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(16, 16, 16, 16)
        main_layout.setSpacing(12)

        # Header Title
        header_layout = QHBoxLayout()
        icon_lbl = QLabel("\U0001f529")
        icon_lbl.setStyleSheet("font-size: 24px;")
        header_layout.addWidget(icon_lbl)
        
        title_vbox = QVBoxLayout()
        title_lbl = QLabel("Base Plate Leveling Screws & Horseshoe Shims")
        title_lbl.setStyleSheet("font-size: 15px; font-weight: bold; color: #f8fafc;")
        desc_lbl = QLabel("Fine elevation adjustment and plumbing prior to cementitious grout injection.")
        desc_lbl.setStyleSheet("font-size: 11px; color: #94a3b8;")
        title_vbox.addWidget(title_lbl)
        title_vbox.addWidget(desc_lbl)
        header_layout.addLayout(title_vbox)
        header_layout.addStretch()
        main_layout.addLayout(header_layout)

        # Screws Group
        grp_screws = QGroupBox("Threaded Leveling Screws")
        g1 = QGridLayout(grp_screws)
        
        g1.addWidget(QLabel("Screw Diameter:"), 0, 0)
        self.combo_dia = QComboBox()
        self.combo_dia.addItems(["M20 (Pitch 2.5mm)", "M24 (Pitch 3.0mm)", "M30 (Pitch 3.5mm)"])
        self.combo_dia.setCurrentText("M24 (Pitch 3.0mm)")
        g1.addWidget(self.combo_dia, 0, 1)

        g1.addWidget(QLabel("Corner Arrangement:"), 1, 0)
        self.combo_arr = QComboBox()
        self.combo_arr.addItem("4 Corners (Outside Anchor Rods)", LevelingArrangement.CORNERS_OUTSIDE.value)
        self.combo_arr.addItem("4 Corners (Inside Anchor Rods)", LevelingArrangement.CORNERS_INSIDE.value)
        g1.addWidget(self.combo_arr, 1, 1)

        g1.addWidget(QLabel("Corner Offset:"), 2, 0)
        self.spin_offset = QDoubleSpinBox()
        self.spin_offset.setRange(20.0, 150.0)
        self.spin_offset.setValue(40.0)
        self.spin_offset.setSuffix(" mm")
        g1.addWidget(self.spin_offset, 2, 1)

        g1.addWidget(QLabel("Grout Space Clearance:"), 3, 0)
        self.spin_grout = QDoubleSpinBox()
        self.spin_grout.setRange(20.0, 120.0)
        self.spin_grout.setValue(50.0)
        self.spin_grout.setSuffix(" mm")
        self.spin_grout.valueChanged.connect(self._update_shim_preview)
        g1.addWidget(self.spin_grout, 3, 1)
        main_layout.addWidget(grp_screws)

        # Shims Group
        grp_shims = QGroupBox("Slotted Horseshoe Leveling Shims")
        g2 = QGridLayout(grp_shims)
        
        g2.addWidget(QLabel("Shim Type:"), 0, 0)
        self.combo_shim_type = QComboBox()
        self.combo_shim_type.addItem("Horseshoe Slotted (Around Anchor Rods)", ShimType.HORSESHOE_SLOTTED.value)
        self.combo_shim_type.addItem("Flat Pack (Under Screws)", ShimType.FLAT_PACK.value)
        g2.addWidget(self.combo_shim_type, 0, 1)

        g2.addWidget(QLabel("Target Stack Height:"), 1, 0)
        self.lbl_target_h = QLabel("50.0 mm")
        self.lbl_target_h.setStyleSheet("color: #38bdf8; font-weight: bold;")
        g2.addWidget(self.lbl_target_h, 1, 1)

        g2.addWidget(QLabel("Calculated Shim Pack:"), 2, 0)
        self.lbl_shim_stack = QLabel("10 x 5.0mm slotted plates")
        self.lbl_shim_stack.setStyleSheet("color: #10b981; font-weight: 500;")
        g2.addWidget(self.lbl_shim_stack, 2, 1)
        main_layout.addWidget(grp_shims)

        main_layout.addStretch()

        # Action Buttons
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        
        self.btn_cancel = QPushButton("Cancel")
        self.btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(self.btn_cancel)

        self.btn_apply = QPushButton("Apply")
        self.btn_apply.setObjectName("btn_apply")
        self.btn_apply.clicked.connect(self._on_apply)
        btn_layout.addWidget(self.btn_apply)

        main_layout.addLayout(btn_layout)

    def _populate_fields(self):
        if not self.screw_data:
            return
        if "screw_dia" in self.screw_data:
            d = float(self.screw_data["screw_dia"])
            for i in range(self.combo_dia.count()):
                if f"M{int(d)}" in self.combo_dia.itemText(i):
                    self.combo_dia.setCurrentIndex(i)
                    break
        if "corner_offset_mm" in self.screw_data:
            self.spin_offset.setValue(float(self.screw_data["corner_offset_mm"]))
        if "grout_space_mm" in self.screw_data:
            self.spin_grout.setValue(float(self.screw_data["grout_space_mm"]))

    def _update_shim_preview(self):
        grout = self.spin_grout.value()
        self.lbl_target_h.setText(f"{grout:.1f} mm")
        stack = calculate_shim_stack(grout)
        
        # Format breakdown
        counts = {}
        for s in stack:
            counts[s] = counts.get(s, 0) + 1
        breakdown_str = " + ".join([f"{c}x{t:.0f}mm" for t, c in sorted(counts.items(), reverse=True)])
        self.lbl_shim_stack.setText(f"{len(stack)} plates ({breakdown_str})")

    def get_data(self) -> Dict[str, Any]:
        dia = 24.0
        txt = self.combo_dia.currentText()
        if "M20" in txt: dia = 20.0
        elif "M30" in txt: dia = 30.0

        return {
            "screw_dia": dia,
            "arrangement": self.combo_arr.currentData(),
            "corner_offset_mm": self.spin_offset.value(),
            "grout_space_mm": self.spin_grout.value(),
            "shim_type": self.combo_shim_type.currentData(),
            "shim_stack": calculate_shim_stack(self.spin_grout.value()),
        }

    def _on_apply(self):
        data = self.get_data()
        self.screws_applied.emit(data)
        self.accept()
