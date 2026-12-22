"""
gui.dialogs.direct_manipulation_dialog

Direct Manipulation (DM) properties and control dialog.
Provides interactive control over DM handles, snap tolerances, live dimension overlays,
3-axis gizmos, and contextual mini-toolbar settings.
Strict Zero-Emoji Policy.
"""

from __future__ import annotations
from typing import Optional, Dict, Any, List

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QTabWidget,
    QWidget,
    QLabel,
    QLineEdit,
    QPushButton,
    QCheckBox,
    QDoubleSpinBox,
    QSpinBox,
    QComboBox,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QGroupBox,
)

from core.direct_manipulation_engine import (
    DirectManipulationEngine,
    Vector3,
    HandleType,
    GizmoAxis,
)


class DirectManipulationDialog(QDialog):
    """Configuration and state inspection dialog for Tekla Direct Manipulation."""

    handles_updated = Signal()
    dimension_applied = Signal(float)
    action_triggered = Signal(str)

    def __init__(self, dm_engine: Optional[DirectManipulationEngine] = None, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Direct Manipulation Settings (D)")
        self.resize(650, 480)

        self.engine = dm_engine or DirectManipulationEngine()
        self._init_ui()
        self.refresh_from_engine()

    def _init_ui(self) -> None:
        layout = QVBoxLayout(self)

        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)

        self._setup_grip_tab()
        self._setup_selection_tab()
        self._setup_dimension_tab()
        self._setup_gizmo_tab()
        self._setup_mini_toolbar_tab()

        # Bottom buttons
        btn_layout = QHBoxLayout()
        self.chk_dm_enabled = QCheckBox("Direct Manipulation Enabled (D)")
        self.chk_dm_enabled.setChecked(self.engine.is_enabled)
        self.chk_dm_enabled.toggled.connect(self._on_toggle_dm)
        btn_layout.addWidget(self.chk_dm_enabled)

        btn_layout.addStretch()

        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.accept)
        btn_layout.addWidget(self.btn_close)

        layout.addLayout(btn_layout)

    def _setup_grip_tab(self) -> None:
        tab = QWidget()
        lay = QVBoxLayout(tab)

        grp_general = QGroupBox("Grip Handle Behavior")
        form_lay = QVBoxLayout(grp_general)

        h1 = QHBoxLayout()
        h1.addWidget(QLabel("Snap Tolerance (mm):"))
        self.spn_snap_tol = QDoubleSpinBox()
        self.spn_snap_tol.setRange(1.0, 500.0)
        self.spn_snap_tol.setValue(self.engine.snapping.snap_tolerance)
        self.spn_snap_tol.valueChanged.connect(self._on_snap_tol_changed)
        h1.addWidget(self.spn_snap_tol)
        form_lay.addLayout(h1)

        self.chk_ortho = QCheckBox("Snap to Orthogonal & 45 deg Increments")
        self.chk_ortho.setChecked(True)
        form_lay.addWidget(self.chk_ortho)

        self.chk_live_dims = QCheckBox("Show Dynamic Dimensions during Drag")
        self.chk_live_dims.setChecked(True)
        form_lay.addWidget(self.chk_live_dims)

        lay.addWidget(grp_general)
        lay.addStretch()
        self.tabs.addTab(tab, "Grip Settings")

    def _setup_selection_tab(self) -> None:
        tab = QWidget()
        lay = QVBoxLayout(tab)

        lay.addWidget(QLabel("Active Element DM Handles:"))
        self.tbl_handles = QTableWidget(0, 4)
        self.tbl_handles.setHorizontalHeaderLabels(["Handle ID", "Type", "Position (X, Y, Z)", "Constraint"])
        self.tbl_handles.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        lay.addWidget(self.tbl_handles)

        self.tabs.addTab(tab, "Active Grips")

    def _setup_dimension_tab(self) -> None:
        tab = QWidget()
        lay = QVBoxLayout(tab)

        grp_dim = QGroupBox("Live Measurement Parameter")
        dim_lay = QVBoxLayout(grp_dim)

        h1 = QHBoxLayout()
        h1.addWidget(QLabel("Current Distance (mm):"))
        self.lbl_dim_val = QLabel("0.0")
        h1.addWidget(self.lbl_dim_val)
        dim_lay.addLayout(h1)

        h2 = QHBoxLayout()
        h2.addWidget(QLabel("Inline Input (e.g. 6000, +500, -200):"))
        self.txt_inline_dim = QLineEdit()
        self.txt_inline_dim.setPlaceholderText("Enter distance or offset...")
        h2.addWidget(self.txt_inline_dim)

        self.btn_apply_dim = QPushButton("Apply Distance")
        self.btn_apply_dim.clicked.connect(self._on_apply_inline_dim)
        h2.addWidget(self.btn_apply_dim)
        dim_lay.addLayout(h2)

        lay.addWidget(grp_dim)
        lay.addStretch()
        self.tabs.addTab(tab, "Live Dimensions")

    def _setup_gizmo_tab(self) -> None:
        tab = QWidget()
        lay = QVBoxLayout(tab)

        grp_gizmo = QGroupBox("3-Axis Transform Gizmo")
        g_lay = QVBoxLayout(grp_gizmo)

        h1 = QHBoxLayout()
        h1.addWidget(QLabel("Gizmo Axis Length (mm):"))
        self.spn_axis_len = QDoubleSpinBox()
        self.spn_axis_len.setRange(100.0, 5000.0)
        self.spn_axis_len.setValue(self.engine.gizmo.axis_length)
        self.spn_axis_len.valueChanged.connect(self._on_gizmo_length_changed)
        h1.addWidget(self.spn_axis_len)
        g_lay.addLayout(h1)

        h2 = QHBoxLayout()
        h2.addWidget(QLabel("Active Axis Lock:"))
        self.cmb_gizmo_axis = QComboBox()
        self.cmb_gizmo_axis.addItems(["FREE", "X", "Y", "Z", "XY", "XZ", "YZ"])
        self.cmb_gizmo_axis.currentTextChanged.connect(self._on_gizmo_axis_selected)
        h2.addWidget(self.cmb_gizmo_axis)
        g_lay.addLayout(h2)

        lay.addWidget(grp_gizmo)
        lay.addStretch()
        self.tabs.addTab(tab, "Transform Gizmo")

    def _setup_mini_toolbar_tab(self) -> None:
        tab = QWidget()
        lay = QVBoxLayout(tab)

        lay.addWidget(QLabel("Contextual Mini-Toolbar Actions:"))
        self.tbl_actions = QTableWidget(0, 3)
        self.tbl_actions.setHorizontalHeaderLabels(["Action ID", "Label", "Tooltip"])
        self.tbl_actions.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        lay.addWidget(self.tbl_actions)

        btn_trigger = QPushButton("Trigger Selected Action")
        btn_trigger.clicked.connect(self._on_trigger_toolbar_action)
        lay.addWidget(btn_trigger)

        self.tabs.addTab(tab, "Contextual Toolbar")

    def refresh_from_engine(self) -> None:
        """Populates UI elements from the underlying DirectManipulationEngine."""
        self.chk_dm_enabled.setChecked(self.engine.is_enabled)
        self.spn_snap_tol.setValue(self.engine.snapping.snap_tolerance)

        # Grips Table
        self.tbl_handles.setRowCount(0)
        for h in self.engine.handles:
            r = self.tbl_handles.rowCount()
            self.tbl_handles.insertRow(r)
            self.tbl_handles.setItem(r, 0, QTableWidgetItem(h.handle_id))
            self.tbl_handles.setItem(r, 1, QTableWidgetItem(h.handle_type.value))
            pos_str = f"({h.position.x:.1f}, {h.position.y:.1f}, {h.position.z:.1f})"
            self.tbl_handles.setItem(r, 2, QTableWidgetItem(pos_str))
            self.tbl_handles.setItem(r, 3, QTableWidgetItem(h.constraint.value))

        # Live Measurement
        if self.engine.measurement:
            self.lbl_dim_val.setText(f"{self.engine.measurement.get_dimension_value():.1f} mm")
        else:
            self.lbl_dim_val.setText("None")

        # Mini Toolbar
        self.tbl_actions.setRowCount(0)
        for act in self.engine.mini_toolbar.actions:
            r = self.tbl_actions.rowCount()
            self.tbl_actions.insertRow(r)
            self.tbl_actions.setItem(r, 0, QTableWidgetItem(act.action_id))
            self.tbl_actions.setItem(r, 1, QTableWidgetItem(act.label))
            self.tbl_actions.setItem(r, 2, QTableWidgetItem(act.tooltip))

    def _on_toggle_dm(self, enabled: bool) -> None:
        self.engine.is_enabled = enabled

    def _on_snap_tol_changed(self, val: float) -> None:
        self.engine.snapping.snap_tolerance = val

    def _on_gizmo_length_changed(self, val: float) -> None:
        self.engine.gizmo.axis_length = val

    def _on_gizmo_axis_selected(self, text: str) -> None:
        if text == "FREE":
            self.engine.gizmo.active_axis = None
        else:
            self.engine.gizmo.active_axis = GizmoAxis[text]

    def _on_apply_inline_dim(self) -> None:
        text = self.txt_inline_dim.text().strip()
        if not text or not self.engine.measurement:
            return
        parsed = self.engine.measurement.parse_inline_input(text)
        if parsed is not None:
            self.dimension_applied.emit(parsed)
            self.lbl_dim_val.setText(f"{parsed:.1f} mm")

    def _on_trigger_toolbar_action(self) -> None:
        row = self.tbl_actions.currentRow()
        if row >= 0:
            act_id = self.tbl_actions.item(row, 0).text()
            cb = self.engine.mini_toolbar.trigger_action(act_id)
            if cb:
                self.action_triggered.emit(cb)
