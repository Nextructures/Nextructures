"""
gui/dialogs/purlin_overlap_dialog.py

Tekla Structures Cold-Formed Purlin & Girt Overlap Properties Dialog (Components 1 / 75).
Allows structural detailers to configure cold-formed Z/C purlin overlap splices,
rafter cleat plates/angles, anti-sag sag rods, and verify EN 1993-1-3 bending capacities.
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

from core.cold_formed import (
    ColdFormedSectionType,
    PurlinJointType,
    CleatType,
    COLD_FORMED_CATALOG,
    PurlinOverlapSpec,
    calculate_purlin_capacity,
    get_cold_formed_profile
)


class PurlinOverlapDialog(QDialog):
    """Tekla Structures Purlin Overlap Connection Dialog (Macro 1 / 75)."""

    purlin_applied = Signal(dict)

    def __init__(self, purlin_data: Optional[Dict[str, Any]] = None, parent=None):
        super().__init__(parent)
        self.purlin_data = purlin_data or {}
        self.setWindowTitle("Cold-Formed Purlin Overlap (Tekla 1 / 75) -- Detailing Parity")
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
        icon_lbl = QLabel("[ACCEL]")
        icon_lbl.setStyleSheet("font-size: 24px;")
        header_layout.addWidget(icon_lbl)
        
        title_vbox = QVBoxLayout()
        title_lbl = QLabel("Cold-Formed Purlin & Girt Overlap (Tekla 1 / 75)")
        title_lbl.setStyleSheet("font-size: 15px; font-weight: bold; color: #f8fafc;")
        desc_lbl = QLabel("Z/C purlin overlap splices, rafter cleats, anti-sag sag rods & EN 1993-1-3 capacity.")
        desc_lbl.setStyleSheet("font-size: 11px; color: #94a3b8;")
        title_vbox.addWidget(title_lbl)
        title_vbox.addWidget(desc_lbl)
        header_layout.addLayout(title_vbox)
        header_layout.addStretch()
        main_layout.addLayout(header_layout)

        # Tab Widget
        tabs = QTabWidget()

        # Tab 1: Purlin Geometry
        t1 = QWidget()
        t1_layout = QVBoxLayout(t1)
        
        grp_purlin = QGroupBox("Cold-Formed Section & Joint Type")
        g1 = QGridLayout(grp_purlin)
        g1.addWidget(QLabel("Purlin Profile:"), 0, 0)
        self.combo_profile = QComboBox()
        for p_name in COLD_FORMED_CATALOG.keys():
            self.combo_profile.addItem(p_name)
        self.combo_profile.setCurrentText("Z200/20")
        self.combo_profile.currentTextChanged.connect(self._on_params_changed)
        g1.addWidget(self.combo_profile, 0, 1)

        self.lbl_prof_dims = QLabel("Depth: 200mm, Flange: 75/70mm, Thk: 2.0mm (Weff = 36.8 cm\u00b3)")
        self.lbl_prof_dims.setStyleSheet("color: #38bdf8; font-size: 11px;")
        g1.addWidget(self.lbl_prof_dims, 1, 0, 1, 2)

        g1.addWidget(QLabel("Joint System:"), 2, 0)
        self.combo_joint = QComboBox()
        self.combo_joint.addItem("Tekla 1: Continuous Overlap (Nested)", PurlinJointType.CONTINUOUS_OVERLAP_1.value)
        self.combo_joint.addItem("Tekla 75: Sleeve Connector Splice", PurlinJointType.SLEEVE_SPLICE_75.value)
        self.combo_joint.addItem("Direct Butt Cleat Connection", PurlinJointType.BUTT_CLEAT.value)
        self.combo_joint.currentIndexChanged.connect(self._on_params_changed)
        g1.addWidget(self.combo_joint, 2, 1)

        g1.addWidget(QLabel("Purlin Span Length:"), 3, 0)
        self.spin_span = QDoubleSpinBox()
        self.spin_span.setRange(2000.0, 15000.0)
        self.spin_span.setValue(6000.0)
        self.spin_span.setSuffix(" mm")
        self.spin_span.valueChanged.connect(self._on_params_changed)
        g1.addWidget(self.spin_span, 3, 1)

        g1.addWidget(QLabel("Overlap Length:"), 4, 0)
        self.spin_overlap = QDoubleSpinBox()
        self.spin_overlap.setRange(300.0, 2500.0)
        self.spin_overlap.setValue(900.0)
        self.spin_overlap.setSuffix(" mm")
        self.spin_overlap.valueChanged.connect(self._on_params_changed)
        g1.addWidget(self.spin_overlap, 4, 1)
        t1_layout.addWidget(grp_purlin)
        t1_layout.addStretch()
        tabs.addTab(t1, "Purlin Geometry")

        # Tab 2: Rafter Cleat & Fasteners
        t2 = QWidget()
        t2_layout = QVBoxLayout(t2)
        
        grp_cleat = QGroupBox("Rafter Support Cleat")
        g2 = QGridLayout(grp_cleat)
        g2.addWidget(QLabel("Cleat Type:"), 0, 0)
        self.combo_cleat = QComboBox()
        self.combo_cleat.addItem("Angle Cleat (L-Shape)", CleatType.ANGLE_CLEAT.value)
        self.combo_cleat.addItem("Plate Cleat (Flat Plate)", CleatType.PLATE_CLEAT.value)
        self.combo_cleat.currentIndexChanged.connect(self._on_params_changed)
        g2.addWidget(self.combo_cleat, 0, 1)

        g2.addWidget(QLabel("Cleat Profile:"), 1, 0)
        self.combo_cleat_prof = QComboBox()
        self.combo_cleat_prof.addItems(["L100x75x8", "L125x75x8", "L150x90x10", "PL8x170", "PL10x180"])
        self.combo_cleat_prof.setCurrentText("L100x75x8")
        g2.addWidget(self.combo_cleat_prof, 1, 1)

        g2.addWidget(QLabel("Cleat Height:"), 2, 0)
        self.spin_cleat_h = QDoubleSpinBox()
        self.spin_cleat_h.setRange(100.0, 350.0)
        self.spin_cleat_h.setValue(170.0)
        self.spin_cleat_h.setSuffix(" mm")
        g2.addWidget(self.spin_cleat_h, 2, 1)
        t2_layout.addWidget(grp_cleat)

        grp_bolts = QGroupBox("Fastener Pattern")
        g3 = QGridLayout(grp_bolts)
        g3.addWidget(QLabel("Bolt Diameter:"), 0, 0)
        self.combo_bolt = QComboBox()
        self.combo_bolt.addItems(["M12 (Grade 8.8)", "M16 (Grade 8.8)"])
        self.combo_bolt.setCurrentText("M12 (Grade 8.8)")
        g3.addWidget(self.combo_bolt, 0, 1)

        g3.addWidget(QLabel("Bolt Rows:"), 1, 0)
        self.spin_bolt_rows = QSpinBox()
        self.spin_bolt_rows.setRange(1, 4)
        self.spin_bolt_rows.setValue(2)
        g3.addWidget(self.spin_bolt_rows, 1, 1)

        g3.addWidget(QLabel("Bolt Vertical Pitch:"), 2, 0)
        self.spin_bolt_pitch = QDoubleSpinBox()
        self.spin_bolt_pitch.setRange(50.0, 150.0)
        self.spin_bolt_pitch.setValue(80.0)
        self.spin_bolt_pitch.setSuffix(" mm")
        g3.addWidget(self.spin_bolt_pitch, 2, 1)
        t2_layout.addWidget(grp_bolts)
        t2_layout.addStretch()
        tabs.addTab(t2, "Cleat & Fasteners")

        # Tab 3: Anti-Sag Rods & Verification
        t3 = QWidget()
        t3_layout = QVBoxLayout(t3)
        
        grp_sag = QGroupBox("Anti-Sag Bridging System")
        g4 = QGridLayout(grp_sag)
        g4.addWidget(QLabel("Anti-Sag Rods:"), 0, 0)
        self.combo_sag = QComboBox()
        self.combo_sag.addItem("None (Single Purlin Span)", 0)
        self.combo_sag.addItem("1 Sag Rod (Midspan Restraint)", 1)
        self.combo_sag.addItem("2 Sag Rods (Third-Point Restraint)", 2)
        self.combo_sag.setCurrentIndex(1)
        self.combo_sag.currentIndexChanged.connect(self._on_params_changed)
        g4.addWidget(self.combo_sag, 0, 1)

        g4.addWidget(QLabel("Sag Rod Diameter:"), 1, 0)
        self.combo_sag_dia = QComboBox()
        self.combo_sag_dia.addItems(["\u00d812 mm (Threaded)", "\u00d816 mm (Threaded)"])
        self.combo_sag_dia.setCurrentText("\u00d812 mm (Threaded)")
        g4.addWidget(self.combo_sag_dia, 1, 1)

        self.chk_strut = QCheckBox("Add Top Flange Bridging Strut")
        self.chk_strut.setChecked(False)
        g4.addWidget(self.chk_strut, 2, 0, 1, 2)
        t3_layout.addWidget(grp_sag)

        grp_cap = QGroupBox("EN 1993-1-3 Moment Capacity Check")
        g5 = QGridLayout(grp_cap)
        g5.addWidget(QLabel("Design UDL Load:"), 0, 0)
        self.spin_load = QDoubleSpinBox()
        self.spin_load.setRange(0.5, 20.0)
        self.spin_load.setSingleStep(0.5)
        self.spin_load.setValue(2.5)
        self.spin_load.setSuffix(" kN/m")
        self.spin_load.valueChanged.connect(self._on_params_changed)
        g5.addWidget(self.spin_load, 0, 1)

        g5.addWidget(QLabel("Bending Moment Utilization:"), 1, 0)
        self.bar_moment = QProgressBar()
        self.bar_moment.setRange(0, 100)
        g5.addWidget(self.bar_moment, 1, 1)

        self.lbl_cap_status = QLabel("STATUS: PASS")
        self.lbl_cap_status.setStyleSheet("font-weight: bold; color: #10b981; font-size: 13px;")
        g5.addWidget(self.lbl_cap_status, 2, 0, 1, 2)
        t3_layout.addWidget(grp_cap)
        t3_layout.addStretch()
        tabs.addTab(t3, "Sag Rods & Capacity")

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
        if not self.purlin_data:
            return
        if "profile_name" in self.purlin_data:
            self.combo_profile.setCurrentText(str(self.purlin_data["profile_name"]))
        if "span_length_mm" in self.purlin_data:
            self.spin_span.setValue(float(self.purlin_data["span_length_mm"]))
        if "overlap_length_mm" in self.purlin_data:
            self.spin_overlap.setValue(float(self.purlin_data["overlap_length_mm"]))
        if "cleat_height_mm" in self.purlin_data:
            self.spin_cleat_h.setValue(float(self.purlin_data["cleat_height_mm"]))
        if "bolt_rows" in self.purlin_data:
            self.spin_bolt_rows.setValue(int(self.purlin_data["bolt_rows"]))

    def _on_params_changed(self):
        prof = get_cold_formed_profile(self.combo_profile.currentText())
        self.lbl_prof_dims.setText(
            f"Depth: {prof.depth_mm:.0f}mm, Flange: {prof.top_flange_mm:.0f}/{prof.bottom_flange_mm:.0f}mm, "
            f"Thk: {prof.thickness_mm:.1f}mm (Weff = {prof.weff_cm3:.1f} cm\u00b3)"
        )
        self._update_capacities()

    def _update_capacities(self):
        spec = self._build_spec()
        res = calculate_purlin_capacity(spec)
        
        pct = min(100, int(res.utilization * 100))
        self.bar_moment.setValue(pct)
        self.bar_moment.setFormat(f"{res.applied_moment_kNm:.2f} kNm / {res.moment_capacity_overlap_kNm:.2f} kNm ({pct}%)")
        
        if res.is_acceptable:
            self.lbl_cap_status.setText("STATUS: PASS (EN 1993-1-3 Compliant)")
            self.lbl_cap_status.setStyleSheet("font-weight: bold; color: #10b981; font-size: 13px;")
        else:
            self.lbl_cap_status.setText("STATUS: OVERSTRESSED (Increase profile or add sag rods)")
            self.lbl_cap_status.setStyleSheet("font-weight: bold; color: #ef4444; font-size: 13px;")

    def _build_spec(self) -> PurlinOverlapSpec:
        joint_val = self.combo_joint.currentData() or PurlinJointType.CONTINUOUS_OVERLAP_1.value
        cleat_val = self.combo_cleat.currentData() or CleatType.ANGLE_CLEAT.value
        bolt_dia = 16.0 if "M16" in self.combo_bolt.currentText() else 12.0
        sag_count = self.combo_sag.currentData() or 1
        sag_dia = 16.0 if "16" in self.combo_sag_dia.currentText() else 12.0

        return PurlinOverlapSpec(
            profile_name=self.combo_profile.currentText(),
            span_length_mm=self.spin_span.value(),
            overlap_length_mm=self.spin_overlap.value(),
            joint_type=PurlinJointType(joint_val),
            cleat_type=CleatType(cleat_val),
            cleat_profile=self.combo_cleat_prof.currentText(),
            cleat_height_mm=self.spin_cleat_h.value(),
            bolt_dia=bolt_dia,
            bolt_rows=self.spin_bolt_rows.value(),
            bolt_pitch_mm=self.spin_bolt_pitch.value(),
            sag_rods_count=sag_count,
            sag_rod_dia=sag_dia,
            has_bridging_strut=self.chk_strut.isChecked(),
            design_load_kn_m=self.spin_load.value()
        )

    def get_data(self) -> Dict[str, Any]:
        spec = self._build_spec()
        res = calculate_purlin_capacity(spec)
        return {
            "profile_name": spec.profile_name,
            "span_length_mm": spec.span_length_mm,
            "overlap_length_mm": spec.overlap_length_mm,
            "joint_type": spec.joint_type.value,
            "cleat_type": spec.cleat_type.value,
            "cleat_profile": spec.cleat_profile,
            "cleat_height_mm": spec.cleat_height_mm,
            "bolt_dia": spec.bolt_dia,
            "bolt_rows": spec.bolt_rows,
            "bolt_pitch_mm": spec.bolt_pitch_mm,
            "sag_rods_count": spec.sag_rods_count,
            "sag_rod_dia": spec.sag_rod_dia,
            "has_bridging_strut": spec.has_bridging_strut,
            "applied_moment_kNm": res.applied_moment_kNm,
            "moment_capacity_overlap_kNm": res.moment_capacity_overlap_kNm,
            "utilization": res.utilization,
            "is_acceptable": res.is_acceptable,
        }

    def _on_apply(self):
        data = self.get_data()
        self.purlin_applied.emit(data)
        self.accept()
