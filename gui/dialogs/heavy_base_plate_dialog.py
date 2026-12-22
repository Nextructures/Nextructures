"""
gui/dialogs/heavy_base_plate_dialog.py

Tekla Structures Component 1004 (Base plate) Properties Dialog.
Allows structural detailers to configure column base plates, cementitious grout layers,
hooked anchor rods (Type J / L), leveling nuts, and bottom shear lugs.
"""

from __future__ import annotations
import os
from typing import Optional, Dict, Any
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel,
    QComboBox, QDoubleSpinBox, QSpinBox, QCheckBox, QPushButton,
    QGroupBox, QTabWidget, QWidget, QInputDialog, QMessageBox
)
from PySide6.QtCore import Qt, Signal

from export.tekla_connection_preset_io import TeklaConnectionPresetIO, TeklaConnectionPreset


class HeavyBasePlateDialog(QDialog):
    """Tekla Structures Component 1004 (Heavy Base Plate) Properties Dialog."""

    baseplate_applied = Signal(dict)

    def __init__(self, baseplate_data: Optional[Dict[str, Any]] = None, model_dir: Optional[str] = None, parent=None):
        super().__init__(parent)
        self.baseplate_data = baseplate_data or {}
        self.model_dir = model_dir
        self.setWindowTitle("Base Plate (1004) Properties -- Tekla Structures 2022 Parity")
        self.resize(560, 560)

        self._setup_dark_theme()
        self._init_ui()
        self._populate_fields()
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

        # Standard Preset bar (Tekla Structures *.j1004)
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

        # Tab 1: Base Plate & Grout
        tab_bp = QWidget()
        l_bp = QGridLayout(tab_bp)
        l_bp.setSpacing(10)

        l_bp.addWidget(QLabel("Plate Width (X) mm:"), 0, 0)
        self.spn_width = QDoubleSpinBox()
        self.spn_width.setRange(100.0, 2500.0)
        self.spn_width.setValue(float(self.baseplate_data.get("plate_width", 500.0)))
        l_bp.addWidget(self.spn_width, 0, 1)

        l_bp.addWidget(QLabel("Plate Length (Y) mm:"), 0, 2)
        self.spn_length = QDoubleSpinBox()
        self.spn_length.setRange(100.0, 2500.0)
        self.spn_length.setValue(float(self.baseplate_data.get("plate_length", 500.0)))
        l_bp.addWidget(self.spn_length, 0, 3)

        l_bp.addWidget(QLabel("Plate Thickness mm:"), 1, 0)
        self.spn_thick = QDoubleSpinBox()
        self.spn_thick.setRange(10.0, 150.0)
        self.spn_thick.setValue(float(self.baseplate_data.get("plate_thickness", 30.0)))
        l_bp.addWidget(self.spn_thick, 1, 1)

        l_bp.addWidget(QLabel("Steel Grade:"), 1, 2)
        self.cmb_mat = QComboBox()
        self.cmb_mat.addItems(["A36", "S275", "S355", "A572-50"])
        mat_str = str(self.baseplate_data.get("material", "A36"))
        idx_mat = self.cmb_mat.findText(mat_str)
        if idx_mat >= 0:
            self.cmb_mat.setCurrentIndex(idx_mat)
        l_bp.addWidget(self.cmb_mat, 1, 3)

        l_bp.addWidget(QLabel("Grout Layer Thickness mm:"), 2, 0)
        self.spn_grout = QDoubleSpinBox()
        self.spn_grout.setRange(0.0, 150.0)
        self.spn_grout.setValue(float(self.baseplate_data.get("grout_thickness", 50.0)))
        l_bp.addWidget(self.spn_grout, 2, 1)

        self.tabs.addTab(tab_bp, "Base Plate & Grout")

        # Tab 2: Anchor Rods
        tab_rod = QWidget()
        l_rod = QGridLayout(tab_rod)
        l_rod.setSpacing(10)

        l_rod.addWidget(QLabel("Anchor Rod Diameter:"), 0, 0)
        self.cmb_rod_dia = QComboBox()
        self.cmb_rod_dia.addItems(["M20", "M24", "M27", "M30", "M36", "M42"])
        dia_str = f"M{int(self.baseplate_data.get('anchor_rod_diameter', 30))}"
        idx_dia = self.cmb_rod_dia.findText(dia_str)
        if idx_dia >= 0: self.cmb_rod_dia.setCurrentIndex(idx_dia)
        l_rod.addWidget(self.cmb_rod_dia, 0, 1)

        l_rod.addWidget(QLabel("Embedment Depth mm:"), 0, 2)
        self.spn_embed = QDoubleSpinBox()
        self.spn_embed.setRange(150.0, 2000.0)
        self.spn_embed.setValue(float(self.baseplate_data.get("anchor_embedment_length", 600.0)))
        l_rod.addWidget(self.spn_embed, 0, 3)

        l_rod.addWidget(QLabel("Anchor Rows (Y):"), 1, 0)
        self.spn_rows = QSpinBox()
        self.spn_rows.setRange(2, 8)
        self.spn_rows.setValue(int(self.baseplate_data.get("anchor_rows", 2)))
        l_rod.addWidget(self.spn_rows, 1, 1)

        l_rod.addWidget(QLabel("Anchor Columns (X):"), 1, 2)
        self.spn_cols = QSpinBox()
        self.spn_cols.setRange(2, 8)
        self.spn_cols.setValue(int(self.baseplate_data.get("anchor_cols", 2)))
        l_rod.addWidget(self.spn_cols, 1, 3)

        l_rod.addWidget(QLabel("Pitch Y mm:"), 2, 0)
        self.spn_pitch = QDoubleSpinBox()
        self.spn_pitch.setRange(80.0, 1000.0)
        self.spn_pitch.setValue(float(self.baseplate_data.get("anchor_pitch", 340.0)))
        l_rod.addWidget(self.spn_pitch, 2, 1)

        l_rod.addWidget(QLabel("Gauge X mm:"), 2, 2)
        self.spn_gauge = QDoubleSpinBox()
        self.spn_gauge.setRange(80.0, 1000.0)
        self.spn_gauge.setValue(float(self.baseplate_data.get("anchor_gauge", 340.0)))
        l_rod.addWidget(self.spn_gauge, 2, 3)

        self.chk_leveling = QCheckBox("Include Leveling Nuts & Washers beneath plate")
        self.chk_leveling.setChecked(bool(self.baseplate_data.get("has_leveling_nuts", True)))
        l_rod.addWidget(self.chk_leveling, 3, 0, 1, 4)

        self.tabs.addTab(tab_rod, "Anchor Rods")

        # Tab 3: Shear Lug
        tab_lug = QWidget()
        l_lug = QGridLayout(tab_lug)
        l_lug.setSpacing(10)

        self.chk_shear_lug = QCheckBox("Enable Welded Bottom Shear Lug / Key")
        self.chk_shear_lug.setChecked(bool(self.baseplate_data.get("has_shear_lug", True)))
        l_lug.addWidget(self.chk_shear_lug, 0, 0, 1, 4)

        l_lug.addWidget(QLabel("Lug Depth (Z) mm:"), 1, 0)
        self.spn_lug_depth = QDoubleSpinBox()
        self.spn_lug_depth.setRange(30.0, 400.0)
        self.spn_lug_depth.setValue(float(self.baseplate_data.get("shear_lug_depth", 100.0)))
        l_lug.addWidget(self.spn_lug_depth, 1, 1)

        l_lug.addWidget(QLabel("Lug Width (X) mm:"), 1, 2)
        self.spn_lug_width = QDoubleSpinBox()
        self.spn_lug_width.setRange(30.0, 500.0)
        self.spn_lug_width.setValue(float(self.baseplate_data.get("shear_lug_width", 150.0)))
        l_lug.addWidget(self.spn_lug_width, 1, 3)

        l_lug.addWidget(QLabel("Lug Thickness mm:"), 2, 0)
        self.spn_lug_th = QDoubleSpinBox()
        self.spn_lug_th.setRange(10.0, 80.0)
        self.spn_lug_th.setValue(float(self.baseplate_data.get("shear_lug_thickness", 25.0)))
        l_lug.addWidget(self.spn_lug_th, 2, 1)

        self.tabs.addTab(tab_lug, "Shear Lug")

        # Tab 4: Stiffeners
        tab_stiff = QWidget()
        l_stiff = QGridLayout(tab_stiff)
        l_stiff.setSpacing(10)

        self.chk_stiffeners = QCheckBox("Enable Column Stiffener Plates")
        self.chk_stiffeners.setChecked(bool(self.baseplate_data.get("has_stiffeners", False)))
        l_stiff.addWidget(self.chk_stiffeners, 0, 0, 1, 4)

        l_stiff.addWidget(QLabel("Stiffener Thickness mm:"), 1, 0)
        self.spn_stiff_th = QDoubleSpinBox()
        self.spn_stiff_th.setRange(6.0, 50.0)
        self.spn_stiff_th.setValue(float(self.baseplate_data.get("stiffener_thickness", 12.0)))
        l_stiff.addWidget(self.spn_stiff_th, 1, 1)

        l_stiff.addWidget(QLabel("Stiffener Height mm:"), 1, 2)
        self.spn_stiff_h = QDoubleSpinBox()
        self.spn_stiff_h.setRange(50.0, 600.0)
        self.spn_stiff_h.setValue(float(self.baseplate_data.get("stiffener_height", 200.0)))
        l_stiff.addWidget(self.spn_stiff_h, 1, 3)

        l_stiff.addWidget(QLabel("Stiffener Width mm:"), 2, 0)
        self.spn_stiff_w = QDoubleSpinBox()
        self.spn_stiff_w.setRange(50.0, 400.0)
        self.spn_stiff_w.setValue(float(self.baseplate_data.get("stiffener_width", 120.0)))
        l_stiff.addWidget(self.spn_stiff_w, 2, 1)

        l_stiff.addWidget(QLabel("Corner Chamfer mm:"), 2, 2)
        self.spn_stiff_chamfer = QDoubleSpinBox()
        self.spn_stiff_chamfer.setRange(0.0, 100.0)
        self.spn_stiff_chamfer.setValue(float(self.baseplate_data.get("stiffener_chamfer", 25.0)))
        l_stiff.addWidget(self.spn_stiff_chamfer, 2, 3)

        self.tabs.addTab(tab_stiff, "Stiffeners")

        # Tab 5: Welds
        tab_weld = QWidget()
        l_weld = QGridLayout(tab_weld)
        l_weld.setSpacing(10)

        l_weld.addWidget(QLabel("Flange Fillet Throat (a) mm:"), 0, 0)
        self.spn_weld_flange = QDoubleSpinBox()
        self.spn_weld_flange.setRange(3.0, 25.0)
        self.spn_weld_flange.setValue(float(self.baseplate_data.get("weld_flange_size", 8.0)))
        l_weld.addWidget(self.spn_weld_flange, 0, 1)

        l_weld.addWidget(QLabel("Web Fillet Throat (a) mm:"), 0, 2)
        self.spn_weld_web = QDoubleSpinBox()
        self.spn_weld_web.setRange(3.0, 25.0)
        self.spn_weld_web.setValue(float(self.baseplate_data.get("weld_web_size", 6.0)))
        l_weld.addWidget(self.spn_weld_web, 0, 3)

        self.chk_shop_weld = QCheckBox("Shop Welds (Column to Base Plate)")
        self.chk_shop_weld.setChecked(bool(self.baseplate_data.get("is_shop_weld", True)))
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

    def _populate_fields(self):
        pass

    def get_data(self) -> Dict[str, Any]:
        dia_txt = self.cmb_rod_dia.currentText()
        dia_val = float(dia_txt.replace("M", ""))
        return {
            "plate_width": self.spn_width.value(),
            "plate_length": self.spn_length.value(),
            "plate_thickness": self.spn_thick.value(),
            "material": self.cmb_mat.currentText(),
            "grout_thickness": self.spn_grout.value(),
            "anchor_rod_diameter": dia_val,
            "anchor_embedment_length": self.spn_embed.value(),
            "anchor_rows": self.spn_rows.value(),
            "anchor_cols": self.spn_cols.value(),
            "anchor_pitch": self.spn_pitch.value(),
            "anchor_gauge": self.spn_gauge.value(),
            "has_leveling_nuts": self.chk_leveling.isChecked(),
            "has_shear_lug": self.chk_shear_lug.isChecked(),
            "shear_lug_depth": self.spn_lug_depth.value(),
            "shear_lug_width": self.spn_lug_width.value(),
            "shear_lug_thickness": self.spn_lug_th.value(),
            "has_stiffeners": self.chk_stiffeners.isChecked(),
            "stiffener_thickness": self.spn_stiff_th.value(),
            "stiffener_height": self.spn_stiff_h.value(),
            "stiffener_width": self.spn_stiff_w.value(),
            "stiffener_chamfer": self.spn_stiff_chamfer.value(),
            "weld_flange_size": self.spn_weld_flange.value(),
            "weld_web_size": self.spn_weld_web.value(),
            "is_shop_weld": self.chk_shop_weld.isChecked(),
            "macro": "1004",
        }

    def _on_apply(self):
        data = self.get_data()
        self.baseplate_data.update(data)
        self.baseplate_applied.emit(self.baseplate_data)
        self.accept()

    def _populate_preset_list(self) -> None:
        """Populates the preset combobox from model and authentic Tekla environment."""
        names = TeklaConnectionPresetIO.get_preset_names(1004, model_dir=self.model_dir)
        if not names:
            names = ["standard"]
        elif "standard" not in names:
            names.insert(0, "standard")

        self.cmb_preset.blockSignals(True)
        self.cmb_preset.clear()
        self.cmb_preset.addItems(names)
        self.cmb_preset.blockSignals(False)

    def _load_selected_preset(self) -> None:
        """Loads the selected preset and updates dialog spinboxes."""
        name = self.cmb_preset.currentText().strip()
        if not name:
            return

        presets = TeklaConnectionPresetIO.discover_presets(1004, model_dir=self.model_dir)
        match = next((p for p in presets if p.preset_name.lower() == name.lower()), None)
        if not match:
            return

        data = match.to_connection_dict()
        if "plate_width" in data:
            self.spn_width.setValue(data["plate_width"])
        if "plate_length" in data:
            self.spn_length.setValue(data["plate_length"])
        if "plate_thickness" in data:
            self.spn_thick.setValue(data["plate_thickness"])
        if "material" in data:
            idx = self.cmb_mat.findText(data["material"])
            if idx >= 0:
                self.cmb_mat.setCurrentIndex(idx)
        if "grout_thickness" in data:
            self.spn_grout.setValue(data["grout_thickness"])
        if "anchor_rod_diameter" in data:
            dia_str = f"M{int(data['anchor_rod_diameter'])}"
            idx = self.cmb_rod_dia.findText(dia_str)
            if idx >= 0:
                self.cmb_rod_dia.setCurrentIndex(idx)

    def _save_current_preset(self) -> None:
        """Saves current dialog values as a Tekla *.j1004 preset."""
        name = self.cmb_preset.currentText().strip() or "standard"
        out_dir = os.path.join(self.model_dir, "attributes") if self.model_dir else os.path.join(os.getcwd(), "attributes")
        os.makedirs(out_dir, exist_ok=True)
        file_path = os.path.join(out_dir, f"{name}.j1004")

        preset = TeklaConnectionPreset(name, 1004, file_path=file_path)
        preset.from_connection_dict(self.get_data())
        TeklaConnectionPresetIO.write_preset(file_path, preset)
        self._populate_preset_list()
        idx = self.cmb_preset.findText(name)
        if idx >= 0:
            self.cmb_preset.setCurrentIndex(idx)

    def _save_as_preset(self) -> None:
        """Prompts for a new preset name and saves it."""
        name, ok = QInputDialog.getText(self, "Save Preset As", "Enter preset name:")
        if ok and name.strip():
            clean_name = name.strip()
            self.cmb_preset.setEditText(clean_name)
            self._save_current_preset()

