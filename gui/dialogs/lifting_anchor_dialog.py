"""
lifting_anchor_dialog.py

Tekla Structures Component 80 Precast Concrete Lifting Anchors & Rigging Clutches Dialog.
Calculates lifting forces, sling angles, dynamic suction factors, concrete cone breakout,
and generates spherical head anchors, recess formers, and hairpin rebar.
"""

import os
import math
from typing import Optional, List, Dict, Any
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QComboBox,
    QDoubleSpinBox, QSpinBox, QCheckBox, QGroupBox, QWidget, QFileDialog,
    QMessageBox, QSplitter
)
from PySide6.QtCore import Qt, QPointF, QRectF, Signal
from PySide6.QtGui import (
    QPainter, QPen, QBrush, QColor, QFont, QPolygonF
)

from core.connections import LiftingAnchor80Connection


class LiftingAnchorPreviewWidget(QWidget):
    """2D CAD canvas rendering the precast concrete element with lifting anchors and rigging sling."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setMinimumSize(560, 260)
        self.connection: Optional[LiftingAnchor80Connection] = None

    def set_connection(self, conn: LiftingAnchor80Connection) -> None:
        self.connection = conn
        self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Background
        painter.fillRect(self.rect(), QColor("#0f172a"))

        if not self.connection:
            return

        w = self.width()
        h = self.height()
        mid_x = w * 0.52

        # --- 1. Left View: Rigging Side Elevation (Crane Hook & Slings) ---
        painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(15, 20, "RIGGING ELEVATION (CRANE HOOK & SLINGS)")

        pad_x = 25.0
        avail_w_e = mid_x - 2 * pad_x
        scale_e = avail_w_e / max(1.0, self.connection.element_length_mm)

        elem_w_px = self.connection.element_length_mm * scale_e
        elem_h_px = min(40.0, max(15.0, self.connection.element_height_mm * scale_e * 2.0))
        elem_y = h * 0.68

        # Draw Concrete Element in Elevation (Gray)
        painter.setPen(QPen(QColor("#64748b"), 1.5))
        painter.setBrush(QBrush(QColor("#334155")))
        rect_elem = QRectF(pad_x, elem_y, elem_w_px, elem_h_px)
        painter.drawRect(rect_elem)

        # Draw Crane Hook at Top Center
        hook_cx = pad_x + elem_w_px / 2.0
        hook_cy = 40.0
        painter.setPen(QPen(QColor("#f59e0b"), 3.0))
        painter.setBrush(QBrush(QColor("#f59e0b")))
        painter.drawEllipse(QPointF(hook_cx, hook_cy), 7.0, 7.0)

        # Draw Sling Chains from Hook to Anchors
        rig = self.connection.rigging_analysis
        for anc in self.connection.anchors:
            # Map 3D x coordinate to elevation x
            ax_px = pad_x + elem_w_px / 2.0 + anc["x"] * scale_e
            ay_px = elem_y

            # Sling line
            painter.setPen(QPen(QColor("#fbbf24"), 1.5, Qt.PenStyle.DashLine))
            painter.drawLine(QPointF(hook_cx, hook_cy), QPointF(ax_px, ay_px))

            # Anchor insert inside concrete (downwards)
            anc_len_px = min(elem_h_px - 4.0, anc["length"] * scale_e * 2.5)
            painter.setPen(QPen(QColor("#38bdf8"), 2.5))
            painter.drawLine(QPointF(ax_px, ay_px), QPointF(ax_px, ay_px + anc_len_px))

            # Spherical head / void former dot
            painter.setBrush(QBrush(QColor("#38bdf8")))
            painter.drawEllipse(QPointF(ax_px, ay_px), 4.0, 4.0)

        # Sling angle text
        painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        painter.setPen(QColor("#fbbf24"))
        painter.drawText(int(hook_cx + 12), int(hook_cy + 25), f"\u03b2 = {self.connection.sling_angle_deg:.0f}\u00b0")

        # --- 2. Right View: Top Surface Plan View (Anchor Placement) ---
        painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(int(mid_x + 15), 20, f"TOP PLAN VIEW ({self.connection.num_anchors} ANCHORS)")

        avail_w_p = w - mid_x - 30.0
        avail_h_p = h - 60.0
        scale_p = min(avail_w_p / max(1.0, self.connection.element_length_mm),
                      avail_h_p / max(1.0, self.connection.element_width_mm)) * 0.85

        plan_cx = mid_x + avail_w_p / 2.0 + 10.0
        plan_cy = 30.0 + avail_h_p / 2.0

        p_len_px = self.connection.element_length_mm * scale_p
        p_wid_px = self.connection.element_width_mm * scale_p

        # Draw concrete outline in plan
        painter.setPen(QPen(QColor("#475569"), 1.5))
        painter.setBrush(QBrush(QColor("#1e293b")))
        rect_plan = QRectF(plan_cx - p_len_px / 2.0, plan_cy - p_wid_px / 2.0, p_len_px, p_wid_px)
        painter.drawRect(rect_plan)

        # Draw Anchors and Recess Formers in plan
        for anc in self.connection.anchors:
            px = plan_cx + anc["x"] * scale_p
            py = plan_cy + anc["y"] * scale_p

            # Recess former outer ring
            painter.setPen(QPen(QColor("#f59e0b"), 1.5))
            painter.setBrush(QBrush(QColor(245, 158, 11, 40)))
            painter.drawEllipse(QPointF(px, py), 9.0, 9.0)

            # Anchor spherical head / socket center
            painter.setPen(QPen(QColor("#38bdf8"), 1.5))
            painter.setBrush(QBrush(QColor("#38bdf8")))
            painter.drawEllipse(QPointF(px, py), 3.5, 3.5)

            # Hairpin rebar legs (dashed rose lines)
            if self.connection.has_hairpin_reinforcement:
                painter.setPen(QPen(QColor("#f43f5e"), 1.0, Qt.PenStyle.DashLine))
                painter.drawLine(QPointF(px - 14, py - 6), QPointF(px + 14, py - 6))
                painter.drawLine(QPointF(px - 14, py + 6), QPointF(px + 14, py + 6))


class LiftingAnchorDialog(QDialog):
    """Tekla Structures Dialog for Component 80 Precast Lifting Anchors & Rigging Clutches."""

    anchor_applied = Signal(dict)
    anchors_applied = Signal(object)

    def __init__(
        self,
        connection: Optional[LiftingAnchor80Connection] = None,
        anchor_data: Optional[Dict[str, Any]] = None,
        parent: Optional[QWidget] = None
    ):
        super().__init__(parent)
        self.setWindowTitle("Precast Concrete Lifting Anchors (Component 80)")
        self.resize(840, 600)
        self.setStyleSheet("""
            QDialog {
                background-color: #0f172a;
                color: #f8fafc;
                font-family: 'Segoe UI', sans-serif;
            }
            QGroupBox {
                border: 1px solid #334155;
                border-radius: 6px;
                margin-top: 8px;
                padding-top: 12px;
                font-weight: bold;
                color: #38bdf8;
            }
            QLabel {
                color: #cbd5e1;
                font-size: 11px;
            }
            QDoubleSpinBox, QSpinBox, QComboBox {
                background-color: #1e293b;
                color: #ffffff;
                border: 1px solid #475569;
                border-radius: 4px;
                padding: 4px;
                font-size: 11px;
            }
            QPushButton {
                background-color: #0284c7;
                color: #ffffff;
                border: none;
                border-radius: 4px;
                padding: 6px 14px;
                font-weight: bold;
                font-size: 11px;
            }
            QPushButton:hover {
                background-color: #0369a1;
            }
        """)

        self.anchor_data = anchor_data or {}
        self.connection: Optional[LiftingAnchor80Connection] = connection

        self._setup_ui()
        if self.connection:
            self._sync_from_connection()
        self._recalculate()

    def _setup_ui(self) -> None:
        main_layout = QVBoxLayout(self)

        # 2D CAD Preview Canvas
        self.preview_canvas = LiftingAnchorPreviewWidget(self)
        self.preview_widget = self.preview_canvas
        main_layout.addWidget(self.preview_canvas)

        # Controls Layout
        ctrl_layout = QHBoxLayout()

        # --- Group 1: Anchor Specification ---
        grp_anc = QGroupBox("Lifting Anchor Insert", self)
        lay_anc = QVBoxLayout(grp_anc)

        h_type = QHBoxLayout()
        h_type.addWidget(QLabel("Type:"))
        self.combo_type = QComboBox(self)
        self.combo_type.addItems(["SPHERICAL_HEAD (Deha / Frimeda)", "SPREAD_ANCHOR (Flat Plate)", "THREADED_SOCKET (Ferrule)"])
        self.combo_type.currentIndexChanged.connect(self._recalculate)
        h_type.addWidget(self.combo_type)
        lay_anc.addLayout(h_type)

        h_cls = QHBoxLayout()
        h_cls.addWidget(QLabel("Load Class:"))
        self.combo_class = QComboBox(self)
        self.combo_class.addItems(["1.3 Tonnes", "2.5 Tonnes", "5.0 Tonnes", "7.5 Tonnes", "10.0 Tonnes", "15.0 Tonnes"])
        self.combo_class.setCurrentText("2.5 Tonnes")
        self.combo_class.currentIndexChanged.connect(self._recalculate)
        h_cls.addWidget(self.combo_class)
        lay_anc.addLayout(h_cls)

        h_len = QHBoxLayout()
        h_len.addWidget(QLabel("Anchor Length (mm):"))
        self.spin_len = QDoubleSpinBox(self)
        self.spin_len.setRange(80.0, 500.0)
        self.spin_len.setValue(170.0)
        self.spin_len.valueChanged.connect(self._recalculate)
        h_len.addWidget(self.spin_len)
        lay_anc.addLayout(h_len)

        h_num = QHBoxLayout()
        h_num.addWidget(QLabel("Number of Anchors:"))
        self.spin_num = QSpinBox(self)
        self.spin_num.setRange(2, 8)
        self.spin_num.setValue(4)
        self.spin_num.valueChanged.connect(self._recalculate)
        h_num.addWidget(self.spin_num)
        lay_anc.addLayout(h_num)

        ctrl_layout.addWidget(grp_anc)

        # --- Group 2: Precast Element Geometry ---
        grp_elem = QGroupBox("Precast Concrete Element", self)
        lay_elem = QVBoxLayout(grp_elem)

        h_wt = QHBoxLayout()
        h_wt.addWidget(QLabel("Weight (Tonnes):"))
        self.spin_wt = QDoubleSpinBox(self)
        self.spin_wt.setRange(0.5, 60.0)
        self.spin_wt.setValue(6.0)
        self.spin_wt.valueChanged.connect(self._recalculate)
        h_wt.addWidget(self.spin_wt)
        lay_elem.addLayout(h_wt)

        h_dims = QHBoxLayout()
        h_dims.addWidget(QLabel("L:"))
        self.spin_l = QDoubleSpinBox(self)
        self.spin_l.setRange(1000.0, 24000.0)
        self.spin_l.setValue(6000.0)
        self.spin_l.valueChanged.connect(self._recalculate)
        h_dims.addWidget(self.spin_l)

        h_dims.addWidget(QLabel("W:"))
        self.spin_w = QDoubleSpinBox(self)
        self.spin_w.setRange(200.0, 4000.0)
        self.spin_w.setValue(1200.0)
        self.spin_w.valueChanged.connect(self._recalculate)
        h_dims.addWidget(self.spin_w)

        h_dims.addWidget(QLabel("H:"))
        self.spin_h = QDoubleSpinBox(self)
        self.spin_h.setRange(100.0, 2000.0)
        self.spin_h.setValue(300.0)
        self.spin_h.valueChanged.connect(self._recalculate)
        h_dims.addWidget(self.spin_h)
        lay_elem.addLayout(h_dims)

        h_fck = QHBoxLayout()
        h_fck.addWidget(QLabel("fck (MPa):"))
        self.spin_fck = QDoubleSpinBox(self)
        self.spin_fck.setRange(15.0, 80.0)
        self.spin_fck.setValue(35.0)
        self.spin_fck.valueChanged.connect(self._recalculate)
        h_fck.addWidget(self.spin_fck)
        lay_elem.addLayout(h_fck)

        ctrl_layout.addWidget(grp_elem)

        # --- Group 3: Rigging & Safety Factors ---
        grp_rig = QGroupBox("Rigging & Suction (CEN/TR 15728)", self)
        lay_rig = QVBoxLayout(grp_rig)

        h_ang = QHBoxLayout()
        h_ang.addWidget(QLabel("Sling Angle \u03b2 (\u00b0):"))
        self.spin_ang = QDoubleSpinBox(self)
        self.spin_ang.setRange(0.0, 60.0)
        self.spin_ang.setValue(30.0)
        self.spin_ang.valueChanged.connect(self._recalculate)
        self.spin_angle = self.spin_ang
        h_ang.addWidget(self.spin_ang)
        lay_rig.addLayout(h_ang)

        h_dyn = QHBoxLayout()
        h_dyn.addWidget(QLabel("Dynamic Factor:"))
        self.spin_dyn = QDoubleSpinBox(self)
        self.spin_dyn.setRange(1.1, 2.0)
        self.spin_dyn.setValue(1.3)
        self.spin_dyn.setSingleStep(0.1)
        self.spin_dyn.valueChanged.connect(self._recalculate)
        h_dyn.addWidget(self.spin_dyn)
        lay_rig.addLayout(h_dyn)

        self.chk_recess = QCheckBox("Rubber Void Recess Former", self)
        self.chk_recess.setChecked(True)
        self.chk_recess.stateChanged.connect(self._recalculate)
        lay_rig.addWidget(self.chk_recess)

        self.chk_hairpin = QCheckBox("Hairpin Rebar Reinforcement", self)
        self.chk_hairpin.setChecked(True)
        self.chk_hairpin.stateChanged.connect(self._recalculate)
        lay_rig.addWidget(self.chk_hairpin)

        ctrl_layout.addWidget(grp_rig)
        main_layout.addLayout(ctrl_layout)

        # Safety Factor Status Banner
        self.lbl_sf_badge = QLabel("RIGGING STATUS: SAFE (SF = 2.85)", self)
        self.lbl_sf_badge.setStyleSheet("""
            background-color: #065f46;
            color: #34d399;
            font-weight: bold;
            font-size: 12px;
            padding: 8px;
            border-radius: 4px;
        """)
        main_layout.addWidget(self.lbl_sf_badge)

        # Bottom Action Bar
        bar = QHBoxLayout()
        self.lbl_force = QLabel("Anchor Pull: 0 kN | Resistance: 0 kN", self)
        self.lbl_force.setStyleSheet("color: #38bdf8; font-weight: bold;")
        bar.addWidget(self.lbl_force)
        bar.addStretch()

        btn_cancel = QPushButton("Close", self)
        btn_cancel.setStyleSheet("background-color: #475569;")
        btn_cancel.clicked.connect(self.reject)
        bar.addWidget(btn_cancel)

        btn_apply = QPushButton("Apply Lifting Anchors", self)
        btn_apply.clicked.connect(self._on_apply)
        bar.addWidget(btn_apply)

        main_layout.addLayout(bar)

    def _sync_from_connection(self) -> None:
        if self.connection:
            if hasattr(self, 'spin_l') and hasattr(self.connection, "element_length_mm"):
                self.spin_l.setValue(self.connection.element_length_mm)
            if hasattr(self, 'spin_w') and hasattr(self.connection, "element_width_mm"):
                self.spin_w.setValue(self.connection.element_width_mm)
            if hasattr(self, 'spin_h') and hasattr(self.connection, "element_height_mm"):
                self.spin_h.setValue(self.connection.element_height_mm)
            if hasattr(self, 'spin_wt') and hasattr(self.connection, "element_weight_ton"):
                self.spin_wt.setValue(self.connection.element_weight_ton)
            if hasattr(self, 'spin_num') and hasattr(self.connection, "num_anchors"):
                self.spin_num.setValue(self.connection.num_anchors)
            if hasattr(self, 'spin_ang') and hasattr(self.connection, "sling_angle_deg"):
                self.spin_ang.setValue(self.connection.sling_angle_deg)
            if hasattr(self, 'spin_dyn') and hasattr(self.connection, "dynamic_factor"):
                self.spin_dyn.setValue(self.connection.dynamic_factor)
            if hasattr(self, 'spin_fck') and hasattr(self.connection, "concrete_strength_fck"):
                self.spin_fck.setValue(self.connection.concrete_strength_fck)
            if hasattr(self, 'spin_len') and hasattr(self.connection, "anchor_length_mm"):
                self.spin_len.setValue(self.connection.anchor_length_mm)

    def _recalculate(self) -> None:
        cls_str = self.combo_class.currentText().split()[0]
        load_cls = float(cls_str)
        anc_type = "SPHERICAL_HEAD" if "SPHERICAL" in self.combo_type.currentText() else (
            "SPREAD_ANCHOR" if "SPREAD" in self.combo_type.currentText() else "THREADED_SOCKET"
        )

        prev_id = self.connection.element_id if self.connection and hasattr(self.connection, "element_id") else "ELEMENT_1"
        prev_type = self.connection.element_type if self.connection and hasattr(self.connection, "element_type") else "BEAM"

        self.connection = LiftingAnchor80Connection(
            element_id=prev_id,
            element_type=prev_type,
            anchor_type=anc_type,
            load_class_ton=load_cls,
            anchor_length_mm=self.spin_len.value(),
            num_anchors=self.spin_num.value(),
            element_weight_ton=self.spin_wt.value(),
            element_length_mm=self.spin_l.value(),
            element_width_mm=self.spin_w.value(),
            element_height_mm=self.spin_h.value(),
            sling_angle_deg=self.spin_ang.value(),
            dynamic_factor=self.spin_dyn.value(),
            formwork_suction_kpa=1.5,
            concrete_strength_fck=self.spin_fck.value(),
            has_recess_former=self.chk_recess.isChecked(),
            has_hairpin_reinforcement=self.chk_hairpin.isChecked(),
            edge_distance_mm=150.0
        )

        self.preview_canvas.set_connection(self.connection)

        rig = self.connection.rigging_analysis
        self.lbl_force.setText(
            f"Anchor Pull: {rig['anchor_pull_kn']:.1f} kN | "
            f"Steel Cap: {rig['steel_capacity_kn']:.1f} kN | "
            f"Cone Breakout: {rig['cone_breakout_kn']:.1f} kN"
        )

        if rig["is_safe"]:
            self.lbl_sf_badge.setText(f"CEN/TR 15728 STATUS: SAFE (Safety Factor = {rig['safety_factor']:.2f} >= 2.0)")
            self.lbl_sf_badge.setStyleSheet("""
                background-color: #065f46;
                color: #34d399;
                font-weight: bold;
                font-size: 12px;
                padding: 8px;
                border-radius: 4px;
            """)
        else:
            self.lbl_sf_badge.setText(f"CEN/TR 15728 STATUS: UNSAFE (Safety Factor = {rig['safety_factor']:.2f} < 2.0)")
            self.lbl_sf_badge.setStyleSheet("""
                background-color: #991b1b;
                color: #f87171;
                font-weight: bold;
                font-size: 12px;
                padding: 8px;
                border-radius: 4px;
            """)

    def _on_apply(self) -> None:
        if self.connection:
            self.anchors_applied.emit(self.connection)
            self.anchor_applied.emit({
                "macro": 80,
                "anchors": self.connection.anchors,
                "recess_formers": self.connection.recess_formers,
                "hairpins": self.connection.hairpins,
                "rigging": self.connection.rigging_analysis
            })
        self.accept()
