"""
gui/dialogs/weld_prep_dialog.py

Tekla Structures Automated Weld Preparation & Edge Beveling Dialog (AWS D1.1 / EN ISO 9692-1).
Allows structural detailers to configure edge preparations (Single-V, Single-Bevel, Double-V, K-Bevel),
view an interactive 2D cross-section diagram, and calculate weld metal volume and consumable wire mass.
"""

from __future__ import annotations
import os
import math
from typing import Optional, Dict, Any
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel,
    QComboBox, QDoubleSpinBox, QPushButton, QGroupBox,
    QCheckBox, QWidget, QFrame
)
from PySide6.QtCore import Qt, Signal, QRectF, QPointF
from PySide6.QtGui import QPainter, QPen, QBrush, QColor, QFont, QPainterPath

from core.weld_prep import (
    BevelType,
    WeldProcessType,
    JointType,
    JointAccess,
    WeldPrepDefinition,
    calculate_weld_preparation
)


class WeldPrepPreviewWidget(QWidget):
    """Interactive 2D cross-section preview canvas for weld edge preparation."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(320, 200)
        self.prep_def: Optional[WeldPrepDefinition] = None

    def set_weld_prep(self, prep_def: WeldPrepDefinition):
        self.prep_def = prep_def
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        # Background
        painter.fillRect(self.rect(), QColor(15, 23, 42))

        if not self.prep_def:
            return

        w = self.width()
        h = self.height()
        cx = w / 2.0
        cy = h / 2.0

        p = self.prep_def
        scale = 3.5  # px per mm
        thk_px = max(20.0, min(140.0, p.plate_thickness_mm * scale))
        top_y = cy - (thk_px / 2.0)
        bot_y = cy + (thk_px / 2.0)
        gap_px = max(4.0, p.root_gap_mm * scale)
        root_face_px = max(2.0, p.root_face_mm * scale)
        rad_bevel = math.radians(p.bevel_angle_deg)

        # Left plate body
        left_plate = QPainterPath()
        left_plate.moveTo(cx - 120, top_y)
        if p.bevel_type == BevelType.SINGLE_V:
            bev_dx = (thk_px - root_face_px) * math.tan(rad_bevel)
            left_plate.lineTo(cx - (gap_px / 2.0) - bev_dx, top_y)
            left_plate.lineTo(cx - (gap_px / 2.0), bot_y - root_face_px)
            left_plate.lineTo(cx - (gap_px / 2.0), bot_y)
        elif p.bevel_type == BevelType.DOUBLE_V:
            h_half = (thk_px - root_face_px) / 2.0
            bev_dx = h_half * math.tan(rad_bevel)
            left_plate.lineTo(cx - (gap_px / 2.0) - bev_dx, top_y)
            left_plate.lineTo(cx - (gap_px / 2.0), cy - (root_face_px / 2.0))
            left_plate.lineTo(cx - (gap_px / 2.0), cy + (root_face_px / 2.0))
            left_plate.lineTo(cx - (gap_px / 2.0) - bev_dx, bot_y)
        elif p.bevel_type == BevelType.SQUARE_BUTT:
            left_plate.lineTo(cx - (gap_px / 2.0), top_y)
            left_plate.lineTo(cx - (gap_px / 2.0), bot_y)
        else:
            # Single bevel / bevel
            bev_dx = (thk_px - root_face_px) * math.tan(rad_bevel)
            left_plate.lineTo(cx - (gap_px / 2.0) - bev_dx, top_y)
            left_plate.lineTo(cx - (gap_px / 2.0), bot_y - root_face_px)
            left_plate.lineTo(cx - (gap_px / 2.0), bot_y)

        left_plate.lineTo(cx - 120, bot_y)
        left_plate.closeSubpath()

        # Right plate body (straight for single-bevel, mirrored for V)
        right_plate = QPainterPath()
        right_plate.moveTo(cx + 120, top_y)
        if p.bevel_type == BevelType.SINGLE_V:
            bev_dx = (thk_px - root_face_px) * math.tan(rad_bevel)
            right_plate.lineTo(cx + (gap_px / 2.0) + bev_dx, top_y)
            right_plate.lineTo(cx + (gap_px / 2.0), bot_y - root_face_px)
            right_plate.lineTo(cx + (gap_px / 2.0), bot_y)
        elif p.bevel_type == BevelType.DOUBLE_V:
            h_half = (thk_px - root_face_px) / 2.0
            bev_dx = h_half * math.tan(rad_bevel)
            right_plate.lineTo(cx + (gap_px / 2.0) + bev_dx, top_y)
            right_plate.lineTo(cx + (gap_px / 2.0), cy - (root_face_px / 2.0))
            right_plate.lineTo(cx + (gap_px / 2.0), cy + (root_face_px / 2.0))
            right_plate.lineTo(cx + (gap_px / 2.0) + bev_dx, bot_y)
        elif p.bevel_type == BevelType.SQUARE_BUTT:
            right_plate.lineTo(cx + (gap_px / 2.0), top_y)
            right_plate.lineTo(cx + (gap_px / 2.0), bot_y)
        else:
            # Straight root backing side
            right_plate.lineTo(cx + (gap_px / 2.0), top_y)
            right_plate.lineTo(cx + (gap_px / 2.0), bot_y)

        right_plate.lineTo(cx + 120, bot_y)
        right_plate.closeSubpath()

        # Fill plates
        plate_pen = QPen(QColor(100, 116, 139), 1.5)
        plate_brush = QBrush(QColor(30, 41, 59))
        painter.setPen(plate_pen)
        painter.setBrush(plate_brush)
        painter.drawPath(left_plate)
        painter.drawPath(right_plate)

        # Draw Weld Metal Zone in Gold Hatching
        weld_zone = QPainterPath()
        if p.bevel_type == BevelType.SINGLE_V:
            bev_dx = (thk_px - root_face_px) * math.tan(rad_bevel)
            weld_zone.moveTo(cx - (gap_px / 2.0) - bev_dx, top_y)
            weld_zone.lineTo(cx + (gap_px / 2.0) + bev_dx, top_y)
            weld_zone.lineTo(cx + (gap_px / 2.0), bot_y - root_face_px)
            weld_zone.lineTo(cx + (gap_px / 2.0), bot_y)
            weld_zone.lineTo(cx - (gap_px / 2.0), bot_y)
            weld_zone.lineTo(cx - (gap_px / 2.0), bot_y - root_face_px)
            weld_zone.closeSubpath()
        elif p.bevel_type == BevelType.SQUARE_BUTT:
            weld_zone.addRect(cx - (gap_px / 2.0), top_y, gap_px, thk_px)
        else:
            bev_dx = (thk_px - root_face_px) * math.tan(rad_bevel)
            weld_zone.moveTo(cx - (gap_px / 2.0) - bev_dx, top_y)
            weld_zone.lineTo(cx + (gap_px / 2.0), top_y)
            weld_zone.lineTo(cx + (gap_px / 2.0), bot_y)
            weld_zone.lineTo(cx - (gap_px / 2.0), bot_y)
            weld_zone.lineTo(cx - (gap_px / 2.0), bot_y - root_face_px)
            weld_zone.closeSubpath()

        weld_pen = QPen(QColor(245, 158, 11), 1.5, Qt.DashLine)
        weld_brush = QBrush(QColor(245, 158, 11, 80))
        painter.setPen(weld_pen)
        painter.setBrush(weld_brush)
        painter.drawPath(weld_zone)

        # Backing Bar if enabled
        if p.has_backing_bar:
            bar_w = 40.0
            bar_h = 10.0
            painter.setPen(QPen(QColor(56, 189, 248), 1.5))
            painter.setBrush(QBrush(QColor(2, 132, 199, 120)))
            painter.drawRect(cx - (bar_w / 2.0), bot_y, bar_w, bar_h)

        # Dimension text tags
        painter.setPen(QColor(241, 245, 249))
        painter.setFont(QFont("Arial", 9, QFont.Bold))
        painter.drawText(int(cx - 105), int(top_y - 8), f"t = {p.plate_thickness_mm:.0f}mm")
        painter.drawText(int(cx - 20), int(top_y - 8), f"Angle {p.included_angle_deg:.0f}\u00b0")
        painter.drawText(int(cx - 15), int(bot_y + 18), f"Gap {p.root_gap_mm:.1f}")


class WeldPrepDialog(QDialog):
    """Tekla Structures Weld Preparation & Edge Beveling Properties Dialog."""

    weld_prep_applied = Signal(dict)

    def __init__(self, prep_data: Optional[Dict[str, Any]] = None, parent=None):
        super().__init__(parent)
        self.prep_data = prep_data or {}
        self.setWindowTitle("Automated Weld Preparation & Edge Bevel (AWS D1.1 / ISO 9692) -- Tekla Parity")
        self.resize(600, 580)

        self._setup_dark_theme()
        self._init_ui()
        self._populate_fields()
        self._update_preview()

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
            QCheckBox {
                color: #cbd5e1;
                font-size: 12px;
                spacing: 8px;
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
        icon_lbl = QLabel("[MEASURE]")
        icon_lbl.setStyleSheet("font-size: 24px;")
        header_layout.addWidget(icon_lbl)
        
        title_vbox = QVBoxLayout()
        title_lbl = QLabel("Automated Weld Preparation & Edge Beveling")
        title_lbl.setStyleSheet("font-size: 15px; font-weight: bold; color: #f8fafc;")
        desc_lbl = QLabel("AWS D1.1 / EN ISO 9692-1 bevel geometry, groove volume, and electrode consumable mass.")
        desc_lbl.setStyleSheet("font-size: 11px; color: #94a3b8;")
        title_vbox.addWidget(title_lbl)
        title_vbox.addWidget(desc_lbl)
        header_layout.addLayout(title_vbox)
        header_layout.addStretch()
        main_layout.addLayout(header_layout)

        # 2D Cross-section preview widget
        self.preview_widget = WeldPrepPreviewWidget()
        main_layout.addWidget(self.preview_widget)

        # Bevel Settings Group
        grp_geom = QGroupBox("Bevel Geometry & Joint Specifications")
        g1 = QGridLayout(grp_geom)

        g1.addWidget(QLabel("Joint Type:"), 0, 0)
        self.combo_joint = QComboBox()
        self.combo_joint.addItem("Butt Joint (Inline Plates)", JointType.BUTT_JOINT.value)
        self.combo_joint.addItem("T-Joint (Perpendicular Flange/Web)", JointType.T_JOINT.value)
        self.combo_joint.addItem("Corner Joint (Box Corner)", JointType.CORNER_JOINT.value)
        self.combo_joint.currentIndexChanged.connect(self._update_preview)
        g1.addWidget(self.combo_joint, 0, 1)

        g1.addWidget(QLabel("Bevel Preparation:"), 0, 2)
        self.combo_bevel = QComboBox()
        self.combo_bevel.addItem("Auto-Select (AWS Table 3.4)", "AUTO")
        self.combo_bevel.addItem("Single-V Groove (60\u00b0 Included)", BevelType.SINGLE_V.value)
        self.combo_bevel.addItem("Single-Bevel Groove (45\u00b0)", BevelType.SINGLE_BEVEL.value)
        self.combo_bevel.addItem("Double-V / X Groove (60\u00b0)", BevelType.DOUBLE_V.value)
        self.combo_bevel.addItem("Double-Bevel / K Groove (45\u00b0)", BevelType.DOUBLE_BEVEL.value)
        self.combo_bevel.addItem("Square Butt (I-Groove)", BevelType.SQUARE_BUTT.value)
        self.combo_bevel.currentIndexChanged.connect(self._update_preview)
        g1.addWidget(self.combo_bevel, 0, 3)

        g1.addWidget(QLabel("Plate Thickness (t):"), 1, 0)
        self.spin_thk = QDoubleSpinBox()
        self.spin_thk.setRange(2.0, 100.0)
        self.spin_thk.setValue(20.0)
        self.spin_thk.setSuffix(" mm")
        self.spin_thk.valueChanged.connect(self._update_preview)
        g1.addWidget(self.spin_thk, 1, 1)

        g1.addWidget(QLabel("Joint Access:"), 1, 2)
        self.combo_access = QComboBox()
        self.combo_access.addItem("Single-Sided Access", JointAccess.SINGLE_SIDED.value)
        self.combo_access.addItem("Double-Sided Access", JointAccess.DOUBLE_SIDED.value)
        self.combo_access.currentIndexChanged.connect(self._update_preview)
        g1.addWidget(self.combo_access, 1, 3)

        g1.addWidget(QLabel("Welding Process:"), 2, 0)
        self.combo_process = QComboBox()
        self.combo_process.addItem("FCAW (Flux-Cored Arc, Eff 85%)", WeldProcessType.FCAW.value)
        self.combo_process.addItem("SMAW (Stick Electrode, Eff 65%)", WeldProcessType.SMAW.value)
        self.combo_process.addItem("GMAW (MIG/MAG Solid Wire, Eff 92%)", WeldProcessType.GMAW.value)
        self.combo_process.addItem("SAW (Submerged Arc, Eff 98%)", WeldProcessType.SAW.value)
        self.combo_process.currentIndexChanged.connect(self._update_preview)
        g1.addWidget(self.combo_process, 2, 1)

        self.chk_backing = QCheckBox("Add Steel Backing Bar (PL6x25)")
        self.chk_backing.toggled.connect(self._update_preview)
        g1.addWidget(self.chk_backing, 2, 2, 1, 2)
        main_layout.addWidget(grp_geom)

        # Consumable and Volume Estimation Group
        grp_res = QGroupBox("Groove Volumetrics & Consumable Mass")
        g2 = QGridLayout(grp_res)

        g2.addWidget(QLabel("Groove Area:"), 0, 0)
        self.lbl_area = QLabel("0.0 mm\u00b2")
        self.lbl_area.setStyleSheet("color: #38bdf8; font-weight: bold;")
        g2.addWidget(self.lbl_area, 0, 1)

        g2.addWidget(QLabel("Weld Metal Volume (L=500mm):"), 0, 2)
        self.lbl_vol = QLabel("0.0 cm\u00b3")
        self.lbl_vol.setStyleSheet("color: #38bdf8; font-weight: bold;")
        g2.addWidget(self.lbl_vol, 0, 3)

        g2.addWidget(QLabel("Required Wire Mass:"), 1, 0)
        self.lbl_wire = QLabel("0.00 kg")
        self.lbl_wire.setStyleSheet("color: #10b981; font-weight: bold; font-size: 13px;")
        g2.addWidget(self.lbl_wire, 1, 1)

        g2.addWidget(QLabel("Groove Geometry:"), 1, 2)
        self.lbl_geom_summary = QLabel("Angle 60\u00b0, Root Face 2mm, Gap 2.5mm")
        self.lbl_geom_summary.setStyleSheet("color: #f1f5f9; font-size: 11px;")
        g2.addWidget(self.lbl_geom_summary, 1, 3)
        main_layout.addWidget(grp_res)

        main_layout.addStretch()

        # Action Buttons
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        
        self.btn_cancel = QPushButton("Cancel")
        self.btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(self.btn_cancel)

        self.btn_apply = QPushButton("Apply Bevel to Edge")
        self.btn_apply.setObjectName("btn_apply")
        self.btn_apply.clicked.connect(self._on_apply)
        btn_layout.addWidget(self.btn_apply)

        main_layout.addLayout(btn_layout)

    def _populate_fields(self):
        if not self.prep_data:
            return
        if "plate_thickness_mm" in self.prep_data:
            self.spin_thk.setValue(float(self.prep_data["plate_thickness_mm"]))
        if "has_backing_bar" in self.prep_data:
            self.chk_backing.setChecked(bool(self.prep_data["has_backing_bar"]))

    def _update_preview(self):
        prep_def = self._build_prep_def()
        self.preview_widget.set_weld_prep(prep_def)
        
        self.lbl_area.setText(f"{prep_def.groove_area_mm2:.1f} mm\u00b2")
        self.lbl_vol.setText(f"{prep_def.weld_metal_volume_cm3:.1f} cm\u00b3")
        self.lbl_wire.setText(f"{prep_def.weld_wire_mass_kg:.2f} kg")
        self.lbl_geom_summary.setText(
            f"Type: {prep_def.bevel_type.value}, Angle: {prep_def.included_angle_deg:.0f}\u00b0, "
            f"Root: {prep_def.root_face_mm:.1f}mm, Gap: {prep_def.root_gap_mm:.1f}mm"
        )

    def _build_prep_def(self) -> WeldPrepDefinition:
        jt_val = self.combo_joint.currentData() or JointType.BUTT_JOINT.value
        bev_val = self.combo_bevel.currentData()
        bev_override = BevelType(bev_val) if bev_val and bev_val != "AUTO" else None
        acc_val = self.combo_access.currentData() or JointAccess.SINGLE_SIDED.value
        proc_val = self.combo_process.currentData() or WeldProcessType.FCAW.value

        p_def = calculate_weld_preparation(
            plate_thickness_mm=self.spin_thk.value(),
            joint_type=JointType(jt_val),
            access=JointAccess(acc_val),
            process=WeldProcessType(proc_val),
            prep_length_mm=500.0,
            bevel_override=bev_override
        )
        p_def.has_backing_bar = self.chk_backing.isChecked()
        return p_def

    def get_data(self) -> Dict[str, Any]:
        p = self._build_prep_def()
        return p.to_dict()

    def _on_apply(self):
        data = self.get_data()
        self.weld_prep_applied.emit(data)
        self.accept()
