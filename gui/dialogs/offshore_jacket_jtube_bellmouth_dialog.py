"""
gui/dialogs/offshore_jacket_jtube_bellmouth_dialog.py

Tekla Structures 2022 Parity Interactive Dialog for Offshore Wind Jacket J-Tube
Dynamic Export Cable Clamp & Bellmouth Node (Tekla Component S51).
Keyboard Shortcut: Ctrl+Alt+Shift+4
"""

from typing import Optional
from PySide6.QtCore import Qt, Signal, QRectF, QPointF
from PySide6.QtGui import QColor, QPainter, QPen, QBrush, QFont
from PySide6.QtWidgets import (
    QDialog, QWidget, QVBoxLayout, QHBoxLayout, QTabWidget,
    QGroupBox, QFormLayout, QLabel, QDoubleSpinBox, QSpinBox,
    QComboBox, QPushButton
)

from core.offshore_jacket_jtube_bellmouth_engine import (
    OffshoreJacketJTubeBellmouthParameters, OffshoreJacketJTubeBellmouthReport,
    OffshoreJacketJTubeBellmouthEngine, JTubeClampArrangement
)


class OffshoreJacketJTubeBellmouthPreviewWidget(QWidget):
    """2D Live CAD preview canvas for Jacket J-Tube & Bellmouth Node (Component S51)."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = OffshoreJacketJTubeBellmouthParameters()
        self.engine = OffshoreJacketJTubeBellmouthEngine(self.params)
        self.report = self.engine.calculate()
        self.setMinimumHeight(240)

    def set_data(self, params: OffshoreJacketJTubeBellmouthParameters, report: OffshoreJacketJTubeBellmouthReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()

        # Deep Ocean Background
        painter.fillRect(0, 0, w, h, QColor("#081120"))
        cx = w * 0.45
        cy = h * 0.48

        # Background grid
        painter.setPen(QPen(QColor("#1e293b"), 1, Qt.PenStyle.DotLine))
        for x in range(0, w, 40):
            painter.drawLine(x, 0, x, h)
        for y in range(0, h, 40):
            painter.drawLine(0, y, w, y)

        scale = min(w / 8000.0, h / 32000.0)

        # Seabed Mudline Level (Dashed Ochre)
        mudline_y = h - 35.0
        painter.setPen(QPen(QColor("#78350f"), 1.5, Qt.PenStyle.DashLine))
        painter.drawLine(QPointF(0, mudline_y), QPointF(w, mudline_y))
        painter.setFont(QFont("Segoe UI", 6))
        painter.setPen(QColor("#d97706"))
        painter.drawText(QPointF(12, mudline_y - 4), "SEABED MUDLINE")

        # 1. Main Tubular Jacket Leg Chord (Vertical Column on Left)
        leg_w_px = max(24.0, min(50.0, self.params.jacket_leg_od_mm * scale))
        leg_x = cx - 120.0
        leg_h_px = mudline_y - 20.0

        painter.setPen(QPen(QColor("#1e3a8a"), 2))
        painter.setBrush(QBrush(QColor(30, 58, 138, 140)))
        painter.drawRect(QRectF(leg_x, 20.0, leg_w_px, leg_h_px))

        # 2. Main J-Tube Curved Conduit Pipe
        jtube_w_px = max(8.0, min(16.0, self.params.jtube_od_mm * scale))
        standoff_px = max(35.0, min(80.0, self.params.clamp_standoff_distance_mm * scale))
        j_x = leg_x + leg_w_px + standoff_px

        painter.setPen(QPen(QColor("#0284c7"), 2))
        painter.setBrush(QBrush(QColor(2, 132, 199, 160)))

        # Vertical shank of J-Tube
        bend_start_y = mudline_y - 90.0
        painter.drawRect(QRectF(j_x, 20.0, jtube_w_px, bend_start_y - 20.0))

        # Curved sweep radius to bottom right exit
        rad_px = max(40.0, min(90.0, self.params.jtube_bend_radius_mm * scale))
        painter.drawArc(QRectF(j_x - rad_px, bend_start_y - rad_px, rad_px * 2, rad_px * 2), 270 * 16, 90 * 16)

        # 3. Flared Trumpet Bellmouth Entry Nozzle (Mudline Exit)
        bell_exit_w = max(18.0, min(40.0, self.params.bellmouth_exit_dia_mm * scale))
        bell_x = j_x + rad_px - 10.0
        bell_y = mudline_y - 15.0

        painter.setPen(QPen(QColor("#38bdf8"), 2))
        painter.setBrush(QBrush(QColor(56, 189, 248, 180)))
        painter.drawPolygon([
            QPointF(bell_x, bell_y - 20.0),
            QPointF(bell_x + 10.0, bell_y - 20.0),
            QPointF(bell_x + 25.0, bell_y),
            QPointF(bell_x - 15.0, bell_y)
        ])

        painter.setFont(QFont("Segoe UI", 6, QFont.Weight.Bold))
        painter.setPen(QColor("#7dd3fc"))
        painter.drawText(QPointF(bell_x - 20, bell_y + 16), "BELLMOUTH NOZZLE")

        # 4. Split-Collar Band Clamps (4x Assemblies along Leg)
        clamp_steps = [0.20, 0.45, 0.70, 0.90]
        for frac in clamp_steps:
            cy_clamp = 20.0 + (bend_start_y - 20.0) * frac

            # Standoff connecting strut
            painter.setPen(QPen(QColor("#64748b"), 2))
            painter.drawLine(QPointF(leg_x + leg_w_px, cy_clamp), QPointF(j_x, cy_clamp))

            # Clamp band around leg
            painter.setPen(QPen(QColor("#f59e0b"), 2))
            painter.setBrush(QBrush(QColor(245, 158, 11, 190)))
            painter.drawRect(QRectF(leg_x - 3, cy_clamp - 8, leg_w_px + 6, 16))

            # Neoprene liner
            painter.setPen(QPen(QColor("#0f172a"), 1))
            painter.setBrush(QBrush(QColor("#0f172a")))
            painter.drawRect(QRectF(leg_x, cy_clamp - 5, leg_w_px, 10))

            # Preloaded clamping stud bolts
            painter.setPen(QPen(QColor("#fbbf24"), 2))
            painter.drawEllipse(QPointF(leg_x - 6, cy_clamp), 2, 2)
            painter.drawEllipse(QPointF(leg_x + leg_w_px + 6, cy_clamp), 2, 2)

        # 5. Articulated Cable Centralizer Collar
        painter.setPen(QPen(QColor("#10b981"), 2))
        painter.setBrush(QBrush(QColor(16, 185, 129, 180)))
        painter.drawRect(QRectF(bell_x - 8, bell_y - 35.0, 16, 12))

        # Title & Engineering Overlay
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QColor("#38bdf8"))
        painter.drawText(12, 20, "OFFSHORE JACKET J-TUBE & BELLMOUTH NODE (S51)")

        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(12, 38, f"Conduit Pipe \u00d8{self.params.jtube_od_mm:.0f}x{self.params.jtube_wt_mm:.1f}mm (MBR {self.params.jtube_bend_radius_mm/1000:.1f}m) | Bellmouth \u00d8{self.params.bellmouth_exit_dia_mm:.0f}mm | Jacket Leg \u00d8{self.params.jacket_leg_od_mm:.0f}mm")
        painter.drawText(12, 54, f"J-Tube Bending Util: {self.report.jtube_bending_utilization:.2f} | Ovalization: {self.report.jtube_ovalization_pct:.2f}% (Util {self.report.ovalization_utilization:.2f}) | Clamp Slip Util: {self.report.clamp_slip_utilization:.2f}")

        # Status Badge
        badge_color = QColor("#10b981") if self.report.status == "PASS" else QColor("#ef4444")
        painter.setPen(QPen(badge_color, 2))
        painter.setBrush(QBrush(QColor(badge_color.red(), badge_color.green(), badge_color.blue(), 50)))
        painter.drawRoundedRect(QRectF(w - 120, 10, 108, 28), 4, 4)
        painter.setPen(badge_color)
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.drawText(w - 110, 28, f"{self.report.status} ({(self.report.overall_utilization*100):.0f}%)")


class OffshoreJacketJTubeBellmouthDialog(QDialog):
    """Tekla Structures Dialog for Jacket J-Tube & Bellmouth Node (Component S51)."""

    applied = Signal(object)
    create_elements_requested = Signal(object)
    jtube_applied = Signal(object)
    bellmouth_applied = Signal(object)

    def __init__(self, params: Optional[OffshoreJacketJTubeBellmouthParameters] = None, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = params or OffshoreJacketJTubeBellmouthParameters()
        self.setWindowTitle("Offshore Wind Jacket J-Tube & Bellmouth Node (S51) [Ctrl+Alt+Shift+4]")
        self.resize(890, 640)
        self.setStyleSheet("""
            QDialog { background-color: #1e293b; color: #f8fafc; }
            QTabWidget::pane { border: 1px solid #334155; background-color: #0f172a; }
            QTabBar::tab { background-color: #1e293b; color: #94a3b8; padding: 8px 16px; border: 1px solid #334155; }
            QTabBar::tab:selected { background-color: #0f172a; color: #38bdf8; font-weight: bold; }
            QGroupBox { border: 1px solid #334155; border-radius: 4px; margin-top: 10px; font-weight: bold; color: #38bdf8; }
            QGroupBox::title { subcontrol-origin: margin; left: 8px; padding: 0 4px; }
            QLabel { color: #f8fafc; font-size: 11px; }
            QLineEdit, QDoubleSpinBox, QSpinBox, QComboBox {
                background-color: #0f172a; border: 1px solid #334155; color: #f8fafc;
                border-radius: 3px; padding: 3px 6px; font-size: 11px;
            }
            QLineEdit:focus, QDoubleSpinBox:focus, QSpinBox:focus, QComboBox:focus { border: 1px solid #38bdf8; }
            QPushButton {
                background-color: #0284c7; color: white; border-radius: 4px;
                padding: 6px 14px; font-weight: bold; font-size: 11px;
            }
            QPushButton:hover { background-color: #0369a1; }
            QPushButton#secondaryBtn { background-color: #334155; }
            QPushButton#secondaryBtn:hover { background-color: #475569; }
        """)

        self._build_ui()
        self._recalculate()

    def _build_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(12, 12, 12, 12)
        main_layout.setSpacing(10)

        # 2D Live Preview Canvas
        self.preview_widget = OffshoreJacketJTubeBellmouthPreviewWidget(self)
        main_layout.addWidget(self.preview_widget, stretch=1)

        # Tab Widget
        self.tabs = QTabWidget(self)

        # Tab 1: J-Tube & Bellmouth
        tab_j = QWidget()
        lay_j = QVBoxLayout(tab_j)
        grp_j = QGroupBox("J-Tube Curved Conduit & Mudline Bellmouth")
        f_j = QFormLayout(grp_j)

        self.spin_j_od = QDoubleSpinBox()
        self.spin_j_od.setRange(250.0, 900.0)
        self.spin_j_od.setValue(self.params.jtube_od_mm)
        self.spin_j_od.setSuffix(" mm")
        self.spin_j_od.valueChanged.connect(self._on_param_change)
        f_j.addRow("J-Tube Conduit Outer Diameter:", self.spin_j_od)

        self.spin_j_wt = QDoubleSpinBox()
        self.spin_j_wt.setRange(10.0, 50.0)
        self.spin_j_wt.setValue(self.params.jtube_wt_mm)
        self.spin_j_wt.setSuffix(" mm")
        self.spin_j_wt.valueChanged.connect(self._on_param_change)
        f_j.addRow("J-Tube Wall Thickness:", self.spin_j_wt)

        self.spin_mbr = QDoubleSpinBox()
        self.spin_mbr.setRange(1500.0, 8000.0)
        self.spin_mbr.setValue(self.params.jtube_bend_radius_mm)
        self.spin_mbr.setSuffix(" mm")
        self.spin_mbr.valueChanged.connect(self._on_param_change)
        f_j.addRow("Minimum Bend Radius (MBR):", self.spin_mbr)

        self.spin_j_len = QDoubleSpinBox()
        self.spin_j_len.setRange(10000.0, 60000.0)
        self.spin_j_len.setValue(self.params.jtube_total_length_mm)
        self.spin_j_len.setSuffix(" mm")
        self.spin_j_len.valueChanged.connect(self._on_param_change)
        f_j.addRow("J-Tube Total Height:", self.spin_j_len)

        self.spin_bell_od = QDoubleSpinBox()
        self.spin_bell_od.setRange(500.0, 1800.0)
        self.spin_bell_od.setValue(self.params.bellmouth_exit_dia_mm)
        self.spin_bell_od.setSuffix(" mm")
        self.spin_bell_od.valueChanged.connect(self._on_param_change)
        f_j.addRow("Bellmouth Flare Exit Diameter:", self.spin_bell_od)

        self.spin_bell_t = QDoubleSpinBox()
        self.spin_bell_t.setRange(12.0, 60.0)
        self.spin_bell_t.setValue(self.params.bellmouth_wall_thk_mm)
        self.spin_bell_t.setSuffix(" mm")
        self.spin_bell_t.valueChanged.connect(self._on_param_change)
        f_j.addRow("Bellmouth Shell Thickness:", self.spin_bell_t)

        lay_j.addWidget(grp_j)
        self.tabs.addTab(tab_j, "J-Tube & Bellmouth")

        # Tab 2: Jacket Clamps & Bolts
        tab_cl = QWidget()
        lay_cl = QVBoxLayout(tab_cl)
        grp_c = QGroupBox("Jacket Leg Split Collar Clamps & Stud Bolts")
        f_c = QFormLayout(grp_c)

        self.combo_type = QComboBox()
        self.combo_type.addItems([e.value for e in JTubeClampArrangement])
        self.combo_type.setCurrentText(self.params.clamp_type.value)
        self.combo_type.currentTextChanged.connect(self._on_param_change)
        f_c.addRow("Clamp Arrangement:", self.combo_type)

        self.spin_leg_od = QDoubleSpinBox()
        self.spin_leg_od.setRange(1000.0, 4500.0)
        self.spin_leg_od.setValue(self.params.jacket_leg_od_mm)
        self.spin_leg_od.setSuffix(" mm")
        self.spin_leg_od.valueChanged.connect(self._on_param_change)
        f_c.addRow("Jacket Leg Outer Diameter:", self.spin_leg_od)

        self.spin_cl_w = QDoubleSpinBox()
        self.spin_cl_w.setRange(300.0, 1500.0)
        self.spin_cl_w.setValue(self.params.clamp_collar_width_mm)
        self.spin_cl_w.setSuffix(" mm")
        self.spin_cl_w.valueChanged.connect(self._on_param_change)
        f_c.addRow("Clamp Collar Band Width:", self.spin_cl_w)

        self.spin_standoff = QDoubleSpinBox()
        self.spin_standoff.setRange(400.0, 2000.0)
        self.spin_standoff.setValue(self.params.clamp_standoff_distance_mm)
        self.spin_standoff.setSuffix(" mm")
        self.spin_standoff.valueChanged.connect(self._on_param_change)
        f_c.addRow("Clear Standoff Distance:", self.spin_standoff)

        self.spin_cl_cnt = QSpinBox()
        self.spin_cl_cnt.setRange(2, 12)
        self.spin_cl_cnt.setValue(self.params.clamp_count)
        self.spin_cl_cnt.valueChanged.connect(self._on_param_change)
        f_c.addRow("Clamps Along Leg Count:", self.spin_cl_cnt)

        self.spin_b_dia = QDoubleSpinBox()
        self.spin_b_dia.setRange(24.0, 72.0)
        self.spin_b_dia.setValue(self.params.bolt_dia_mm)
        self.spin_b_dia.setSuffix(" mm")
        self.spin_b_dia.valueChanged.connect(self._on_param_change)
        f_c.addRow("Clamp Stud Bolt Diameter:", self.spin_b_dia)

        self.spin_b_preload = QDoubleSpinBox()
        self.spin_b_preload.setRange(100.0, 1500.0)
        self.spin_b_preload.setValue(self.params.bolt_preload_kn)
        self.spin_b_preload.setSuffix(" kN")
        self.spin_b_preload.valueChanged.connect(self._on_param_change)
        f_c.addRow("Bolt Preload Clamping Tension:", self.spin_b_preload)

        lay_cl.addWidget(grp_c)
        self.tabs.addTab(tab_cl, "Clamps & Bolts")

        # Tab 3: Cable & Metocean Loads
        tab_ld = QWidget()
        lay_ld = QVBoxLayout(tab_ld)
        grp_l = QGroupBox("Cable Pull-In Installation & Metocean Demands")
        f_l = QFormLayout(grp_l)

        self.spin_pull_t = QDoubleSpinBox()
        self.spin_pull_t.setRange(50.0, 1500.0)
        self.spin_pull_t.setValue(self.params.cable_pull_in_tension_kn)
        self.spin_pull_t.setSuffix(" kN")
        self.spin_pull_t.valueChanged.connect(self._on_param_change)
        f_l.addRow("Cable Pull-In Tension:", self.spin_pull_t)

        self.spin_drag = QDoubleSpinBox()
        self.spin_drag.setRange(20.0, 800.0)
        self.spin_drag.setValue(self.params.wave_current_drag_force_kn)
        self.spin_drag.setSuffix(" kN")
        self.spin_drag.valueChanged.connect(self._on_param_change)
        f_l.addRow("Wave/Current Hydrodynamic Drag:", self.spin_drag)

        self.spin_viv = QDoubleSpinBox()
        self.spin_viv.setRange(10.0, 400.0)
        self.spin_viv.setValue(self.params.vortex_induced_vibration_lift_kn)
        self.spin_viv.setSuffix(" kN")
        self.spin_viv.valueChanged.connect(self._on_param_change)
        f_l.addRow("Vortex Cross-Flow Dynamic Lift:", self.spin_viv)

        lay_ld.addWidget(grp_l)
        self.tabs.addTab(tab_ld, "Loads & Environment")

        main_layout.addWidget(self.tabs)

        # Action Buttons
        btn_layout = QHBoxLayout()
        self.btn_apply = QPushButton("Apply")
        self.btn_apply.clicked.connect(self._on_apply_clicked)

        self.btn_create_3d = QPushButton("Create 3D Component")
        self.btn_create_3d.clicked.connect(self._on_create_clicked)

        self.btn_close = QPushButton("Close")
        self.btn_close.setObjectName("secondaryBtn")
        self.btn_close.clicked.connect(self.reject)

        btn_layout.addStretch()
        btn_layout.addWidget(self.btn_apply)
        btn_layout.addWidget(self.btn_create_3d)
        btn_layout.addWidget(self.btn_close)
        main_layout.addLayout(btn_layout)

    def _on_param_change(self):
        self.params.clamp_type = JTubeClampArrangement(self.combo_type.currentText())
        self.params.jtube_od_mm = self.spin_j_od.value()
        self.params.jtube_wt_mm = self.spin_j_wt.value()
        self.params.jtube_bend_radius_mm = self.spin_mbr.value()
        self.params.jtube_total_length_mm = self.spin_j_len.value()
        self.params.bellmouth_exit_dia_mm = self.spin_bell_od.value()
        self.params.bellmouth_wall_thk_mm = self.spin_bell_t.value()
        self.params.jacket_leg_od_mm = self.spin_leg_od.value()
        self.params.clamp_collar_width_mm = self.spin_cl_w.value()
        self.params.clamp_standoff_distance_mm = self.spin_standoff.value()
        self.params.clamp_count = self.spin_cl_cnt.value()
        self.params.bolt_dia_mm = self.spin_b_dia.value()
        self.params.bolt_preload_kn = self.spin_b_preload.value()
        self.params.cable_pull_in_tension_kn = self.spin_pull_t.value()
        self.params.wave_current_drag_force_kn = self.spin_drag.value()
        self.params.vortex_induced_vibration_lift_kn = self.spin_viv.value()
        self._recalculate()

    def _recalculate(self):
        self.engine = OffshoreJacketJTubeBellmouthEngine(self.params)
        report = self.engine.calculate()
        self.preview_widget.set_data(self.params, report)

    def _on_apply_clicked(self):
        self._on_param_change()
        self.applied.emit(self.params)
        self.jtube_applied.emit(self.params)
        self.bellmouth_applied.emit(self.params)

    def _on_create_clicked(self):
        self._on_param_change()
        self.create_elements_requested.emit(self.params)
        self.applied.emit(self.params)
        self.jtube_applied.emit(self.params)
        self.bellmouth_applied.emit(self.params)
        self.accept()

    _apply = _on_apply_clicked
    _create_3d = _on_create_clicked
