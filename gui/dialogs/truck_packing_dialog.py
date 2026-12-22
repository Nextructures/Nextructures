"""
truck_packing_dialog.py

Tekla Structures Shipping Container & Flatbed Truck Packing Optimizer Dialog.
Simulates 3D packing of structural steel assemblies into flatbed trailers and containers,
analyzes Center of Gravity (CoG) and axle weight balance, and exports transport manifests.
"""

import os
from typing import Optional, List, Dict, Any
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QComboBox,
    QCheckBox, QGroupBox, QWidget, QFileDialog, QMessageBox, QTextEdit,
    QTableWidget, QTableWidgetItem, QHeaderView, QSplitter
)
from PySide6.QtCore import Qt, QPointF, QRectF, Signal
from PySide6.QtGui import (
    QPainter, QPen, QBrush, QColor, QFont
)

from core.truck_packing import (
    STANDARD_VEHICLES, VehicleSpecification, CargoPackage,
    PackedCargoItem, TruckLoadResult, TruckPackingOptimizer
)


class TruckTrailerCanvas(QWidget):
    """2D CAD canvas rendering the truck trailer deck in plan & side elevation."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setMinimumSize(600, 260)
        self.result: Optional[TruckLoadResult] = None

    def set_load_result(self, result: TruckLoadResult) -> None:
        self.result = result
        self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Background
        painter.fillRect(self.rect(), QColor("#0f172a"))

        if not self.result:
            painter.setPen(QColor("#64748b"))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "No load plan generated.")
            return

        w = self.width()
        h = self.height()
        v = self.result.vehicle

        # Top half: Plan View (Top View of Trailer Deck)
        # Bottom half: Side Elevation View (Profile of Trailer Deck with Wheels)
        pad_x = 40.0
        avail_w = w - 2 * pad_x

        scale_x = avail_w / max(1.0, v.internal_length_mm)
        deck_w_px = v.internal_length_mm * scale_x

        # --- 1. Plan View ---
        plan_h_px = 80.0
        plan_y = 35.0
        plan_scale_y = plan_h_px / max(1.0, v.internal_width_mm)

        painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(int(pad_x), int(plan_y - 8), f"PLAN VIEW (TOP DECK: {v.internal_length_mm:.0f} x {v.internal_width_mm:.0f} mm)")

        # Headboard (Front of trailer)
        painter.setPen(QPen(QColor("#e2e8f0"), 3.0))
        painter.drawLine(QPointF(pad_x, plan_y), QPointF(pad_x, plan_y + plan_h_px))

        # Trailer Deck Outline
        painter.setPen(QPen(QColor("#475569"), 1.5))
        painter.setBrush(QBrush(QColor("#1e293b")))
        painter.drawRect(QRectF(pad_x, plan_y, deck_w_px, plan_h_px))

        # Kingpin position (Plan)
        kp_x_px = pad_x + 1000.0 * scale_x
        painter.setPen(QPen(QColor("#f59e0b"), 1.5, Qt.PenStyle.DashLine))
        painter.drawLine(QPointF(kp_x_px, plan_y - 2), QPointF(kp_x_px, plan_y + plan_h_px + 2))

        # Draw packed cargo in Plan View
        for it in self.result.packed_items:
            bx = pad_x + it.x * scale_x
            by = plan_y + it.y * plan_scale_y
            bw = max(2.0, it.placed_l * scale_x)
            bh = max(2.0, it.placed_w * plan_scale_y)

            painter.setPen(QPen(QColor("#0284c7"), 1.0))
            col = QColor(it.color_hex)
            col.setAlpha(190)
            painter.setBrush(QBrush(col))
            painter.drawRect(QRectF(bx, by, bw, bh))

            if bw > 25.0 and bh > 14.0:
                painter.setFont(QFont("Segoe UI", 7, QFont.Weight.Bold))
                painter.setPen(QColor("#ffffff"))
                painter.drawText(QRectF(bx, by, bw, bh), Qt.AlignmentFlag.AlignCenter, it.assembly_mark)

        # Plan View CoG marker
        if self.result.total_cargo_weight_kg > 0:
            cog_px = pad_x + self.result.cog_x_mm * scale_x
            cog_py = plan_y + plan_h_px / 2.0
            painter.setPen(QPen(QColor("#ef4444"), 2.0))
            painter.setBrush(QBrush(QColor("#ef4444")))
            painter.drawEllipse(QPointF(cog_px, cog_py), 5.0, 5.0)

        # --- 2. Side Elevation View ---
        elev_y = plan_y + plan_h_px + 45.0
        elev_h_px = 65.0
        elev_scale_z = elev_h_px / max(1.0, v.internal_height_mm)

        painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(int(pad_x), int(elev_y - 8), f"SIDE ELEVATION VIEW (HEIGHT: {v.internal_height_mm:.0f} mm)")

        # Headboard
        painter.setPen(QPen(QColor("#e2e8f0"), 3.0))
        painter.drawLine(QPointF(pad_x, elev_y), QPointF(pad_x, elev_y + elev_h_px))

        # Trailer Deck
        painter.setPen(QPen(QColor("#475569"), 1.5))
        painter.setBrush(QBrush(QColor("#1e293b")))
        painter.drawRect(QRectF(pad_x, elev_y, deck_w_px, elev_h_px))

        # Wheels / Bogie in elevation
        bogie_center_x = pad_x + (1000.0 + v.wheelbase_mm) * scale_x
        wheel_radius = 8.0
        painter.setBrush(QBrush(QColor("#334155")))
        painter.setPen(QPen(QColor("#64748b"), 1.5))
        for wo in (-20.0, 0.0, 20.0):
            wx = bogie_center_x + wo
            if pad_x < wx < pad_x + deck_w_px:
                painter.drawEllipse(QPointF(wx, elev_y + elev_h_px + wheel_radius), wheel_radius, wheel_radius)

        # Kingpin in elevation
        painter.setPen(QPen(QColor("#f59e0b"), 2.0))
        painter.drawLine(QPointF(kp_x_px, elev_y + elev_h_px), QPointF(kp_x_px, elev_y + elev_h_px + 8.0))

        # Draw packed cargo in Elevation View
        for it in self.result.packed_items:
            bx = pad_x + it.x * scale_x
            bw = max(2.0, it.placed_l * scale_x)
            bh = max(2.0, it.placed_h * elev_scale_z)
            # deck floor is at elev_y + elev_h_px
            by = elev_y + elev_h_px - (it.z * elev_scale_z) - bh

            painter.setPen(QPen(QColor("#0284c7"), 1.0))
            col = QColor(it.color_hex)
            col.setAlpha(190)
            painter.setBrush(QBrush(col))
            painter.drawRect(QRectF(bx, by, bw, bh))

        # Side Elevation CoG Marker
        if self.result.total_cargo_weight_kg > 0:
            cog_px = pad_x + self.result.cog_x_mm * scale_x
            cog_pz = elev_y + elev_h_px - (self.result.cog_z_mm * elev_scale_z)
            painter.setPen(QPen(QColor("#ef4444"), 2.0))
            painter.setBrush(QBrush(QColor("#ef4444")))
            painter.drawEllipse(QPointF(cog_px, cog_pz), 5.0, 5.0)

            painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
            painter.setPen(QColor("#ef4444"))
            painter.drawText(int(cog_px + 8), int(cog_pz + 4), f"CoG (X={self.result.cog_x_mm:.0f} mm)")


class TruckPackingDialog(QDialog):
    """Tekla Structures 3D Truck & Shipping Container Packing Optimizer Dialog."""

    load_plan_applied = Signal(dict)

    def __init__(
        self,
        scene_objects: Optional[List[Dict[str, Any]]] = None,
        parent: Optional[QWidget] = None
    ):
        super().__init__(parent)
        self.setWindowTitle("Shipping Container & Flatbed Truck Packing Optimizer (Ctrl+Alt+T)")
        self.resize(920, 680)
        self.setStyleSheet("""
            QDialog {
                background-color: #0b1329;
                color: #f8fafc;
                font-family: 'Segoe UI', sans-serif;
            }
            QGroupBox {
                border: 1px solid #1e293b;
                border-radius: 6px;
                margin-top: 8px;
                padding-top: 10px;
                font-weight: bold;
                color: #38bdf8;
            }
            QLabel {
                color: #cbd5e1;
                font-size: 11px;
            }
            QComboBox, QCheckBox {
                background-color: #1e293b;
                color: #ffffff;
                border: 1px solid #334155;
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
            QTableWidget {
                background-color: #111827;
                color: #f1f5f9;
                gridline-color: #1e293b;
                border: 1px solid #334155;
                border-radius: 4px;
                font-size: 11px;
            }
            QHeaderView::section {
                background-color: #1e293b;
                color: #94a3b8;
                font-weight: bold;
                border: 1px solid #334155;
                padding: 4px;
            }
        """)

        self.scene_objects = scene_objects or []
        self.packages: List[CargoPackage] = []
        self.result: Optional[TruckLoadResult] = None

        self._init_packages()
        self._setup_ui()
        self._run_optimization()

    def _init_packages(self) -> None:
        """Extracts packages from 3D scene elements, or provides standard structural steel test kit."""
        if self.scene_objects:
            self.packages = TruckPackingOptimizer.extract_assemblies_for_transport(self.scene_objects)

        if not self.packages:
            # Standard structural steel shipment kit (Columns, Beams, Trusses)
            self.packages = [
                CargoPackage("PKG_1", "COL_C1", 6000.0, 300.0, 300.0, 850.0, quantity=4, phase=1, color_hex="#38bdf8"),
                CargoPackage("PKG_2", "COL_C2", 6000.0, 300.0, 300.0, 850.0, quantity=4, phase=1, color_hex="#38bdf8"),
                CargoPackage("PKG_3", "BEAM_B1", 8000.0, 200.0, 400.0, 620.0, quantity=6, phase=2, color_hex="#fbbf24"),
                CargoPackage("PKG_4", "RAFTER_R1", 7500.0, 250.0, 350.0, 540.0, quantity=4, phase=2, color_hex="#34d399"),
                CargoPackage("PKG_5", "BRACE_D1", 5000.0, 150.0, 150.0, 180.0, quantity=8, phase=1, color_hex="#f472b6"),
                CargoPackage("PKG_6", "BASE_PLATE_KIT", 1200.0, 800.0, 400.0, 1400.0, quantity=2, phase=1, color_hex="#a78bfa"),
            ]

    def _setup_ui(self) -> None:
        main_layout = QVBoxLayout(self)

        # Top Controls Bar
        ctrl_bar = QHBoxLayout()
        ctrl_bar.addWidget(QLabel("Transport Vehicle:"))
        self.combo_vehicle = QComboBox(self)
        for k, v in STANDARD_VEHICLES.items():
            self.combo_vehicle.addItem(v.name, k)
        self.combo_vehicle.setCurrentIndex(3)  # FLATBED_13_6M default
        self.combo_vehicle.currentIndexChanged.connect(self._run_optimization)
        ctrl_bar.addWidget(self.combo_vehicle)

        self.chk_phase = QCheckBox("Load by Erection Phase", self)
        self.chk_phase.setChecked(True)
        self.chk_phase.stateChanged.connect(self._run_optimization)
        ctrl_bar.addWidget(self.chk_phase)

        ctrl_bar.addStretch()

        btn_recalc = QPushButton("Optimize Load Plan", self)
        btn_recalc.clicked.connect(self._run_optimization)
        ctrl_bar.addWidget(btn_recalc)

        main_layout.addLayout(ctrl_bar)

        # KPI Summary Cards
        kpi_bar = QHBoxLayout()

        self.lbl_weight = QLabel("Loaded: 0 kg (0%)", self)
        self.lbl_weight.setStyleSheet("background-color: #1e293b; padding: 8px; border-radius: 4px; font-weight: bold; color: #38bdf8;")
        kpi_bar.addWidget(self.lbl_weight)

        self.lbl_vol = QLabel("Volume: 0 m\u00b3 (0%)", self)
        self.lbl_vol.setStyleSheet("background-color: #1e293b; padding: 8px; border-radius: 4px; font-weight: bold; color: #34d399;")
        kpi_bar.addWidget(self.lbl_vol)

        self.lbl_axles = QLabel("Kingpin: 0 kg | Bogie: 0 kg", self)
        self.lbl_axles.setStyleSheet("background-color: #1e293b; padding: 8px; border-radius: 4px; font-weight: bold; color: #fbbf24;")
        kpi_bar.addWidget(self.lbl_axles)

        self.lbl_status = QLabel("BALANCED", self)
        self.lbl_status.setStyleSheet("background-color: #065f46; color: #34d399; padding: 8px; border-radius: 4px; font-weight: bold;")
        kpi_bar.addWidget(self.lbl_status)

        main_layout.addLayout(kpi_bar)

        # Splitter: Canvas on top, Table & Manifest on bottom
        splitter = QSplitter(Qt.Orientation.Vertical, self)

        # 2D Trailer CAD Canvas
        self.canvas = TruckTrailerCanvas(self)
        splitter.addWidget(self.canvas)

        # Bottom section: Manifest Table
        tab_widget = QWidget()
        lay_tab = QVBoxLayout(tab_widget)
        lay_tab.setContentsMargins(0, 0, 0, 0)

        self.table = QTableWidget(self)
        self.table.setColumnCount(8)
        self.table.setHorizontalHeaderLabels([
            "#", "Mark", "Length (mm)", "Width (mm)", "Height (mm)", "Weight (kg)", "Load Pos (X, Y, Z)", "Tier"
        ])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        lay_tab.addWidget(self.table)

        splitter.addWidget(tab_widget)
        splitter.setSizes([260, 240])
        main_layout.addWidget(splitter)

        # Bottom Action Bar
        bar = QHBoxLayout()
        btn_csv = QPushButton("Export Manifest (CSV)...", self)
        btn_csv.clicked.connect(self._export_csv)
        bar.addWidget(btn_csv)

        bar.addStretch()

        btn_close = QPushButton("Close", self)
        btn_close.setStyleSheet("background-color: #475569;")
        btn_close.clicked.connect(self.reject)
        bar.addWidget(btn_close)

        btn_apply = QPushButton("Apply Transport Plan", self)
        btn_apply.clicked.connect(self._on_apply)
        bar.addWidget(btn_apply)

        main_layout.addLayout(bar)

    def _run_optimization(self) -> None:
        veh_key = self.combo_vehicle.currentData() or "FLATBED_13_6M"
        vehicle = STANDARD_VEHICLES.get(veh_key, STANDARD_VEHICLES["FLATBED_13_6M"])
        by_phase = self.chk_phase.isChecked()

        self.result = TruckPackingOptimizer.pack_transport(
            packages=self.packages,
            vehicle=vehicle,
            pack_by_phase=by_phase
        )

        self.canvas.set_load_result(self.result)

        # Update KPI labels
        self.lbl_weight.setText(
            f"Weight: {self.result.total_cargo_weight_kg:,.0f} kg ({self.result.payload_utilization_pct:.1f}% Payload)"
        )
        self.lbl_vol.setText(
            f"Volume: {self.result.volume_utilization_pct:.1f}% Deck Space"
        )
        self.lbl_axles.setText(
            f"Kingpin: {self.result.kingpin_load_kg:,.0f} kg | Bogie: {self.result.bogie_load_kg:,.0f} kg"
        )

        if self.result.axle_balance_status == "BALANCED":
            self.lbl_status.setText("STATUS: BALANCED (LEGAL)")
            self.lbl_status.setStyleSheet("background-color: #065f46; color: #34d399; padding: 8px; border-radius: 4px; font-weight: bold;")
        else:
            self.lbl_status.setText(f"STATUS: {self.result.axle_balance_status}")
            self.lbl_status.setStyleSheet("background-color: #991b1b; color: #f87171; padding: 8px; border-radius: 4px; font-weight: bold;")

        # Populate Table
        self.table.setRowCount(len(self.result.packed_items))
        for row, it in enumerate(self.result.packed_items):
            self.table.setItem(row, 0, QTableWidgetItem(str(row + 1)))
            self.table.setItem(row, 1, QTableWidgetItem(it.assembly_mark))
            self.table.setItem(row, 2, QTableWidgetItem(f"{it.placed_l:.0f}"))
            self.table.setItem(row, 3, QTableWidgetItem(f"{it.placed_w:.0f}"))
            self.table.setItem(row, 4, QTableWidgetItem(f"{it.placed_h:.0f}"))
            self.table.setItem(row, 5, QTableWidgetItem(f"{it.weight_kg:,.1f}"))
            self.table.setItem(row, 6, QTableWidgetItem(f"({it.x:.0f}, {it.y:.0f}, {it.z:.0f})"))
            self.table.setItem(row, 7, QTableWidgetItem(f"Tier {it.tier}"))

    def _export_csv(self) -> None:
        if not self.result:
            return
        if not os.environ.get("PYTEST_CURRENT_TEST"):
            path, _ = QFileDialog.getSaveFileName(self, "Export Transport Manifest", "Transport_Manifest.csv", "CSV (*.csv);;All Files (*)")
            if path:
                with open(path, "w", encoding="utf-8") as f:
                    f.write(self.result.manifest_csv)
                QMessageBox.information(self, "Manifest Exported", f"Successfully exported manifest to:\n{path}")

    def _on_apply(self) -> None:
        if self.result:
            self.load_plan_applied.emit({
                "vehicle": self.result.vehicle.vehicle_type,
                "total_weight_kg": self.result.total_cargo_weight_kg,
                "items_packed": len(self.result.packed_items),
                "kingpin_load_kg": self.result.kingpin_load_kg,
                "bogie_load_kg": self.result.bogie_load_kg,
                "cog": (self.result.cog_x_mm, self.result.cog_y_mm, self.result.cog_z_mm)
            })
        self.accept()
