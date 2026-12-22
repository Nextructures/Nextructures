"""
gui/dialogs/offshore_monopile_jtube_centralizer_dialog.py

Tekla Structures 2022 Parity Interactive CAD Dialog for Offshore Monopile Internal J-Tube Centralizer Clamp & Elastomeric Guide (Tekla Macro S41).
Shortcut: Ctrl+Alt+Shift+H.
"""

import os
from typing import Optional
import math
from PySide6.QtCore import Qt, Signal, QRectF, QPointF
from PySide6.QtGui import QPainter, QPen, QBrush, QColor, QFont
from PySide6.QtWidgets import (
    QDialog, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QTabWidget, QLabel, QPushButton, QDoubleSpinBox, QSpinBox,
    QComboBox, QGroupBox, QFormLayout
)

from core.offshore_monopile_jtube_centralizer_engine import (
    OffshoreMonopileJTubeCentralizerParameters, OffshoreMonopileJTubeCentralizerReport,
    OffshoreMonopileJTubeCentralizerEngine, CentralizerArrangement
)


class OffshoreMonopileJTubeCentralizerPreviewWidget(QWidget):
    """
    Real-time 2D CAD plan/cross-section canvas rendering the Monopile J-Tube Centralizer,
    curved monopile inner shell wall, radial standoff box arms, split collar clamp,
    chloroprene elastomeric damping liner, and central J-tube conduit.
    """

    def __init__(self, params: OffshoreMonopileJTubeCentralizerParameters, parent=None):
        super().__init__(parent)
        self.params = params
        self.report = OffshoreMonopileJTubeCentralizerEngine(params).calculate()
        self.setMinimumSize(460, 480)
        self.setStyleSheet("background-color: #0f172a; border-radius: 8px;")

    def update_data(self, params: OffshoreMonopileJTubeCentralizerParameters, report: OffshoreMonopileJTubeCentralizerReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()
        cx = w / 2.0
        cy = h * 0.50

        p = self.params
        r = self.report

        # Background grid
        painter.setPen(QPen(QColor("#1e293b"), 1, Qt.PenStyle.DotLine))
        for x in range(0, w, 40):
            painter.drawLine(x, 0, x, h)
        for y in range(0, h, 40):
            painter.drawLine(0, y, w, y)

        # Scale factor (centered on J-tube with radius out to monopile wall)
        r_monopile_wall_mm = (p.jtube_outer_dia_mm / 2.0) + p.standoff_arm_length_mm + 150.0
        scale = min((w * 0.40) / max(100.0, r_monopile_wall_mm), (h * 0.40) / max(100.0, r_monopile_wall_mm))

        # 1. Monopile Outer Arc
        r_mono_px = r_monopile_wall_mm * scale
        painter.setPen(QPen(QColor("#475569"), 3, Qt.PenStyle.DashDotLine))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawEllipse(QPointF(cx, cy), r_mono_px, r_mono_px)

        # 2. Radial Standoff Arms (Tripod 120 deg)
        arm_count = max(3, p.standoff_arm_count)
        arm_w_px = p.standoff_rhs_height_mm * scale * 1.5
        r_inner_clamp_mm = (p.jtube_outer_dia_mm / 2.0) + p.elastomer_liner_thk_mm + p.clamp_collar_thk_mm
        r_in_px = r_inner_clamp_mm * scale

        painter.setPen(QPen(QColor("#0284c7"), 2))
        painter.setBrush(QBrush(QColor("#0369a1")))

        for i in range(arm_count):
            angle = i * (2.0 * math.pi / arm_count)
            cos_a = math.cos(angle)
            sin_a = math.sin(angle)

            x1 = cx + r_in_px * cos_a
            y1 = cy + r_in_px * sin_a
            x2 = cx + r_mono_px * cos_a
            y2 = cy + r_mono_px * sin_a

            painter.drawLine(int(x1), int(y1), int(x2), int(y2))

            # Wall Footing Doubler Pad
            pad_w = 40.0
            painter.setPen(QPen(QColor("#38bdf8"), 2))
            painter.setBrush(QBrush(QColor("#0ea5e9")))
            painter.drawRect(QRectF(x2 - 10, y2 - 10, 20, 20))

        # 3. Outer Split Collar Steel Shell
        r_out_px = r_in_px
        painter.setPen(QPen(QColor("#38bdf8"), 2))
        painter.setBrush(QBrush(QColor("#334155")))
        painter.drawEllipse(QPointF(cx, cy), r_out_px, r_out_px)

        # 4. Chloroprene Elastomer Damping Liner
        r_el_px = ((p.jtube_outer_dia_mm / 2.0) + p.elastomer_liner_thk_mm) * scale
        painter.setPen(QPen(QColor("#0f172a"), 2))
        painter.setBrush(QBrush(QColor("#1e293b")))
        painter.drawEllipse(QPointF(cx, cy), r_el_px, r_el_px)

        # 5. Central J-Tube Conduit (24" OD)
        r_tube_px = (p.jtube_outer_dia_mm / 2.0) * scale
        painter.setPen(QPen(QColor("#f59e0b"), 2))
        painter.setBrush(QBrush(QColor("#d97706")))
        painter.drawEllipse(QPointF(cx, cy), r_tube_px, r_tube_px)

        # Inner Bore
        r_bore_px = ((p.jtube_outer_dia_mm / 2.0) - p.jtube_wall_thk_mm) * scale
        painter.setPen(QPen(QColor("#f59e0b"), 1))
        painter.setBrush(QBrush(QColor("#0f172a")))
        painter.drawEllipse(QPointF(cx, cy), r_bore_px, r_bore_px)

        # 6. Split Bolting Flanges & Studs (Left & Right)
        flange_x1 = cx - r_out_px - 20
        flange_x2 = cx + r_out_px
        painter.setPen(QPen(QColor("#f8fafc"), 2))
        painter.setBrush(QBrush(QColor("#64748b")))
        painter.drawRect(QRectF(flange_x1, cy - 15, 20, 30))
        painter.drawRect(QRectF(flange_x2, cy - 15, 20, 30))

        # Bolt dots
        painter.setBrush(QBrush(QColor("#f1f5f9")))
        painter.drawEllipse(QPointF(flange_x1 + 10, cy), 3, 3)
        painter.drawEllipse(QPointF(flange_x2 + 10, cy), 3, 3)

        # 7. Status HUD Badge
        util = r.overall_utilization
        badge_bg = QColor("#15803d") if util <= 1.0 else QColor("#b91c1c")
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(badge_bg))
        painter.drawRoundedRect(QRectF(15, 15, 310, 48), 6, 6)

        painter.setPen(QPen(QColor("#ffffff")))
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.drawText(25, 34, f"DNV-ST-0126: {r.status} (Util: {util:.3f})")
        painter.setFont(QFont("Segoe UI", 8))
        painter.drawText(25, 52, f"Gov: {r.governing_mode} | Clamp F: {r.total_clamping_normal_force_kn:.0f} kN")


