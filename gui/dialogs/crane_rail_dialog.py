"""
gui/dialogs/crane_rail_dialog.py

Tekla Structures Crane Runway Girder & Rail Fixing Properties Dialog (Components 7 / 28).
Allows structural detailers to configure DIN 536 crane rails, Gantrex/Pandrol adjustable clips,
elastomeric impact pads, surge channels, and verify wheel load & lateral surge capacities.
"""

from __future__ import annotations
import os
from typing import Optional, Dict, Any
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel,
    QComboBox, QDoubleSpinBox, QSpinBox, QPushButton, QGroupBox,
    QCheckBox, QTabWidget, QWidget, QProgressBar
)
from PySide6.QtCore import Qt, Signal

from core.crane_rail import (
    CraneRailType,
    CraneClipType,
    DIN536_RAIL_CATALOG,
    CraneRunwayGirderSpec,
    calculate_crane_capacities,
    get_crane_rail_profile
)


class CraneRailDialog(QDialog):
    """Tekla Structures Crane Runway Rail & Fixings Dialog (Macro 7 / 28)."""

    crane_rail_applied = Signal(dict)

    def __init__(self, rail_data: Optional[Dict[str, Any]] = None, parent=None):
        super().__init__(parent)
        self.rail_data = rail_data or {}
        self.setWindowTitle("Crane Runway Girder & Rail Fixings (7 / 28) -- Tekla Parity")
        self.resize(580, 560)

        self._setup_dark_theme()
        self._init_ui()
        self._populate_fields()
        self._update_capacities()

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
            QCheckBox {
                color: #cbd5e1;
                font-size: 12px;
                spacing: 8px;
            }
            QTabWidget::pane {
                border: 1px solid #334155;
                background-color: #0f172a;
                top: -1px;
            }
            QTabBar::tab {
                background-color: #1e293b;
                color: #94a3b8;
                padding: 8px 16px;
                border: 1px solid #334155;
                border-bottom: none;
                border-top-left-radius: 4px;
                border-top-right-radius: 4px;
            }
            QTabBar::tab:selected {
                background-color: #0f172a;
                color: #38bdf8;
                border-bottom: 2px solid #38bdf8;
                font-weight: 600;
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
            QProgressBar {
                border: 1px solid #475569;
                border-radius: 4px;
                text-align: center;
                background-color: #1e293b;
                color: #f8fafc;
                font-size: 11px;
            }
            QProgressBar::chunk {
                background-color: #10b981;
                border-radius: 3px;
            }
        """)

    def _init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(16, 16, 16, 16)
        main_layout.setSpacing(12)

        # Header Title
        header_layout = QHBoxLayout()
        icon_lbl = QLabel("\U0001f686")
        icon_lbl.setStyleSheet("font-size: 24px;")
        header_layout.addWidget(icon_lbl)
        
        title_vbox = QVBoxLayout()
        title_lbl = QLabel("Crane Runway Girder & Rail Fixings (Tekla 7 / 28)")
        title_lbl.setStyleSheet("font-size: 15px; font-weight: bold; color: #f8fafc;")
        desc_lbl = QLabel("DIN 536 rail profiles, Gantrex clips, elastomeric sole pads & surge cap girder.")
        desc_lbl.setStyleSheet("font-size: 11px; color: #94a3b8;")
        title_vbox.addWidget(title_lbl)
        title_vbox.addWidget(desc_lbl)
        header_layout.addLayout(title_vbox)
        header_layout.addStretch()
        main_layout.addLayout(header_layout)

        # Tab Widget
        tabs = QTabWidget()

        # Tab 1: Rail & Girder
        t1 = QWidget()
        t1_layout = QVBoxLayout(t1)
        
        grp_rail = QGroupBox("DIN 536 Crane Rail Profile")
        g1 = QGridLayout(grp_rail)
        g1.addWidget(QLabel("Rail Section:"), 0, 0)
        self.combo_rail = QComboBox()
        for r_name in DIN536_RAIL_CATALOG.keys():
            self.combo_rail.addItem(r_name)
        self.combo_rail.setCurrentText("A75")
        self.combo_rail.currentTextChanged.connect(self._on_params_changed)
        g1.addWidget(self.combo_rail, 0, 1)

        self.lbl_rail_dims = QLabel("Height: 85mm, Head: 75mm, Base: 200mm (56.2 kg/m)")
        self.lbl_rail_dims.setStyleSheet("color: #38bdf8; font-size: 11px;")
        g1.addWidget(self.lbl_rail_dims, 1, 0, 1, 2)

        g1.addWidget(QLabel("Girder Span Length:"), 2, 0)
        self.spin_span = QDoubleSpinBox()
        self.spin_span.setRange(1000.0, 30000.0)
        self.spin_span.setValue(6000.0)
        self.spin_span.setSuffix(" mm")
        self.spin_span.valueChanged.connect(self._on_params_changed)
        g1.addWidget(self.spin_span, 2, 1)
        t1_layout.addWidget(grp_rail)

        grp_surge = QGroupBox("Surge Girder & Impact Sole Pad")
        g2 = QGridLayout(grp_surge)
        self.chk_surge = QCheckBox("Add Top Flange Surge Channel")
        self.chk_surge.setChecked(True)
        self.chk_surge.toggled.connect(self._on_params_changed)
        g2.addWidget(self.chk_surge, 0, 0)

        self.combo_surge = QComboBox()
        self.combo_surge.addItems(["UPN 200", "UPN 240", "UPN 300", "PFC 300"])
        self.combo_surge.setCurrentText("UPN 300")
        self.combo_surge.currentTextChanged.connect(self._on_params_changed)
        g2.addWidget(self.combo_surge, 0, 1)

        self.chk_pad = QCheckBox("Continuous Elastomeric Pad (Gantrex Mk VII)")
        self.chk_pad.setChecked(True)
        self.chk_pad.toggled.connect(self._on_params_changed)
        g2.addWidget(self.chk_pad, 1, 0)

        self.spin_pad_thk = QDoubleSpinBox()
        self.spin_pad_thk.setRange(3.0, 15.0)
        self.spin_pad_thk.setValue(7.0)
        self.spin_pad_thk.setSuffix(" mm")
        self.spin_pad_thk.valueChanged.connect(self._on_params_changed)
        g2.addWidget(self.spin_pad_thk, 1, 1)
        t1_layout.addWidget(grp_surge)
        t1_layout.addStretch()
        tabs.addTab(t1, "Rail & Girder")

        # Tab 2: Rail Clips & Fasteners
        t2 = QWidget()
        t2_layout = QVBoxLayout(t2)
        
        grp_clips = QGroupBox("Adjustable Crane Rail Clips")
        g3 = QGridLayout(grp_clips)
        g3.addWidget(QLabel("Clip System:"), 0, 0)
        self.combo_clip = QComboBox()
        self.combo_clip.addItem("Gantrex RailLok (Flexible Rubber Nose)", CraneClipType.GANTREX_RAILLOK.value)
        self.combo_clip.addItem("Welded Base Clamp", CraneClipType.WELDED_BASE_CLAMP.value)
        self.combo_clip.addItem("Bolted Base Clamp", CraneClipType.BOLTED_BASE_CLAMP.value)
        self.combo_clip.currentIndexChanged.connect(self._on_params_changed)
        g3.addWidget(self.combo_clip, 0, 1)

        g3.addWidget(QLabel("Longitudinal Pitch:"), 1, 0)
        self.spin_clip_pitch = QDoubleSpinBox()
        self.spin_clip_pitch.setRange(300.0, 1500.0)
        self.spin_clip_pitch.setValue(600.0)
        self.spin_clip_pitch.setSuffix(" mm")
        self.spin_clip_pitch.valueChanged.connect(self._on_params_changed)
        g3.addWidget(self.spin_clip_pitch, 1, 1)

        g3.addWidget(QLabel("Clip Fastener Diameter:"), 2, 0)
        self.combo_clip_bolt = QComboBox()
        self.combo_clip_bolt.addItems(["M16 (Grade 8.8)", "M20 (Grade 8.8)", "M24 (Grade 8.8)"])
        self.combo_clip_bolt.setCurrentText("M20 (Grade 8.8)")
        self.combo_clip_bolt.currentTextChanged.connect(self._on_params_changed)
        g3.addWidget(self.combo_clip_bolt, 2, 1)

        g3.addWidget(QLabel("Lateral Adjustment Allowance:"), 3, 0)
        self.lbl_adjust = QLabel("\u00b1 10 mm (Self-locking wedge)")
        self.lbl_adjust.setStyleSheet("color: #38bdf8; font-size: 11px;")
        g3.addWidget(self.lbl_adjust, 3, 1)
        t2_layout.addWidget(grp_clips)
        t2_layout.addStretch()
        tabs.addTab(t2, "Clips & Fasteners")

        # Tab 3: Crane Load Capacity & Verification
        t3 = QWidget()
        t3_layout = QVBoxLayout(t3)
        
        grp_loads = QGroupBox("Operational Crane Service Loads")
        g4 = QGridLayout(grp_loads)
        g4.addWidget(QLabel("Rated Crane Capacity:"), 0, 0)
        self.spin_capacity = QDoubleSpinBox()
        self.spin_capacity.setRange(1.0, 150.0)
        self.spin_capacity.setValue(20.0)
        self.spin_capacity.setSuffix(" tonnes")
        self.spin_capacity.valueChanged.connect(self._on_params_changed)
        g4.addWidget(self.spin_capacity, 0, 1)

        g4.addWidget(QLabel("Dynamic Factor (EN 1991-3):"), 1, 0)
        self.spin_dyn = QDoubleSpinBox()
        self.spin_dyn.setRange(1.0, 1.6)
        self.spin_dyn.setSingleStep(0.05)
        self.spin_dyn.setValue(1.25)
        self.spin_dyn.valueChanged.connect(self._on_params_changed)
        g4.addWidget(self.spin_dyn, 1, 1)

        g4.addWidget(QLabel("Lateral Surge Ratio:"), 2, 0)
        self.spin_surge_ratio = QDoubleSpinBox()
        self.spin_surge_ratio.setRange(0.05, 0.30)
        self.spin_surge_ratio.setSingleStep(0.05)
        self.spin_surge_ratio.setValue(0.15)
        self.spin_surge_ratio.setSuffix(" (15%)")
        self.spin_surge_ratio.valueChanged.connect(self._on_params_changed)
        g4.addWidget(self.spin_surge_ratio, 2, 1)
        t3_layout.addWidget(grp_loads)

        grp_res = QGroupBox("Code Compliance Checks (EN 1991-3 / CMAA 70)")
        g5 = QGridLayout(grp_res)
        g5.addWidget(QLabel("Vertical Wheel Bearing:"), 0, 0)
        self.bar_vertical = QProgressBar()
        self.bar_vertical.setRange(0, 100)
        g5.addWidget(self.bar_vertical, 0, 1)

        g5.addWidget(QLabel("Lateral Surge Slip:"), 1, 0)
        self.bar_lateral = QProgressBar()
        self.bar_lateral.setRange(0, 100)
        g5.addWidget(self.bar_lateral, 1, 1)

        self.lbl_status = QLabel("STATUS: PASS")
        self.lbl_status.setStyleSheet("font-weight: bold; color: #10b981; font-size: 13px;")
        g5.addWidget(self.lbl_status, 2, 0, 1, 2)
        t3_layout.addWidget(grp_res)
        t3_layout.addStretch()
        tabs.addTab(t3, "Capacity Verification")

        main_layout.addWidget(tabs)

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
        if not self.rail_data:
            return
        if "rail_profile" in self.rail_data:
            self.combo_rail.setCurrentText(str(self.rail_data["rail_profile"]))
        if "span_length_mm" in self.rail_data:
            self.spin_span.setValue(float(self.rail_data["span_length_mm"]))
        if "has_surge_channel" in self.rail_data:
            self.chk_surge.setChecked(bool(self.rail_data["has_surge_channel"]))
        if "surge_channel_profile" in self.rail_data:
            self.combo_surge.setCurrentText(str(self.rail_data["surge_channel_profile"]))
        if "has_continuous_pad" in self.rail_data:
            self.chk_pad.setChecked(bool(self.rail_data["has_continuous_pad"]))
        if "pad_thickness_mm" in self.rail_data:
            self.spin_pad_thk.setValue(float(self.rail_data["pad_thickness_mm"]))
        if "clip_pitch_mm" in self.rail_data:
            self.spin_clip_pitch.setValue(float(self.rail_data["clip_pitch_mm"]))
        if "crane_capacity_tonnes" in self.rail_data:
            self.spin_capacity.setValue(float(self.rail_data["crane_capacity_tonnes"]))

    def _on_params_changed(self):
        # Update rail dims label
        rail = get_crane_rail_profile(self.combo_rail.currentText())
        self.lbl_rail_dims.setText(
            f"Height: {rail.height_mm:.0f}mm, Head: {rail.head_width_mm:.0f}mm, "
            f"Base: {rail.base_width_mm:.0f}mm ({rail.mass_kg_m:.1f} kg/m)"
        )
        self._update_capacities()

    def _update_capacities(self):
        spec = self._build_spec()
        res = calculate_crane_capacities(spec)
        
        v_pct = min(100, int(res.vertical_utilization * 100))
        h_pct = min(100, int(res.lateral_utilization * 100))
        
        self.bar_vertical.setValue(v_pct)
        self.bar_vertical.setFormat(f"{res.vertical_wheel_load_kn:.1f} kN / {res.rail_bearing_capacity_kn:.1f} kN ({v_pct}%)")
        
        self.bar_lateral.setValue(h_pct)
        self.bar_lateral.setFormat(f"{res.lateral_surge_load_kn:.1f} kN / {res.clip_lateral_resistance_kn:.1f} kN ({h_pct}%)")
        
        if res.is_acceptable:
            self.lbl_status.setText("STATUS: PASS (Complies with EN 1991-3 / CMAA 70)")
            self.lbl_status.setStyleSheet("font-weight: bold; color: #10b981; font-size: 13px;")
        else:
            self.lbl_status.setText("STATUS: OVERSTRESSED (Increase rail profile or clip count)")
            self.lbl_status.setStyleSheet("font-weight: bold; color: #ef4444; font-size: 13px;")

    def _build_spec(self) -> CraneRunwayGirderSpec:
        bolt_txt = self.combo_clip_bolt.currentText()
        bolt_dia = 20.0
        if "M16" in bolt_txt:
            bolt_dia = 16.0
        elif "M24" in bolt_txt:
            bolt_dia = 24.0

        clip_type_val = self.combo_clip.currentData() or CraneClipType.GANTREX_RAILLOK.value
        
        return CraneRunwayGirderSpec(
            beam_profile="HEB 500",
            span_length_mm=self.spin_span.value(),
            has_surge_channel=self.chk_surge.isChecked(),
            surge_channel_profile=self.combo_surge.currentText(),
            has_continuous_pad=self.chk_pad.isChecked(),
            pad_thickness_mm=self.spin_pad_thk.value(),
            rail_profile=self.combo_rail.currentText(),
            clip_pitch_mm=self.spin_clip_pitch.value(),
            clip_type=CraneClipType(clip_type_val),
            clip_bolt_dia=bolt_dia,
            crane_capacity_tonnes=self.spin_capacity.value(),
            dynamic_factor=self.spin_dyn.value(),
            surge_factor=self.spin_surge_ratio.value()
        )

    def get_data(self) -> Dict[str, Any]:
        spec = self._build_spec()
        res = calculate_crane_capacities(spec)
        return {
            "rail_profile": spec.rail_profile,
            "span_length_mm": spec.span_length_mm,
            "has_surge_channel": spec.has_surge_channel,
            "surge_channel_profile": spec.surge_channel_profile,
            "has_continuous_pad": spec.has_continuous_pad,
            "pad_thickness_mm": spec.pad_thickness_mm,
            "clip_pitch_mm": spec.clip_pitch_mm,
            "clip_type": spec.clip_type.value,
            "clip_bolt_dia": spec.clip_bolt_dia,
            "crane_capacity_tonnes": spec.crane_capacity_tonnes,
            "vertical_utilization": res.vertical_utilization,
            "lateral_utilization": res.lateral_utilization,
            "is_acceptable": res.is_acceptable,
        }

    def _on_apply(self):
        data = self.get_data()
        self.crane_rail_applied.emit(data)
        self.accept()
