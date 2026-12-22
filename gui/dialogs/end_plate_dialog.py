"""
end_plate_dialog.py

Tekla Structures Component 144 / 185 (End Plate / Full Depth End Plate) Properties Dialog for OpenBIM / NexTructures.
Provides:
- End plate geometry (Thickness, Width, Height, Material grade)
- Bolt group configuration (Diameter, Standard/Grade, Rows, Pitch, Gauge, Edge distances, Slotted holes)
- Automatic secondary beam top/bottom flange cutouts (copes)
- Shop double-fillet and groove welds (Web and Flanges)
- Preset loading / saving (Tekla *.j144 format)

Strict zero-emoji compliance.
"""

from __future__ import annotations
import os
from typing import Optional, Dict, Any
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel,
    QComboBox, QDoubleSpinBox, QSpinBox, QCheckBox, QPushButton,
    QGroupBox, QTabWidget, QWidget, QInputDialog
)
from PySide6.QtCore import Qt, Signal

from export.tekla_connection_preset_io import TeklaConnectionPresetIO, TeklaConnectionPreset


class EndPlateDialog(QDialog):
    """Tekla Structures Component 144 / 185 Properties Dialog."""

    connection_applied = Signal(dict)

    def __init__(self, connection_data: Optional[Dict[str, Any]] = None, model_dir: Optional[str] = None, parent=None):
        super().__init__(parent)
        self.connection_data = connection_data or {}
        self.model_dir = model_dir
        self.setWindowTitle("End Plate (144) Properties - Tekla Structures 2022 Parity")
        self.resize(560, 560)

        self._setup_dark_theme()
        self._init_ui()
        self._populate_preset_list()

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
            }
            QTabBar::tab:selected {
                background-color: #1e293b;
                color: #38bdf8;
                font-weight: 600;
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
            QComboBox, QDoubleSpinBox, QSpinBox, QCheckBox {
                background-color: #0f172a;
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

        # Preset bar
        preset_layout = QHBoxLayout()
        preset_layout.addWidget(QLabel("Preset:"))
        self.cmb_preset = QComboBox()
        self.cmb_preset.setEditable(True)
        preset_layout.addWidget(self.cmb_preset, 1)

        self.btn_load_preset = QPushButton("Load")
        self.btn_load_preset.clicked.connect(self._load_selected_preset)
        preset_layout.addWidget(self.btn_load_preset)

        self.btn_save_preset = QPushButton("Save")
        self.btn_save_preset.clicked.connect(self._save_current_preset)
        preset_layout.addWidget(self.btn_save_preset)

        self.btn_saveas_preset = QPushButton("Save as...")
        self.btn_saveas_preset.clicked.connect(self._save_as_preset)
        preset_layout.addWidget(self.btn_saveas_preset)

        layout.addLayout(preset_layout)

        self.tabs = QTabWidget()

        # Tab 1: End Plate Geometry
        tab_ep = QWidget()
        l_ep = QGridLayout(tab_ep)
        l_ep.setSpacing(10)

        l_ep.addWidget(QLabel("Plate Thickness mm:"), 0, 0)
        self.spn_thick = QDoubleSpinBox()
        self.spn_thick.setRange(8.0, 60.0)
        self.spn_thick.setValue(float(self.connection_data.get("plate_thickness", 20.0)))
        l_ep.addWidget(self.spn_thick, 0, 1)

        l_ep.addWidget(QLabel("Plate Width mm:"), 0, 2)
        self.spn_width = QDoubleSpinBox()
        self.spn_width.setRange(100.0, 600.0)
        self.spn_width.setValue(float(self.connection_data.get("plate_width", 200.0)))
        l_ep.addWidget(self.spn_width, 0, 3)

        l_ep.addWidget(QLabel("Plate Height mm:"), 1, 0)
        self.spn_height = QDoubleSpinBox()
        self.spn_height.setRange(150.0, 1200.0)
        self.spn_height.setValue(float(self.connection_data.get("plate_height", 450.0)))
        l_ep.addWidget(self.spn_height, 1, 1)

        l_ep.addWidget(QLabel("Steel Grade:"), 1, 2)
        self.cmb_mat = QComboBox()
        self.cmb_mat.addItems(["A36", "S275", "S355", "A572-50", "A992"])
        mat_str = str(self.connection_data.get("material", "A36"))
        idx_mat = self.cmb_mat.findText(mat_str)
        if idx_mat >= 0:
            self.cmb_mat.setCurrentIndex(idx_mat)
        l_ep.addWidget(self.cmb_mat, 1, 3)

        l_ep.addWidget(QLabel("Fitting Clearance mm:"), 2, 0)
        self.spn_gap = QDoubleSpinBox()
        self.spn_gap.setRange(0.0, 30.0)
        self.spn_gap.setValue(float(self.connection_data.get("fitting_gap", 0.0)))
        l_ep.addWidget(self.spn_gap, 2, 1)

        self.tabs.addTab(tab_ep, "End Plate")

        # Tab 2: Bolts
        tab_bolt = QWidget()
        l_bolt = QGridLayout(tab_bolt)
        l_bolt.setSpacing(10)

        l_bolt.addWidget(QLabel("Bolt Size:"), 0, 0)
        self.cmb_bolt_dia = QComboBox()
        self.cmb_bolt_dia.addItems(["M16", "M20", "M22", "M24", "M27", "M30"])
        dia_str = f"M{int(self.connection_data.get('bolt_diameter', 20))}"
        idx_dia = self.cmb_bolt_dia.findText(dia_str)
        if idx_dia >= 0:
            self.cmb_bolt_dia.setCurrentIndex(idx_dia)
        l_bolt.addWidget(self.cmb_bolt_dia, 0, 1)

        l_bolt.addWidget(QLabel("Bolt Standard:"), 0, 2)
        self.cmb_bolt_std = QComboBox()
        self.cmb_bolt_std.addItems(["8.8", "10.9", "A325", "A490"])
        std_str = str(self.connection_data.get("bolt_standard", "8.8"))
        idx_std = self.cmb_bolt_std.findText(std_str)
        if idx_std >= 0:
            self.cmb_bolt_std.setCurrentIndex(idx_std)
        l_bolt.addWidget(self.cmb_bolt_std, 0, 3)

        l_bolt.addWidget(QLabel("Bolt Rows (Vertical):"), 1, 0)
        self.spn_rows = QSpinBox()
        self.spn_rows.setRange(2, 10)
        self.spn_rows.setValue(int(self.connection_data.get("bolt_rows", 4)))
        l_bolt.addWidget(self.spn_rows, 1, 1)

        l_bolt.addWidget(QLabel("Bolt Columns:"), 1, 2)
        self.spn_cols = QSpinBox()
        self.spn_cols.setRange(2, 4)
        self.spn_cols.setValue(int(self.connection_data.get("bolt_cols", 2)))
        l_bolt.addWidget(self.spn_cols, 1, 3)

        l_bolt.addWidget(QLabel("Pitch (Vertical) mm:"), 2, 0)
        self.spn_pitch = QDoubleSpinBox()
        self.spn_pitch.setRange(50.0, 200.0)
        self.spn_pitch.setValue(float(self.connection_data.get("bolt_pitch", 75.0)))
        l_bolt.addWidget(self.spn_pitch, 2, 1)

        l_bolt.addWidget(QLabel("Gauge (Horizontal) mm:"), 2, 2)
        self.spn_gauge = QDoubleSpinBox()
        self.spn_gauge.setRange(60.0, 300.0)
        self.spn_gauge.setValue(float(self.connection_data.get("bolt_gauge", 100.0)))
        l_bolt.addWidget(self.spn_gauge, 2, 3)

        l_bolt.addWidget(QLabel("Hole Type:"), 3, 0)
        self.cmb_hole_type = QComboBox()
        self.cmb_hole_type.addItems(["Standard Round", "Slotted Vertical", "Slotted Horizontal", "Oversized"])
        ht_str = str(self.connection_data.get("hole_type", "Standard Round"))
        idx_ht = self.cmb_hole_type.findText(ht_str)
        if idx_ht >= 0:
            self.cmb_hole_type.setCurrentIndex(idx_ht)
        l_bolt.addWidget(self.cmb_hole_type, 3, 1)

        self.tabs.addTab(tab_bolt, "Bolts")

        # Tab 3: Beam Copes / Flange Cutouts
        tab_cope = QWidget()
        l_cope = QGridLayout(tab_cope)
        l_cope.setSpacing(10)

        self.chk_top_cope = QCheckBox("Enable Top Flange Cutout (Cope)")
        self.chk_top_cope.setChecked(bool(self.connection_data.get("has_top_cope", False)))
        l_cope.addWidget(self.chk_top_cope, 0, 0, 1, 4)

        l_cope.addWidget(QLabel("Top Cope Length mm:"), 1, 0)
        self.spn_tc_len = QDoubleSpinBox()
        self.spn_tc_len.setRange(20.0, 300.0)
        self.spn_tc_len.setValue(float(self.connection_data.get("top_cope_length", 120.0)))
        l_cope.addWidget(self.spn_tc_len, 1, 1)

        l_cope.addWidget(QLabel("Top Cope Depth mm:"), 1, 2)
        self.spn_tc_dep = QDoubleSpinBox()
        self.spn_tc_dep.setRange(15.0, 200.0)
        self.spn_tc_dep.setValue(float(self.connection_data.get("top_cope_depth", 40.0)))
        l_cope.addWidget(self.spn_tc_dep, 1, 3)

        self.chk_bot_cope = QCheckBox("Enable Bottom Flange Cutout (Cope)")
        self.chk_bot_cope.setChecked(bool(self.connection_data.get("has_bottom_cope", False)))
        l_cope.addWidget(self.chk_bot_cope, 2, 0, 1, 4)

        l_cope.addWidget(QLabel("Bottom Cope Length mm:"), 3, 0)
        self.spn_bc_len = QDoubleSpinBox()
        self.spn_bc_len.setRange(20.0, 300.0)
        self.spn_bc_len.setValue(float(self.connection_data.get("bottom_cope_length", 120.0)))
        l_cope.addWidget(self.spn_bc_len, 3, 1)

        l_cope.addWidget(QLabel("Bottom Cope Depth mm:"), 3, 2)
        self.spn_bc_dep = QDoubleSpinBox()
        self.spn_bc_dep.setRange(15.0, 200.0)
        self.spn_bc_dep.setValue(float(self.connection_data.get("bottom_cope_depth", 40.0)))
        l_cope.addWidget(self.spn_bc_dep, 3, 3)

        self.tabs.addTab(tab_cope, "Beam Copes")

        # Tab 4: Welds
        tab_weld = QWidget()
        l_weld = QGridLayout(tab_weld)
        l_weld.setSpacing(10)

        l_weld.addWidget(QLabel("Web Fillet Weld Throat (a) mm:"), 0, 0)
        self.spn_weld_web = QDoubleSpinBox()
        self.spn_weld_web.setRange(3.0, 20.0)
        self.spn_weld_web.setValue(float(self.connection_data.get("weld_web_size", 6.0)))
        l_weld.addWidget(self.spn_weld_web, 0, 1)

        l_weld.addWidget(QLabel("Flange Fillet Throat (a) mm:"), 0, 2)
        self.spn_weld_flg = QDoubleSpinBox()
        self.spn_weld_flg.setRange(3.0, 25.0)
        self.spn_weld_flg.setValue(float(self.connection_data.get("weld_flange_size", 8.0)))
        l_weld.addWidget(self.spn_weld_flg, 0, 3)

        self.chk_shop_weld = QCheckBox("Shop Welds (Attach End Plate to Secondary Beam)")
        self.chk_shop_weld.setChecked(bool(self.connection_data.get("is_shop_weld", True)))
        l_weld.addWidget(self.chk_shop_weld, 1, 0, 1, 4)

        self.tabs.addTab(tab_weld, "Welds")

        layout.addWidget(self.tabs)

        # Buttons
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

    def get_data(self) -> Dict[str, Any]:
        dia_txt = self.cmb_bolt_dia.currentText()
        dia_val = float(dia_txt.replace("M", ""))
        return {
            "plate_thickness": self.spn_thick.value(),
            "plate_width": self.spn_width.value(),
            "plate_height": self.spn_height.value(),
            "material": self.cmb_mat.currentText(),
            "fitting_gap": self.spn_gap.value(),
            "bolt_diameter": dia_val,
            "bolt_standard": self.cmb_bolt_std.currentText(),
            "bolt_rows": self.spn_rows.value(),
            "bolt_cols": self.spn_cols.value(),
            "bolt_pitch": self.spn_pitch.value(),
            "bolt_gauge": self.spn_gauge.value(),
            "hole_type": self.cmb_hole_type.currentText(),
            "has_top_cope": self.chk_top_cope.isChecked(),
            "top_cope_length": self.spn_tc_len.value(),
            "top_cope_depth": self.spn_tc_dep.value(),
            "has_bottom_cope": self.chk_bot_cope.isChecked(),
            "bottom_cope_length": self.spn_bc_len.value(),
            "bottom_cope_depth": self.spn_bc_dep.value(),
            "weld_web_size": self.spn_weld_web.value(),
            "weld_flange_size": self.spn_weld_flg.value(),
            "is_shop_weld": self.chk_shop_weld.isChecked(),
            "macro": "144",
        }

    def _on_apply(self):
        data = self.get_data()
        self.connection_data.update(data)
        self.connection_applied.emit(self.connection_data)
        self.accept()

    def _populate_preset_list(self) -> None:
        names = TeklaConnectionPresetIO.get_preset_names(144, model_dir=self.model_dir)
        if not names:
            names = ["standard"]
        elif "standard" not in names:
            names.insert(0, "standard")

        self.cmb_preset.blockSignals(True)
        self.cmb_preset.clear()
        self.cmb_preset.addItems(names)
        self.cmb_preset.blockSignals(False)

    def _load_selected_preset(self) -> None:
        name = self.cmb_preset.currentText().strip()
        if not name:
            return
        presets = TeklaConnectionPresetIO.discover_presets(144, model_dir=self.model_dir)
        match = next((p for p in presets if p.preset_name.lower() == name.lower()), None)
        if not match:
            return
        data = match.to_connection_dict()
        if "plate_thickness" in data:
            self.spn_thick.setValue(data["plate_thickness"])
        if "plate_width" in data:
            self.spn_width.setValue(data["plate_width"])
        if "plate_height" in data:
            self.spn_height.setValue(data["plate_height"])
        if "bolt_rows" in data:
            self.spn_rows.setValue(int(data["bolt_rows"]))
        if "bolt_pitch" in data:
            self.spn_pitch.setValue(data["bolt_pitch"])
        if "bolt_gauge" in data:
            self.spn_gauge.setValue(data["bolt_gauge"])

    def _save_current_preset(self) -> None:
        name = self.cmb_preset.currentText().strip() or "standard"
        out_dir = os.path.join(self.model_dir, "attributes") if self.model_dir else os.path.join(os.getcwd(), "attributes")
        os.makedirs(out_dir, exist_ok=True)
        file_path = os.path.join(out_dir, f"{name}.j144")
        preset = TeklaConnectionPreset(name, 144, file_path=file_path)
        preset.from_connection_dict(self.get_data())
        TeklaConnectionPresetIO.write_preset(file_path, preset)
        self._populate_preset_list()

    def _save_as_preset(self) -> None:
        name, ok = QInputDialog.getText(self, "Save Preset As", "Enter preset name:")
        if ok and name.strip():
            self.cmb_preset.setEditText(name.strip())
            self._save_current_preset()
