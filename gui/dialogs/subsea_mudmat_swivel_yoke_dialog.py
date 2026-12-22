"""
gui/dialogs/subsea_mudmat_swivel_yoke_dialog.py

Tekla Structures 2022 Parity Interactive CAD Dialog for Subsea Mudmat Deployment Swivel Yoke
& Articulated Bridle Hinge (Tekla Component 1048).
Shortcut: Ctrl+Alt+Shift+K.
"""

import os
import math
from typing import Optional
from PySide6.QtCore import Qt, Signal, QRectF, QPointF
from PySide6.QtGui import QPainter, QPen, QBrush, QColor, QFont, QPolygonF
from PySide6.QtWidgets import (
    QDialog, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QTabWidget, QLabel, QPushButton, QDoubleSpinBox, QSpinBox,
    QComboBox, QGroupBox, QFormLayout
)

from core.subsea_mudmat_swivel_yoke_engine import (
    SubseaMudmatSwivelYokeParameters, SubseaMudmatSwivelYokeReport,
    SubseaMudmatSwivelYokeEngine, YokeArticulationType
)


class SubseaMudmatSwivelYokePreviewWidget(QWidget):
    """
    Real-time 2D CAD elevation canvas rendering the Subsea Mudmat Swivel Yoke assembly,
    side cheeks, pin bearing bosses, alloy hinge pin, shackle swivel head,
    bronze thrust washers, and baseplate mounting pad.
    """

    def __init__(self, params: SubseaMudmatSwivelYokeParameters, parent=None):
        super().__init__(parent)
        self.params = params
        self.report = SubseaMudmatSwivelYokeEngine(params).calculate()
        self.setMinimumSize(460, 480)
        self.setStyleSheet("background-color: #0f172a; border-radius: 8px;")

    def update_data(self, params: SubseaMudmatSwivelYokeParameters, report: SubseaMudmatSwivelYokeReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()
        cx = w / 2.0
        cy = h * 0.52

        p = self.params
        r = self.report

        # Background grid
        painter.setPen(QPen(QColor("#1e293b"), 1, Qt.PenStyle.DotLine))
        for x in range(0, w, 40):
            painter.drawLine(x, 0, x, h)
        for y in range(0, h, 40):
            painter.drawLine(0, y, w, y)

        # Scale factor
        scale = min(
            (w * 0.75) / max(100.0, p.base_plate_length_mm),
            (h * 0.65) / max(100.0, p.yoke_height_mm + p.base_plate_thk_mm + 200.0)
        )

        base_l_px = p.base_plate_length_mm * scale
        base_t_px = p.base_plate_thk_mm * scale
        yoke_w_px = p.yoke_width_mm * scale
        yoke_h_px = p.yoke_height_mm * scale
        flange_t_px = p.flange_thk_mm * scale

        base_top_y = cy + yoke_h_px * 0.35
        base_bot_y = base_top_y + base_t_px

        # 1. Base Mounting Pad Plate
        painter.setPen(QPen(QColor("#38bdf8"), 2))
        painter.setBrush(QBrush(QColor("#1e293b")))
        painter.drawRect(QRectF(cx - base_l_px / 2.0, base_top_y, base_l_px, base_t_px))

        # 2. Yoke Cheek Flanges (Left & Right)
        cheek_left_x = cx - yoke_w_px / 2.0
        cheek_right_x = cx + yoke_w_px / 2.0 - flange_t_px
        cheek_top_y = base_top_y - yoke_h_px

        painter.setPen(QPen(QColor("#0ea5e9"), 2))
        painter.setBrush(QBrush(QColor("#334155")))
        # Left cheek
        painter.drawRect(QRectF(cheek_left_x, cheek_top_y, flange_t_px, yoke_h_px))
        # Right cheek
        painter.drawRect(QRectF(cheek_right_x, cheek_top_y, flange_t_px, yoke_h_px))

        # 3. Yoke Rear Spine Box Plate
        painter.setPen(QPen(QColor("#475569"), 1.5, Qt.PenStyle.DashLine))
        painter.setBrush(QBrush(QColor(71, 85, 105, 120)))
        painter.drawRect(QRectF(cheek_left_x + flange_t_px, cheek_top_y + 40, yoke_w_px - 2.0 * flange_t_px, yoke_h_px - 40))

        # 4. Pin Boss Bearing Collars
        pin_center_y = cheek_top_y + (p.boss_outer_dia_mm / 2.0) * scale + 10.0
        boss_r_px = (p.boss_outer_dia_mm / 2.0) * scale
        pin_r_px = (p.pin_dia_mm / 2.0) * scale

        painter.setPen(QPen(QColor("#0284c7"), 2))
        painter.setBrush(QBrush(QColor(2, 132, 199, 140)))
        # Left collar
        painter.drawEllipse(QPointF(cheek_left_x + flange_t_px / 2.0, pin_center_y), boss_r_px, boss_r_px)
        # Right collar
        painter.drawEllipse(QPointF(cheek_right_x + flange_t_px / 2.0, pin_center_y), boss_r_px, boss_r_px)

        # 5. Articulated Bridle Swivel Head Shackle Bracket
        head_w_px = (yoke_w_px * 0.45)
        head_h_px = 120.0 * scale
        head_x = cx - head_w_px / 2.0
        head_y = pin_center_y - head_h_px

        painter.setPen(QPen(QColor("#0369a1"), 2.5))
        painter.setBrush(QBrush(QColor(3, 105, 161, 200)))
        poly_head = QPolygonF([
            QPointF(head_x, pin_center_y),
            QPointF(head_x, head_y),
            QPointF(cx - 20, head_y - 40),
            QPointF(cx + 20, head_y - 40),
            QPointF(head_x + head_w_px, head_y),
            QPointF(head_x + head_w_px, pin_center_y)
        ])
        painter.drawPolygon(poly_head)

        # 6. Bronze Thrust Washers (Left & Right of center swivel head)
        washer_t_px = p.thrust_washer_thk_mm * scale * 1.5
        painter.setPen(QPen(QColor("#d97706"), 1.5))
        painter.setBrush(QBrush(QColor("#b45309")))
        painter.drawRect(QRectF(head_x - washer_t_px, pin_center_y - boss_r_px * 0.7, washer_t_px, boss_r_px * 1.4))
        painter.drawRect(QRectF(head_x + head_w_px, pin_center_y - boss_r_px * 0.7, washer_t_px, boss_r_px * 1.4))

        # 7. Main Forged Alloy Hinge Pin
        painter.setPen(QPen(QColor("#f8fafc"), 2))
        painter.setBrush(QBrush(QColor("#e2e8f0")))
        painter.drawEllipse(QPointF(cx, pin_center_y), pin_r_px, pin_r_px)
        painter.drawLine(int(cheek_left_x - 15), int(pin_center_y), int(cheek_right_x + flange_t_px + 15), int(pin_center_y))

        # 8. Bridle Pull Line (Vector indicating sling angle)
        sling_rad = math.radians(p.sling_angle_deg)
        sling_vec_len = 110.0
        pull_x = cx + sling_vec_len * math.cos(sling_rad)
        pull_y = (head_y - 40) - sling_vec_len * math.sin(sling_rad)
        painter.setPen(QPen(QColor("#f59e0b"), 2.5, Qt.PenStyle.DashLine))
        painter.drawLine(int(cx), int(head_y - 40), int(pull_x), int(pull_y))

        # 9. Sacrificial Anodes
        anode_w_px = 35.0
        anode_h_px = 16.0
        painter.setPen(QPen(QColor("#94a3b8"), 1.5))
        painter.setBrush(QBrush(QColor("#64748b")))
        painter.drawRect(QRectF(cx - base_l_px * 0.45, base_top_y - anode_h_px, anode_w_px, anode_h_px))
        painter.drawRect(QRectF(cx + base_l_px * 0.45 - anode_w_px, base_top_y - anode_h_px, anode_w_px, anode_h_px))

        # Dimension / Info HUD
        painter.setPen(QColor("#f8fafc"))
        painter.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        painter.drawText(16, 26, "Subsea Mudmat Deployment Swivel Yoke (Tekla 1048)")

        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(16, 44, f"DNV-ST-N001 / ASME BTH-1 Cat B | Pin \u00d8{p.pin_dia_mm:.0f}mm ({p.pin_steel_grade})")
        painter.drawText(16, 60, f"Yoke {p.yoke_width_mm:.0f}x{p.yoke_height_mm:.0f}mm | Base Pad {p.base_plate_length_mm:.0f}x{p.base_plate_width_mm:.0f}x{p.base_plate_thk_mm:.0f}mm")
        painter.drawText(16, 76, f"Sling WLL: {p.sling_tension_kn:.0f} kN | DAF: {p.dynamic_amp_factor:.2f} | Factored Hook: {r.factored_design_load_kn:.1f} kN")

        # Result badge
        status_bg = QColor("#15803d") if r.status == "PASS" else QColor("#b91c1c")
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(status_bg))
        painter.drawRoundedRect(QRectF(w - 180, 16, 164, 48), 6, 6)

        painter.setPen(QColor("#ffffff"))
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.drawText(int(w - 170), 34, f"{r.status}: Util {r.overall_utilization:.3f}")
        painter.setFont(QFont("Segoe UI", 8))
        painter.drawText(int(w - 170), 52, f"Gov: {r.governing_mode[:14]}")


