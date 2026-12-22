"""
clip_angle_dialog.py

Tekla Structures Component 141 (Clip Angle / Two Sided Web Angle) Properties Dialog for OpenBIM / NexTructures.
Provides:
- Angle profile selection (e.g. L100*100*10, L150*100*12) and steel grade
- Secondary web bolt array (Rows, Pitch, Diameter, Grade, Slotted holes)
- Primary support connection (Bolted or Welded, Support Gauge, Weld throat size)
- Slotted holes and erection tolerance settings
- Preset loading / saving (Tekla *.j141 format)

Strict zero-emoji compliance.
"""

from __future__ import annotations
import os
from typing import Optional, Dict, Any
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel,
    QComboBox, QDoubleSpinBox, QSpinBox, QCheckBox, QPushButton,
    QTabWidget, QWidget, QInputDialog
)
from PySide6.QtCore import Qt, Signal

from export.tekla_connection_preset_io import TeklaConnectionPresetIO, TeklaConnectionPreset


class ClipAngleDialog(QDialog):
    """Tekla Structures Component 141 (Clip Angle) Properties Dialog."""

    connection_applied = Signal(dict)

    def __init__(self, connection_data: Optional[Dict[str, Any]] = None, model_dir: Optional[str] = None, parent=None):
        super().__init__(parent)
        self.connection_data = connection_data or {}
        self.model_dir = model_dir
        self.setWindowTitle("Clip Angle (141) Properties - Tekla Structures 2022 Parity")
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

        # Tab 1: Angle Cleats
        tab_angle = QWidget()
        l_ang = QGridLayout(tab_angle)
        l_ang.setSpacing(10)

        l_ang.addWidget(QLabel("Angle Profile:"), 0, 0)
        self.cmb_profile = QComboBox()
        self.cmb_profile.addItems([
            "L100*100*10", "L100*100*8", "L150*100*10", "L150*100*12", "L90*90*8", "L75*75*6"
        ])
        prof_str = str(self.connection_data.get("profile", "L100*100*10"))
        idx_p = self.cmb_profile.findText(prof_str)
        if idx_p >= 0:
            self.cmb_profile.setCurrentIndex(idx_p)
        l_ang.addWidget(self.cmb_profile, 0, 1)

        l_ang.addWidget(QLabel("Angle Length mm:"), 0, 2)
        self.spn_length = QDoubleSpinBox()
        self.spn_length.setRange(100.0, 1000.0)
        self.spn_length.setValue(float(self.connection_data.get("length", 230.0)))
        l_ang.addWidget(self.spn_length, 0, 3)

        l_ang.addWidget(QLabel("Steel Grade:"), 1, 0)
        self.cmb_mat = QComboBox()
        self.cmb_mat.addItems(["A36", "S275", "S355", "A572-50"])
        mat_str = str(self.connection_data.get("material", "A36"))
        idx_m = self.cmb_mat.findText(mat_str)
        if idx_m >= 0:
            self.cmb_mat.setCurrentIndex(idx_m)
        l_ang.addWidget(self.cmb_mat, 1, 1)

        l_ang.addWidget(QLabel("Erection Gap mm:"), 1, 2)
        self.spn_gap = QDoubleSpinBox()
        self.spn_gap.setRange(0.0, 25.0)
        self.spn_gap.setValue(float(self.connection_data.get("gap", 10.0)))
        l_ang.addWidget(self.spn_gap, 1, 3)

        self.tabs.addTab(tab_angle, "Angle Cleats")

        # Tab 2: Secondary Web Bolts
        tab_web = QWidget()
        l_web = QGridLayout(tab_web)
        l_web.setSpacing(10)

        l_web.addWidget(QLabel("Bolt Size:"), 0, 0)
        self.cmb_bolt_dia = QComboBox()
        self.cmb_bolt_dia.addItems(["M16", "M20", "M24"])
        b_str = str(self.connection_data.get("bolt_size", "M20"))
        idx_b = self.cmb_bolt_dia.findText(b_str)
        if idx_b >= 0:
            self.cmb_bolt_dia.setCurrentIndex(idx_b)
        l_web.addWidget(self.cmb_bolt_dia, 0, 1)

        l_web.addWidget(QLabel("Bolt Grade:"), 0, 2)
        self.cmb_bolt_std = QComboBox()
        self.cmb_bolt_std.addItems(["8.8", "10.9", "A325", "A490"])
        std_str = str(self.connection_data.get("bolt_standard", "8.8"))
        idx_std = self.cmb_bolt_std.findText(std_str)
        if idx_std >= 0:
            self.cmb_bolt_std.setCurrentIndex(idx_std)
        l_web.addWidget(self.cmb_bolt_std, 0, 3)

        l_web.addWidget(QLabel("Bolt Rows (Vertical):"), 1, 0)
        self.spn_rows = QSpinBox()
        self.spn_rows.setRange(1, 10)
        self.spn_rows.setValue(int(self.connection_data.get("bolt_rows", 3)))
        l_web.addWidget(self.spn_rows, 1, 1)

        l_web.addWidget(QLabel("Bolt Pitch mm:"), 1, 2)
        self.spn_pitch = QDoubleSpinBox()
        self.spn_pitch.setRange(50.0, 150.0)
        self.spn_pitch.setValue(float(self.connection_data.get("bolt_pitch", 75.0)))
        l_web.addWidget(self.spn_pitch, 1, 3)

        l_web.addWidget(QLabel("Hole Type:"), 2, 0)
        self.cmb_hole_type = QComboBox()
        self.cmb_hole_type.addItems(["Standard Round", "Slotted Horizontal", "Slotted Vertical", "Oversized"])
        ht_str = str(self.connection_data.get("hole_type", "Standard Round"))
        idx_ht = self.cmb_hole_type.findText(ht_str)
        if idx_ht >= 0:
            self.cmb_hole_type.setCurrentIndex(idx_ht)
        l_web.addWidget(self.cmb_hole_type, 2, 1)

        self.tabs.addTab(tab_web, "Web Bolts")

        # Tab 3: Primary Joint (Bolts / Welds)
        tab_prim = QWidget()
        l_prim = QGridLayout(tab_prim)
        l_prim.setSpacing(10)

        l_prim.addWidget(QLabel("Joint to Supporting Part:"), 0, 0)
        self.cmb_primary_joint = QComboBox()
        self.cmb_primary_joint.addItems(["Bolted", "Welded"])
        pj_str = str(self.connection_data.get("primary_joint", "Bolted"))
        idx_pj = self.cmb_primary_joint.findText(pj_str)
        if idx_pj >= 0:
            self.cmb_primary_joint.setCurrentIndex(idx_pj)
        l_prim.addWidget(self.cmb_primary_joint, 0, 1)

        l_prim.addWidget(QLabel("Support Bolt Gauge mm:"), 1, 0)
        self.spn_supp_gauge = QDoubleSpinBox()
        self.spn_supp_gauge.setRange(60.0, 250.0)
        self.spn_supp_gauge.setValue(float(self.connection_data.get("support_gauge", 100.0)))
        l_prim.addWidget(self.spn_supp_gauge, 1, 1)

        l_prim.addWidget(QLabel("Fillet Weld Size mm:"), 2, 0)
        self.spn_weld_size = QDoubleSpinBox()
        self.spn_weld_size.setRange(3.0, 20.0)
        self.spn_weld_size.setValue(float(self.connection_data.get("weld_size", 6.0)))
        l_prim.addWidget(self.spn_weld_size, 2, 1)

        self.tabs.addTab(tab_prim, "Supporting Joint")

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
            "profile": self.cmb_profile.currentText(),
            "length": self.spn_length.value(),
            "material": self.cmb_mat.currentText(),
            "gap": self.spn_gap.value(),
            "bolt_size": self.cmb_bolt_dia.currentText(),
            "bolt_diameter": dia_val,
            "bolt_standard": self.cmb_bolt_std.currentText(),
            "bolt_rows": self.spn_rows.value(),
            "bolt_pitch": self.spn_pitch.value(),
            "hole_type": self.cmb_hole_type.currentText(),
            "primary_joint": self.cmb_primary_joint.currentText(),
            "support_gauge": self.spn_supp_gauge.value(),
            "weld_size": self.spn_weld_size.value(),
            "macro": "141",
        }

    def _on_apply(self):
        data = self.get_data()
        self.connection_data.update(data)
        self.connection_applied.emit(self.connection_data)
        self.accept()

    def _populate_preset_list(self) -> None:
        names = TeklaConnectionPresetIO.get_preset_names(141, model_dir=self.model_dir)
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
        presets = TeklaConnectionPresetIO.discover_presets(141, model_dir=self.model_dir)
        match = next((p for p in presets if p.preset_name.lower() == name.lower()), None)
        if not match:
            return
        data = match.to_connection_dict()
        if "profile" in data:
            idx = self.cmb_profile.findText(data["profile"])
            if idx >= 0:
                self.cmb_profile.setCurrentIndex(idx)
        if "bolt_rows" in data:
            self.spn_rows.setValue(int(data["bolt_rows"]))
        if "bolt_pitch" in data:
            self.spn_pitch.setValue(data["bolt_pitch"])

    def _save_current_preset(self) -> None:
        name = self.cmb_preset.currentText().strip() or "standard"
        out_dir = os.path.join(self.model_dir, "attributes") if self.model_dir else os.path.join(os.getcwd(), "attributes")
        os.makedirs(out_dir, exist_ok=True)
        file_path = os.path.join(out_dir, f"{name}.j141")
        preset = TeklaConnectionPreset(name, 141, file_path=file_path)
        preset.from_connection_dict(self.get_data())
        TeklaConnectionPresetIO.write_preset(file_path, preset)
        self._populate_preset_list()

    def _save_as_preset(self) -> None:
        name, ok = QInputDialog.getText(self, "Save Preset As", "Enter preset name:")
        if ok and name.strip():
            self.cmb_preset.setEditText(name.strip())
            self._save_current_preset()
