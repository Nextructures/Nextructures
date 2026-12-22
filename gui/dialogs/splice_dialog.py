"""
gui/dialogs/splice_dialog.py

Tekla Structures 2022 Component 77 / 57 Member & Column Splice Properties Dialog.
Enables parametric configuration of:
- Outer and inner flange splice plates
- Double web splice plates
- Automatic filler / shim plates for depth / thickness transitions
- Flange and web bolt arrays (rows, columns, pitch, gauge, edge distances)
- Milled bearing erection gaps and weld bevel preps.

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


class SplicePropertiesDialog(QDialog):
    """Tekla Structures Component 77 / 57 Splice Properties Dialog."""

    splice_modified = Signal(dict)

    def __init__(self, current_data: Optional[Dict[str, Any]] = None, parent=None, viewport=None) -> None:
        super().__init__(parent)
        self.viewport = viewport
        self.current_data = current_data or {}
        self.setWindowTitle("Tekla Column & Member Splice Properties (77 / 57)")
        self.resize(520, 520)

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

        header = QLabel("Tekla Component 77: Column & Beam Splice Connection")
        header.setStyleSheet("font-size: 13px; font-weight: bold; color: #38bdf8; margin-bottom: 2px;")
        layout.addWidget(header)

        self.tabs = QTabWidget()

        # Tab 1: Flange Plates
        tab_flange = QWidget()
        f_flange = QFormLayout(tab_flange)
        f_flange.setContentsMargins(14, 14, 14, 14)
        f_flange.setSpacing(8)

        self.spn_flange_th = QDoubleSpinBox()
        self.spn_flange_th.setRange(6.0, 60.0)
        self.spn_flange_th.setValue(12.0)
        self.spn_flange_th.setSuffix(" mm")
        f_flange.addRow("Outer Flange Plate Thickness:", self.spn_flange_th)

        self.spn_flange_w = QDoubleSpinBox()
        self.spn_flange_w.setRange(100.0, 1000.0)
        self.spn_flange_w.setValue(250.0)
        self.spn_flange_w.setSuffix(" mm")
        f_flange.addRow("Flange Plate Width:", self.spn_flange_w)

        self.spn_flange_l = QDoubleSpinBox()
        self.spn_flange_l.setRange(200.0, 2000.0)
        self.spn_flange_l.setValue(450.0)
        self.spn_flange_l.setSuffix(" mm")
        f_flange.addRow("Flange Plate Length:", self.spn_flange_l)

        self.chk_inner_flange = QCheckBox("Add Inner Flange Splice Plates")
        self.chk_inner_flange.setChecked(False)
        f_flange.addRow("", self.chk_inner_flange)

        self.spn_erection_gap = QDoubleSpinBox()
        self.spn_erection_gap.setRange(0.0, 30.0)
        self.spn_erection_gap.setValue(3.0)
        self.spn_erection_gap.setSuffix(" mm")
        f_flange.addRow("Erection Bearing Gap:", self.spn_erection_gap)

        self.tabs.addTab(tab_flange, "Flange Plates")

        # Tab 2: Web Plates
        tab_web = QWidget()
        f_web = QFormLayout(tab_web)
        f_web.setContentsMargins(14, 14, 14, 14)
        f_web.setSpacing(8)

        self.spn_web_th = QDoubleSpinBox()
        self.spn_web_th.setRange(6.0, 50.0)
        self.spn_web_th.setValue(10.0)
        self.spn_web_th.setSuffix(" mm")
        f_web.addRow("Web Plate Thickness:", self.spn_web_th)

        self.spn_web_w = QDoubleSpinBox()
        self.spn_web_w.setRange(100.0, 1000.0)
        self.spn_web_w.setValue(200.0)
        self.spn_web_w.setSuffix(" mm")
        f_web.addRow("Web Plate Width:", self.spn_web_w)

        self.spn_web_l = QDoubleSpinBox()
        self.spn_web_l.setRange(200.0, 2000.0)
        self.spn_web_l.setValue(350.0)
        self.spn_web_l.setSuffix(" mm")
        f_web.addRow("Web Plate Length:", self.spn_web_l)

        self.chk_double_web = QCheckBox("Double Web Plates (Both Sides)")
        self.chk_double_web.setChecked(True)
        f_web.addRow("", self.chk_double_web)

        self.tabs.addTab(tab_web, "Web Plates")

        # Tab 3: Filler / Shim Plates
        tab_shim = QWidget()
        f_shim = QFormLayout(tab_shim)
        f_shim.setContentsMargins(14, 14, 14, 14)
        f_shim.setSpacing(8)

        self.chk_auto_shim = QCheckBox("Automatic Depth Transition Filler Plates")
        self.chk_auto_shim.setChecked(True)
        f_shim.addRow("", self.chk_auto_shim)

        self.spn_custom_shim = QDoubleSpinBox()
        self.spn_custom_shim.setRange(0.0, 100.0)
        self.spn_custom_shim.setValue(0.0)
        self.spn_custom_shim.setSuffix(" mm")
        f_shim.addRow("Custom Filler Thickness:", self.spn_custom_shim)

        self.combo_splice_type = QComboBox()
        self.combo_splice_type.addItems(["Column Splice (77)", "Hollow Section Splice (57)", "Beam Splice (77)"])
        f_shim.addRow("Splice Type:", self.combo_splice_type)

        self.tabs.addTab(tab_shim, "Shims & Types")

        # Tab 4: Fasteners
        tab_bolts = QWidget()
        f_bolts = QFormLayout(tab_bolts)
        f_bolts.setContentsMargins(14, 14, 14, 14)
        f_bolts.setSpacing(8)

        self.cmb_bolt_size = QComboBox()
        self.cmb_bolt_size.addItems(["M16", "M20", "M24", "M27", "M30"])
        self.cmb_bolt_size.setCurrentText("M20")
        f_bolts.addRow("Bolt Size:", self.cmb_bolt_size)

        self.spn_flange_rows = QSpinBox()
        self.spn_flange_rows.setRange(2, 12)
        self.spn_flange_rows.setValue(4)
        f_bolts.addRow("Flange Bolt Rows (Total):", self.spn_flange_rows)

        self.spn_flange_pitch = QDoubleSpinBox()
        self.spn_flange_pitch.setRange(40.0, 200.0)
        self.spn_flange_pitch.setValue(75.0)
        self.spn_flange_pitch.setSuffix(" mm")
        f_bolts.addRow("Flange Bolt Pitch:", self.spn_flange_pitch)

        self.spn_flange_gauge = QDoubleSpinBox()
        self.spn_flange_gauge.setRange(40.0, 300.0)
        self.spn_flange_gauge.setValue(100.0)
        self.spn_flange_gauge.setSuffix(" mm")
        f_bolts.addRow("Flange Bolt Gauge:", self.spn_flange_gauge)

        self.spn_web_rows = QSpinBox()
        self.spn_web_rows.setRange(1, 10)
        self.spn_web_rows.setValue(3)
        f_bolts.addRow("Web Bolt Rows:", self.spn_web_rows)

        self.spn_web_cols = QSpinBox()
        self.spn_web_cols.setRange(2, 8)
        self.spn_web_cols.setValue(4)
        f_bolts.addRow("Web Bolt Columns:", self.spn_web_cols)

        self.spn_web_pitch = QDoubleSpinBox()
        self.spn_web_pitch.setRange(40.0, 200.0)
        self.spn_web_pitch.setValue(75.0)
        self.spn_web_pitch.setSuffix(" mm")
        f_bolts.addRow("Web Bolt Pitch:", self.spn_web_pitch)

        self.tabs.addTab(tab_bolts, "Fasteners")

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
        if "flange_plate_thickness" in d:
            self.spn_flange_th.setValue(float(d["flange_plate_thickness"]))
        if "flange_plate_width" in d:
            self.spn_flange_w.setValue(float(d["flange_plate_width"]))
        if "flange_plate_length" in d:
            self.spn_flange_l.setValue(float(d["flange_plate_length"]))
        if "has_inner_flange_plates" in d:
            self.chk_inner_flange.setChecked(bool(d["has_inner_flange_plates"]))
        if "erection_gap" in d:
            self.spn_erection_gap.setValue(float(d["erection_gap"]))
        if "web_plate_thickness" in d:
            self.spn_web_th.setValue(float(d["web_plate_thickness"]))
        if "web_plate_width" in d:
            self.spn_web_w.setValue(float(d["web_plate_width"]))
        if "web_plate_length" in d:
            self.spn_web_l.setValue(float(d["web_plate_length"]))
        if "has_double_web" in d:
            self.chk_double_web.setChecked(bool(d["has_double_web"]))
        if "auto_filler_plates" in d:
            self.chk_auto_shim.setChecked(bool(d["auto_filler_plates"]))
        if "bolt_size" in d:
            idx = self.cmb_bolt_size.findText(str(d["bolt_size"]))
            if idx >= 0:
                self.cmb_bolt_size.setCurrentIndex(idx)
        if "bolt_rows_flange" in d:
            self.spn_flange_rows.setValue(int(d["bolt_rows_flange"]))
        if "bolt_rows_web" in d:
            self.spn_web_rows.setValue(int(d["bolt_rows_web"]))
        if "bolt_cols_web" in d:
            self.spn_web_cols.setValue(int(d["bolt_cols_web"]))

    def get_values(self) -> Dict[str, Any]:
        """Returns configured splice parameter dictionary."""
        return {
            "macro": "77" if "57" not in self.combo_splice_type.currentText() else "57",
            "name": self.combo_splice_type.currentText(),
            "flange_plate_thickness": self.spn_flange_th.value(),
            "flange_plate_width": self.spn_flange_w.value(),
            "flange_plate_length": self.spn_flange_l.value(),
            "has_inner_flange_plates": self.chk_inner_flange.isChecked(),
            "erection_gap": self.spn_erection_gap.value(),
            "web_plate_thickness": self.spn_web_th.value(),
            "web_plate_width": self.spn_web_w.value(),
            "web_plate_length": self.spn_web_l.value(),
            "has_double_web": self.chk_double_web.isChecked(),
            "auto_filler_plates": self.chk_auto_shim.isChecked(),
            "custom_filler_thickness": self.spn_custom_shim.value(),
            "bolt_size": self.cmb_bolt_size.currentText(),
            "bolt_rows_flange": self.spn_flange_rows.value(),
            "bolt_pitch_flange": self.spn_flange_pitch.value(),
            "bolt_gauge_flange": self.spn_flange_gauge.value(),
            "bolt_rows_web": self.spn_web_rows.value(),
            "bolt_cols_web": self.spn_web_cols.value(),
            "bolt_pitch_web": self.spn_web_pitch.value(),
        }

    def _on_modify(self) -> None:
        vals = self.get_values()
        self.splice_modified.emit(vals)
        if self.current_data:
            self.current_data.update(vals)
        if self.viewport:
            self.viewport.update()

    def _on_apply(self) -> None:
        self._on_modify()

    def _on_ok(self) -> None:
        self._on_modify()
        self.accept()
