"""
gui/dialogs/hollowcore_dialog.py

Tekla Structures Precast Hollowcore Slab Floor Layout Dialog (Component 56).
Allows parametric bay laying of extruded hollowcore planks:
- Automatic arrangement of standard 1200 mm planks + longitudinal ripped cuts
- Profile selection (HDC 200, HDC 265, HDC 320, HDC 400)
- High-tensile 7-wire strand pattern (Y1860S7) and initial jacking forces
- Upward camber vs dead load deflection calculation
- V-joint grout volume and bill of materials schedule
"""

from __future__ import annotations
import math
import os
from typing import Dict, Any, List, Optional, Tuple

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QComboBox,
    QDoubleSpinBox, QSpinBox, QPushButton, QTableWidget, QTableWidgetItem,
    QHeaderView, QTabWidget, QWidget, QGroupBox
)
from PySide6.QtCore import Qt, QPointF, QRectF
from PySide6.QtGui import QPainter, QColor, QPen, QBrush, QFont

from core.hollowcore_slab import (
    HollowcoreEngine, HollowcoreLayoutSpec, HollowcoreLayoutResult,
    HollowcoreProfile, StrandDiameter, PROFILE_CATALOG
)


class HollowcorePreviewWidget(QWidget):
    """
    Live 2D floor bay plan layout and plank cross-section diagram.
    """

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setMinimumHeight(240)
        self.result: Optional[HollowcoreLayoutResult] = None

    def set_result(self, result: HollowcoreLayoutResult) -> None:
        self.result = result
        self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()

        painter.fillRect(0, 0, w, h, QColor("#090d16"))

        if not self.result or not self.result.planks:
            painter.setPen(QColor("#64748b"))
            painter.setFont(QFont("Segoe UI", 11))
            painter.drawText(0, 0, w, h, Qt.AlignmentFlag.AlignCenter, "No Hollowcore Bay Configured")
            return

        spec = self.result.spec
        res = self.result

        # Split canvas: Top 60% = Bay Plan View; Bottom 40% = Cross Section
        h_plan = int(h * 0.62)
        h_sect = h - h_plan

        # 1. Bay Plan View (X = span, Y = width)
        margin = 35.0
        avail_w = w - 2 * margin
        avail_h = h_plan - 2 * margin

        scale = min(avail_w / max(1.0, spec.bay_length_mm), avail_h / max(1.0, spec.bay_width_mm))
        total_px_w = spec.bay_length_mm * scale
        total_px_h = spec.bay_width_mm * scale
        ox = margin + (avail_w - total_px_w) / 2.0
        oy = margin + (avail_h - total_px_h) / 2.0

        # Draw Bay Boundary
        painter.setPen(QPen(QColor("#475569"), 1, Qt.PenStyle.DashLine))
        painter.drawRect(QRectF(ox, oy, total_px_w, total_px_h))

        # Bearing areas at ends (X=0 and X=L)
        b_px = max(4.0, spec.bearing_length_mm * scale)
        painter.fillRect(QRectF(ox, oy, b_px, total_px_h), QColor(245, 158, 11, 40))
        painter.fillRect(QRectF(ox + total_px_w - b_px, oy, b_px, total_px_h), QColor(245, 158, 11, 40))

        # Draw individual planks
        cur_sy = oy
        for plank in res.planks:
            p_h = plank.width_mm * scale
            rect = QRectF(ox, cur_sy, total_px_w, p_h)

            # Planks shading
            if plank.is_ripped:
                painter.setPen(QPen(QColor("#f59e0b"), 1.5))
                painter.setBrush(QBrush(QColor(245, 158, 11, 30)))
            else:
                painter.setPen(QPen(QColor("#0284c7"), 1.2))
                painter.setBrush(QBrush(QColor(14, 165, 233, 20)))

            painter.drawRect(rect)

            # Mark label
            painter.setPen(QColor("#e2e8f0"))
            painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
            painter.drawText(int(ox + total_px_w / 2 - 35), int(cur_sy + p_h / 2 + 4), f"{plank.mark} ({plank.width_mm:.0f}mm)")

            cur_sy += p_h

        # Annotations
        painter.setPen(QColor("#94a3b8"))
        painter.setFont(QFont("Segoe UI", 9))
        painter.drawText(ox, oy - 8, f"Span L = {spec.bay_length_mm:.0f} mm")
        painter.drawText(ox - 30, oy + total_px_h / 2, f"W={spec.bay_width_mm:.0f}")

        # 2. Bottom Cross-Section of standard plank
        sect_y = h_plan + 10
        prop = PROFILE_CATALOG[spec.profile_type]
        nom_w = prop.nominal_width_mm
        depth = prop.depth_mm

        sect_avail_w = w - 80.0
        sect_avail_h = h_sect - 25.0
        s_scale = min(sect_avail_w / nom_w, sect_avail_h / depth)

        pw = nom_w * s_scale
        ph = depth * s_scale
        px0 = 40.0 + (sect_avail_w - pw) / 2.0
        py0 = sect_y + (sect_avail_h - ph) / 2.0

        # Outer plank profile
        painter.setPen(QPen(QColor("#38bdf8"), 1.5))
        painter.setBrush(QBrush(QColor("#1e293b")))
        painter.drawRoundedRect(px0, py0, pw, ph, 3, 3)

        # Draw circular voids
        void_d = prop.void_diam_mm * s_scale
        v_spacing = pw / (prop.num_voids + 1)
        painter.setPen(QPen(QColor("#0284c7"), 1))
        painter.setBrush(QBrush(QColor("#090d16")))
        for v in range(prop.num_voids):
            vcx = px0 + v_spacing * (v + 1)
            vcy = py0 + ph / 2.0
            painter.drawEllipse(QPointF(vcx, vcy), void_d / 2.0, void_d / 2.0)

        # Draw strands (Bottom flange dots in red)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(QColor("#ef4444")))
        str_sp = pw / (spec.bottom_strands_per_plank + 1)
        for s in range(spec.bottom_strands_per_plank):
            sx = px0 + str_sp * (s + 1)
            sy = py0 + ph - 8.0 * s_scale
            painter.drawEllipse(QPointF(sx, sy), 3, 3)

        # Section Label
        painter.setPen(QColor("#94a3b8"))
        painter.setFont(QFont("Segoe UI", 8))
        pt_lbl = spec.profile_type.value if hasattr(spec.profile_type, "value") else str(spec.profile_type)
        painter.drawText(px0, py0 - 4, f"Cross-Section: {pt_lbl} ({nom_w:.0f}x{depth:.0f}mm, {prop.num_voids} Voids)")


