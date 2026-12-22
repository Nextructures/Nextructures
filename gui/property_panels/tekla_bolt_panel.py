"""
tekla_bolt_panel.py

Tekla Structures 2022+ Parity Bolt Group Property Panel.
Features:
- Fastener specifications: Bolt diameter (M12-M36, 1/2"-1-1/2"), Standard (8.8, 10.9, A325, A490).
- Hole definitions: Tolerance, Hole type (Plain, Oversize, Slotted X/Y, Tap, Countersunk).
- Array geometry: Rectangular array (dx, dy spacing strings), Polar circle, XY coordinate list.
- Hardware toggles: Washer 1-3, Nut 1-2, Bolt shank, Thread in material.
- Connected assemblies & parts.
"""

from __future__ import annotations
import re
from typing import Optional, Dict, Any, List
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QFormLayout, QLineEdit, QComboBox,
    QDoubleSpinBox, QSpinBox, QGroupBox, QCheckBox, QLabel
)
from PySide6.QtCore import Qt, Signal

from .tekla_element_panel_base import TeklaElementPanelBase


class TeklaBoltPanel(TeklaElementPanelBase):
    """
    Property panel for Tekla Structures Bolt Groups.
    """
    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(panel_title="Bolt Group Properties", parent=parent)

    def _setup_content_groups(self) -> None:
        self._build_bolt_specs_group()
        self._build_hole_specs_group()
        self._build_array_geometry_group()
        self._build_hardware_group()
        self._build_connected_parts_group()

    def _build_bolt_specs_group(self) -> None:
        grp = QGroupBox("Bolt Specifications")
        form = QFormLayout(grp)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignLeft)

        # Bolt Diameter
        self.bolt_size_combo = QComboBox()
        self.bolt_size_combo.setEditable(True)
        self.bolt_size_combo.addItems([
            "M12", "M16", "M20", "M22", "M24", "M27", "M30", "M36",
            "1/2\"", "5/8\"", "3/4\"", "7/8\"", "1\"", "1-1/8\"", "1-1/4\"", "1-1/2\""
        ])
        self.bolt_size_combo.setCurrentText("M20")
        self.bolt_size_combo.currentTextChanged.connect(lambda t: self.property_modified.emit("bolt_size", t))
        self.add_checked_row(form, "bolt_size", "Bolt Size:", self.bolt_size_combo)

        # Bolt Standard
        self.bolt_std_combo = QComboBox()
        self.bolt_std_combo.setEditable(True)
        self.bolt_std_combo.addItems(["8.8", "10.9", "A325", "A490", "CSK", "ISO 4014"])
        self.bolt_std_combo.setCurrentText("8.8")
        self.bolt_std_combo.currentTextChanged.connect(lambda t: self.property_modified.emit("bolt_standard", t))
        self.add_checked_row(form, "bolt_standard", "Standard:", self.bolt_std_combo)

        # Bolt Type: Workshop vs Site
        self.bolt_type_combo = QComboBox()
        self.bolt_type_combo.addItems(["Workshop", "Site"])
        self.bolt_type_combo.currentTextChanged.connect(lambda t: self.property_modified.emit("bolt_type", t))
        self.add_checked_row(form, "bolt_type", "Bolt Type:", self.bolt_type_combo)

        # Thread in Material
        self.thread_in_mat_chk = QCheckBox("Thread in material")
        self.thread_in_mat_chk.setChecked(True)
        self.thread_in_mat_chk.toggled.connect(lambda b: self.property_modified.emit("thread_in_material", b))
        self.add_checked_row(form, "thread_in_material", "Thread In:", self.thread_in_mat_chk)

        # Cut Length & Extra Length
        len_widget = QWidget()
        l_layout = QHBoxLayout(len_widget)
        l_layout.setContentsMargins(0, 0, 0, 0)
        self.cut_length_spin = QDoubleSpinBox()
        self.cut_length_spin.setRange(0.0, 1000.0)
        self.cut_length_spin.setValue(100.0)
        self.cut_length_spin.setSuffix(" mm")
        self.extra_length_spin = QDoubleSpinBox()
        self.extra_length_spin.setRange(0.0, 500.0)
        self.extra_length_spin.setValue(0.0)
        self.extra_length_spin.setSuffix(" mm")
        l_layout.addWidget(QLabel("Cut:"))
        l_layout.addWidget(self.cut_length_spin)
        l_layout.addWidget(QLabel("Extra:"))
        l_layout.addWidget(self.extra_length_spin)
        self.add_checked_row(form, "cut_and_extra_length", "Lengths:", len_widget)

        self.scroll_layout.addWidget(grp)

    def _build_hole_specs_group(self) -> None:
        grp = QGroupBox("Holes & Slots")
        form = QFormLayout(grp)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignLeft)

        # Tolerance
        self.tolerance_spin = QDoubleSpinBox()
        self.tolerance_spin.setRange(0.0, 20.0)
        self.tolerance_spin.setValue(2.0)
        self.tolerance_spin.setSuffix(" mm")
        self.add_checked_row(form, "tolerance", "Tolerance:", self.tolerance_spin)

        # Hole Type
        self.hole_type_combo = QComboBox()
        self.hole_type_combo.addItems([
            "Plain Round", "Oversized", "Slotted X", "Slotted Y", "Tapped", "Countersunk"
        ])
        self.hole_type_combo.currentTextChanged.connect(self._on_hole_type_changed)
        self.add_checked_row(form, "hole_type", "Hole Type:", self.hole_type_combo)

        # Slotted dimensions
        slot_widget = QWidget()
        s_layout = QHBoxLayout(slot_widget)
        s_layout.setContentsMargins(0, 0, 0, 0)
        self.slot_x_spin = QDoubleSpinBox()
        self.slot_x_spin.setRange(0.0, 200.0)
        self.slot_x_spin.setSuffix(" mm")
        self.slot_y_spin = QDoubleSpinBox()
        self.slot_y_spin.setRange(0.0, 200.0)
        self.slot_y_spin.setSuffix(" mm")
        s_layout.addWidget(QLabel("X:"))
        s_layout.addWidget(self.slot_x_spin)
        s_layout.addWidget(QLabel("Y:"))
        s_layout.addWidget(self.slot_y_spin)
        self.add_checked_row(form, "slotted_dimensions", "Slotted Hole:", slot_widget)

        # Slot rotation
        self.slot_rot_spin = QDoubleSpinBox()
        self.slot_rot_spin.setRange(-360.0, 360.0)
        self.slot_rot_spin.setSuffix(" deg")
        self.add_checked_row(form, "rotate_slots", "Rotate Slots:", self.slot_rot_spin)

        self.scroll_layout.addWidget(grp)

    def _on_hole_type_changed(self, text: str) -> None:
        is_slotted = "Slotted" in text
        self.slot_x_spin.setEnabled(is_slotted)
        self.slot_y_spin.setEnabled(is_slotted)
        self.slot_rot_spin.setEnabled(is_slotted)

    def _build_array_geometry_group(self) -> None:
        grp = QGroupBox("Bolt Group Shape & Spacing")
        form = QFormLayout(grp)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignLeft)

        # Shape selector
        self.shape_combo = QComboBox()
        self.shape_combo.addItems(["Array", "Circle", "XY List"])
        self.shape_combo.currentTextChanged.connect(self._on_shape_changed)
        self.add_checked_row(form, "shape", "Shape:", self.shape_combo)

        # Distance X string
        self.dist_x_edit = QLineEdit("70 70")
        self.dist_x_edit.setPlaceholderText("e.g. 70 70 or 2*70 100")
        self.dist_x_edit.textChanged.connect(lambda t: self.property_modified.emit("dist_x", t))
        self.add_checked_row(form, "dist_x", "Distance X:", self.dist_x_edit)

        # Distance Y string
        self.dist_y_edit = QLineEdit("100")
        self.dist_y_edit.setPlaceholderText("e.g. 100 or 2*100")
        self.dist_y_edit.textChanged.connect(lambda t: self.property_modified.emit("dist_y", t))
        self.add_checked_row(form, "dist_y", "Distance Y:", self.dist_y_edit)

        # Edge distances
        edge_widget = QWidget()
        e_layout = QHBoxLayout(edge_widget)
        e_layout.setContentsMargins(0, 0, 0, 0)
        self.edge_x_spin = QDoubleSpinBox()
        self.edge_x_spin.setRange(0.0, 1000.0)
        self.edge_x_spin.setValue(40.0)
        self.edge_x_spin.setSuffix(" mm")
        self.edge_y_spin = QDoubleSpinBox()
        self.edge_y_spin.setRange(0.0, 1000.0)
        self.edge_y_spin.setValue(40.0)
        self.edge_y_spin.setSuffix(" mm")
        e_layout.addWidget(QLabel("dx:"))
        e_layout.addWidget(self.edge_x_spin)
        e_layout.addWidget(QLabel("dy:"))
        e_layout.addWidget(self.edge_y_spin)
        self.add_checked_row(form, "edge_distances", "Edge Dist:", edge_widget)

        # Circle options (diameter & bolt count)
        circle_widget = QWidget()
        c_layout = QHBoxLayout(circle_widget)
        c_layout.setContentsMargins(0, 0, 0, 0)
        self.circle_diam_spin = QDoubleSpinBox()
        self.circle_diam_spin.setRange(10.0, 10000.0)
        self.circle_diam_spin.setValue(300.0)
        self.circle_diam_spin.setSuffix(" mm")
        self.circle_count_spin = QSpinBox()
        self.circle_count_spin.setRange(3, 128)
        self.circle_count_spin.setValue(8)
        c_layout.addWidget(QLabel("Diam:"))
        c_layout.addWidget(self.circle_diam_spin)
        c_layout.addWidget(QLabel("Count:"))
        c_layout.addWidget(self.circle_count_spin)
        self.add_checked_row(form, "circle_params", "Circle Def:", circle_widget)

        self.scroll_layout.addWidget(grp)

    def _on_shape_changed(self, shape_name: str) -> None:
        is_array = (shape_name == "Array")
        is_circle = (shape_name == "Circle")
        self.dist_x_edit.setEnabled(is_array)
        self.dist_y_edit.setEnabled(is_array)
        self.circle_diam_spin.setEnabled(is_circle)
        self.circle_count_spin.setEnabled(is_circle)

    def _build_hardware_group(self) -> None:
        grp = QGroupBox("Fastener Hardware Assembly")
        form = QFormLayout(grp)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignLeft)

        # Shank toggle
        self.chk_bolt = QCheckBox("Bolt (Shank & Head)")
        self.chk_bolt.setChecked(True)
        self.add_checked_row(form, "bolt_shank", "Bolt:", self.chk_bolt)

        # Washers row
        wash_widget = QWidget()
        w_layout = QHBoxLayout(wash_widget)
        w_layout.setContentsMargins(0, 0, 0, 0)
        self.chk_washer1 = QCheckBox("W1")
        self.chk_washer1.setChecked(True)
        self.chk_washer2 = QCheckBox("W2")
        self.chk_washer2.setChecked(False)
        self.chk_washer3 = QCheckBox("W3")
        self.chk_washer3.setChecked(False)
        w_layout.addWidget(self.chk_washer1)
        w_layout.addWidget(self.chk_washer2)
        w_layout.addWidget(self.chk_washer3)
        self.add_checked_row(form, "washers", "Washers:", wash_widget)

        # Nuts row
        nut_widget = QWidget()
        n_layout = QHBoxLayout(nut_widget)
        n_layout.setContentsMargins(0, 0, 0, 0)
        self.chk_nut1 = QCheckBox("N1")
        self.chk_nut1.setChecked(True)
        self.chk_nut2 = QCheckBox("N2")
        self.chk_nut2.setChecked(False)
        n_layout.addWidget(self.chk_nut1)
        n_layout.addWidget(self.chk_nut2)
        self.add_checked_row(form, "nuts", "Nuts:", nut_widget)

        self.scroll_layout.addWidget(grp)

    def _build_connected_parts_group(self) -> None:
        grp = QGroupBox("Connected Parts")
        form = QFormLayout(grp)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignLeft)

        self.primary_part_edit = QLineEdit()
        self.primary_part_edit.setPlaceholderText("Primary Part ID")
        self.add_checked_row(form, "primary_part_id", "Main Part:", self.primary_part_edit)

        self.secondary_parts_edit = QLineEdit()
        self.secondary_parts_edit.setPlaceholderText("Secondary Part IDs (comma-separated)")
        self.add_checked_row(form, "secondary_part_ids", "Secondaries:", self.secondary_parts_edit)

        self.chk_connect_assemblies = QCheckBox("Connect assemblies")
        self.chk_connect_assemblies.setChecked(True)
        self.add_checked_row(form, "connect_assemblies", "Assemblies:", self.chk_connect_assemblies)

        self.scroll_layout.addWidget(grp)
