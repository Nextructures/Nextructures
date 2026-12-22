"""
gui/dialogs/surface_treatment_dialog.py

Tekla Structures Surface Treatment Properties Dialog.
Allows structural detailers to specify protective coatings, hot-dip galvanizing,
and intumescent fireproofing layers on selected steel/concrete parts.
"""

from __future__ import annotations
import os
from typing import Optional, Dict, Any
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel,
    QLineEdit, QComboBox, QDoubleSpinBox, QPushButton, QColorDialog,
    QFrame, QMessageBox
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor

from core.surface_treatment import (
    SurfaceTreatment, SurfaceTreatmentType, SURFACE_TREATMENT_PRESETS, SurfaceTreatmentEngine
)


class SurfaceTreatmentDialog(QDialog):
    """Tekla Structures Surface Treatment Properties Dialog."""

    treatment_applied = Signal(dict)

    def __init__(self, target_obj: Optional[Dict[str, Any]] = None, parent=None) -> None:
        super().__init__(parent)
        self.target_obj = target_obj or {}
        obj_name = self.target_obj.get("name", "Selected Part")
        self.setWindowTitle(f"Surface Treatment Properties -- {obj_name}")
        self.resize(520, 480)

        # Existing treatment or default
        existing_list = self.target_obj.get("surface_treatments", [])
        if existing_list and isinstance(existing_list[0], dict):
            self.current_treatment = SurfaceTreatment.from_dict(existing_list[0])
        else:
            self.current_treatment = SURFACE_TREATMENT_PRESETS["GALV_ISO1461"]

        self._setup_dark_theme()
        self._init_ui()
        self._sync_treatment_to_ui(self.current_treatment)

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
            QLineEdit, QComboBox, QDoubleSpinBox {
                background-color: #1e293b;
                border: 1px solid #334155;
                border-radius: 4px;
                color: #f8fafc;
                padding: 6px 10px;
                font-size: 12px;
            }
            QLineEdit:focus, QComboBox:focus, QDoubleSpinBox:focus {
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
            QPushButton#btnDanger {
                background-color: #991b1b;
                border-color: #7f1d1d;
            }
            QPushButton#btnDanger:hover {
                background-color: #b91c1c;
            }
        """)

    def _init_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        # Title / Info Banner
        header = QVBoxLayout()
        title_lbl = QLabel("\U0001f6e1 Surface Treatment & Protective Coating")
        title_lbl.setStyleSheet("font-size: 14px; font-weight: bold; color: #38bdf8;")
        header.addWidget(title_lbl)

        obj_name = self.target_obj.get("name", "Element")
        prof = self.target_obj.get("profile", "")
        self.area_m2 = SurfaceTreatmentEngine.calculate_surface_area(self.target_obj) if self.target_obj else 0.0
        sub_lbl = QLabel(f"Target: {obj_name} ({prof})  |  Surface Area: {self.area_m2:.2f} m\u00b2")
        sub_lbl.setStyleSheet("color: #94a3b8; font-size: 11px;")
        header.addWidget(sub_lbl)
        layout.addLayout(header)

        # Separator line
        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet("color: #334155;")
        layout.addWidget(sep)

        # Presets Picker
        preset_layout = QHBoxLayout()
        preset_layout.addWidget(QLabel("Standard Preset:"))
        self.cmb_presets = QComboBox()
        for k, p in SURFACE_TREATMENT_PRESETS.items():
            self.cmb_presets.addItem(p.name, k)
        self.cmb_presets.currentIndexChanged.connect(self._on_preset_changed)
        preset_layout.addWidget(self.cmb_presets, 1)
        layout.addLayout(preset_layout)

        # Form Fields Grid
        grid = QGridLayout()
        grid.setSpacing(8)

        grid.addWidget(QLabel("Treatment Name:"), 0, 0)
        self.txt_name = QLineEdit()
        grid.addWidget(self.txt_name, 0, 1)

        grid.addWidget(QLabel("Category / Type:"), 1, 0)
        self.cmb_type = QComboBox()
        for st in SurfaceTreatmentType:
            self.cmb_type.addItem(st.name.replace("_", " ").title(), st.value)
        grid.addWidget(self.cmb_type, 1, 1)

        grid.addWidget(QLabel("Layer Thickness (mm):"), 2, 0)
        self.spn_thickness = QDoubleSpinBox()
        self.spn_thickness.setRange(0.0, 50.0)
        self.spn_thickness.setDecimals(3)
        self.spn_thickness.setSingleStep(0.05)
        self.spn_thickness.valueChanged.connect(self._update_mass_label)
        grid.addWidget(self.spn_thickness, 2, 1)

        grid.addWidget(QLabel("Fire Resistance Rating:"), 3, 0)
        self.cmb_fire = QComboBox()
        self.cmb_fire.addItem("None (0 min)", 0)
        self.cmb_fire.addItem("30 Minutes (R30)", 30)
        self.cmb_fire.addItem("60 Minutes (R60)", 60)
        self.cmb_fire.addItem("90 Minutes (R90)", 90)
        self.cmb_fire.addItem("120 Minutes (R120)", 120)
        self.cmb_fire.addItem("180 Minutes (R180)", 180)
        grid.addWidget(self.cmb_fire, 3, 1)

        grid.addWidget(QLabel("Color Swatch:"), 4, 0)
        color_row = QHBoxLayout()
        self.btn_color = QPushButton("Pick Color...")
        self.btn_color.clicked.connect(self._pick_color)
        self.lbl_color_swatch = QLabel("      ")
        self.lbl_color_swatch.setFixedSize(36, 24)
        self.lbl_color_swatch.setStyleSheet("background-color: #cbd5e1; border: 1px solid #475569; border-radius: 3px;")
        color_row.addWidget(self.lbl_color_swatch)
        color_row.addWidget(self.btn_color)
        color_row.addStretch()
        grid.addLayout(color_row, 4, 1)

        grid.addWidget(QLabel("Description / Spec:"), 5, 0)
        self.txt_desc = QLineEdit()
        grid.addWidget(self.txt_desc, 5, 1)

        layout.addLayout(grid)

        # Added Dry Mass Box
        self.lbl_mass = QLabel("Estimated Added Mass: 0.00 kg")
        self.lbl_mass.setStyleSheet("color: #38bdf8; font-weight: bold; font-size: 11px; padding: 4px 0;")
        layout.addWidget(self.lbl_mass)

        layout.addStretch()

        # Action Buttons
        btn_box = QHBoxLayout()
        self.btn_remove = QPushButton("Remove Treatment")
        self.btn_remove.setObjectName("btnDanger")
        self.btn_remove.clicked.connect(self._on_remove)
        btn_box.addWidget(self.btn_remove)

        btn_box.addStretch()

        self.btn_apply = QPushButton("Apply to Member")
        self.btn_apply.setObjectName("btnPrimary")
        self.btn_apply.clicked.connect(self._on_apply)
        btn_box.addWidget(self.btn_apply)

        self.btn_cancel = QPushButton("Close")
        self.btn_cancel.clicked.connect(self.reject)
        btn_box.addWidget(self.btn_cancel)

        layout.addLayout(btn_box)

    def _sync_treatment_to_ui(self, t: SurfaceTreatment) -> None:
        self.txt_name.setText(t.name)
        idx_type = self.cmb_type.findData(t.treatment_type)
        if idx_type >= 0:
            self.cmb_type.setCurrentIndex(idx_type)
        self.spn_thickness.setValue(t.thickness_mm)
        idx_fire = self.cmb_fire.findData(t.fire_rating_min)
        if idx_fire >= 0:
            self.cmb_fire.setCurrentIndex(idx_fire)
        self.selected_color = t.color_code
        self.lbl_color_swatch.setStyleSheet(f"background-color: {t.color_code}; border: 1px solid #475569; border-radius: 3px;")
        self.txt_desc.setText(t.description)
        self._update_mass_label()

    def _on_preset_changed(self, idx: int) -> None:
        preset_key = self.cmb_presets.itemData(idx)
        if preset_key in SURFACE_TREATMENT_PRESETS:
            self._sync_treatment_to_ui(SURFACE_TREATMENT_PRESETS[preset_key])

    def _pick_color(self) -> None:
        init_col = QColor(getattr(self, "selected_color", "#cbd5e1"))
        col = QColorDialog.getColor(init_col, self, "Pick Surface Treatment Color")
        if col.isValid():
            self.selected_color = col.name()
            self.lbl_color_swatch.setStyleSheet(f"background-color: {self.selected_color}; border: 1px solid #475569; border-radius: 3px;")

    def _update_mass_label(self) -> None:
        th = self.spn_thickness.value()
        # Approximate density ~ 1.2 kg/(m2 * mm)
        density = th * 1.25 if th > 0 else 0.6
        mass = round(self.area_m2 * density, 2)
        self.lbl_mass.setText(f"Estimated Added Mass: {mass:.2f} kg  (Thickness: {th:.3f} mm, Area: {self.area_m2:.2f} m\u00b2)")

    def _on_apply(self) -> None:
        data = {
            "name": self.txt_name.text().strip(),
            "treatment_type": self.cmb_type.currentData(),
            "thickness_mm": self.spn_thickness.value(),
            "fire_rating_min": self.cmb_fire.currentData(),
            "color_code": getattr(self, "selected_color", "#cbd5e1"),
            "description": self.txt_desc.text().strip(),
            "surface_area_m2": self.area_m2,
        }
        if self.target_obj:
            self.target_obj["surface_treatments"] = [data]
        self.treatment_applied.emit(data)
        self.accept()

    def _on_remove(self) -> None:
        if self.target_obj and "surface_treatments" in self.target_obj:
            del self.target_obj["surface_treatments"]
        self.treatment_applied.emit({})
        self.accept()
