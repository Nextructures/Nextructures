"""
gui/dialogs/embed_properties_dialog.py

Tekla Structures Precast Embed Plate & Headed Studs Properties Dialog.
Allows structural engineers and precast detailers to configure steel embed plates,
Nelson headed shear studs, edge distances, and anchor spacings with real-time
concrete breakout tension (ACI 318 / EN 1992-4) capacity checks.
"""

from __future__ import annotations
import os
from typing import Optional, Dict, Any
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel,
    QComboBox, QDoubleSpinBox, QSpinBox, QPushButton, QGroupBox, QFrame
)
from PySide6.QtCore import Qt, Signal

from core.embed_engine import EmbedPlateDefinition, HeadedStudSpec, EmbedAnchorType, EmbedPlateEngine


class EmbedPropertiesDialog(QDialog):
    """Tekla Structures Embed Plate Properties Dialog."""

    embed_applied = Signal(dict)

    def __init__(self, embed_data: Optional[Dict[str, Any]] = None, parent=None):
        super().__init__(parent)
        self.embed_data = embed_data or {}
        self.setWindowTitle("Embed Plate Properties -- Tekla Structures 2022 Parity")
        self.resize(520, 500)

        self._setup_dark_theme()
        self._init_ui()
        self._populate_fields()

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
            QComboBox, QDoubleSpinBox, QSpinBox {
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

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        # 1. Base Plate Dimensions
        grp_plate = QGroupBox("Base Steel Plate Geometry")
        l_pl = QGridLayout(grp_plate)
        l_pl.setSpacing(8)

        l_pl.addWidget(QLabel("Plate Width (X) mm:"), 0, 0)
        self.spn_width = QDoubleSpinBox()
        self.spn_width.setRange(50.0, 2000.0)
        self.spn_width.setValue(float(self.embed_data.get("width", 200.0)))
        self.spn_width.valueChanged.connect(self._update_capacities)
        l_pl.addWidget(self.spn_width, 0, 1)

        l_pl.addWidget(QLabel("Plate Height (Z) mm:"), 0, 2)
        self.spn_height = QDoubleSpinBox()
        self.spn_height.setRange(50.0, 2000.0)
        self.spn_height.setValue(float(self.embed_data.get("height", 300.0)))
        self.spn_height.valueChanged.connect(self._update_capacities)
        l_pl.addWidget(self.spn_height, 0, 3)

        l_pl.addWidget(QLabel("Thickness mm:"), 1, 0)
        self.spn_thick = QDoubleSpinBox()
        self.spn_thick.setRange(6.0, 100.0)
        self.spn_thick.setValue(float(self.embed_data.get("thickness", 16.0)))
        l_pl.addWidget(self.spn_thick, 1, 1)

        l_pl.addWidget(QLabel("Material:"), 1, 2)
        self.cmb_mat = QComboBox()
        self.cmb_mat.addItems(["A36", "S275", "S355", "A572-50", "304_SS"])
        l_pl.addWidget(self.cmb_mat, 1, 3)

        layout.addWidget(grp_plate)

        # 2. Headed Studs Array
        grp_studs = QGroupBox("Headed Shear Studs (Nelson Studs)")
        l_st = QGridLayout(grp_studs)
        l_st.setSpacing(8)

        l_st.addWidget(QLabel("Stud Diameter:"), 0, 0)
        self.cmb_dia = QComboBox()
        self.cmb_dia.addItems(["\u00d813 mm (1/2\")", "\u00d816 mm (5/8\")", "\u00d819 mm (3/4\")", "\u00d822 mm (7/8\")", "\u00d825 mm (1\")"])
        self.cmb_dia.setCurrentIndex(2)  # Default \u00d819
        self.cmb_dia.currentIndexChanged.connect(self._update_capacities)
        l_st.addWidget(self.cmb_dia, 0, 1)

        l_st.addWidget(QLabel("Stud Embed Length mm:"), 0, 2)
        self.spn_length = QDoubleSpinBox()
        self.spn_length.setRange(50.0, 500.0)
        self.spn_length.setValue(float(self.embed_data.get("stud_length", 150.0)))
        self.spn_length.valueChanged.connect(self._update_capacities)
        l_st.addWidget(self.spn_length, 0, 3)

        l_st.addWidget(QLabel("Rows (Vertical):"), 1, 0)
        self.spn_rows = QSpinBox()
        self.spn_rows.setRange(1, 12)
        self.spn_rows.setValue(int(self.embed_data.get("rows", 3)))
        self.spn_rows.valueChanged.connect(self._update_capacities)
        l_st.addWidget(self.spn_rows, 1, 1)

        l_st.addWidget(QLabel("Columns (Horizontal):"), 1, 2)
        self.spn_cols = QSpinBox()
        self.spn_cols.setRange(1, 12)
        self.spn_cols.setValue(int(self.embed_data.get("columns", 2)))
        self.spn_cols.valueChanged.connect(self._update_capacities)
        l_st.addWidget(self.spn_cols, 1, 3)

        l_st.addWidget(QLabel("Pitch X (mm):"), 2, 0)
        self.spn_pitch_x = QDoubleSpinBox()
        self.spn_pitch_x.setRange(30.0, 500.0)
        self.spn_pitch_x.setValue(float(self.embed_data.get("pitch_x", 100.0)))
        self.spn_pitch_x.valueChanged.connect(self._update_capacities)
        l_st.addWidget(self.spn_pitch_x, 2, 1)

        l_st.addWidget(QLabel("Pitch Y (mm):"), 2, 2)
        self.spn_pitch_y = QDoubleSpinBox()
        self.spn_pitch_y.setRange(30.0, 500.0)
        self.spn_pitch_y.setValue(float(self.embed_data.get("pitch_y", 100.0)))
        self.spn_pitch_y.valueChanged.connect(self._update_capacities)
        l_st.addWidget(self.spn_pitch_y, 2, 3)

        layout.addWidget(grp_studs)

        # 3. Capacity Preview
        self.lbl_capacity = QLabel("Design Tension (DNcbg): 0.0 kN  |  Design Shear (DVsa): 0.0 kN")
        self.lbl_capacity.setStyleSheet("color: #4ade80; font-weight: bold; font-family: Consolas; font-size: 11px;")
        layout.addWidget(self.lbl_capacity)

        # 4. Buttons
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

        self._update_capacities()

    def _populate_fields(self):
        pass

    def _get_stud_diameter(self) -> float:
        dia_str = self.cmb_dia.currentText()
        if "13" in dia_str: return 13.0
        elif "16" in dia_str: return 16.0
        elif "19" in dia_str: return 19.0
        elif "22" in dia_str: return 22.0
        elif "25" in dia_str: return 25.0
        return 19.0

    def _build_definition(self) -> EmbedPlateDefinition:
        dia = self._get_stud_diameter()
        return EmbedPlateDefinition(
            thickness=self.spn_thick.value(),
            width=self.spn_width.value(),
            height=self.spn_height.value(),
            material=self.cmb_mat.currentText(),
            stud_spec=HeadedStudSpec(
                diameter=dia,
                length=self.spn_length.value(),
                head_diameter=dia * 1.68,
                head_thickness=dia * 0.52,
            ),
            rows=self.spn_rows.value(),
            columns=self.spn_cols.value(),
            pitch_x=self.spn_pitch_x.value(),
            pitch_y=self.spn_pitch_y.value(),
            concrete_fc_mpa=30.0,
        )

    def _update_capacities(self):
        pdef = self._build_definition()
        t_cap = pdef.calculate_concrete_breakout_capacity_kn()
        v_cap = pdef.calculate_steel_stud_shear_capacity_kn()
        tot = pdef.rows * pdef.columns
        self.lbl_capacity.setText(
            f"Anchors: {tot}x \u00d8{int(pdef.stud_spec.diameter)} | "
            f"Tension (DNcbg): {t_cap:.1f} kN | Shear (DVsa): {v_cap:.1f} kN"
        )

    def get_data(self) -> Dict[str, Any]:
        pdef = self._build_definition()
        d = pdef.to_dict()
        d["tension_capacity_kn"] = pdef.calculate_concrete_breakout_capacity_kn()
        d["shear_capacity_kn"] = pdef.calculate_steel_stud_shear_capacity_kn()
        return d

    def _on_apply(self):
        data = self.get_data()
        self.embed_data.update(data)
        self.embed_applied.emit(self.embed_data)
        self.accept()
