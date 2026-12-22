"""
gui/dialogs/erection_sequence_dialog.py

Tekla Structures 4D Erection Sequence & Phasing Visualizer Dialog (Ctrl+Shift+T).
Features:
- Interactive 4D construction timeline slider with animated step playback.
- Playback controls: First, Previous, Play/Pause animation timer, Next, Last.
- Visualization modes: By Erection Status, By Step Progression, By Crane Zone.
- Crane radius reach verification and collision checking.
- Ground-up auto sequence generator and formatted ASCII schedule export.
"""

from __future__ import annotations
import os
from typing import Optional, Dict, Any, List
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel,
    QComboBox, QSpinBox, QPushButton, QGroupBox, QCheckBox,
    QSlider, QTableWidget, QTableWidgetItem, QHeaderView,
    QApplication, QMessageBox
)
from PySide6.QtGui import QColor, QFont
from PySide6.QtCore import Qt, Signal, QTimer

from core.erection_sequence import ErectionSequenceManager, ErectionTask, ErectionStatus


class ErectionSequenceDialog(QDialog):
    """Tekla Structures 4D Erection Scheduling & Phasing Visualizer."""

    step_changed = Signal(int)
    visualizer_toggled = Signal(bool)
    shading_mode_changed = Signal(str)

    def __init__(self, manager: Optional[ErectionSequenceManager] = None, scene_objects: Optional[List[Any]] = None, parent=None):
        super().__init__(parent)
        self.manager = manager or ErectionSequenceManager()
        self.scene_objects = scene_objects or []
        self.setWindowTitle("4D Erection Scheduling & Phasing Visualizer (Ctrl+Shift+T) -- Tekla Parity")
        self.resize(850, 580)

        # Animation timer
        self.play_timer = QTimer(self)
        self.play_timer.setInterval(800)
        self.play_timer.timeout.connect(self._on_timer_step)
        self.is_playing = False

        self._setup_dark_theme()
        self._init_ui()

        # If no tasks yet, auto-sequence from scene objects
        if not self.manager.tasks and self.scene_objects:
            self.manager.auto_sequence_elements(self.scene_objects)

        self._update_slider_range()
        self._populate_tasks_table()
        self._sync_ui_to_step(self.manager.current_step)

    def _setup_dark_theme(self):
        self.setStyleSheet("""
            QDialog {
                background-color: #0f172a;
                color: #f1f5f9;
                font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
            }
            QLabel {
                color: #cbd5e1;
                font-size: 12px;
            }
            QGroupBox {
                border: 1px solid #334155;
                border-radius: 4px;
                margin-top: 10px;
                font-weight: 600;
                color: #38bdf8;
                padding-top: 12px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 4px;
            }
            QComboBox, QSpinBox {
                background-color: #1e293b;
                border: 1px solid #475569;
                border-radius: 4px;
                color: #f8fafc;
                padding: 4px 8px;
                font-size: 12px;
            }
            QTableWidget {
                background-color: #1e293b;
                border: 1px solid #334155;
                color: #f8fafc;
                gridline-color: #334155;
                selection-background-color: #0284c7;
            }
            QHeaderView::section {
                background-color: #0f172a;
                color: #94a3b8;
                padding: 4px;
                border: 1px solid #334155;
                font-weight: bold;
            }
            QSlider::groove:horizontal {
                border: 1px solid #334155;
                height: 8px;
                background: #1e293b;
                border-radius: 4px;
            }
            QSlider::sub-page:horizontal {
                background: #0284c7;
                border-radius: 4px;
            }
            QSlider::handle:horizontal {
                background: #38bdf8;
                border: 1px solid #0369a1;
                width: 18px;
                margin-top: -5px;
                margin-bottom: -5px;
                border-radius: 9px;
            }
            QPushButton {
                background-color: #1e293b;
                border: 1px solid #475569;
                border-radius: 4px;
                color: #f1f5f9;
                padding: 6px 12px;
                font-weight: 500;
            }
            QPushButton:hover {
                background-color: #334155;
                border-color: #64748b;
            }
            QPushButton#btn_primary {
                background-color: #0284c7;
                border-color: #0369a1;
                color: #ffffff;
                font-weight: bold;
            }
            QPushButton#btn_primary:hover {
                background-color: #0369a1;
            }
        """)

    def _init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(14, 14, 14, 14)
        main_layout.setSpacing(10)

        # Header Title
        hdr = QLabel("[BIM] 4D Erection Scheduling & Phasing Visualizer (Tekla Parity)")
        hdr.setStyleSheet("font-size: 14px; font-weight: bold; color: #38bdf8; margin-bottom: 2px;")
        main_layout.addWidget(hdr)

        # Timeline Slider & Playback Toolbar
        gb_time = QGroupBox("Construction Timeline Playback", self)
        v_time = QVBoxLayout(gb_time)

        # Slider and Step Label
        h_slide = QHBoxLayout()
        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setMinimum(1)
        self.slider.setMaximum(1)
        self.slider.setValue(1)
        self.slider.valueChanged.connect(self._on_slider_moved)
        h_slide.addWidget(self.slider)

        self.lbl_step_counter = QLabel("Step: 1 / 1")
        self.lbl_step_counter.setStyleSheet("font-weight: bold; color: #f59e0b; min-width: 90px;")
        h_slide.addWidget(self.lbl_step_counter)
        v_time.addLayout(h_slide)

        # Playback Buttons
        h_btn = QHBoxLayout()
        self.btn_first = QPushButton("\u23ee First")
        self.btn_first.clicked.connect(self._step_first)
        h_btn.addWidget(self.btn_first)

        self.btn_prev = QPushButton("\u25c0 Prev")
        self.btn_prev.clicked.connect(self._step_prev)
        h_btn.addWidget(self.btn_prev)

        self.btn_play = QPushButton("\u25b6 Play")
        self.btn_play.setObjectName("btn_primary")
        self.btn_play.clicked.connect(self._toggle_play)
        h_btn.addWidget(self.btn_play)

        self.btn_next = QPushButton("\u25b6 Next")
        self.btn_next.clicked.connect(self._step_next)
        h_btn.addWidget(self.btn_next)

        self.btn_last = QPushButton("\u23ed Last")
        self.btn_last.clicked.connect(self._step_last)
        h_btn.addWidget(self.btn_last)

        h_btn.addSpacing(20)
        h_btn.addWidget(QLabel("Speed:"))
        self.combo_speed = QComboBox()
        self.combo_speed.addItems(["Slow (1.2s)", "Normal (0.8s)", "Fast (0.4s)"])
        self.combo_speed.setCurrentIndex(1)
        self.combo_speed.currentIndexChanged.connect(self._change_speed)
        h_btn.addWidget(self.combo_speed)

        h_btn.addStretch()
        v_time.addLayout(h_btn)
        main_layout.addWidget(gb_time)

        # Options Strip: Shading Mode & Crane Toggle
        h_opts = QHBoxLayout()
        h_opts.addWidget(QLabel("Shading Mode:"))
        self.combo_shading = QComboBox()
        self.combo_shading.addItems(["STATUS (Planned/Erected)", "PROGRESSION (Gradient)", "CRANE (Lifting Zones)"])
        self.combo_shading.currentIndexChanged.connect(self._on_shading_mode_changed)
        h_opts.addWidget(self.combo_shading)

        self.chk_crane_env = QCheckBox("Show Crane Envelopes (35m Radius)")
        self.chk_crane_env.setChecked(self.manager.show_crane_envelopes)
        self.chk_crane_env.toggled.connect(self._on_crane_toggle)
        h_opts.addWidget(self.chk_crane_env)

        self.chk_enable_viz = QCheckBox("Enable 4D Viewport Ghosting")
        self.chk_enable_viz.setChecked(True)
        self.chk_enable_viz.toggled.connect(self._on_viz_toggle)
        h_opts.addWidget(self.chk_enable_viz)

        h_opts.addStretch()
        self.btn_resequence = QPushButton("[ACCEL] Auto-Sequence (Ground-Up)")
        self.btn_resequence.clicked.connect(self._resequence_objects)
        h_opts.addWidget(self.btn_resequence)

        main_layout.addLayout(h_opts)

        # Tasks Table
        self.table = QTableWidget(self)
        self.table.setColumnCount(8)
        self.table.setHorizontalHeaderLabels([
            "Step", "Mark", "Name", "Elevation mm", "Centroid (X, Y)", "Weight kg", "Crane", "Status"
        ])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.itemClicked.connect(self._on_table_row_clicked)
        main_layout.addWidget(self.table)

        # Bottom Actions
        b_layout = QHBoxLayout()
        self.btn_export_rep = QPushButton("[LIST] Export Schedule Report")
        self.btn_export_rep.clicked.connect(self._export_report)
        b_layout.addWidget(self.btn_export_rep)
        b_layout.addStretch()

        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.accept)
        b_layout.addWidget(self.btn_close)

        main_layout.addLayout(b_layout)

    def _update_slider_range(self):
        max_s = self.manager.max_step
        self.slider.setRange(1, max_s)

    def _populate_tasks_table(self):
        tasks = self.manager.tasks
        self.table.setRowCount(len(tasks))
        for row, t in enumerate(tasks):
            cx, cy, _ = t.centroid
            self.table.setItem(row, 0, QTableWidgetItem(str(t.step_number)))
            self.table.setItem(row, 1, QTableWidgetItem(t.mark))
            self.table.setItem(row, 2, QTableWidgetItem(t.name))
            self.table.setItem(row, 3, QTableWidgetItem(f"{t.elevation_z:.1f}"))
            self.table.setItem(row, 4, QTableWidgetItem(f"({int(cx)}, {int(cy)})"))
            self.table.setItem(row, 5, QTableWidgetItem(f"{t.weight_kg:.1f}"))
            self.table.setItem(row, 6, QTableWidgetItem(t.crane_id))
            self.table.setItem(row, 7, QTableWidgetItem(t.status.value))

    def _sync_ui_to_step(self, step: int):
        self.manager.set_current_step(step)
        self.slider.blockSignals(True)
        self.slider.setValue(step)
        self.slider.blockSignals(False)

        max_s = self.manager.max_step
        self.lbl_step_counter.setText(f"Step: {step} / {max_s}")

        # Highlight current row in table
        for r in range(self.table.rowCount()):
            is_cur = (r + 1 == step)
            color = QColor("#f59e0b") if is_cur else (QColor("#10b981") if r + 1 < step else QColor("#94a3b8"))
            for c in range(self.table.columnCount()):
                item = self.table.item(r, c)
                if item:
                    item.setForeground(color)
                    if is_cur:
                        item.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
                    else:
                        item.setFont(QFont("Segoe UI", 9))

        if 0 <= step - 1 < self.table.rowCount():
            self.table.selectRow(step - 1)

        self.step_changed.emit(step)

    def _on_slider_moved(self, value: int):
        self._sync_ui_to_step(value)

    def _on_table_row_clicked(self, item):
        row = self.table.row(item)
        self._sync_ui_to_step(row + 1)

    def _step_first(self):
        self._sync_ui_to_step(1)

    def _step_prev(self):
        self._sync_ui_to_step(max(1, self.manager.current_step - 1))

    def _step_next(self):
        self._sync_ui_to_step(min(self.manager.max_step, self.manager.current_step + 1))

    def _step_last(self):
        self._sync_ui_to_step(self.manager.max_step)

    def _toggle_play(self):
        if self.is_playing:
            self.play_timer.stop()
            self.btn_play.setText("\u25b6 Play")
            self.is_playing = False
        else:
            if self.manager.current_step >= self.manager.max_step:
                self._sync_ui_to_step(1)
            self.play_timer.start()
            self.btn_play.setText("\u23f8 Pause")
            self.is_playing = True

    def _on_timer_step(self):
        cur = self.manager.current_step
        if cur < self.manager.max_step:
            self._sync_ui_to_step(cur + 1)
        else:
            self._toggle_play()

    def _change_speed(self, idx: int):
        intervals = [1200, 800, 400]
        self.play_timer.setInterval(intervals[idx])

    def _on_shading_mode_changed(self, idx: int):
        modes = ["STATUS", "PROGRESSION", "CRANE"]
        mode = modes[idx]
        self.manager.shading_mode = mode
        self.shading_mode_changed.emit(mode)

    def _on_crane_toggle(self, checked: bool):
        self.manager.show_crane_envelopes = checked
        self.visualizer_toggled.emit(checked)

    def _on_viz_toggle(self, checked: bool):
        self.manager.is_visualizer_active = checked
        self.visualizer_toggled.emit(checked)

    def _resequence_objects(self):
        if self.scene_objects:
            self.manager.auto_sequence_elements(self.scene_objects)
            self._update_slider_range()
            self._populate_tasks_table()
            self._sync_ui_to_step(1)

    def _export_report(self):
        rep = self.manager.generate_schedule_report()
        QApplication.clipboard().setText(rep)
        if not os.environ.get("PYTEST_CURRENT_TEST"):
            QMessageBox.information(
                self,
                "Report Copied",
                f"4D Erection Schedule report copied to clipboard ({len(self.manager.tasks)} tasks)."
            )
