"""
gui/dialogs/rigging_sling_dialog.py

Tekla Structures Assembly CoG & Crane Rigging Sling Calculator Dialog (Ctrl+Shift+G).
Provides heavy structural steel and precast erectors with precise 3D Center of Gravity
and crane rigging kinematics, sling angles, and shackle safety audits per ASME B30.9 and EN 13414.
"""

from __future__ import annotations
import math
import os
from typing import Dict, Any, List, Optional, Tuple

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QComboBox,
    QDoubleSpinBox, QSpinBox, QPushButton, QTableWidget, QTableWidgetItem,
    QHeaderView, QTabWidget, QWidget, QTextEdit, QApplication, QGroupBox
)
from PySide6.QtCore import Qt, QPointF
from PySide6.QtGui import QPainter, QColor, QPen, QBrush, QFont, QPolygonF

from core.rigging_sling import (
    RiggingSlingEngine, SlingType, RiggingAnalysisResult, SlingLegResult
)


class RiggingPreviewWidget(QWidget):
    """
    Live 2D schematic elevation view showing assembly silhouette, pick points,
    rigging sling legs, crane hook, and Center of Gravity plumb line.
    """

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setMinimumHeight(240)
        self.result: Optional[RiggingAnalysisResult] = None

    def set_result(self, result: RiggingAnalysisResult) -> None:
        self.result = result
        self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()

        # Dark viewport canvas background
        painter.fillRect(0, 0, w, h, QColor("#090d16"))

        # Grid lines
        painter.setPen(QPen(QColor("#1e293b"), 1, Qt.PenStyle.DashLine))
        for x in range(0, w, 40):
            painter.drawLine(x, 0, x, h)
        for y in range(0, h, 40):
            painter.drawLine(0, y, w, y)

        if not self.result or not self.result.legs:
            painter.setPen(QColor("#64748b"))
            painter.setFont(QFont("Segoe UI", 11))
            painter.drawText(0, 0, w, h, Qt.AlignmentFlag.AlignCenter, "No Assembly Rigging Data Available")
            return

        res = self.result
        cx, cy, cz = res.cog
        hook_x, hook_y, hook_z = res.crane_hook_pos

        # World bounds for normalization
        xs = [l.pick_point[0] for l in res.legs] + [hook_x, cx]
        zs = [l.pick_point[2] for l in res.legs] + [hook_z, cz]
        min_x, max_x = min(xs) - 800, max(xs) + 800
        min_z, max_z = min(zs) - 400, max(zs) + 400

        span_x = max(100.0, max_x - min_x)
        span_z = max(100.0, max_z - min_z)

        def to_screen(wx: float, wz: float) -> Tuple[float, float]:
            sx = 40.0 + (wx - min_x) / span_x * (w - 80.0)
            sz = (h - 40.0) - (wz - min_z) / span_z * (h - 80.0)
            return sx, sz

        # 1. Draw Assembly Beam/Member Representation
        min_pick_x = min(l.pick_point[0] for l in res.legs)
        max_pick_x = max(l.pick_point[0] for l in res.legs)
        p1_x, p1_z = to_screen(min_pick_x - 400.0, cz)
        p2_x, p2_z = to_screen(max_pick_x + 400.0, cz)

        painter.setPen(QPen(QColor("#0284c7"), 2))
        painter.setBrush(QBrush(QColor(14, 165, 233, 40)))
        beam_h = 24
        painter.drawRoundedRect(p1_x, p1_z - beam_h / 2, p2_x - p1_x, beam_h, 3, 3)

        # 2. Draw Crane Hook
        hk_sx, hk_sz = to_screen(hook_x, hook_z)
        painter.setPen(QPen(QColor("#f59e0b"), 3))
        painter.setBrush(QBrush(QColor("#fbbf24")))
        painter.drawEllipse(QPointF(hk_sx, hk_sz), 8, 8)
        # Hook graphic shape
        painter.drawLine(hk_sx, hk_sz - 12, hk_sx, hk_sz - 24)
        painter.drawArc(hk_sx - 6, hk_sz + 4, 12, 12, 0, -180 * 16)

        # 3. Draw Sling Legs
        for leg in res.legs:
            px, pz = to_screen(leg.pick_point[0], leg.pick_point[2])
            leg_color = QColor("#10b981") if leg.is_angle_optimal else (QColor("#f59e0b") if leg.is_angle_acceptable else QColor("#ef4444"))
            painter.setPen(QPen(leg_color, 2, Qt.PenStyle.SolidLine))
            painter.drawLine(hk_sx, hk_sz, px, pz)

            # Draw Shackle ring at pick point
            painter.setPen(QPen(QColor("#e2e8f0"), 2))
            painter.setBrush(QBrush(QColor("#475569")))
            painter.drawEllipse(QPointF(px, pz), 5, 5)

            # Leg angle label
            mid_x = (hk_sx + px) / 2
            mid_z = (hk_sz + pz) / 2
            painter.setPen(QColor("#94a3b8"))
            painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
            painter.drawText(mid_x + 6, mid_z, f"{leg.angle_to_horizontal_deg:.0f}\u00b0 ({leg.tension_tonnes:.1f}t)")

        # 4. Draw Center of Gravity (CoG) Symbol and Plumb Line
        cog_sx, cog_sz = to_screen(cx, cz)
        painter.setPen(QPen(QColor("#f43f5e"), 1.5, Qt.PenStyle.DashDotLine))
        painter.drawLine(cog_sx, hk_sz - 20, cog_sx, cog_sz + 30)

        # CoG Crosshair Icon
        painter.setPen(QPen(QColor("#f43f5e"), 2))
        painter.setBrush(QBrush(QColor(244, 63, 94, 60)))
        painter.drawEllipse(QPointF(cog_sx, cog_sz), 9, 9)
        painter.drawLine(cog_sx - 13, cog_sz, cog_sx + 13, cog_sz)
        painter.drawLine(cog_sx, cog_sz - 13, cog_sx, cog_sz + 13)

        # CoG Badge
        painter.setPen(QColor("#f43f5e"))
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.drawText(cog_sx + 12, cog_sz + 4, f"[BALANCE] CoG ({cx:.0f}, {cy:.0f}, {cz:.0f})")

        # Hook capacity badge
        painter.setPen(QColor("#fbbf24"))
        painter.drawText(hk_sx + 14, hk_sz - 6, f"[BIM] Crane Hook (Z: {hook_z:.0f} mm)")