class HollowcoreLayoutDialog(QDialog):
    """
    Tekla Structures System Component 56 Precast Hollowcore Floor Layout Dialog.
    """

    def __init__(
        self,
        spec: Optional[HollowcoreLayoutSpec] = None,
        parent: Optional[QWidget] = None
    ) -> None:
        super().__init__(parent)
        self.spec = spec or HollowcoreLayoutSpec()
        self.setWindowTitle(f"Hollowcore Floor Layout (Component 56) -- {self.spec.bay_name}")
        self.resize(780, 680)
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowContextHelpButtonHint)

        self._init_ui()
        self._refresh_layout()

    def _init_ui(self) -> None:
        self.setStyleSheet("""
            QDialog {
                background-color: #0f172a;
                color: #f8fafc;
                font-family: 'Segoe UI', -apple-system, sans-serif;
                font-size: 12px;
            }
            QGroupBox {
                border: 1px solid #334155;
                border-radius: 6px;
                margin-top: 10px;
                padding-top: 10px;
                font-weight: bold;
                color: #38bdf8;
            }
            QLineEdit, QComboBox, QDoubleSpinBox, QSpinBox {
                background-color: #1e293b;
                color: #f8fafc;
                border: 1px solid #334155;
                border-radius: 4px;
                padding: 4px 8px;
            }
            QTableWidget {
                background-color: #1e293b;
                color: #e2e8f0;
                gridline-color: #334155;
                border: 1px solid #334155;
                border-radius: 4px;
                font-size: 11px;
            }
            QHeaderView::section {
                background-color: #0f172a;
                color: #94a3b8;
                font-weight: bold;
                border: 1px solid #334155;
            }
            QPushButton {
                background-color: #334155;
                color: #ffffff;
                border: 1px solid #475569;
                border-radius: 4px;
                padding: 6px 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #475569;
            }
            QPushButton#btn_primary {
                background-color: #0284c7;
                border: none;
            }
            QPushButton#btn_primary:hover {
                background-color: #0369a1;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        layout.setContentsMargins(14, 14, 14, 14)

        lbl_title = QLabel("[MEASURE] PRECAST HOLLOWCORE SLAB FLOOR LAYOUT (TEKLA COMPONENT 56)")
        lbl_title.setStyleSheet("font-size: 13px; font-weight: bold; color: #38bdf8;")
        layout.addWidget(lbl_title)

        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)

        # Tab 1: Layout Parameters & Live Diagram
        tab_layout = QWidget()
        vbox_lay = QVBoxLayout(tab_layout)

        grp_bay = QGroupBox("Floor Bay Geometry")
        g1 = QHBoxLayout(grp_bay)

        v_name = QVBoxLayout()
        v_name.addWidget(QLabel("Bay Mark:"))
        self.txt_name = QLineEdit(self.spec.bay_name)
        v_name.addWidget(self.txt_name)
        g1.addLayout(v_name)

        v_l = QVBoxLayout()
        v_l.addWidget(QLabel("Span L (mm):"))
        self.spn_len = QDoubleSpinBox()
        self.spn_len.setRange(1000.0, 20000.0)
        self.spn_len.setValue(self.spec.bay_length_mm)
        self.spn_len.setSingleStep(200.0)
        v_l.addWidget(self.spn_len)
        g1.addLayout(v_l)

        v_w = QVBoxLayout()
        v_w.addWidget(QLabel("Bay Width W (mm):"))
        self.spn_w = QDoubleSpinBox()
        self.spn_w.setRange(1000.0, 30000.0)
        self.spn_w.setValue(self.spec.bay_width_mm)
        self.spn_w.setSingleStep(200.0)
        v_w.addWidget(self.spn_w)
        g1.addLayout(v_w)

        v_prof = QVBoxLayout()
        v_prof.addWidget(QLabel("Profile Type:"))
        self.cmb_prof = QComboBox()
        for p in HollowcoreProfile:
            self.cmb_prof.addItem(p.value, p)
        self.cmb_prof.setCurrentIndex(1)  # HDC_265
        v_prof.addWidget(self.cmb_prof)
        g1.addLayout(v_prof)

        vbox_lay.addWidget(grp_bay)

        # Live Canvas Preview
        self.preview_widget = HollowcorePreviewWidget()
        vbox_lay.addWidget(self.preview_widget)

        self.tabs.addTab(tab_layout, "Bay Layout & Strands")

        # Tab 2: Strands & Planks Schedule
        tab_sched = QWidget()
        vbox_sched = QVBoxLayout(tab_sched)

        grp_strands = QGroupBox("Prestressing Strands Specification (Y1860S7)")
        g2 = QHBoxLayout(grp_strands)

        v_sd = QVBoxLayout()
        v_sd.addWidget(QLabel("Strand Size:"))
        self.cmb_strand_dia = QComboBox()
        for sd in StrandDiameter:
            self.cmb_strand_dia.addItem(sd.value.replace("_", " "), sd)
        self.cmb_strand_dia.setCurrentIndex(1)  # DIA_12_5
        v_sd.addWidget(self.cmb_strand_dia)
        g2.addLayout(v_sd)

        v_bot = QVBoxLayout()
        v_bot.addWidget(QLabel("Bottom Strands:"))
        self.spn_bot_str = QSpinBox()
        self.spn_bot_str.setRange(2, 12)
        self.spn_bot_str.setValue(self.spec.bottom_strands_per_plank)
        v_bot.addWidget(self.spn_bot_str)
        g2.addLayout(v_bot)

        v_top = QVBoxLayout()
        v_top.addWidget(QLabel("Top Strands:"))
        self.spn_top_str = QSpinBox()
        self.spn_top_str.setRange(0, 4)
        self.spn_top_str.setValue(self.spec.top_strands_per_plank)
        v_top.addWidget(self.spn_top_str)
        g2.addLayout(v_top)

        vbox_sched.addWidget(grp_strands)

        # Planks Schedule Table
        grp_table = QGroupBox("Hollowcore Planks Schedule & Cutting Bill")
        tbl_vbox = QVBoxLayout(grp_table)
        self.tbl_planks = QTableWidget(0, 6)
        self.tbl_planks.setHorizontalHeaderLabels([
            "Mark", "Type", "Width (mm)", "Length (mm)", "Mass (kg)", "Strands"
        ])
        self.tbl_planks.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        tbl_vbox.addWidget(self.tbl_planks)
        vbox_sched.addWidget(grp_table)

        self.tabs.addTab(tab_sched, "Plank Schedule & Cuts")

        # Bottom Buttons
        btn_layout = QHBoxLayout()
        self.lbl_status = QLabel()
        self.lbl_status.setStyleSheet("color: #10b981; font-weight: bold;")
        btn_layout.addWidget(self.lbl_status)
        btn_layout.addStretch()

        self.btn_apply = QPushButton("Apply / Update")
        self.btn_apply.setObjectName("btn_primary")
        self.btn_apply.clicked.connect(self._refresh_layout)
        btn_layout.addWidget(self.btn_apply)

        self.btn_ok = QPushButton("OK")
        self.btn_ok.clicked.connect(self.accept)
        btn_layout.addWidget(self.btn_ok)

        self.btn_cancel = QPushButton("Cancel")
        self.btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(self.btn_cancel)

        layout.addLayout(btn_layout)

        # Events
        self.spn_len.valueChanged.connect(self._refresh_layout)
        self.spn_w.valueChanged.connect(self._refresh_layout)
        self.cmb_prof.currentIndexChanged.connect(self._refresh_layout)
        self.cmb_strand_dia.currentIndexChanged.connect(self._refresh_layout)
        self.spn_bot_str.valueChanged.connect(self._refresh_layout)
        self.spn_top_str.valueChanged.connect(self._refresh_layout)

    def _refresh_layout(self) -> None:
        self.spec.bay_name = self.txt_name.text().strip() or "BAY-1"
        self.spec.bay_length_mm = self.spn_len.value()
        self.spec.bay_width_mm = self.spn_w.value()
        self.spec.profile_type = self.cmb_prof.currentData() or HollowcoreProfile.HDC_265
        self.spec.strand_diameter = self.cmb_strand_dia.currentData() or StrandDiameter.DIA_12_5
        self.spec.bottom_strands_per_plank = self.spn_bot_str.value()
        self.spec.top_strands_per_plank = self.spn_top_str.value()

        res = HollowcoreEngine.layout_floor_bay(self.spec)
        self.preview_widget.set_result(res)

        self.lbl_status.setText(
            f"[OK] {len(res.planks)} Planks | Total Mass: {res.total_mass_kg:.0f} kg | "
            f"Camber: {res.net_camber_mm:+.1f} mm | Grout: {res.grout_volume_liters:.0f} L"
        )

        # Update table
        self.tbl_planks.setRowCount(len(res.planks))
        for row, p in enumerate(res.planks):
            self.tbl_planks.setItem(row, 0, QTableWidgetItem(p.mark))
            self.tbl_planks.setItem(row, 1, QTableWidgetItem("RIPPED CUT" if p.is_ripped else "STANDARD 1200"))
            self.tbl_planks.setItem(row, 2, QTableWidgetItem(f"{p.width_mm:.0f}"))
            self.tbl_planks.setItem(row, 3, QTableWidgetItem(f"{p.length_mm:.0f}"))
            self.tbl_planks.setItem(row, 4, QTableWidgetItem(f"{p.mass_kg:.1f}"))
            self.tbl_planks.setItem(row, 5, QTableWidgetItem(f"{p.num_strands}x {p.strand_diameter}"))
