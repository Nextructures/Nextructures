"""
tekla_polybeam_panel.py

Tekla Structures 2022+ Parity Polybeam Property Panel.
Features:
- Polybeam profile & material catalog integration.
- Trajectory vertices table with X, Y, Z coordinates and tangent fillet radii.
- Position alignment engine (On plane, Rotation, At depth).
- Numbering series.
"""

from __future__ import annotations
from typing import Optional, Dict, Any, List
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QFormLayout, QLineEdit, QComboBox,
    QDoubleSpinBox, QSpinBox, QGroupBox, QPushButton, QTableWidget,
    QTableWidgetItem, QHeaderView, QLabel
)
from PySide6.QtCore import Qt, Signal

from .tekla_element_panel_base import TeklaElementPanelBase, TEKLA_CLASS_COLORS


class TeklaPolybeamPanel(TeklaElementPanelBase):
    """
    Property panel for Tekla Structures Polybeams.
    """
    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(panel_title="Polybeam Properties", parent=parent)

    def _setup_content_groups(self) -> None:
        self._build_general_group()
        self._build_position_group()
        self._build_numbering_group()
        self._build_points_group()

    def _build_general_group(self) -> None:
        grp = QGroupBox("General & Material")
        form = QFormLayout(grp)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignLeft)

        self.name_edit = QLineEdit("POLYBEAM")
        self.add_checked_row(form, "name", "Name:", self.name_edit)

        # Profile
        self.profile_combo = QComboBox()
        self.profile_combo.setEditable(True)
        self.profile_combo.addItems([
            "UB305x165x40", "UB406x178x54", "HEA200", "HEA300", "IPE200", "SHS100x100x5"
        ])
        self.add_checked_row(form, "profile", "Profile:", self.profile_combo)

        # Material
        self.material_combo = QComboBox()
        self.material_combo.setEditable(True)
        self.material_combo.addItems(["S275JR", "S355JR", "S355J2", "A36"])
        self.add_checked_row(form, "material", "Material:", self.material_combo)

        # Class
        self.class_combo = QComboBox()
        for c_id in TEKLA_CLASS_COLORS.keys():
            self.class_combo.addItem(f"Class {c_id}", c_id)
        self.add_checked_row(form, "class", "Class:", self.class_combo)

        # Finish
        self.finish_edit = QLineEdit("PAINT")
        self.add_checked_row(form, "finish", "Finish:", self.finish_edit)

        self.scroll_layout.addWidget(grp)

    def _build_position_group(self) -> None:
        grp = QGroupBox("Position & Alignment")
        form = QFormLayout(grp)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignLeft)

        # On plane
        self.on_plane_combo = QComboBox()
        self.on_plane_combo.addItems(["Middle", "Left", "Right"])
        self.add_checked_row(form, "on_plane", "On Plane:", self.on_plane_combo)

        # Rotation
        self.rot_combo = QComboBox()
        self.rot_combo.addItems(["Top", "Front", "Back", "Below"])
        self.add_checked_row(form, "rotation", "Rotation:", self.rot_combo)

        # At depth
        self.depth_combo = QComboBox()
        self.depth_combo.addItems(["Middle", "Front", "Behind"])
        self.add_checked_row(form, "at_depth", "At Depth:", self.depth_combo)

        self.scroll_layout.addWidget(grp)

    def _build_numbering_group(self) -> None:
        grp = QGroupBox("Numbering Series")
        form = QFormLayout(grp)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignLeft)

        # Part prefix and start no
        p_widget = QWidget()
        p_layout = QHBoxLayout(p_widget)
        p_layout.setContentsMargins(0, 0, 0, 0)
        self.part_prefix = QLineEdit("pb")
        self.part_prefix.setMaximumWidth(50)
        self.part_start_no = QSpinBox()
        self.part_start_no.setRange(1, 99999)
        self.part_start_no.setValue(1)
        p_layout.addWidget(QLabel("Prefix:"))
        p_layout.addWidget(self.part_prefix)
        p_layout.addWidget(QLabel("Start #:"))
        p_layout.addWidget(self.part_start_no)
        self.add_checked_row(form, "part_numbering", "Part:", p_widget)

        # Assembly prefix and start no
        a_widget = QWidget()
        a_layout = QHBoxLayout(a_widget)
        a_layout.setContentsMargins(0, 0, 0, 0)
        self.asm_prefix = QLineEdit("PB")
        self.asm_prefix.setMaximumWidth(50)
        self.asm_start_no = QSpinBox()
        self.asm_start_no.setRange(1, 99999)
        self.asm_start_no.setValue(1)
        a_layout.addWidget(QLabel("Prefix:"))
        a_layout.addWidget(self.asm_prefix)
        a_layout.addWidget(QLabel("Start #:"))
        a_layout.addWidget(self.asm_start_no)
        self.add_checked_row(form, "assembly_numbering", "Assembly:", a_widget)

        self.scroll_layout.addWidget(grp)

    def _build_points_group(self) -> None:
        grp = QGroupBox("Trajectory Internal Points")
        p_layout = QVBoxLayout(grp)

        self.points_table = QTableWidget(3, 4)
        self.points_table.setHorizontalHeaderLabels(["X (mm)", "Y (mm)", "Z (mm)", "Radius (mm)"])
        self.points_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.points_table.setMaximumHeight(140)
        p_layout.addWidget(self.points_table)

        btn_row = QHBoxLayout()
        self.btn_add_pt = QPushButton("Add Point")
        self.btn_add_pt.clicked.connect(self._add_point_row)
        self.btn_del_pt = QPushButton("Delete Point")
        self.btn_del_pt.clicked.connect(self._delete_point_row)
        btn_row.addWidget(self.btn_add_pt)
        btn_row.addWidget(self.btn_del_pt)
        p_layout.addLayout(btn_row)

        self.scroll_layout.addWidget(grp)

    def _add_point_row(self) -> None:
        r = self.points_table.rowCount()
        self.points_table.insertRow(r)
        self.points_table.setItem(r, 0, QTableWidgetItem("0.0"))
        self.points_table.setItem(r, 1, QTableWidgetItem("0.0"))
        self.points_table.setItem(r, 2, QTableWidgetItem("0.0"))
        self.points_table.setItem(r, 3, QTableWidgetItem("0.0"))

    def _delete_point_row(self) -> None:
        curr = self.points_table.currentRow()
        if curr >= 0 and self.points_table.rowCount() > 2:
            self.points_table.removeRow(curr)