class SubseaMudmatSwivelYokeDialog(QDialog):
    """
    Parametric dialog for Subsea Mudmat Deployment Swivel Yoke (Tekla Component 1048).
    Shortcut: Ctrl+Alt+Shift+K.
    """
    swivel_yoke_applied = Signal(dict)

    def __init__(self, target_obj=None, parent=None):
        super().__init__(parent)
        self.target_obj = target_obj
        self.params = SubseaMudmatSwivelYokeParameters()
        self._updating = False

        self.setWindowTitle("Subsea Mudmat Deployment Swivel Yoke (Component 1048)")
        self.resize(1020, 680)

        self._setup_ui()
        self._sync_inputs_from_params()
        self._recalculate()

    def _setup_ui(self):
        main_layout = QHBoxLayout(self)

        # Left panel: Input controls
        left_panel = QVBoxLayout()
        self.tabs = QTabWidget()

        # Tab 1: Yoke & Pin Geometry
        tab_geom = QWidget()
        form_geom = QFormLayout(tab_geom)

        self.combo_type = QComboBox()
        for t in YokeArticulationType:
            self.combo_type.addItem(t.value.replace("_", " ").title(), t)
        self.combo_type.currentIndexChanged.connect(self._on_param_changed)
        form_geom.addRow("Articulation Type:", self.combo_type)

        self.spin_width = QDoubleSpinBox()
        self.spin_width.setRange(400.0, 1500.0)
        self.spin_width.setSuffix(" mm")
        self.spin_width.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Yoke Body Width:", self.spin_width)

        self.spin_height = QDoubleSpinBox()
        self.spin_height.setRange(500.0, 2000.0)
        self.spin_height.setSuffix(" mm")
        self.spin_height.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Yoke Height:", self.spin_height)

        self.spin_flange_thk = QDoubleSpinBox()
        self.spin_flange_thk.setRange(30.0, 120.0)
        self.spin_flange_thk.setSuffix(" mm")
        self.spin_flange_thk.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Cheek Flange Thk:", self.spin_flange_thk)

        self.spin_pin_dia = QDoubleSpinBox()
        self.spin_pin_dia.setRange(80.0, 300.0)
        self.spin_pin_dia.setSuffix(" mm")
        self.spin_pin_dia.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Hinge Pin Dia (42CrMo4):", self.spin_pin_dia)

        self.spin_boss_od = QDoubleSpinBox()
        self.spin_boss_od.setRange(150.0, 500.0)
        self.spin_boss_od.setSuffix(" mm")
        self.spin_boss_od.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Pin Boss Collar OD:", self.spin_boss_od)

        self.spin_washer_thk = QDoubleSpinBox()
        self.spin_washer_thk.setRange(10.0, 50.0)
        self.spin_washer_thk.setSuffix(" mm")
        self.spin_washer_thk.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Bronze Washer Thk:", self.spin_washer_thk)

        self.tabs.addTab(tab_geom, "Yoke & Pin")

        # Tab 2: Base Pad & Rigging
        tab_base = QWidget()
        form_base = QFormLayout(tab_base)

        self.spin_base_len = QDoubleSpinBox()
        self.spin_base_len.setRange(600.0, 2500.0)
        self.spin_base_len.setSuffix(" mm")
        self.spin_base_len.valueChanged.connect(self._on_param_changed)
        form_base.addRow("Base Pad Length:", self.spin_base_len)

        self.spin_base_wid = QDoubleSpinBox()
        self.spin_base_wid.setRange(500.0, 1800.0)
        self.spin_base_wid.setSuffix(" mm")
        self.spin_base_wid.valueChanged.connect(self._on_param_changed)
        form_base.addRow("Base Pad Width:", self.spin_base_wid)

        self.spin_base_thk = QDoubleSpinBox()
        self.spin_base_thk.setRange(40.0, 140.0)
        self.spin_base_thk.setSuffix(" mm")
        self.spin_base_thk.valueChanged.connect(self._on_param_changed)
        form_base.addRow("Base Pad Thk:", self.spin_base_thk)

        self.spin_tension = QDoubleSpinBox()
        self.spin_tension.setRange(300.0, 8000.0)
        self.spin_tension.setSuffix(" kN")
        self.spin_tension.valueChanged.connect(self._on_param_changed)
        form_base.addRow("Sling Tension WLL:", self.spin_tension)

        self.spin_angle = QDoubleSpinBox()
        self.spin_angle.setRange(30.0, 90.0)
        self.spin_angle.setSuffix(" deg")
        self.spin_angle.valueChanged.connect(self._on_param_changed)
        form_base.addRow("Bridle Angle:", self.spin_angle)

        self.spin_daf = QDoubleSpinBox()
        self.spin_daf.setRange(1.0, 2.5)
        self.spin_daf.setSingleStep(0.05)
        self.spin_daf.valueChanged.connect(self._on_param_changed)
        form_base.addRow("Splash Zone DAF:", self.spin_daf)

        self.tabs.addTab(tab_base, "Base & Rigging")
        left_panel.addWidget(self.tabs)

        # Status and Action Buttons
        self.lbl_status = QLabel("Calculating...")
        self.lbl_status.setStyleSheet("padding: 6px; font-weight: bold; border-radius: 4px;")
        left_panel.addWidget(self.lbl_status)

        btn_layout = QHBoxLayout()
        self.btn_apply = QPushButton("Apply (Ctrl+Alt+Shift+K)")
        self.btn_apply.clicked.connect(self._on_apply)
        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.reject)
        btn_layout.addWidget(self.btn_apply)
        btn_layout.addWidget(self.btn_close)
        left_panel.addLayout(btn_layout)

        main_layout.addLayout(left_panel, stretch=1)

        # Right panel: 2D Live Preview Canvas
        self.preview = SubseaMudmatSwivelYokePreviewWidget(self.params)
        main_layout.addWidget(self.preview, stretch=1)

    def _sync_inputs_from_params(self):
        self._updating = True
        p = self.params
        idx = self.combo_type.findData(p.articulation_type)
        if idx >= 0:
            self.combo_type.setCurrentIndex(idx)
        self.spin_width.setValue(p.yoke_width_mm)
        self.spin_height.setValue(p.yoke_height_mm)
        self.spin_flange_thk.setValue(p.flange_thk_mm)
        self.spin_pin_dia.setValue(p.pin_dia_mm)
        self.spin_boss_od.setValue(p.boss_outer_dia_mm)
        self.spin_washer_thk.setValue(p.thrust_washer_thk_mm)
        self.spin_base_len.setValue(p.base_plate_length_mm)
        self.spin_base_wid.setValue(p.base_plate_width_mm)
        self.spin_base_thk.setValue(p.base_plate_thk_mm)
        self.spin_tension.setValue(p.sling_tension_kn)
        self.spin_angle.setValue(p.sling_angle_deg)
        self.spin_daf.setValue(p.dynamic_amp_factor)
        self._updating = False

    def _on_param_changed(self):
        if self._updating:
            return
        p = self.params
        p.articulation_type = self.combo_type.currentData()
        p.yoke_width_mm = self.spin_width.value()
        p.yoke_height_mm = self.spin_height.value()
        p.flange_thk_mm = self.spin_flange_thk.value()
        p.pin_dia_mm = self.spin_pin_dia.value()
        p.boss_outer_dia_mm = self.spin_boss_od.value()
        p.thrust_washer_thk_mm = self.spin_washer_thk.value()
        p.base_plate_length_mm = self.spin_base_len.value()
        p.base_plate_width_mm = self.spin_base_wid.value()
        p.base_plate_thk_mm = self.spin_base_thk.value()
        p.sling_tension_kn = self.spin_tension.value()
        p.sling_angle_deg = self.spin_angle.value()
        p.dynamic_amp_factor = self.spin_daf.value()
        self._recalculate()

    def _recalculate(self):
        engine = SubseaMudmatSwivelYokeEngine(self.params)
        report = engine.calculate()
        self.preview.update_data(self.params, report)

        bg = "#15803d" if report.status == "PASS" else "#b91c1c"
        self.lbl_status.setStyleSheet(f"background-color: {bg}; color: white; padding: 6px; font-weight: bold; border-radius: 4px;")
        self.lbl_status.setText(f"{report.status} | Util: {report.overall_utilization:.3f} | Gov: {report.governing_mode}")

    def _on_apply(self):
        self.swivel_yoke_applied.emit({
            "component_type": "SUBSEA_MUDMAT_SWIVEL_YOKE_1048",
            "macro_number": 1048,
            "params": self.params,
            "target_obj": self.target_obj
        })
        self.accept()
