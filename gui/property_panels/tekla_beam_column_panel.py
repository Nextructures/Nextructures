"""
tekla_beam_column_panel.py

Tekla Structures 2022+ Parity Column and Beam Property Panel.
Features:
- Polymorphic adaptation for COLUMN and BEAM elements.
- Column elevation controls: Bottom Level (Z_bottom), Top Level (Z_top).
- Beam 3D offsets: Start point (dx, dy, dz), End point (dx, dy, dz).
- Position alignment engine: On plane, Rotation, At depth, with millimeter offsets.
- Numbering series: Part prefix/start, Assembly prefix/start.
- Deforming: Cambering, Warping, Shortening.
- Catalog pickers for Profile and Material.
"""

from __future__ import annotations
import math
from typing import Optional, Dict, Any, List
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QFormLayout, QLineEdit, QComboBox,
    QDoubleSpinBox, QSpinBox, QGroupBox, QPushButton, QCheckBox, QLabel
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor

from .tekla_element_panel_base import TeklaElementPanelBase, TEKLA_CLASS_COLORS

try:
    from gui.dialogs.profile_picker import ProfilePickerDialog
except ImportError:
    ProfilePickerDialog = None

try:
    from gui.dialogs.material_picker import MaterialPickerDialog
except ImportError:
    MaterialPickerDialog = None


