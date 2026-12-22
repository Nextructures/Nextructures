"""
sag_rod_dialog.py

Tekla Structures Component 74 Sag Rods & Anti-Sag Purlin Bracing System Dialog.
Generates anti-sag threaded rods connecting cold-formed Z/C purlin webs,
ridge apex diagonal cross-ties, fly bracings, and eaves strut anchorage.
"""

import os
from typing import Optional, List, Dict, Any
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QComboBox,
    QDoubleSpinBox, QSpinBox, QCheckBox, QGroupBox, QWidget, QFileDialog,
    QMessageBox
)
from PySide6.QtCore import Qt, QPointF, QRectF, Signal
from PySide6.QtGui import (
    QPainter, QPen, QBrush, QColor, QFont
)

from core.connections import SagRod74Connection


class SagRodPreviewWidget(QWidget):
    """2D CAD canvas rendering the purlin bay with sag rods, apex ties, and fly bracings."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setMinimumSize(500, 260)
        self.rod_diameter: float = 16.0
        self.rod_pattern: str = "ONE_ROW"
        self.bay_length: float = 6000.0
        self.purlin_spacing: float = 1400.0
        self.num_purlin_lines: int = 4
        self.has_apex_tie: bool = True
        self.has_fly_bracing: bool = True
        self.connection: Optional[SagRod74Connection] = None

    def set_connection(self, conn: SagRod74Connection) -> None:
        self.connection = conn
        self.rod_diameter = conn.rod_diameter
        self.rod_pattern = conn.rod_pattern
        self.bay_length = conn.bay_length
        self.purlin_spacing = conn.purlin_spacing
        self.num_purlin_lines = conn.num_purlin_lines
        self.has_apex_tie = conn.has_apex_tie
        self.has_fly_bracing = conn.has_fly_bracing
        self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Background
        painter.fillRect(self.rect(), QColor("#0f172a"))

        w = self.width()
        h = self.height()
        pad_x = 50.0
        pad_y = 40.0

        painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(15, 20, f"ROOF BAY ANTI-SAG BRACING LAYOUT (SPAN: {self.bay_length:.0f} mm)")

        avail_w = w - 2 * pad_x
        avail_h = h - 2 * pad_y

        scale_x = avail_w / max(1.0, self.bay_length)
        total_purlin_span = max(1.0, (self.num_purlin_lines - 1) * self.purlin_spacing)
        scale_y = avail_h / total_purlin_span

        # Draw Rafters at left and right boundaries
        painter.setPen(QPen(QColor("#64748b"), 3.5))
        painter.drawLine(QPointF(pad_x, pad_y - 10), QPointF(pad_x, pad_y + avail_h + 10))
        painter.drawLine(QPointF(pad_x + avail_w, pad_y - 10), QPointF(pad_x + avail_w, pad_y + avail_h + 10))

        painter.setFont(QFont("Segoe UI", 7))
        painter.setPen(QColor("#64748b"))
        painter.drawText(int(pad_x - 35), int(pad_y + avail_h / 2.0), "RAFTER")
        painter.drawText(int(pad_x + avail_w + 5), int(pad_y + avail_h / 2.0), "RAFTER")

        # Draw Purlin lines (Z-sections) running horizontally across bay
        painter.setPen(QPen(QColor("#eab308"), 2.0))
        for p_idx in range(self.num_purlin_lines):
            py = pad_y + (self.num_purlin_lines - 1 - p_idx) * self.purlin_spacing * scale_y
            painter.drawLine(QPointF(pad_x, py), QPointF(pad_x + avail_w, py))

            # Purlin label
            painter.setFont(QFont("Segoe UI", 7, QFont.Weight.Bold))
            painter.setPen(QColor("#fbbf24"))
            painter.drawText(int(pad_x + 10), int(py - 4), f"Purlin {p_idx + 1}")
            painter.setPen(QPen(QColor("#eab308"), 2.0))

        # Draw Sag Rod Lines (Cyan)
        if self.connection:
            painter.setPen(QPen(QColor("#38bdf8"), 2.0))
            for rod in self.connection.sag_rods:
                rx = pad_x + rod["x"] * scale_x
                ry1 = pad_y + (self.num_purlin_lines - 1) * self.purlin_spacing * scale_y - (rod["start_y"] * scale_y)
                ry2 = pad_y + (self.num_purlin_lines - 1) * self.purlin_spacing * scale_y - (rod["end_y"] * scale_y)

                painter.drawLine(QPointF(rx, ry1), QPointF(rx, ry2))

                # Nut & washer dots at purlin intersections
                painter.setBrush(QBrush(QColor("#f8fafc")))
                painter.drawEllipse(QPointF(rx, ry1), 3.0, 3.0)
                painter.drawEllipse(QPointF(rx, ry2), 3.0, 3.0)

            # Draw Apex Diagonal Ties (Violet)
            painter.setPen(QPen(QColor("#c084fc"), 1.8, Qt.PenStyle.DashLine))
            top_py = pad_y
            for tie in self.connection.apex_ties:
                x1 = pad_x + tie["start_pt"][0] * scale_x
                x2 = pad_x + tie["end_pt"][0] * scale_x
                painter.drawLine(QPointF(x1, top_py), QPointF(x2, top_py - 25.0))

            # Draw Fly Bracing Struts (Rose)
            painter.setPen(QPen(QColor("#f43f5e"), 2.2))
            for fb in self.connection.fly_braces:
                fx = pad_x + fb["x"] * scale_x
                f_py = pad_y + (self.num_purlin_lines - 1) * self.purlin_spacing * scale_y - (fb["purlin_y"] * scale_y)
                # Inclined strut from rafter to purlin
                dir_x = 30.0 if fb["x"] == 0.0 else -30.0
                painter.drawLine(QPointF(fx, f_py), QPointF(fx + dir_x, f_py + 25.0))


class SagRodDialog(QDialog):
    """Tekla Structures Dialog for Component 74 Sag Rods & Anti-Sag System."""

    sag_rod_applied = Signal(dict)

    def __init__(
        self,
        sag_data: Optional[Dict[str, Any]] = None,
        parent: Optional[QWidget] = None
    ):
        super().__init__(parent)
        self.setWindowTitle("Sag Rods & Anti-Sag Purlin Bracing System (Component 74)")
        self.resize(780, 560)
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

        self.sag_data = sag_data or {}
        self.connection: Optional[SagRod74Connection] = None

        self._setup_ui()
        self._recalculate()

    def _setup_ui(self) -> None:
        main_layout = QVBoxLayout(self)

        # 2D CAD Preview Canvas
        self.preview_canvas = SagRodPreviewWidget(self)
        main_layout.addWidget(self.preview_canvas)

        # Controls Layout
        ctrl_layout = QHBoxLayout()

        # --- Group 1: Bay & Purlin Geometry ---
        grp_bay = QGroupBox("Roof Bay Geometry", self)
        lay_bay = QVBoxLayout(grp_bay)

        h_span = QHBoxLayout()
        h_span.addWidget(QLabel("Bay Span (mm):"))
        self.spin_bay = QDoubleSpinBox(self)
        self.spin_bay.setRange(2000.0, 15000.0)
        self.spin_bay.setValue(6000.0)
        self.spin_bay.valueChanged.connect(self._recalculate)
        h_span.addWidget(self.spin_bay)
        lay_bay.addLayout(h_span)

        h_sp = QHBoxLayout()
        h_sp.addWidget(QLabel("Purlin Spacing (mm):"))
        self.spin_sp = QDoubleSpinBox(self)
        self.spin_sp.setRange(600.0, 3000.0)
        self.spin_sp.setValue(1400.0)
        self.spin_sp.valueChanged.connect(self._recalculate)
        h_sp.addWidget(self.spin_sp)
        lay_bay.addLayout(h_sp)

        h_np = QHBoxLayout()
        h_np.addWidget(QLabel("Purlin Lines:"))
        self.spin_np = QSpinBox(self)
        self.spin_np.setRange(2, 12)
        self.spin_np.setValue(4)
        self.spin_np.valueChanged.connect(self._recalculate)
        h_np.addWidget(self.spin_np)
        lay_bay.addLayout(h_np)

        ctrl_layout.addWidget(grp_bay)

        # --- Group 2: Sag Rod Pattern & Size ---
        grp_rod = QGroupBox("Anti-Sag Rods", self)
        lay_rod = QVBoxLayout(grp_rod)

        h_pat = QHBoxLayout()
        h_pat.addWidget(QLabel("Pattern:"))
        self.combo_pat = QComboBox(self)
        self.combo_pat.addItems(["ONE_ROW (Mid-Span)", "TWO_ROWS (Third Points)", "THREE_ROWS (Quarter Points)"])
        self.combo_pat.currentIndexChanged.connect(self._recalculate)
        h_pat.addWidget(self.combo_pat)
        lay_rod.addLayout(h_pat)

        h_dia = QHBoxLayout()
        h_dia.addWidget(QLabel("Rod Size:"))
        self.combo_dia = QComboBox(self)
        self.combo_dia.addItems(["M12", "M16", "M20"])
        self.combo_dia.setCurrentText("M16")
        self.combo_dia.currentIndexChanged.connect(self._recalculate)
        h_dia.addWidget(self.combo_dia)
        lay_rod.addLayout(h_dia)

        ctrl_layout.addWidget(grp_rod)

        # --- Group 3: Apex & Fly Bracing ---
        grp_ties = QGroupBox("Ridge & Fly Bracing", self)
        lay_ties = QVBoxLayout(grp_ties)

        self.chk_apex = QCheckBox("Ridge Apex Diagonal Ties", self)
        self.chk_apex.setChecked(True)
        self.chk_apex.stateChanged.connect(self._recalculate)
        lay_ties.addWidget(self.chk_apex)

        self.chk_fly = QCheckBox("Rafter Fly Bracing (L50x5)", self)
        self.chk_fly.setChecked(True)
        self.chk_fly.stateChanged.connect(self._recalculate)
        lay_ties.addWidget(self.chk_fly)

        ctrl_layout.addWidget(grp_ties)

        main_layout.addLayout(ctrl_layout)

        # KPI Summary Banner
        self.lbl_kpi = QLabel("Rods: 0 | Total Weight: 0 kg", self)
        self.lbl_kpi.setStyleSheet("""
            background-color: #1e293b;
            color: #38bdf8;
            font-weight: bold;
            font-size: 12px;
            padding: 8px;
            border-radius: 4px;
        """)
        main_layout.addWidget(self.lbl_kpi)

        # Bottom Action Bar
        bar = QHBoxLayout()
        bar.addStretch()

        btn_cancel = QPushButton("Close", self)
        btn_cancel.setStyleSheet("background-color: #475569;")
        btn_cancel.clicked.connect(self.reject)
        bar.addWidget(btn_cancel)

        btn_apply = QPushButton("Apply Sag Rod System", self)
        btn_apply.clicked.connect(self._on_apply)
        bar.addWidget(btn_apply)

        main_layout.addLayout(bar)

    def _recalculate(self) -> None:
        pat_str = "ONE_ROW"
        if "TWO_ROWS" in self.combo_pat.currentText():
            pat_str = "TWO_ROWS"
        elif "THREE_ROWS" in self.combo_pat.currentText():
            pat_str = "THREE_ROWS"

        dia_val = float(self.combo_dia.currentText().replace("M", ""))
        bay_l = self.spin_bay.value()
        p_sp = self.spin_sp.value()
        n_p = self.spin_np.value()
        has_apex = self.chk_apex.isChecked()
        has_fly = self.chk_fly.isChecked()

        self.connection = SagRod74Connection(
            rod_diameter=dia_val,
            rod_pattern=pat_str,
            bay_length=bay_l,
            purlin_spacing=p_sp,
            num_purlin_lines=n_p,
            has_apex_tie=has_apex,
            has_fly_bracing=has_fly,
            has_eaves_strut=True
        )

        self.preview_canvas.set_connection(self.connection)

        self.lbl_kpi.setText(
            f"Sag Rod Lines: {self.connection.build()['num_rod_lines']} | "
            f"Total Rods: {len(self.connection.sag_rods)} | "
            f"Apex Ties: {len(self.connection.apex_ties)} | "
            f"Fly Braces: {len(self.connection.fly_braces)} | "
            f"System Weight: {self.connection.total_weight_kg:.1f} kg"
        )

    def _on_apply(self) -> None:
        if self.connection:
            self.sag_rod_applied.emit({
                "macro": 74,
                "sag_rods": self.connection.sag_rods,
                "apex_ties": self.connection.apex_ties,
                "fly_braces": self.connection.fly_braces,
                "total_weight_kg": self.connection.total_weight_kg
            })
        self.accept()
