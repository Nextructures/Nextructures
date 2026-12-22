"""
tekla_plate_panel.py

Tekla Structures 2022+ Parity Contour Plate Property Panel.
Features:
- Contour plate profile / thickness (PL6 through PL100).
- Position at depth: Front, Middle, Behind with millimeter offset.
- Numbering series: Part/Assembly prefixes and start numbers.
- Boundary vertices table with X, Y, Z coordinates and Chamfer definition (Line, Rounding, Arc, Bevel).
- Material and Class palette integration.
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


class TeklaPlatePanel(TeklaElementPanelBase):
    """
    Property panel for Tekla Structures Contour Plates.
    """
    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(panel_title="Contour Plate Properties", parent=parent)

    def _setup_content_groups(self) -> None:
        self._build_general_group()
        self._build_position_group()
        self._build_numbering_group()
        self._build_vertices_group()

    def _build_general_group(self) -> None:
        grp = QGroupBox("General & Material")
        form = QFormLayout(grp)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignLeft)

        self.name_edit = QLineEdit("PLATE")
        self.add_checked_row(form, "name", "Name:", self.name_edit)

        # Profile / Thickness
        self.profile_combo = QComboBox()
        self.profile_combo.setEditable(True)
        self.profile_combo.addItems([
            "PL6", "PL8", "PL10", "PL12", "PL15", "PL16", "PL20", "PL25", "PL30", "PL40", "PL50"
        ])
        self.profile_combo.setCurrentText("PL12")
        self.add_checked_row(form, "profile", "Profile:", self.profile_combo)

        # Material
        self.material_combo = QComboBox()
        self.material_combo.setEditable(True)
        self.material_combo.addItems(["S275JR", "S355JR", "S355J2", "A36", "A572-50"])
        self.add_checked_row(form, "material", "Material:", self.material_combo)

        # Class palette
        self.class_combo = QComboBox()
        for c_id in TEKLA_CLASS_COLORS.keys():
            self.class_combo.addItem(f"Class {c_id}", c_id)
        self.class_combo.setCurrentIndex(0)
        self.add_checked_row(form, "class", "Class:", self.class_combo)

        # Finish
        self.finish_edit = QLineEdit("PAINT")
        self.add_checked_row(form, "finish", "Finish:", self.finish_edit)

        self.scroll_layout.addWidget(grp)

    def _build_position_group(self) -> None:
        grp = QGroupBox("Position")
        form = QFormLayout(grp)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignLeft)

        depth_widget = QWidget()
        d_layout = QHBoxLayout(depth_widget)
        d_layout.setContentsMargins(0, 0, 0, 0)
        self.depth_combo = QComboBox()
        self.depth_combo.addItems(["Front", "Middle", "Behind"])
        d_layout.addWidget(self.depth_combo, 1)
        self.depth_offset = QDoubleSpinBox()
        self.depth_offset.setRange(-5000.0, 5000.0)
        self.depth_offset.setSuffix(" mm")
        d_layout.addWidget(self.depth_offset, 1)
        self.add_checked_row(form, "at_depth", "At Depth:", depth_widget)

        self.scroll_layout.addWidget(grp)

    def _build_numbering_group(self) -> None:
        grp = QGroupBox("Numbering Series")
        form = QFormLayout(grp)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignLeft)

        # Part prefix and start no
        p_widget = QWidget()
        p_layout = QHBoxLayout(p_widget)
        p_layout.setContentsMargins(0, 0, 0, 0)
        self.part_prefix = QLineEdit("p")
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
        self.asm_prefix = QLineEdit("PL")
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

    def _build_vertices_group(self) -> None:
        grp = QGroupBox("Contour Vertices & Chamfers")
        v_layout = QVBoxLayout(grp)

        self.vertices_table = QTableWidget(4, 5)
        self.vertices_table.setHorizontalHeaderLabels(["X (mm)", "Y (mm)", "Z (mm)", "Chamfer", "Dim (mm)"])
        self.vertices_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.vertices_table.setMaximumHeight(150)
        v_layout.addWidget(self.vertices_table)

        btn_row = QHBoxLayout()
        self.btn_add_pt = QPushButton("Add Point")
        self.btn_add_pt.clicked.connect(self._add_vertex_row)
        self.btn_del_pt = QPushButton("Delete Point")
        self.btn_del_pt.clicked.connect(self._delete_vertex_row)
        btn_row.addWidget(self.btn_add_pt)
        btn_row.addWidget(self.btn_del_pt)
        v_layout.addLayout(btn_row)

        self.scroll_layout.addWidget(grp)

    def _add_vertex_row(self) -> None:
        r = self.vertices_table.rowCount()
        self.vertices_table.insertRow(r)
        self.vertices_table.setItem(r, 0, QTableWidgetItem("0.0"))
        self.vertices_table.setItem(r, 1, QTableWidgetItem("0.0"))
        self.vertices_table.setItem(r, 2, QTableWidgetItem("0.0"))
        self.vertices_table.setItem(r, 3, QTableWidgetItem("None"))
        self.vertices_table.setItem(r, 4, QTableWidgetItem("0.0"))

    def _delete_vertex_row(self) -> None:
        curr = self.vertices_table.currentRow()
        if curr >= 0 and self.vertices_table.rowCount() > 3:
            self.vertices_table.removeRow(curr)