class OffshoreMonopileJTubeCentralizerDialog(QDialog):
    """
    Parametric dialog for Offshore Monopile Internal J-Tube Centralizer Clamp & Elastomeric Guide (Tekla Macro S41).
    """
    centralizer_applied = Signal(dict)

    def __init__(self, target_obj: Optional[dict] = None, parent=None):
        super().__init__(parent)
        self.target_obj = target_obj or {}
        self.params = OffshoreMonopileJTubeCentralizerParameters()
        self._updating = False

        self.setWindowTitle("Offshore Monopile Internal J-Tube Centralizer Guide Clamp (Macro S41)")
        self.setMinimumSize(850, 620)
        self.setStyleSheet("""
            QDialog { background-color: #0f172a; color: #f8fafc; }
            QTabWidget::pane { border: 1px solid #334155; background-color: #1e293b; border-radius: 6px; }
            QTabBar::tab { background-color: #0f172a; color: #94a3b8; padding: 8px 16px; border-top-left-radius: 4px; border-top-right-radius: 4px; }
            QTabBar::tab:selected { background-color: #1e293b; color: #38bdf8; font-weight: bold; }
            QGroupBox { border: 1px solid #334155; border-radius: 6px; margin-top: 10px; font-weight: bold; color: #38bdf8; padding-top: 10px; }
            QLabel { color: #f8fafc; }
            QDoubleSpinBox, QSpinBox, QComboBox { background-color: #0f172a; border: 1px solid #475569; color: #f8fafc; border-radius: 4px; padding: 4px; }
            QPushButton { background-color: #0284c7; color: white; border-radius: 4px; padding: 8px 16px; font-weight: bold; }
            QPushButton:hover { background-color: #0369a1; }
        """)

        self._build_ui()
        self._sync_inputs_from_params()
        self._recalculate()

    def _build_ui(self):
        main_layout = QHBoxLayout(self)

        left_panel = QVBoxLayout()
        self.tabs = QTabWidget()

        # Tab 1: Centralizer Geometry
        tab_geom = QWidget()
        form_geom = QFormLayout(tab_geom)

        self.combo_arr = QComboBox()
        for a in CentralizerArrangement:
            self.combo_arr.addItem(a.value.replace("_", " "), a)
        self.combo_arr.currentIndexChanged.connect(self._on_param_changed)
        form_geom.addRow("Arrangement:", self.combo_arr)

        self.spin_jtube_dia = QDoubleSpinBox()
        self.spin_jtube_dia.setRange(200.0, 1200.0)
        self.spin_jtube_dia.setSuffix(" mm")
        self.spin_jtube_dia.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("J-Tube Pipe OD:", self.spin_jtube_dia)

        self.spin_collar_w = QDoubleSpinBox()
        self.spin_collar_w.setRange(300.0, 1200.0)
        self.spin_collar_w.setSuffix(" mm")
        self.spin_collar_w.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Clamp Collar Width:", self.spin_collar_w)

        self.spin_collar_t = QDoubleSpinBox()
        self.spin_collar_t.setRange(15.0, 80.0)
        self.spin_collar_t.setSuffix(" mm")
        self.spin_collar_t.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Clamp Collar Thickness:", self.spin_collar_t)

        self.spin_liner_t = QDoubleSpinBox()
        self.spin_liner_t.setRange(10.0, 60.0)
        self.spin_liner_t.setSuffix(" mm")
        self.spin_liner_t.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Elastomer Liner Thk:", self.spin_liner_t)

        self.tabs.addTab(tab_geom, "Centralizer Geometry")

        # Tab 2: Standoff Arms & Loads
        tab_arm = QWidget()
        form_arm = QFormLayout(tab_arm)

        self.spin_arm_len = QDoubleSpinBox()
        self.spin_arm_len.setRange(500.0, 3000.0)
        self.spin_arm_len.setSuffix(" mm")
        self.spin_arm_len.valueChanged.connect(self._on_param_changed)
        form_arm.addRow("Standoff Arm Length:", self.spin_arm_len)

        self.spin_bolt_preload = QDoubleSpinBox()
        self.spin_bolt_preload.setRange(100.0, 1000.0)
        self.spin_bolt_preload.setSuffix(" kN")
        self.spin_bolt_preload.valueChanged.connect(self._on_param_changed)
        form_arm.addRow("M36 Bolt Preload:", self.spin_bolt_preload)

        self.spin_drag_load = QDoubleSpinBox()
        self.spin_drag_load.setRange(20.0, 800.0)
        self.spin_drag_load.setSuffix(" kN")
        self.spin_drag_load.valueChanged.connect(self._on_param_changed)
        form_arm.addRow("Hydrodynamic Drag Load:", self.spin_drag_load)

        self.spin_slip_load = QDoubleSpinBox()
        self.spin_slip_load.setRange(50.0, 1200.0)
        self.spin_slip_load.setSuffix(" kN")
        self.spin_slip_load.valueChanged.connect(self._on_param_changed)
        form_arm.addRow("Vertical Slip Load:", self.spin_slip_load)

        self.tabs.addTab(tab_arm, "Standoff & Loads")

        left_panel.addWidget(self.tabs)

        self.lbl_status = QLabel("Calculating...")
        self.lbl_status.setStyleSheet("padding: 6px; font-weight: bold; border-radius: 4px;")
        left_panel.addWidget(self.lbl_status)

        btn_layout = QHBoxLayout()
        self.btn_apply = QPushButton("Apply (Ctrl+Alt+Shift+H)")
        self.btn_apply.clicked.connect(self._on_apply)
        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.reject)
        btn_layout.addWidget(self.btn_apply)
        btn_layout.addWidget(self.btn_close)
        left_panel.addLayout(btn_layout)

        main_layout.addLayout(left_panel, stretch=1)

        self.preview = OffshoreMonopileJTubeCentralizerPreviewWidget(self.params)
        main_layout.addWidget(self.preview, stretch=1)

    def _sync_inputs_from_params(self):
        self._updating = True
        p = self.params
        idx = self.combo_arr.findData(p.arrangement)
        if idx >= 0:
            self.combo_arr.setCurrentIndex(idx)
        self.spin_jtube_dia.setValue(p.jtube_outer_dia_mm)
        self.spin_collar_w.setValue(p.clamp_collar_width_mm)
        self.spin_collar_t.setValue(p.clamp_collar_thk_mm)
        self.spin_liner_t.setValue(p.elastomer_liner_thk_mm)
        self.spin_arm_len.setValue(p.standoff_arm_length_mm)
        self.spin_bolt_preload.setValue(p.bolt_preload_kn)
        self.spin_drag_load.setValue(p.hydrodynamic_transverse_drag_kn)
        self.spin_slip_load.setValue(p.vertical_vibration_slip_load_kn)
        self._updating = False

    def _on_param_changed(self):
        if self._updating:
            return
        p = self.params
        p.arrangement = self.combo_arr.currentData()
        p.jtube_outer_dia_mm = self.spin_jtube_dia.value()
        p.clamp_collar_width_mm = self.spin_collar_w.value()
        p.clamp_collar_thk_mm = self.spin_collar_t.value()
        p.elastomer_liner_thk_mm = self.spin_liner_t.value()
        p.standoff_arm_length_mm = self.spin_arm_len.value()
        p.bolt_preload_kn = self.spin_bolt_preload.value()
        p.hydrodynamic_transverse_drag_kn = self.spin_drag_load.value()
        p.vertical_vibration_slip_load_kn = self.spin_slip_load.value()
        self._recalculate()

    def _recalculate(self):
        engine = OffshoreMonopileJTubeCentralizerEngine(self.params)
        report = engine.calculate()
        self.preview.update_data(self.params, report)

        bg = "#15803d" if report.status == "PASS" else "#b91c1c"
        self.lbl_status.setStyleSheet(f"background-color: {bg}; color: white; padding: 6px; font-weight: bold; border-radius: 4px;")
        self.lbl_status.setText(f"{report.status} | Util: {report.overall_utilization:.3f} | Gov: {report.governing_mode}")

    def _on_apply(self):
        self.centralizer_applied.emit({
            "component_type": "OFFSHORE_MONOPILE_JTUBE_CENTRALIZER_S41",
            "macro_number": 41,
            "params": self.params,
            "target_obj": self.target_obj
        })
        self.accept()