class TeklaBeamColumnPanel(TeklaElementPanelBase):
    """
    Property panel for Tekla Structures Columns and Beams.
    """
    def __init__(self, element_type: str = "BEAM", parent: Optional[QWidget] = None) -> None:
        self.element_type: str = element_type.upper()
        title = "Column Properties" if self.element_type == "COLUMN" else "Beam Properties"
        super().__init__(panel_title=title, parent=parent)

    def _setup_content_groups(self) -> None:
        self._build_general_group()
        if self.element_type == "COLUMN":
            self._build_column_position_group()
        else:
            self._build_beam_position_group()
            self._build_end_offsets_group()
        self._build_numbering_group()
        self._build_deforming_group()
        self._build_uda_group()

    def _build_general_group(self) -> None:
        grp = QGroupBox("General & Material")
        form = QFormLayout(grp)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignLeft)

        default_name = "COLUMN" if self.element_type == "COLUMN" else "BEAM"
        self.name_edit = QLineEdit(default_name)
        self.name_edit.textChanged.connect(lambda t: self.property_modified.emit("name", t))
        self.add_checked_row(form, "name", "Name:", self.name_edit)

        # Profile with browse button
        prof_widget = QWidget()
        prof_layout = QHBoxLayout(prof_widget)
        prof_layout.setContentsMargins(0, 0, 0, 0)
        prof_layout.setSpacing(4)

        self.profile_combo = QComboBox()
        self.profile_combo.setEditable(True)
        default_profiles = [
            "UC203x203x46", "UC254x254x73", "UC305x305x97", "HEB200", "HEB300",
            "UB305x165x40", "UB406x178x54", "UB457x191x67", "IPE200", "IPE300",
            "W14X90", "W16X40", "W18X50", "SHS100x100x5", "SHS150x150x8"
        ]
        self.profile_combo.addItems(default_profiles)
        self.profile_combo.currentTextChanged.connect(lambda t: self.property_modified.emit("profile", t))
        prof_layout.addWidget(self.profile_combo, 1)

        self.btn_browse_profile = QPushButton("...")
        self.btn_browse_profile.setMaximumWidth(28)
        self.btn_browse_profile.clicked.connect(self._open_profile_picker)
        prof_layout.addWidget(self.btn_browse_profile)
        self.add_checked_row(form, "profile", "Profile:", prof_widget, input_widget=self.profile_combo)

        # Material with browse button
        mat_widget = QWidget()
        mat_layout = QHBoxLayout(mat_widget)
        mat_layout.setContentsMargins(0, 0, 0, 0)
        mat_layout.setSpacing(4)

        self.material_combo = QComboBox()
        self.material_combo.setEditable(True)
        self.material_combo.addItems(["S275JR", "S355JR", "S355J2", "A36", "A992", "C25/30"])
        self.material_combo.currentTextChanged.connect(lambda t: self.property_modified.emit("material", t))
        mat_layout.addWidget(self.material_combo, 1)

        self.btn_browse_material = QPushButton("...")
        self.btn_browse_material.setMaximumWidth(28)
        self.btn_browse_material.clicked.connect(self._open_material_picker)
        mat_layout.addWidget(self.btn_browse_material)
        self.add_checked_row(form, "material", "Material:", mat_widget, input_widget=self.material_combo)

        # Class palette combo
        self.class_combo = QComboBox()
        for c_id, hex_c in TEKLA_CLASS_COLORS.items():
            self.class_combo.addItem(f"Class {c_id}", c_id)
        self.class_combo.currentIndexChanged.connect(
            lambda idx: self.property_modified.emit("class", self.class_combo.currentData())
        )
        self.add_checked_row(form, "class", "Class:", self.class_combo)

        # Finish string
        self.finish_edit = QLineEdit("PAINT")
        self.finish_edit.textChanged.connect(lambda t: self.property_modified.emit("finish", t))
        self.add_checked_row(form, "finish", "Finish:", self.finish_edit)

        self.scroll_layout.addWidget(grp)

    def _build_column_position_group(self) -> None:
        grp = QGroupBox("Position & Elevation")
        form = QFormLayout(grp)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignLeft)

        # Vertical
        self.vert_combo = QComboBox()
        self.vert_combo.addItems(["Middle", "Down", "Up"])
        self.add_checked_row(form, "pos_vertical", "Vertical:", self.vert_combo)

        # Rotation
        self.rot_combo = QComboBox()
        self.rot_combo.addItems(["Front", "Top", "Back", "Below"])
        self.add_checked_row(form, "pos_rotation", "Rotation:", self.rot_combo)

        # Rotation angle
        self.rot_angle_spin = QDoubleSpinBox()
        self.rot_angle_spin.setRange(-360.0, 360.0)
        self.rot_angle_spin.setSuffix(" deg")
        self.add_checked_row(form, "rotation_angle", "Angle:", self.rot_angle_spin)

        # Horizontal
        self.horiz_combo = QComboBox()
        self.horiz_combo.addItems(["Middle", "Left", "Right"])
        self.add_checked_row(form, "pos_horizontal", "Horizontal:", self.horiz_combo)

        # Column Elevations (Levels)
        self.bottom_level_spin = QDoubleSpinBox()
        self.bottom_level_spin.setRange(-100000.0, 100000.0)
        self.bottom_level_spin.setSuffix(" mm")
        self.bottom_level_spin.setValue(0.0)
        self.add_checked_row(form, "bottom_level", "Bottom Level:", self.bottom_level_spin)

        self.top_level_spin = QDoubleSpinBox()
        self.top_level_spin.setRange(-100000.0, 100000.0)
        self.top_level_spin.setSuffix(" mm")
        self.top_level_spin.setValue(3500.0)
        self.add_checked_row(form, "top_level", "Top Level:", self.top_level_spin)

        self.scroll_layout.addWidget(grp)

    def _build_beam_position_group(self) -> None:
        grp = QGroupBox("Position & Alignment")
        form = QFormLayout(grp)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignLeft)

        # On plane
        on_plane_widget = QWidget()
        op_layout = QHBoxLayout(on_plane_widget)
        op_layout.setContentsMargins(0, 0, 0, 0)
        self.on_plane_combo = QComboBox()
        self.on_plane_combo.addItems(["Middle", "Left", "Right"])
        op_layout.addWidget(self.on_plane_combo, 1)
        self.on_plane_offset = QDoubleSpinBox()
        self.on_plane_offset.setRange(-5000.0, 5000.0)
        self.on_plane_offset.setSuffix(" mm")
        op_layout.addWidget(self.on_plane_offset, 1)
        self.add_checked_row(form, "on_plane", "On Plane:", on_plane_widget)

        # Rotation
        rot_widget = QWidget()
        rot_layout = QHBoxLayout(rot_widget)
        rot_layout.setContentsMargins(0, 0, 0, 0)
        self.rot_combo = QComboBox()
        self.rot_combo.addItems(["Top", "Front", "Back", "Below"])
        rot_layout.addWidget(self.rot_combo, 1)
        self.rot_angle_spin = QDoubleSpinBox()
        self.rot_angle_spin.setRange(-360.0, 360.0)
        self.rot_angle_spin.setSuffix(" deg")
        rot_layout.addWidget(self.rot_angle_spin, 1)
        self.add_checked_row(form, "rotation", "Rotation:", rot_widget)

        # At depth
        depth_widget = QWidget()
        d_layout = QHBoxLayout(depth_widget)
        d_layout.setContentsMargins(0, 0, 0, 0)
        self.depth_combo = QComboBox()
        self.depth_combo.addItems(["Middle", "Front", "Behind"])
        d_layout.addWidget(self.depth_combo, 1)
        self.depth_offset = QDoubleSpinBox()
        self.depth_offset.setRange(-5000.0, 5000.0)
        self.depth_offset.setSuffix(" mm")
        d_layout.addWidget(self.depth_offset, 1)
        self.add_checked_row(form, "at_depth", "At Depth:", depth_widget)

        self.scroll_layout.addWidget(grp)

    def _build_end_offsets_group(self) -> None:
        grp = QGroupBox("End Offsets (Dx, Dy, Dz)")
        form = QFormLayout(grp)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignLeft)

        # Start Point Offsets
        start_w = QWidget()
        s_layout = QHBoxLayout(start_w)
        s_layout.setContentsMargins(0, 0, 0, 0)
        self.start_dx = QDoubleSpinBox()
        self.start_dx.setRange(-10000.0, 10000.0)
        self.start_dx.setPrefix("Dx:")
        self.start_dy = QDoubleSpinBox()
        self.start_dy.setRange(-10000.0, 10000.0)
        self.start_dy.setPrefix("Dy:")
        self.start_dz = QDoubleSpinBox()
        self.start_dz.setRange(-10000.0, 10000.0)
        self.start_dz.setPrefix("Dz:")
        s_layout.addWidget(self.start_dx)
        s_layout.addWidget(self.start_dy)
        s_layout.addWidget(self.start_dz)
        self.add_checked_row(form, "start_offsets", "Start (0):", start_w)

        # End Point Offsets
        end_w = QWidget()
        e_layout = QHBoxLayout(end_w)
        e_layout.setContentsMargins(0, 0, 0, 0)
        self.end_dx = QDoubleSpinBox()
        self.end_dx.setRange(-10000.0, 10000.0)
        self.end_dx.setPrefix("Dx:")
        self.end_dy = QDoubleSpinBox()
        self.end_dy.setRange(-10000.0, 10000.0)
        self.end_dy.setPrefix("Dy:")
        self.end_dz = QDoubleSpinBox()
        self.end_dz.setRange(-10000.0, 10000.0)
        self.end_dz.setPrefix("Dz:")
        e_layout.addWidget(self.end_dx)
        e_layout.addWidget(self.end_dy)
        e_layout.addWidget(self.end_dz)
        self.add_checked_row(form, "end_offsets", "End (1):", end_w)

        # Curved beam controls
        curve_w = QWidget()
        c_layout = QHBoxLayout(curve_w)
        c_layout.setContentsMargins(0, 0, 0, 0)
        self.curve_radius = QDoubleSpinBox()
        self.curve_radius.setRange(0.0, 1000000.0)
        self.curve_radius.setSuffix(" mm")
        self.curve_segments = QSpinBox()
        self.curve_segments.setRange(2, 128)
        self.curve_segments.setValue(16)
        c_layout.addWidget(QLabel("Radius:"))
        c_layout.addWidget(self.curve_radius)
        c_layout.addWidget(QLabel("Segs:"))
        c_layout.addWidget(self.curve_segments)
        self.add_checked_row(form, "curved_beam", "Curved Beam:", curve_w)

        self.scroll_layout.addWidget(grp)

    def _build_numbering_group(self) -> None:
        grp = QGroupBox("Numbering Series")
        form = QFormLayout(grp)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignLeft)

        # Part prefix and start number
        part_w = QWidget()
        p_layout = QHBoxLayout(part_w)
        p_layout.setContentsMargins(0, 0, 0, 0)
        self.part_prefix = QLineEdit("c" if self.element_type == "COLUMN" else "b")
        self.part_prefix.setMaximumWidth(50)
        self.part_start_no = QSpinBox()
        self.part_start_no.setRange(1, 99999)
        self.part_start_no.setValue(1)
        p_layout.addWidget(QLabel("Prefix:"))
        p_layout.addWidget(self.part_prefix)
        p_layout.addWidget(QLabel("Start #:"))
        p_layout.addWidget(self.part_start_no)
        self.add_checked_row(form, "part_numbering", "Part:", part_w)

        # Assembly prefix and start number
        asm_w = QWidget()
        a_layout = QHBoxLayout(asm_w)
        a_layout.setContentsMargins(0, 0, 0, 0)
        self.asm_prefix = QLineEdit("C" if self.element_type == "COLUMN" else "B")
        self.asm_prefix.setMaximumWidth(50)
        self.asm_start_no = QSpinBox()
        self.asm_start_no.setRange(1, 99999)
        self.asm_start_no.setValue(1)
        a_layout.addWidget(QLabel("Prefix:"))
        a_layout.addWidget(self.asm_prefix)
        a_layout.addWidget(QLabel("Start #:"))
        a_layout.addWidget(self.asm_start_no)
        self.add_checked_row(form, "assembly_numbering", "Assembly:", asm_w)

        self.scroll_layout.addWidget(grp)

    def _build_deforming_group(self) -> None:
        grp = QGroupBox("Deforming")
        form = QFormLayout(grp)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignLeft)

        self.warping_spin = QDoubleSpinBox()
        self.warping_spin.setRange(-90.0, 90.0)
        self.warping_spin.setSuffix(" deg")
        self.add_checked_row(form, "warping", "Warping:", self.warping_spin)

        self.camber_spin = QDoubleSpinBox()
        self.camber_spin.setRange(0.0, 500.0)
        self.camber_spin.setSuffix(" mm")
        self.add_checked_row(form, "cambering", "Cambering:", self.camber_spin)

        self.shortening_spin = QDoubleSpinBox()
        self.shortening_spin.setRange(0.0, 500.0)
        self.shortening_spin.setSuffix(" mm")
        self.add_checked_row(form, "shortening", "Shortening:", self.shortening_spin)

        self.scroll_layout.addWidget(grp)

    def _build_uda_group(self) -> None:
        grp = QGroupBox("User-Defined Attributes (UDAs)")
        form = QFormLayout(grp)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignLeft)

        self.phase_spin = QSpinBox()
        self.phase_spin.setRange(1, 999)
        self.phase_spin.setValue(1)
        self.add_checked_row(form, "phase", "Phase:", self.phase_spin)

        self.comment_edit = QLineEdit()
        self.add_checked_row(form, "comment", "Comment:", self.comment_edit)

        self.prelim_mark_edit = QLineEdit()
        self.add_checked_row(form, "prelim_mark", "Prelim Mark:", self.prelim_mark_edit)

        self.scroll_layout.addWidget(grp)

    def _open_profile_picker(self) -> None:
        if ProfilePickerDialog is not None:
            dlg = ProfilePickerDialog(parent=self)
            if dlg.exec():
                sel = dlg.get_selected_profile()
                if sel:
                    idx = self.profile_combo.findText(sel)
                    if idx >= 0:
                        self.profile_combo.setCurrentIndex(idx)
                    else:
                        self.profile_combo.setEditText(sel)
                    self.property_modified.emit("profile", sel)

    def _open_material_picker(self) -> None:
        if MaterialPickerDialog is not None:
            dlg = MaterialPickerDialog(parent=self)
            if dlg.exec():
                sel = dlg.get_selected_material()
                if sel:
                    idx = self.material_combo.findText(sel)
                    if idx >= 0:
                        self.material_combo.setCurrentIndex(idx)
                    else:
                        self.material_combo.setEditText(sel)
                    self.property_modified.emit("material", sel)
