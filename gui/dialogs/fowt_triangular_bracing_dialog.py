"""
gui/dialogs/fowt_triangular_bracing_dialog.py

Interactive CAD configuration dialog and real-time 2D CAD canvas
for Floating Offshore Wind (FOWT) Semi-Submersible Triangular Bracing & Synthetic Mooring Porch
(Tekla Component 1080).
Shortcut: Alt+Shift+9.
"""

from typing import Optional
import math
from PySide6.QtCore import Qt, Signal, QRectF
from PySide6.QtGui import QPainter, QPen, QColor, QBrush, QFont, QPainterPath
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel,
    QDoubleSpinBox, QComboBox, QPushButton, QTabWidget,
    QWidget, QFrame
)

from core.fowt_triangular_bracing_engine import (
    FowtTriangularBracingParameters, FowtTriangularBracingReport,
    FowtTriangularBracingEngine, FowtFloaterConcept
)


class FowtTriangularBracingPreviewWidget(QFrame):
    """Live 2D CAD plan/elevation preview canvas for FOWT Triangular Bracing Component 1079."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setMinimumSize(420, 260)
        self.setStyleSheet("background-color: #0b132b; border: 1px solid #1c2541; border-radius: 6px;")
        self.params = FowtTriangularBracingParameters()
        self.engine = FowtTriangularBracingEngine(self.params)
        self.report = self.engine.calculate()

    def set_data(self, params: FowtTriangularBracingParameters, report: FowtTriangularBracingReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()

        # Ocean Water Background & Splash Line
        painter.fillRect(0, 0, w, h, QColor("#081120"))
        wl_y = int(h * 0.45)
        painter.fillRect(0, wl_y, w, h - wl_y, QColor("#0c2340"))
        painter.setPen(QPen(QColor("#0284c7"), 1, Qt.PenStyle.DashLine))
        painter.drawLine(0, wl_y, w, wl_y)
        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#38bdf8"))
        painter.drawText(15, wl_y - 6, "Mean Water Level (MWL) / Splash Zone")

        # Geometry scaling
        cx = w * 0.35
        cy = h * 0.65
        col_w_px = min(70.0, max(40.0, self.params.column_outer_dia_mm / 180.0))
        col_h_px = min(170.0, max(100.0, self.params.column_height_m * 4.2))

        # 1. Corner Buoyant Column Shell
        painter.setPen(QPen(QColor("#ca8a04"), 2))
        painter.setBrush(QBrush(QColor("#eab308")))
        col_rect = QRectF(cx - col_w_px * 0.5, cy - col_h_px * 0.7, col_w_px, col_h_px)
        painter.drawRoundedRect(col_rect, 6, 6)

        # 2. Outrigger Mooring Porch Cantilever Box
        l_cant_px = min(45.0, max(22.0, self.params.porch_cantilever_length_m * 10.0))
        porch_rect = QRectF(cx - col_w_px * 0.5 - l_cant_px, cy + 10.0, l_cant_px, 32.0)
        painter.setPen(QPen(QColor("#b45309"), 2))
        painter.setBrush(QBrush(QColor("#d97706")))
        painter.drawRect(porch_rect)

        # Hawse Bellmouth & Alloy Mooring Pin
        painter.setPen(QPen(QColor("#ef4444"), 2))
        painter.setBrush(QBrush(QColor("#ef4444")))
        painter.drawEllipse(QRectF(cx - col_w_px * 0.5 - l_cant_px * 0.8, cy + 22.0, 8.0, 8.0))

        # Synthetic Mooring Line Catenary
        painter.setPen(QPen(QColor("#f43f5e"), 2, Qt.PenStyle.DashDotLine))
        decl_rad = math.radians(self.params.mooring_declination_deg)
        moor_end_x = cx - col_w_px * 0.5 - l_cant_px * 0.8 - 90.0 * math.cos(decl_rad)
        moor_end_y = cy + 26.0 + 90.0 * math.sin(decl_rad)
        painter.drawLine(int(cx - col_w_px * 0.5 - l_cant_px * 0.8), int(cy + 26.0), int(moor_end_x), int(moor_end_y))
        painter.drawText(int(moor_end_x) - 10, int(moor_end_y) + 12, "Synthetic Line (8.5MN)")

        # 3. Lower Horizontal Tubular Pontoon Brace
        pont_r_px = max(6.0, min(14.0, self.params.lower_pontoon_dia_mm / 140.0))
        span_l_px = min(220.0, max(120.0, self.params.brace_span_length_m * 3.0))
        painter.setPen(QPen(QColor("#0284c7"), int(pont_r_px * 2), Qt.PenStyle.SolidLine, Qt.PenCapStyle.FlatCap))
        painter.drawLine(int(cx + col_w_px * 0.5), int(cy + 25.0), int(cx + col_w_px * 0.5 + span_l_px), int(cy + 25.0))

        # 4. Upper Diagonal Space Truss Cross Brace
        diag_r_px = max(5.0, min(11.0, self.params.upper_diag_brace_dia_mm / 140.0))
        diag_ang_rad = math.radians(self.params.upper_diag_angle_deg)
        diag_x2 = cx + col_w_px * 0.5 + span_l_px * 0.8 * math.cos(diag_ang_rad)
        diag_y2 = (cy + 15.0) - span_l_px * 0.8 * math.sin(diag_ang_rad)
        painter.setPen(QPen(QColor("#0ea5e9"), int(diag_r_px * 2), Qt.PenStyle.SolidLine, Qt.PenCapStyle.FlatCap))
        painter.drawLine(int(cx + col_w_px * 0.5), int(cy + 15.0), int(diag_x2), int(diag_y2))

        # 5. Sacrificial Anodes
        painter.setPen(QPen(QColor("#94a3b8"), 1))
        painter.setBrush(QBrush(QColor("#cbd5e1")))
        painter.drawRect(QRectF(cx - col_w_px * 0.5 - l_cant_px * 0.5, cy + 3.0, 10.0, 5.0))

        # Annotations
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QColor("#38bdf8"))
        painter.drawText(15, 22, f"FOWT Triangular Bracing 1079: \u00d8{self.params.column_outer_dia_mm/1000:.1f}m Column | Pontoon \u00d8{self.params.lower_pontoon_dia_mm:.0f}mm")

        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#e2e8f0"))
        painter.drawText(15, 40, f"Storm Line Tension: {self.params.storm_mooring_tension_kn:.0f} kN @ {self.params.mooring_declination_deg:.0f}\u00b0 | Mooring Pin Util: {self.report.mooring_pin_utilization:.2f}")
        painter.drawText(15, 55, f"Porch Bending Stress: {self.report.porch_bending_stress_mpa:.1f} MPa (Util: {self.report.porch_bending_utilization:.2f}) | Doubler Punching Util: {self.report.column_punching_utilization:.2f}")
        painter.drawText(15, 70, f"Pontoon Prying Stress: {self.report.pontoon_prying_axial_stress_mpa:.1f} MPa (Util: {self.report.pontoon_prying_utilization:.2f}) | Slamming Util: {self.report.wave_slamming_utilization:.2f}")

        # Status Badge
        badge_color = QColor("#10b981") if self.report.is_adequate else QColor("#ef4444")
        painter.setPen(QPen(badge_color, 2))
        painter.setBrush(QBrush(QColor(badge_color.red(), badge_color.green(), badge_color.blue(), 50)))
        badge_rect = QRectF(w - 180, 10, 165, 30)
        painter.drawRoundedRect(badge_rect, 4, 4)
        painter.setPen(badge_color)
        painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        badge_txt = "ADEQUATE" if self.report.is_adequate else "OVERSTRESSED"
        painter.drawText(badge_rect, Qt.AlignmentFlag.AlignCenter, f"Status: {badge_txt}")


class FowtTriangularBracingDialog(QDialog):
    """
    Floating Offshore Wind (FOWT) Triangular Bracing & Synthetic Mooring Porch Dialog (1079).
    Shortcut: Alt+Shift+9.
    """
    fowt_applied = Signal(object)
    applied = Signal(object)
    create_elements_requested = Signal(object)

    def __init__(self, parent: Optional[QWidget] = None, params: Optional[FowtTriangularBracingParameters] = None):
        super().__init__(parent)
        self.setWindowTitle("FOWT Semi-Sub Triangular Bracing & Synthetic Mooring Porch (1080)")
        self.resize(780, 520)
        self.setStyleSheet("""
            QDialog { background-color: #0f172a; color: #f8fafc; }
            QTabWidget::pane { border: 1px solid #334155; background-color: #1e293b; }
            QTabBar::tab { background: #0f172a; color: #94a3b8; padding: 6px 14px; border: 1px solid #334155; }
            QTabBar::tab:selected { background: #1e293b; color: #38bdf8; font-weight: bold; }
            QLabel { color: #f8fafc; font-size: 11px; }
            QDoubleSpinBox, QComboBox { background-color: #0f172a; color: #f8fafc; border: 1px solid #334155; border-radius: 4px; padding: 3px; }
            QPushButton { background-color: #0284c7; color: white; border-radius: 4px; padding: 6px 14px; font-weight: bold; }
            QPushButton:hover { background-color: #0369a1; }
        """)

        self.params = params or FowtTriangularBracingParameters()
        self.engine = FowtTriangularBracingEngine(self.params)
        self.report = self.engine.calculate()

        self._init_ui()
        self._update_calculation()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)

        # Header
        header = QLabel("FOWT Semi-Submersible Triangular Bracing & Mooring Porch (Tekla Component 1080)\n"
                        "Compliant with DNV-ST-0119, IEC 61400-3-2, ABS FOWT Rules, & API RP 2SK [Alt+Shift+9]")
        header.setStyleSheet("font-size: 13px; font-weight: bold; color: #38bdf8; margin-bottom: 4px;")
        main_layout.addWidget(header)

        # Content Layout
        content_layout = QHBoxLayout()

        self.tabs = QTabWidget()
        self._create_column_tab()
        self._create_braces_tab()
        self._create_mooring_tab()
        content_layout.addWidget(self.tabs, stretch=3)

        self.preview_widget = FowtTriangularBracingPreviewWidget()
        content_layout.addWidget(self.preview_widget, stretch=4)
        main_layout.addLayout(content_layout)

        # Results Summary Banner
        self.lbl_results = QLabel()
        self.lbl_results.setStyleSheet("background-color: #1e293b; border: 1px solid #334155; border-radius: 4px; padding: 6px; font-size: 11px;")
        main_layout.addWidget(self.lbl_results)

        # Action Buttons
        btn_layout = QHBoxLayout()
        btn_modify = QPushButton("Modify")
        btn_apply = QPushButton("Apply")
        btn_create = QPushButton("Create 3D")
        btn_cancel = QPushButton("Cancel")
        btn_cancel.setStyleSheet("background-color: #475569;")

        btn_modify.clicked.connect(self._update_calculation)
        btn_apply.clicked.connect(self._apply)
        btn_create.clicked.connect(self._create_3d)
        btn_cancel.clicked.connect(self.reject)

        btn_layout.addStretch()
        btn_layout.addWidget(btn_modify)
        btn_layout.addWidget(btn_apply)
        btn_layout.addWidget(btn_create)
        btn_layout.addWidget(btn_cancel)
        main_layout.addLayout(btn_layout)

    def _create_column_tab(self):
        tab = QWidget()
        grid = QGridLayout(tab)

        grid.addWidget(QLabel("Floater Concept:"), 0, 0)
        self.combo_type = QComboBox()
        self.combo_type.addItems([e.value for e in FowtFloaterConcept])
        self.combo_type.setCurrentText(self.params.floater_type.value)
        self.combo_type.currentTextChanged.connect(self._update_params)
        grid.addWidget(self.combo_type, 0, 1)

        grid.addWidget(QLabel("Column Diameter (mm):"), 1, 0)
        self.spin_col_dia = QDoubleSpinBox()
        self.spin_col_dia.setRange(6000.0, 18000.0)
        self.spin_col_dia.setValue(self.params.column_outer_dia_mm)
        self.spin_col_dia.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_col_dia, 1, 1)

        grid.addWidget(QLabel("Column Height (m):"), 2, 0)
        self.spin_col_h = QDoubleSpinBox()
        self.spin_col_h.setRange(15.0, 50.0)
        self.spin_col_h.setValue(self.params.column_height_m)
        self.spin_col_h.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_col_h, 2, 1)

        grid.addWidget(QLabel("Column Shell Wall (mm):"), 3, 0)
        self.spin_col_thk = QDoubleSpinBox()
        self.spin_col_thk.setRange(20.0, 60.0)
        self.spin_col_thk.setValue(self.params.column_shell_thk_mm)
        self.spin_col_thk.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_col_thk, 3, 1)

        grid.setRowStretch(4, 1)
        self.tabs.addTab(tab, "Column Hull")

    def _create_braces_tab(self):
        tab = QWidget()
        grid = QGridLayout(tab)

        grid.addWidget(QLabel("Span Length (m):"), 0, 0)
        self.spin_span = QDoubleSpinBox()
        self.spin_span.setRange(25.0, 90.0)
        self.spin_span.setValue(self.params.brace_span_length_m)
        self.spin_span.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_span, 0, 1)

        grid.addWidget(QLabel("Lower Pontoon OD (mm):"), 1, 0)
        self.spin_pont_dia = QDoubleSpinBox()
        self.spin_pont_dia.setRange(1000.0, 3000.0)
        self.spin_pont_dia.setValue(self.params.lower_pontoon_dia_mm)
        self.spin_pont_dia.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_pont_dia, 1, 1)

        grid.addWidget(QLabel("Lower Pontoon Wall (mm):"), 2, 0)
        self.spin_pont_thk = QDoubleSpinBox()
        self.spin_pont_thk.setRange(20.0, 80.0)
        self.spin_pont_thk.setValue(self.params.lower_pontoon_wall_mm)
        self.spin_pont_thk.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_pont_thk, 2, 1)

        grid.addWidget(QLabel("Upper Diag OD (mm):"), 3, 0)
        self.spin_diag_dia = QDoubleSpinBox()
        self.spin_diag_dia.setRange(800.0, 2200.0)
        self.spin_diag_dia.setValue(self.params.upper_diag_brace_dia_mm)
        self.spin_diag_dia.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_diag_dia, 3, 1)

        grid.setRowStretch(4, 1)
        self.tabs.addTab(tab, "Pontoon & Braces")

    def _create_mooring_tab(self):
        tab = QWidget()
        grid = QGridLayout(tab)

        grid.addWidget(QLabel("Mooring Storm Tension (kN):"), 0, 0)
        self.spin_tension = QDoubleSpinBox()
        self.spin_tension.setRange(2000.0, 20000.0)
        self.spin_tension.setSingleStep(250.0)
        self.spin_tension.setValue(self.params.storm_mooring_tension_kn)
        self.spin_tension.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_tension, 0, 1)

        grid.addWidget(QLabel("Line Declination (\u00b0):"), 1, 0)
        self.spin_decl = QDoubleSpinBox()
        self.spin_decl.setRange(15.0, 60.0)
        self.spin_decl.setValue(self.params.mooring_declination_deg)
        self.spin_decl.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_decl, 1, 1)

        grid.addWidget(QLabel("Mooring Pin OD (mm):"), 2, 0)
        self.spin_pin = QDoubleSpinBox()
        self.spin_pin.setRange(140.0, 350.0)
        self.spin_pin.setValue(self.params.mooring_pin_dia_mm)
        self.spin_pin.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_pin, 2, 1)

        grid.addWidget(QLabel("Porch Cantilever (m):"), 3, 0)
        self.spin_cant = QDoubleSpinBox()
        self.spin_cant.setRange(1.5, 6.0)
        self.spin_cant.setValue(self.params.porch_cantilever_length_m)
        self.spin_cant.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_cant, 3, 1)

        grid.setRowStretch(4, 1)
        self.tabs.addTab(tab, "Mooring Porch & Loads")

    def _update_params(self):
        self.params.floater_type = FowtFloaterConcept(self.combo_type.currentText())
        self.params.column_outer_dia_mm = self.spin_col_dia.value()
        self.params.column_height_m = self.spin_col_h.value()
        self.params.column_shell_thk_mm = self.spin_col_thk.value()
        self.params.brace_span_length_m = self.spin_span.value()
        self.params.lower_pontoon_dia_mm = self.spin_pont_dia.value()
        self.params.lower_pontoon_wall_mm = self.spin_pont_thk.value()
        self.params.upper_diag_brace_dia_mm = self.spin_diag_dia.value()
        self.params.storm_mooring_tension_kn = self.spin_tension.value()
        self.params.mooring_declination_deg = self.spin_decl.value()
        self.params.mooring_pin_dia_mm = self.spin_pin.value()
        self.params.porch_cantilever_length_m = self.spin_cant.value()
        self._update_calculation()

    def _update_calculation(self):
        self.report = self.engine.calculate(self.params)
        self.preview_widget.set_data(self.params, self.report)

        status_color = "#10b981" if self.report.is_adequate else "#ef4444"
        self.lbl_results.setText(
            f"<b>Status:</b> <span style='color:{status_color};'>{self.report.status_summary}</span><br>"
            f"* Mooring Pin Shear: {self.report.mooring_pin_shear_stress_mpa:.1f} MPa / {self.report.allowable_pin_shear_mpa:.1f} MPa (Util: {self.report.mooring_pin_utilization:.2f})<br>"
            f"* Porch Cantilever Moment: {self.report.porch_bending_moment_knm:.1f} kNm (Stress: {self.report.porch_bending_stress_mpa:.1f} MPa, Util: {self.report.porch_bending_utilization:.2f})<br>"
            f"* Column Doubler Punching Util: {self.report.column_punching_utilization:.2f} | Pontoon Prying Stress: {self.report.pontoon_prying_axial_stress_mpa:.1f} MPa (Util: {self.report.pontoon_prying_utilization:.2f})"
        )

    def _apply(self):
        self._update_calculation()
        self.fowt_applied.emit(self.params)
        self.applied.emit(self.params)

    def _create_3d(self):
        self._apply()
        self.create_elements_requested.emit(self.params)
        self.accept()
