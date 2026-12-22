"""
anchor_channel_dialog.py

Tekla Structures Component 126 Cast-In Anchor Channels & T-Head Bolts Dialog (Halfen HTA / HZA).
Calculates EN 1992-4 Annex G resistance (channel lips, stud tension, concrete cone breakout, edge blowout),
and provides live 2D CAD cross-section and elevation preview.
"""

import os
import math
from typing import Optional, List, Dict, Any
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QComboBox,
    QDoubleSpinBox, QSpinBox, QGroupBox, QWidget
)
from PySide6.QtCore import Qt, QPointF, QRectF, Signal
from PySide6.QtGui import (
    QPainter, QPen, QBrush, QColor, QFont, QPolygonF
)

from core.connections import AnchorChannel126Connection


class AnchorChannelPreviewWidget(QWidget):
    """2D CAD canvas rendering the cast-in anchor channel in elevation and cross-section."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setMinimumSize(580, 260)
        self.connection: Optional[AnchorChannel126Connection] = None

    def set_connection(self, conn: AnchorChannel126Connection) -> None:
        self.connection = conn
        self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Dark CAD canvas background
        painter.fillRect(self.rect(), QColor("#0f172a"))

        if not self.connection:
            return

        w = self.width()
        h = self.height()
        mid_x = w * 0.60
        p_dim = self.connection.channel_profile_dims

        # --- 1. Left View: Longitudinal Elevation (Channel, Studs & T-Bolts) ---
        painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(15, 20, f"ELEVATION VIEW: {self.connection.channel_profile} (L = {self.connection.channel_length_mm:.0f} mm)")

        pad_x = 25.0
        avail_w_e = mid_x - 2 * pad_x
        scale_e = avail_w_e / max(100.0, self.connection.channel_length_mm)

        chan_w_px = self.connection.channel_length_mm * scale_e
        chan_h_px = max(14.0, p_dim["height"] * 1.5)
        chan_y = h * 0.42

        # Draw Concrete Surrounding Surface (Light gray hatching / boundary)
        painter.setPen(QPen(QColor("#334155"), 1.0, Qt.PenStyle.DashLine))
        painter.setBrush(QBrush(QColor("#1e293b")))
        rect_conc = QRectF(pad_x - 10.0, chan_y, chan_w_px + 20.0, h * 0.50)
        painter.drawRect(rect_conc)

        # Draw Channel Body (Cold-formed steel profile)
        painter.setPen(QPen(QColor("#0284c7"), 2.0))
        painter.setBrush(QBrush(QColor("#0369a1")))
        rect_chan = QRectF(pad_x, chan_y, chan_w_px, chan_h_px)
        painter.drawRect(rect_chan)

        # Draw Front Slot (Darker slot aperture)
        slot_h_px = chan_h_px * 0.5
        painter.setBrush(QBrush(QColor("#0f172a")))
        painter.setPen(QPen(QColor("#38bdf8"), 1.0))
        rect_slot = QRectF(pad_x + 5.0, chan_y + (chan_h_px - slot_h_px) / 2.0, chan_w_px - 10.0, slot_h_px)
        painter.drawRect(rect_slot)

        # Draw Welded Round Studs extending down into concrete
        stud_len_px = min(h * 0.35, self.connection.stud_length_mm * 0.8)
        stud_dia_px = max(4.0, self.connection.stud_diameter_mm * 0.6)

        for stud in self.connection.studs:
            # Map coordinate x relative to center
            sx_px = pad_x + chan_w_px / 2.0 + stud["x"] * scale_e
            sy_px = chan_y + chan_h_px

            # Stud shaft
            painter.setPen(QPen(QColor("#f59e0b"), stud_dia_px))
            painter.drawLine(QPointF(sx_px, sy_px), QPointF(sx_px, sy_px + stud_len_px))

            # Stud forged anchor head
            painter.setPen(QPen(QColor("#d97706"), 1.0))
            painter.setBrush(QBrush(QColor("#f59e0b")))
            head_dia = stud_dia_px * 2.2
            painter.drawEllipse(QPointF(sx_px, sy_px + stud_len_px), head_dia * 0.5, head_dia * 0.35)

        # Draw T-Head Bolts extending upwards
        bolt_len_px = 35.0
        for bolt in self.connection.t_bolts:
            bx_px = pad_x + chan_w_px / 2.0 + bolt["x"] * scale_e
            by_px = chan_y

            # Threaded bolt shank
            painter.setPen(QPen(QColor("#e2e8f0"), 3.5))
            painter.drawLine(QPointF(bx_px, by_px), QPointF(bx_px, by_px - bolt_len_px))

            # Clamping plate
            cp_w = max(18.0, bolt["head_length"] * 0.8)
            cp_h = 7.0
            painter.setPen(QPen(QColor("#94a3b8"), 1.2))
            painter.setBrush(QBrush(QColor("#475569")))
            rect_cp = QRectF(bx_px - cp_w / 2.0, by_px - cp_h - 4.0, cp_w, cp_h)
            painter.drawRect(rect_cp)

            # Hex nut
            nut_w = 10.0
            nut_h = 6.0
            painter.setPen(QPen(QColor("#fbbf24"), 1.0))
            painter.setBrush(QBrush(QColor("#f59e0b")))
            rect_nut = QRectF(bx_px - nut_w / 2.0, by_px - cp_h - 4.0 - nut_h, nut_w, nut_h)
            painter.drawRect(rect_nut)

        # --- 2. Right View: Cross-Section View (C-Channel Profile & T-Bolt Head) ---
        painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(int(mid_x + 15), 20, "CROSS-SECTION VIEW (EN 1992-4)")

        cs_cx = mid_x + (w - mid_x) / 2.0
        cs_cy = h * 0.45
        scale_cs = 2.4

        pw = p_dim["width"] * scale_cs
        ph = p_dim["height"] * scale_cs
        pt = p_dim["thickness"] * scale_cs
        ps = p_dim["slot_width"] * scale_cs
        pl = p_dim["lip_depth"] * scale_cs

        # Draw concrete cross section outline
        painter.setPen(QPen(QColor("#475569"), 1.0, Qt.PenStyle.DashLine))
        painter.setBrush(QBrush(QColor("#1e293b")))
        painter.drawRect(QRectF(cs_cx - pw - 20, cs_cy - ph - 10, pw * 2 + 40, ph + 80))

        # Draw C-Channel cross section with folded lips
        # Outline coordinates relative to top center
        top_y = cs_cy - ph
        bot_y = cs_cy

        # Outer C-box
        painter.setPen(QPen(QColor("#0284c7"), 2.0))
        painter.setBrush(QBrush(QColor("#0369a1")))

        pts_outer = [
            QPointF(cs_cx - ps / 2.0, top_y),
            QPointF(cs_cx - pw / 2.0, top_y),
            QPointF(cs_cx - pw / 2.0, bot_y),
            QPointF(cs_cx + pw / 2.0, bot_y),
            QPointF(cs_cx + pw / 2.0, top_y),
            QPointF(cs_cx + ps / 2.0, top_y),
            # Inward lips
            QPointF(cs_cx + ps / 2.0, top_y + pl),
            QPointF(cs_cx + pw / 2.0 - pt, top_y + pl),
            QPointF(cs_cx + pw / 2.0 - pt, bot_y - pt),
            QPointF(cs_cx - pw / 2.0 + pt, bot_y - pt),
            QPointF(cs_cx - pw / 2.0 + pt, top_y + pl),
            QPointF(cs_cx - ps / 2.0, top_y + pl),
        ]
        painter.drawPolygon(QPolygonF(pts_outer))

        # Stud welding at back of channel
        painter.setPen(QPen(QColor("#f59e0b"), max(6.0, self.connection.stud_diameter_mm * scale_cs * 0.4)))
        painter.drawLine(QPointF(cs_cx, bot_y), QPointF(cs_cx, bot_y + 45.0))
        painter.setPen(QPen(QColor("#d97706"), 1.0))
        painter.setBrush(QBrush(QColor("#f59e0b")))
        painter.drawEllipse(QPointF(cs_cx, bot_y + 45.0), 8.0, 5.0)

        # T-Head Bolt Head engaged behind channel lips
        b_head_w = min(pw - pt * 2.2, ps * 1.5)
        b_head_h = pl * 1.3
        painter.setPen(QPen(QColor("#e2e8f0"), 1.2))
        painter.setBrush(QBrush(QColor("#cbd5e1")))
        rect_thead = QRectF(cs_cx - b_head_w / 2.0, top_y + pl * 0.3, b_head_w, b_head_h)
        painter.drawRect(rect_thead)

        # Bolt shank through slot
        painter.setPen(QPen(QColor("#e2e8f0"), 4.0))
        painter.drawLine(QPointF(cs_cx, top_y), QPointF(cs_cx, top_y - 30.0))

        # Dimension text
        painter.setFont(QFont("Consolas", 8, QFont.Weight.Bold))
        painter.setPen(QColor("#38bdf8"))
        painter.drawText(int(cs_cx - pw / 2.0), int(bot_y + 65.0), f"{p_dim['width']:.0f}x{p_dim['height']:.0f} mm")


class AnchorChannelDialog(QDialog):
    """Tekla Structures Dialog for Component 126 Cast-In Anchor Channels & T-Head Bolts."""

    channel_applied = Signal(dict)
    connection_applied = Signal(object)

    def __init__(
        self,
        connection: Optional[Any] = None,
        parent: Optional[QWidget] = None,
        channel_data: Optional[Dict[str, Any]] = None
    ):
        super().__init__(parent)
        self.setWindowTitle("Cast-In Anchor Channels & T-Head Bolts (Component 126)")
        self.resize(840, 620)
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

        self.channel_data = channel_data
        if channel_data is not None and connection is None:
            connection = channel_data

        if isinstance(connection, dict):
            self.channel_data = connection
            profile = connection.get("profile_name") or connection.get("channel_profile") or connection.get("profile", "HTA 38/17")
            length = float(connection.get("channel_length_mm") or connection.get("length_mm") or connection.get("length", 1050.0))
            num_anchors = int(connection.get("num_anchors") or connection.get("num_studs", 3))
            self.connection = AnchorChannel126Connection(channel_profile=profile, channel_length_mm=length, num_studs=num_anchors)
        elif isinstance(connection, AnchorChannel126Connection):
            self.connection = connection
        else:
            self.connection = AnchorChannel126Connection()
        self._setup_ui()
        self._sync_from_connection()
        self._recalculate()

    def _setup_ui(self) -> None:
        main_layout = QVBoxLayout(self)

        # 2D CAD Preview Canvas
        self.preview_canvas = AnchorChannelPreviewWidget(self)
        self.preview_widget = self.preview_canvas
        main_layout.addWidget(self.preview_canvas)

        # Controls Layout
        ctrl_layout = QHBoxLayout()

        # --- Group 1: Channel Profile & Geometry ---
        grp_chan = QGroupBox("Anchor Channel (Halfen HTA/HZA)", self)
        lay_chan = QVBoxLayout(grp_chan)

        h_prof = QHBoxLayout()
        h_prof.addWidget(QLabel("Profile:"))
        self.combo_profile = QComboBox(self)
        self.combo_profile.addItems(list(AnchorChannel126Connection.CHANNEL_CATALOG.keys()))
        self.combo_profile.setCurrentText(self.connection.channel_profile)
        self.combo_profile.currentIndexChanged.connect(self._recalculate)
        h_prof.addWidget(self.combo_profile)
        lay_chan.addLayout(h_prof)

        h_len = QHBoxLayout()
        h_len.addWidget(QLabel("Length (mm):"))
        self.spin_len = QDoubleSpinBox(self)
        self.spin_len.setRange(150.0, 6000.0)
        self.spin_len.setValue(self.connection.channel_length_mm)
        self.spin_len.valueChanged.connect(self._recalculate)
        h_len.addWidget(self.spin_len)
        lay_chan.addLayout(h_len)

        h_nstud = QHBoxLayout()
        h_nstud.addWidget(QLabel("Stud Count:"))
        self.spin_num_studs = QSpinBox(self)
        self.spin_num_studs.setRange(2, 20)
        self.spin_num_studs.setValue(self.connection.num_studs)
        self.spin_num_studs.valueChanged.connect(self._recalculate)
        h_nstud.addWidget(self.spin_num_studs)
        lay_chan.addLayout(h_nstud)

        h_slen = QHBoxLayout()
        h_slen.addWidget(QLabel("Stud Length (mm):"))
        self.spin_stud_len = QDoubleSpinBox(self)
        self.spin_stud_len.setRange(50.0, 300.0)
        self.spin_stud_len.setValue(self.connection.stud_length_mm)
        self.spin_stud_len.valueChanged.connect(self._recalculate)
        h_slen.addWidget(self.spin_stud_len)
        lay_chan.addLayout(h_slen)

        self.lbl_prof_dims = QLabel(self)
        self.lbl_prof_dims.setStyleSheet("color: #38bdf8; font-size: 10px;")
        lay_chan.addWidget(self.lbl_prof_dims)

        # Backward compatibility aliases for Phase 22 tests
        self.spn_length = self.spin_len
        self.spn_num_anchors = self.spin_num_studs
        self.cmb_profile = self.combo_profile

        ctrl_layout.addWidget(grp_chan)

        # --- Group 2: T-Head Bolts & Clamping Plate ---
        grp_bolt = QGroupBox("T-Head Bolts & Fixing", self)
        lay_bolt = QVBoxLayout(grp_bolt)

        h_bsize = QHBoxLayout()
        h_bsize.addWidget(QLabel("Bolt Size:"))
        self.combo_bolt_size = QComboBox(self)
        self.combo_bolt_size.addItems(list(AnchorChannel126Connection.BOLT_CATALOG.keys()))
        self.combo_bolt_size.setCurrentText(self.connection.bolt_size)
        self.combo_bolt_size.currentIndexChanged.connect(self._recalculate)
        h_bsize.addWidget(self.combo_bolt_size)
        lay_bolt.addLayout(h_bsize)

        h_nb = QHBoxLayout()
        h_nb.addWidget(QLabel("Bolt Count:"))
        self.spin_bolt_count = QSpinBox(self)
        self.spin_bolt_count.setRange(1, 10)
        self.spin_bolt_count.setValue(self.connection.bolt_count)
        self.spin_bolt_count.valueChanged.connect(self._recalculate)
        h_nb.addWidget(self.spin_bolt_count)
        lay_bolt.addLayout(h_nb)

        h_blen = QHBoxLayout()
        h_blen.addWidget(QLabel("Bolt Length (mm):"))
        self.spin_bolt_len = QDoubleSpinBox(self)
        self.spin_bolt_len.setRange(30.0, 150.0)
        self.spin_bolt_len.setValue(self.connection.bolt_length_mm)
        self.spin_bolt_len.valueChanged.connect(self._recalculate)
        h_blen.addWidget(self.spin_bolt_len)
        lay_bolt.addLayout(h_blen)

        h_cpt = QHBoxLayout()
        h_cpt.addWidget(QLabel("Clamp Pl. Thick (mm):"))
        self.spin_cp_thick = QDoubleSpinBox(self)
        self.spin_cp_thick.setRange(5.0, 40.0)
        self.spin_cp_thick.setValue(self.connection.clamping_plate_thickness_mm)
        self.spin_cp_thick.valueChanged.connect(self._recalculate)
        h_cpt.addWidget(self.spin_cp_thick)
        lay_bolt.addLayout(h_cpt)

        ctrl_layout.addWidget(grp_bolt)

        # --- Group 3: Design Loads & Concrete Boundary ---
        grp_load = QGroupBox("Design Loads (EN 1992-4)", self)
        lay_load = QVBoxLayout(grp_load)

        h_ned = QHBoxLayout()
        h_ned.addWidget(QLabel("Tension N_Ed (kN):"))
        self.spin_ned = QDoubleSpinBox(self)
        self.spin_ned.setRange(0.0, 300.0)
        self.spin_ned.setValue(self.connection.design_tension_kn)
        self.spin_ned.valueChanged.connect(self._recalculate)
        h_ned.addWidget(self.spin_ned)
        lay_load.addLayout(h_ned)

        h_ved = QHBoxLayout()
        h_ved.addWidget(QLabel("Shear V_Ed (kN):"))
        self.spin_ved = QDoubleSpinBox(self)
        self.spin_ved.setRange(0.0, 200.0)
        self.spin_ved.setValue(self.connection.design_shear_kn)
        self.spin_ved.valueChanged.connect(self._recalculate)
        h_ved.addWidget(self.spin_ved)
        lay_load.addLayout(h_ved)

        h_fck = QHBoxLayout()
        h_fck.addWidget(QLabel("Concrete fck (MPa):"))
        self.spin_fck = QDoubleSpinBox(self)
        self.spin_fck.setRange(15.0, 80.0)
        self.spin_fck.setValue(self.connection.concrete_fck)
        self.spin_fck.valueChanged.connect(self._recalculate)
        h_fck.addWidget(self.spin_fck)
        lay_load.addLayout(h_fck)

        h_c1 = QHBoxLayout()
        h_c1.addWidget(QLabel("Edge Dist c1 (mm):"))
        self.spin_c1 = QDoubleSpinBox(self)
        self.spin_c1.setRange(50.0, 1000.0)
        self.spin_c1.setValue(self.connection.edge_distance_c1_mm)
        self.spin_c1.valueChanged.connect(self._recalculate)
        h_c1.addWidget(self.spin_c1)
        lay_load.addLayout(h_c1)

        ctrl_layout.addWidget(grp_load)
        main_layout.addLayout(ctrl_layout)

        # Status Banner
        self.lbl_status = QLabel("EN 1992-4 STATUS: SAFE (Utilization = 0.55)", self)
        self.lbl_status.setStyleSheet("""
            background-color: #065f46;
            color: #34d399;
            font-weight: bold;
            font-size: 12px;
            padding: 8px;
            border-radius: 4px;
        """)
        main_layout.addWidget(self.lbl_status)

        # Bottom Bar
        bar = QHBoxLayout()
        self.lbl_caps = QLabel("NRd: 0 kN | VRd: 0 kN | Utilization: 0.0", self)
        self.lbl_caps.setStyleSheet("color: #38bdf8; font-weight: bold;")
        bar.addWidget(self.lbl_caps)
        bar.addStretch()

        btn_cancel = QPushButton("Close", self)
        btn_cancel.setStyleSheet("background-color: #475569;")
        btn_cancel.clicked.connect(self.reject)
        bar.addWidget(btn_cancel)

        btn_apply = QPushButton("Apply Anchor Channel", self)
        btn_apply.clicked.connect(self._on_apply)
        bar.addWidget(btn_apply)

        main_layout.addLayout(bar)

    def _sync_from_connection(self) -> None:
        if self.connection:
            self.combo_profile.setCurrentText(self.connection.channel_profile)
            self.spin_len.setValue(self.connection.channel_length_mm)
            self.spin_num_studs.setValue(self.connection.num_studs)
            self.spin_stud_len.setValue(self.connection.stud_length_mm)
            self.combo_bolt_size.setCurrentText(self.connection.bolt_size)
            self.spin_bolt_count.setValue(self.connection.bolt_count)
            self.spin_bolt_len.setValue(self.connection.bolt_length_mm)
            self.spin_cp_thick.setValue(self.connection.clamping_plate_thickness_mm)
            self.spin_ned.setValue(self.connection.design_tension_kn)
            self.spin_ved.setValue(self.connection.design_shear_kn)
            self.spin_fck.setValue(self.connection.concrete_fck)
            self.spin_c1.setValue(self.connection.edge_distance_c1_mm)

    def _recalculate(self) -> None:
        prev_elem_id = self.connection.element_id if self.connection else "CONC_ELEM_1"
        self.connection = AnchorChannel126Connection(
            element_id=prev_elem_id,
            channel_profile=self.combo_profile.currentText(),
            channel_length_mm=self.spin_len.value(),
            num_studs=self.spin_num_studs.value(),
            stud_length_mm=self.spin_stud_len.value(),
            bolt_count=self.spin_bolt_count.value(),
            bolt_size=self.combo_bolt_size.currentText(),
            bolt_length_mm=self.spin_bolt_len.value(),
            clamping_plate_thickness_mm=self.spin_cp_thick.value(),
            design_tension_kn=self.spin_ned.value(),
            design_shear_kn=self.spin_ved.value(),
            concrete_fck=self.spin_fck.value(),
            edge_distance_c1_mm=self.spin_c1.value()
        )

        p_dim = self.connection.channel_profile_dims
        if hasattr(self, "lbl_prof_dims"):
            self.lbl_prof_dims.setText(
                f"Dimensions: {p_dim['width']:.1f} x {p_dim['height']:.1f} x {p_dim['thickness']:.1f} mm | Slot: {p_dim['slot_width']:.1f} mm"
            )

        self.preview_canvas.set_connection(self.connection)
        caps = self.connection.capacities
        self.lbl_caps.setText(
            f"NRd,gov: {caps['N_Rd_governing_kn']} kN | "
            f"VRd,gov: {caps['V_Rd_governing_kn']} kN | "
            f"Total Mass: {caps['total_weight_kg']} kg"
        )

        if caps["is_safe"]:
            self.lbl_status.setText(
                f"EN 1992-4 ANNEX G STATUS: SAFE (Utilization = {caps['utilization']:.2f} <= 1.0)"
            )
            self.lbl_status.setStyleSheet("""
                background-color: #065f46;
                color: #34d399;
                font-weight: bold;
                font-size: 12px;
                padding: 8px;
                border-radius: 4px;
            """)
        else:
            self.lbl_status.setText(
                f"EN 1992-4 ANNEX G STATUS: OVERLOADED (Utilization = {caps['utilization']:.2f} > 1.0)"
            )
            self.lbl_status.setStyleSheet("""
                background-color: #991b1b;
                color: #f87171;
                font-weight: bold;
                font-size: 12px;
                padding: 8px;
                border-radius: 4px;
            """)

    def _on_apply(self) -> None:
        self._recalculate()
        if self.channel_data is not None:
            self.channel_data["length"] = self.spin_len.value()
            self.channel_data["profile_name"] = self.combo_profile.currentText()
            self.channel_data["num_anchors"] = self.spin_num_studs.value()
        if self.connection:
            self.connection_applied.emit(self.connection)
            self.channel_applied.emit({
                "macro": 126,
                "profile": self.connection.channel_profile,
                "length_mm": self.connection.channel_length_mm,
                "studs": self.connection.studs,
                "t_bolts": self.connection.t_bolts,
                "capacities": self.connection.capacities
            })
        self.accept()