class RiggingSlingDialog(QDialog):
    """
    Tekla Structures Assembly CoG & Crane Rigging / Sling Calculator (Ctrl+Shift+G).
    """

    def __init__(
        self,
        assembly_data: Optional[Dict[str, Any]] = None,
        parent: Optional[QWidget] = None
    ) -> None:
        super().__init__(parent)
        self.assembly_data = assembly_data or {}
        mark = self.assembly_data.get("assembly_mark", self.assembly_data.get("mark", "A/101"))
        self.setWindowTitle(f"Assembly CoG & Rigging Sling Calculator (Ctrl+Shift+G) -- {mark}")
        self.resize(780, 680)
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowContextHelpButtonHint)

        self._init_ui()
        self._calculate_and_refresh()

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
            QGroupBox::title {
                subcontrol-origin: margin;
                subcontrol-position: top left;
                padding: 0 5px;
            }
            QLineEdit, QComboBox, QDoubleSpinBox, QSpinBox {
                background-color: #1e293b;
                color: #f8fafc;
                border: 1px solid #334155;
                border-radius: 4px;
                padding: 4px 8px;
            }
            QLineEdit:focus, QComboBox:focus, QDoubleSpinBox:focus {
                border-color: #0284c7;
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
                padding: 4px;
            }
            QTextEdit {
                background-color: #1e293b;
                color: #e2e8f0;
                border: 1px solid #334155;
                border-radius: 6px;
                font-family: 'Consolas', monospace;
                font-size: 11.5px;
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
            QPushButton#btn_calculate {
                background-color: #0284c7;
                border: none;
            }
            QPushButton#btn_calculate:hover {
                background-color: #0369a1;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        layout.setContentsMargins(14, 14, 14, 14)

        # Title Header
        lbl_title = QLabel("[BALANCE] ASSEMBLY CENTER OF GRAVITY & RIGGING SLING CALCULATOR")
        lbl_title.setStyleSheet("font-size: 13px; font-weight: bold; color: #38bdf8;")
        layout.addWidget(lbl_title)

        # Tab Widget
        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)

        # Tab 1: Rigging Kinematics & 2D Schematic
        tab_calc = QWidget()
        vbox_calc = QVBoxLayout(tab_calc)

        # Top Parameters Box
        grp_inputs = QGroupBox("Assembly & Crane Configuration")
        grid_in = QHBoxLayout(grp_inputs)

        # Assembly Mark
        v1 = QVBoxLayout()
        v1.addWidget(QLabel("Assembly Mark:"))
        self.txt_mark = QLineEdit(self.assembly_data.get("assembly_mark", "A/101"))
        v1.addWidget(self.txt_mark)
        grid_in.addLayout(v1)

        # Mass
        v2 = QVBoxLayout()
        v2.addWidget(QLabel("Mass (kg):"))
        self.spn_mass = QDoubleSpinBox()
        self.spn_mass.setRange(10.0, 500000.0)
        self.spn_mass.setValue(float(self.assembly_data.get("weight", self.assembly_data.get("mass", 3450.0))))
        self.spn_mass.setSingleStep(50.0)
        v2.addWidget(self.spn_mass)
        grid_in.addLayout(v2)

        # Sling Type
        v3 = QVBoxLayout()
        v3.addWidget(QLabel("Rigging Sling Type:"))
        self.cmb_sling = QComboBox()
        for st in SlingType:
            self.cmb_sling.addItem(st.value.replace("_", " "), st)
        self.cmb_sling.setCurrentIndex(1)  # WIRE_ROPE_4LEG
        v3.addWidget(self.cmb_sling)
        grid_in.addLayout(v3)

        # Headroom Height
        v4 = QVBoxLayout()
        v4.addWidget(QLabel("Hook Headroom (mm):"))
        self.spn_headroom = QDoubleSpinBox()
        self.spn_headroom.setRange(800.0, 20000.0)
        self.spn_headroom.setValue(3500.0)
        self.spn_headroom.setSingleStep(100.0)
        v4.addWidget(self.spn_headroom)
        grid_in.addLayout(v4)

        # DLF
        v5 = QVBoxLayout()
        v5.addWidget(QLabel("Dynamic Factor (DLF):"))
        self.spn_dlf = QDoubleSpinBox()
        self.spn_dlf.setRange(1.0, 2.0)
        self.spn_dlf.setSingleStep(0.05)
        self.spn_dlf.setValue(1.20)
        v5.addWidget(self.spn_dlf)
        grid_in.addLayout(v5)

        vbox_calc.addWidget(grp_inputs)

        # Live 2D Schematic Preview
        self.preview_widget = RiggingPreviewWidget()
        vbox_calc.addWidget(self.preview_widget)

        # Sling Legs Schedule Table
        grp_table = QGroupBox("Sling Legs & Crosby Bow Shackle Capacity Audit (ASME B30.9 / EN 13414)")
        tbl_vbox = QVBoxLayout(grp_table)
        self.tbl_legs = QTableWidget(0, 7)
        self.tbl_legs.setHorizontalHeaderLabels([
            "Leg #", "Length (mm)", "Angle \u03b2", "Static T (t)", "Design T (t)", "Selected Shackle", "Code Status"
        ])
        self.tbl_legs.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.tbl_legs.setFixedHeight(120)
        tbl_vbox.addWidget(self.tbl_legs)
        vbox_calc.addWidget(grp_table)

        self.tabs.addTab(tab_calc, "Rigging Geometry & Slings")

        # Tab 2: Full Engineering Report
        tab_report = QWidget()
        vbox_rep = QVBoxLayout(tab_report)
        self.txt_report = QTextEdit()
        self.txt_report.setReadOnly(True)
        vbox_rep.addWidget(self.txt_report)
        self.tabs.addTab(tab_report, "ASME B30.9 Lift Certificate")

        # Bottom Buttons
        btn_layout = QHBoxLayout()
        self.lbl_status = QLabel("Rigging status: Calculating...")
        self.lbl_status.setStyleSheet("color: #10b981; font-weight: bold;")
        btn_layout.addWidget(self.lbl_status)
        btn_layout.addStretch()

        self.btn_copy = QPushButton("Copy Lift Plan")
        self.btn_copy.clicked.connect(self._copy_report)
        btn_layout.addWidget(self.btn_copy)

        self.btn_calc = QPushButton("Recalculate Rigging")
        self.btn_calc.setObjectName("btn_calculate")
        self.btn_calc.clicked.connect(self._calculate_and_refresh)
        btn_layout.addWidget(self.btn_calc)

        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.accept)
        btn_layout.addWidget(self.btn_close)

        layout.addLayout(btn_layout)

        # Wire change events
        self.cmb_sling.currentIndexChanged.connect(self._calculate_and_refresh)
        self.spn_mass.valueChanged.connect(self._calculate_and_refresh)
        self.spn_headroom.valueChanged.connect(self._calculate_and_refresh)
        self.spn_dlf.valueChanged.connect(self._calculate_and_refresh)

    def _calculate_and_refresh(self) -> None:
        mark = self.txt_mark.text().strip() or "A/101"
        mass = self.spn_mass.value()
        sling_type = self.cmb_sling.currentData() or SlingType.WIRE_ROPE_4LEG
        headroom = self.spn_headroom.value()
        dlf = self.spn_dlf.value()

        # CoG calculation from assembly data or defaults
        cog_x, cog_y, cog_z, calc_mass = RiggingSlingEngine.calculate_assembly_cog(
            main_part=self.assembly_data.get("main_part"),
            secondaries=self.assembly_data.get("secondaries"),
            bolts=self.assembly_data.get("bolts")
        )
        if self.assembly_data.get("weight") is None and calc_mass > 0:
            mass = calc_mass

        res = RiggingSlingEngine.analyze_rigging(
            assembly_mark=mark,
            total_mass_kg=mass,
            cog=(cog_x, cog_y, cog_z),
            sling_type=sling_type,
            headroom_height_mm=headroom,
            dynamic_load_factor=dlf
        )

        self.preview_widget.set_result(res)
        self.txt_report.setPlainText(res.report_text)

        # Populate table
        self.tbl_legs.setRowCount(len(res.legs))
        for row, leg in enumerate(res.legs):
            self.tbl_legs.setItem(row, 0, QTableWidgetItem(f"Leg #{leg.leg_index}"))
            self.tbl_legs.setItem(row, 1, QTableWidgetItem(f"{leg.leg_length_mm:.0f}"))
            self.tbl_legs.setItem(row, 2, QTableWidgetItem(f"{leg.angle_to_horizontal_deg:.1f}\u00b0"))
            self.tbl_legs.setItem(row, 3, QTableWidgetItem(f"{leg.tension_tonnes:.2f} t"))
            self.tbl_legs.setItem(row, 4, QTableWidgetItem(f"{leg.required_wll_tonnes:.2f} t"))
            self.tbl_legs.setItem(row, 5, QTableWidgetItem(leg.shackle_selected))

            status_item = QTableWidgetItem("PASS" if leg.is_angle_acceptable else "FAIL")
            if not leg.is_angle_acceptable:
                status_item.setForeground(QBrush(QColor("#ef4444")))
            elif not leg.is_angle_optimal:
                status_item.setForeground(QBrush(QColor("#f59e0b")))
            else:
                status_item.setForeground(QBrush(QColor("#10b981")))
            self.tbl_legs.setItem(row, 6, status_item)

        if res.is_compliant:
            self.lbl_status.setText(f"[OK] Rigging Safe: {res.recommended_crane_capacity_tonnes:.0f}t Crane WLL Required")
            self.lbl_status.setStyleSheet("color: #10b981; font-weight: bold;")
        else:
            self.lbl_status.setText("\u26a0 Warning: Rigging Sling Angle Violates ASME B30.9")
            self.lbl_status.setStyleSheet("color: #ef4444; font-weight: bold;")

    def _copy_report(self) -> None:
        clip = QApplication.clipboard()
        if clip:
            clip.setText(self.txt_report.toPlainText())
            self.btn_copy.setText("Copied!")
