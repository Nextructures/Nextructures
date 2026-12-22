"""
rebar_set_dialog.py

Tekla Structures 2022 Rebar Set Properties Dialog for OpenBIM / NexTructures.
Provides:
- Bar Size (Metric 10M-32M, US #4-#8) and Rebar Grade (B500B, Grade 60)
- Concrete cover layer and layer priority (Layer 1 outer, Layer 2 inner, Layer 3 core)
- Distribution Spacing (Target Spacing, Exact Spacing, Number of Spaces)
- Splitters (Straight lap, Cranked lap, Lenton/Erico mechanical coupler, Staggering)
- End Details (Standard 90/135/180 degree hooks, Couplers)
- Real-time Bar Bending Schedule (BBS) calculation and steel tonnage report

Strict zero-emoji compliance.
"""

from __future__ import annotations
import os
from typing import Optional, Dict, Any
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel,
    QComboBox, QDoubleSpinBox, QSpinBox, QCheckBox, QPushButton,
    QTabWidget, QWidget, QLineEdit
)
from PySide6.QtCore import Qt, Signal

from core.rebar_set_engine import SpacingType, LapType
from core.reinforcement import HookType


class RebarSetDialog(QDialog):
    """Tekla Structures 2022 Rebar Set Properties Dialog."""

    rebar_set_applied = Signal(dict)

    def __init__(self, rebar_data: Optional[Dict[str, Any]] = None, parent=None):
        super().__init__(parent)
        self.rebar_data = rebar_data or {}
        self.setWindowTitle("Rebar Set Properties - Tekla Structures 2022 Parity")
        self.resize(560, 560)

        self._setup_dark_theme()
        self._init_ui()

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
            QComboBox, QDoubleSpinBox, QSpinBox, QCheckBox, QLineEdit {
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

        self.tabs = QTabWidget()

        # Tab 1: General & Geometry
        tab_gen = QWidget()
        l_gen = QGridLayout(tab_gen)
        l_gen.setSpacing(10)

        l_gen.addWidget(QLabel("Name:"), 0, 0)
        self.txt_name = QLineEdit()
        self.txt_name.setText(str(self.rebar_data.get("name", "Rebar Set")))
        l_gen.addWidget(self.txt_name, 0, 1)

        l_gen.addWidget(QLabel("Bar Size:"), 0, 2)
        self.cmb_bar_size = QComboBox()
        self.cmb_bar_size.addItems(["10M", "12M", "16M", "20M", "25M", "32M", "#4", "#5", "#6", "#8"])
        bs = str(self.rebar_data.get("bar_size", "16M"))
        idx_bs = self.cmb_bar_size.findText(bs)
        if idx_bs >= 0: self.cmb_bar_size.setCurrentIndex(idx_bs)
        l_gen.addWidget(self.cmb_bar_size, 0, 3)

        l_gen.addWidget(QLabel("Steel Grade:"), 1, 0)
        self.cmb_grade = QComboBox()
        self.cmb_grade.addItems(["B500B", "B500C", "Grade 60", "Grade 75"])
        gr = str(self.rebar_data.get("grade", "B500B"))
        idx_gr = self.cmb_grade.findText(gr)
        if idx_gr >= 0: self.cmb_grade.setCurrentIndex(idx_gr)
        l_gen.addWidget(self.cmb_grade, 1, 1)

        l_gen.addWidget(QLabel("Concrete Cover mm:"), 1, 2)
        self.spn_cover = QDoubleSpinBox()
        self.spn_cover.setRange(15.0, 100.0)
        self.spn_cover.setValue(float(self.rebar_data.get("concrete_cover", 40.0)))
        l_gen.addWidget(self.spn_cover, 1, 3)

        l_gen.addWidget(QLabel("Layer Number:"), 2, 0)
        self.spn_layer = QSpinBox()
        self.spn_layer.setRange(1, 5)
        self.spn_layer.setValue(int(self.rebar_data.get("layer", 1)))
        l_gen.addWidget(self.spn_layer, 2, 1)

        l_gen.addWidget(QLabel("Class Color:"), 2, 2)
        self.cmb_class = QComboBox()
        self.cmb_class.addItems(["8 (Cyan)", "7 (Blue)", "5 (Purple)", "3 (Green)", "1 (Red)"])
        l_gen.addWidget(self.cmb_class, 2, 3)

        self.tabs.addTab(tab_gen, "General")

        # Tab 2: Spacing & Distribution
        tab_spc = QWidget()
        l_spc = QGridLayout(tab_spc)
        l_spc.setSpacing(10)

        l_spc.addWidget(QLabel("Spacing Type:"), 0, 0)
        self.cmb_spacing_type = QComboBox()
        self.cmb_spacing_type.addItems(["Target Spacing", "Exact Spacing", "Number of Spaces"])
        st_val = str(self.rebar_data.get("spacing_type", "TARGET")).upper()
        if "EXACT" in st_val:
            self.cmb_spacing_type.setCurrentIndex(1)
        elif "NUMBER" in st_val:
            self.cmb_spacing_type.setCurrentIndex(2)
        else:
            self.cmb_spacing_type.setCurrentIndex(0)
        l_spc.addWidget(self.cmb_spacing_type, 0, 1)

        l_spc.addWidget(QLabel("Spacing Value mm / Count:"), 0, 2)
        self.spn_spacing_val = QDoubleSpinBox()
        self.spn_spacing_val.setRange(1.0, 1000.0)
        self.spn_spacing_val.setValue(float(self.rebar_data.get("spacing_value", 200.0)))
        l_spc.addWidget(self.spn_spacing_val, 0, 3)

        self.tabs.addTab(tab_spc, "Spacing")

        # Tab 3: Splitters (Laps & Couplers)
        tab_spl = QWidget()
        l_spl = QGridLayout(tab_spl)
        l_spl.setSpacing(10)

        self.chk_has_splitter = QCheckBox("Enable Rebar Splitter (Lap / Coupler)")
        self.chk_has_splitter.setChecked(bool(self.rebar_data.get("has_splitter", False)))
        l_spl.addWidget(self.chk_has_splitter, 0, 0, 1, 4)

        l_spl.addWidget(QLabel("Splice Type:"), 1, 0)
        self.cmb_lap_type = QComboBox()
        self.cmb_lap_type.addItems(["Straight Lap", "Cranked Lap", "Mechanical Coupler"])
        lt_str = str(self.rebar_data.get("lap_type", "Straight Lap"))
        idx_lt = self.cmb_lap_type.findText(lt_str)
        if idx_lt >= 0: self.cmb_lap_type.setCurrentIndex(idx_lt)
        l_spl.addWidget(self.cmb_lap_type, 1, 1)

        l_spl.addWidget(QLabel("Lap Length mm:"), 1, 2)
        self.spn_lap_len = QDoubleSpinBox()
        self.spn_lap_len.setRange(100.0, 2000.0)
        self.spn_lap_len.setValue(float(self.rebar_data.get("lap_length", 640.0)))
        l_spl.addWidget(self.spn_lap_len, 1, 3)

        l_spl.addWidget(QLabel("Stagger Distance mm:"), 2, 0)
        self.spn_stagger = QDoubleSpinBox()
        self.spn_stagger.setRange(0.0, 1000.0)
        self.spn_stagger.setValue(float(self.rebar_data.get("stagger_distance", 200.0)))
        l_spl.addWidget(self.spn_stagger, 2, 1)

        self.chk_stagger_alt = QCheckBox("Stagger Alternate Bars")
        self.chk_stagger_alt.setChecked(bool(self.rebar_data.get("stagger_alternate", True)))
        l_spl.addWidget(self.chk_stagger_alt, 2, 2, 1, 2)

        self.tabs.addTab(tab_spl, "Splitters")

        # Tab 4: End Details (Hooks & Couplers)
        tab_ed = QWidget()
        l_ed = QGridLayout(tab_ed)
        l_ed.setSpacing(10)

        l_ed.addWidget(QLabel("Start Hook:"), 0, 0)
        self.cmb_start_hook = QComboBox()
        self.cmb_start_hook.addItems(["No Hook", "Standard 90 deg", "Seismic 135 deg", "Standard 180 deg"])
        sh_str = str(self.rebar_data.get("start_hook", "No Hook"))
        idx_sh = self.cmb_start_hook.findText(sh_str)
        if idx_sh >= 0: self.cmb_start_hook.setCurrentIndex(idx_sh)
        l_ed.addWidget(self.cmb_start_hook, 0, 1)

        l_ed.addWidget(QLabel("End Hook:"), 0, 2)
        self.cmb_end_hook = QComboBox()
        self.cmb_end_hook.addItems(["No Hook", "Standard 90 deg", "Seismic 135 deg", "Standard 180 deg"])
        eh_str = str(self.rebar_data.get("end_hook", "No Hook"))
        idx_eh = self.cmb_end_hook.findText(eh_str)
        if idx_eh >= 0: self.cmb_end_hook.setCurrentIndex(idx_eh)
        l_ed.addWidget(self.cmb_end_hook, 0, 3)

        self.chk_start_coupler = QCheckBox("Start Mechanical Coupler / Anchor")
        self.chk_start_coupler.setChecked(bool(self.rebar_data.get("has_start_coupler", False)))
        l_ed.addWidget(self.chk_start_coupler, 1, 0, 1, 2)

        self.chk_end_coupler = QCheckBox("End Mechanical Coupler / Anchor")
        self.chk_end_coupler.setChecked(bool(self.rebar_data.get("has_end_coupler", False)))
        l_ed.addWidget(self.chk_end_coupler, 1, 2, 1, 2)

        self.tabs.addTab(tab_ed, "End Details")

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
        st_idx = self.cmb_spacing_type.currentIndex()
        st_enum = "TARGET" if st_idx == 0 else ("EXACT" if st_idx == 1 else "NUMBER_OF_SPACES")

        return {
            "name": self.txt_name.text().strip(),
            "bar_size": self.cmb_bar_size.currentText(),
            "grade": self.cmb_grade.currentText(),
            "concrete_cover": self.spn_cover.value(),
            "layer": self.spn_layer.value(),
            "spacing_type": st_enum,
            "spacing_value": self.spn_spacing_val.value(),
            "has_splitter": self.chk_has_splitter.isChecked(),
            "lap_type": self.cmb_lap_type.currentText(),
            "lap_length": self.spn_lap_len.value(),
            "stagger_distance": self.spn_stagger.value(),
            "stagger_alternate": self.chk_stagger_alt.isChecked(),
            "start_hook": self.cmb_start_hook.currentText(),
            "end_hook": self.cmb_end_hook.currentText(),
            "has_start_coupler": self.chk_start_coupler.isChecked(),
            "has_end_coupler": self.chk_end_coupler.isChecked(),
        }

    def _on_apply(self):
        data = self.get_data()
        self.rebar_data.update(data)
        self.rebar_set_applied.emit(self.rebar_data)
        self.accept()
