"""
property_panel.py

Tekla Structures 2022+ Dynamic Property Inspector & Bulk Modification Engine for OpenBIM.
Features:
- Polymorphic adaptation for Beams, Columns, Contour Plates, Bolt Groups, and Welds.
- Interactive Profile & Material Catalog Pickers (ProfilePickerDialog, MaterialPickerDialog).
- Reference line detailing: On plane (Middle/Left/Right), Rotation (Top/Front/Back/Below),
  At depth (Front/Middle/Behind), End offsets Dx, Dy, Dz.
- Fabrication Numbering Series (Part/Assembly prefixes & start numbers, mark freeze toggle).
- Signature Tekla "Checkbox Selective Bulk-Modification" engine for multi-selection (*varies*).
- Real-time search filter and property preset manager (standard, etc.).
"""

from __future__ import annotations
import math
import os
from typing import Optional, Dict, Any, List
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QFormLayout, QLineEdit, QComboBox, 
    QDoubleSpinBox, QGroupBox, QScrollArea, QPushButton, QCheckBox, QLabel,
    QMessageBox
)
from PySide6.QtCore import Qt, Signal, QSize
from gui.ribbon_icons import RibbonIconPainter
from gui.dialogs.profile_picker import ProfilePickerDialog
from gui.dialogs.material_picker import MaterialPickerDialog
from export.tekla_attribute_io import TeklaAttributeIO


class PropertyPanel(QWidget):
    """
    Tekla Structures 2022+ Equivalent Property Pane & Bulk Modification Engine.
    """
    property_changed = Signal(dict)
    properties_applied = Signal(dict, list)  # (modified_fields, target_ids)
    delete_requested = Signal()

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        
        self.model_dir: Optional[str] = None
        self.active_object_type: str = "BEAM"
        self.active_object_data: Optional[Dict[str, Any]] = None
        self.selected_objects: List[Dict[str, Any]] = []
        self._updating_lock: bool = False
        self.checkboxes: Dict[str, QCheckBox] = {}
        self.property_widgets: Dict[str, QWidget] = {}
        self._modified_keys: set = set()
        self.property_rows: List[tuple] = []  # (form_layout, chk, widget, label_text)
        self.is_frozen: bool = False

        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)
        self.layout.setSpacing(4)

        # 1. Header Toolbar (Filter + Presets)
        self._setup_header_toolbar()
        
        # 2. Main Scroll Area with Polymorphic Groups
        self.scroll_area = QScrollArea(self)
        self.scroll_area.setWidgetResizable(True)
        self.scroll_content = QWidget()
        self.scroll_layout = QVBoxLayout(self.scroll_content)
        self.scroll_layout.setContentsMargins(6, 6, 6, 6)
        self.scroll_layout.setSpacing(8)

        self._setup_general_group()
        self._setup_numbering_group()
        self._setup_position_group()
        self._setup_deforming_group()
        self._setup_analysis_group()
        self._setup_cast_unit_group()
        self._setup_plate_group()
        self._setup_bolt_group()
        self._setup_weld_group()
        self._setup_uda_group()
        
        self.scroll_layout.addStretch()
        self.scroll_area.setWidget(self.scroll_content)
        self.layout.addWidget(self.scroll_area)

        # 3. Bottom Action Bar (Modify + Delete)
        self._setup_bottom_actions()
        
        self.set_theme_mode("light")

    def _setup_header_toolbar(self) -> None:
        header_widget = QWidget()
        header_layout = QVBoxLayout(header_widget)
        header_layout.setContentsMargins(6, 6, 6, 2)
        header_layout.setSpacing(4)

        # Search / Filter Properties
        self.filter_edit = QLineEdit()
        self.filter_edit.setPlaceholderText("Filter properties (e.g. Profile, Depth)...")
        self.filter_edit.textChanged.connect(self._on_filter_changed)
        header_layout.addWidget(self.filter_edit)

        # Preset Management Bar
        preset_layout = QHBoxLayout()
        preset_layout.setSpacing(4)
        lbl_p = QLabel("Preset:")
        lbl_p.setStyleSheet("font-weight: bold; font-size: 11px;")
        self.preset_combo = QComboBox()
        self.preset_combo.setEditable(True)
        self.preset_combo.addItems(["standard"])
        
        self.btn_save_preset = QPushButton("Save")
        self.btn_save_preset.setMaximumWidth(45)
        self.btn_save_preset.setToolTip("Save property preset (standard.<ext>)")
        self.btn_save_preset.clicked.connect(self._on_save_preset)

        self.btn_load_preset = QPushButton("Load")
        self.btn_load_preset.setMaximumWidth(45)
        self.btn_load_preset.setToolTip("Load property preset from attributes or environment")
        self.btn_load_preset.clicked.connect(self._on_load_preset)

        self.btn_save_as_preset = QPushButton("Save as...")
        self.btn_save_as_preset.setMaximumWidth(65)
        self.btn_save_as_preset.setToolTip("Save preset under a new name")
        self.btn_save_as_preset.clicked.connect(self._on_save_as_preset)

        preset_layout.addWidget(lbl_p)
        preset_layout.addWidget(self.preset_combo, 1)
        preset_layout.addWidget(self.btn_save_preset)
        preset_layout.addWidget(self.btn_load_preset)
        preset_layout.addWidget(self.btn_save_as_preset)
        header_layout.addLayout(preset_layout)

        # Selection Summary Label
        self.selection_label = QLabel("No Object Selected")
        self.selection_label.setStyleSheet("color: #0284c7; font-weight: bold; font-size: 11px;")
        header_layout.addWidget(self.selection_label)

        self.layout.addWidget(header_widget)

    def _add_checked_row(self, form: QFormLayout, key: str, label_text: str, widget: QWidget) -> QCheckBox:
        chk = QCheckBox(label_text)
        chk.setToolTip("Check to apply this property in bulk modification")
        chk.setStyleSheet("font-weight: 500; font-size: 11px;")
        self.checkboxes[key] = chk
        if not hasattr(self, "property_widgets"):
            self.property_widgets = {}
        self.property_widgets[key] = widget
        form.addRow(chk, widget)
        
        # Track for text filtering
        self.property_rows.append((form, chk, widget, label_text.lower()))
        return chk

    def _setup_general_group(self) -> None:
        self.general_group = QGroupBox("General & Material")
        form = QFormLayout(self.general_group)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignLeft)

        self.name_edit = QLineEdit("BEAM")
        self.name_edit.textChanged.connect(lambda: self._on_field_edited("name"))
        self._add_checked_row(form, "name", "Name:", self.name_edit)

        # Profile with [...] Catalog Picker
        prof_layout = QHBoxLayout()
        prof_layout.setContentsMargins(0, 0, 0, 0)
        prof_layout.setSpacing(4)
        self.profile_combo = QComboBox()
        self.profile_combo.setEditable(True)
        self.profile_combo.addItems([
            "IPE200", "IPE300", "HEA100", "HEA200", "HEA300",
            "W14X90", "W16X40", "W18X50", "SHS100x100x5", "PL25*500*500"
        ])
        self.profile_combo.currentTextChanged.connect(lambda: self._on_field_edited("profile"))
        
        self.btn_pick_profile = QPushButton("...")
        self.btn_pick_profile.setToolTip("Open Full Profile Catalog (Ctrl+P)")
        self.btn_pick_profile.setMaximumWidth(28)
        self.btn_pick_profile.clicked.connect(self._open_profile_catalog)
        prof_layout.addWidget(self.profile_combo, 1)
        prof_layout.addWidget(self.btn_pick_profile)
        
        prof_container = QWidget()
        prof_container.setLayout(prof_layout)
        self._add_checked_row(form, "profile", "Profile:", prof_container)

        # Material with [...] Catalog Picker
        mat_layout = QHBoxLayout()
        mat_layout.setContentsMargins(0, 0, 0, 0)
        mat_layout.setSpacing(4)
        self.material_combo = QComboBox()
        self.material_combo.setEditable(True)
        self.material_combo.addItems(["S235JR", "S275JR", "S355JR", "S355J2", "A36", "A992", "C25/30"])
        self.material_combo.currentTextChanged.connect(lambda: self._on_field_edited("material"))

        self.btn_pick_material = QPushButton("...")
        self.btn_pick_material.setToolTip("Open Material Catalog")
        self.btn_pick_material.setMaximumWidth(28)
        self.btn_pick_material.clicked.connect(self._open_material_catalog)
        mat_layout.addWidget(self.material_combo, 1)
        mat_layout.addWidget(self.btn_pick_material)

        mat_container = QWidget()
        mat_container.setLayout(mat_layout)
        self._add_checked_row(form, "material", "Material:", mat_container)

        self.class_edit = QLineEdit("1")
        self.class_edit.textChanged.connect(lambda: self._on_field_edited("class"))
        self._add_checked_row(form, "class", "Class:", self.class_edit)

        self.finish_edit = QLineEdit("PAINT")
        self.finish_edit.textChanged.connect(lambda: self._on_field_edited("finish"))
        self._add_checked_row(form, "finish", "Finish:", self.finish_edit)

        self.scroll_layout.addWidget(self.general_group)

    def _setup_numbering_group(self) -> None:
        self.num_group = QGroupBox("Numbering Series & Fabrication Mark")
        form = QFormLayout(self.num_group)

        # Part Numbering
        part_layout = QHBoxLayout()
        self.part_prefix_edit = QLineEdit("w")
        self.part_prefix_edit.setMaximumWidth(50)
        self.part_prefix_edit.textChanged.connect(lambda: self._on_field_edited("part_prefix"))
        
        self.part_start_spin = QDoubleSpinBox()
        self.part_start_spin.setRange(1, 999999)
        self.part_start_spin.setDecimals(0)
        self.part_start_spin.setValue(1)
        self.part_start_spin.valueChanged.connect(lambda: self._on_field_edited("part_start"))
        part_layout.addWidget(QLabel("Pref:"))
        part_layout.addWidget(self.part_prefix_edit)
        part_layout.addWidget(QLabel("Start:"))
        part_layout.addWidget(self.part_start_spin)
        
        part_cont = QWidget()
        part_cont.setLayout(part_layout)
        self._add_checked_row(form, "part_numbering", "Part Series:", part_cont)

        # Assembly Numbering
        ass_layout = QHBoxLayout()
        self.ass_prefix_edit = QLineEdit("B")
        self.ass_prefix_edit.setMaximumWidth(50)
        self.ass_prefix_edit.textChanged.connect(lambda: self._on_field_edited("ass_prefix"))

        self.ass_start_spin = QDoubleSpinBox()
        self.ass_start_spin.setRange(1, 999999)
        self.ass_start_spin.setDecimals(0)
        self.ass_start_spin.setValue(1)
        self.ass_start_spin.valueChanged.connect(lambda: self._on_field_edited("ass_start"))
        ass_layout.addWidget(QLabel("Pref:"))
        ass_layout.addWidget(self.ass_prefix_edit)
        ass_layout.addWidget(QLabel("Start:"))
        ass_layout.addWidget(self.ass_start_spin)

        ass_cont = QWidget()
        ass_cont.setLayout(ass_layout)
        self._add_checked_row(form, "ass_numbering", "Assembly Series:", ass_cont)

        # Aliases for 100% attribute parity
        self.assembly_prefix_edit = self.ass_prefix_edit
        self.assembly_start_spin = self.ass_start_spin

        # Assembly & Part Fabricator Marks Display
        self.assembly_mark_edit = QLineEdit("")
        self.assembly_mark_edit.setPlaceholderText("e.g. 16801G.8040, C1, B101")
        self.assembly_mark_edit.textChanged.connect(lambda: self._on_field_edited("assembly_mark"))
        form.addRow("Assembly Mark:", self.assembly_mark_edit)

        self.part_mark_edit = QLineEdit("")
        self.part_mark_edit.setPlaceholderText("e.g. 16801p/2099, p1, w1")
        self.part_mark_edit.textChanged.connect(lambda: self._on_field_edited("part_mark"))
        form.addRow("Part Mark:", self.part_mark_edit)

        self.assembly_role_label = QLabel("Main Part (Primary Member)")
        form.addRow("Assembly Role:", self.assembly_role_label)

        self.fastener_count_label = QLabel("0 Bolt Group(s) | 0 Weld(s)")
        form.addRow("Fasteners / Welds:", self.fastener_count_label)

        # Mark Freeze Button
        self.btn_freeze_mark = QPushButton("Freeze Mark (Unlocked)")
        self.btn_freeze_mark.setCheckable(True)
        self.btn_freeze_mark.clicked.connect(self._toggle_mark_freeze)
        form.addRow(self.btn_freeze_mark)

        self.scroll_layout.addWidget(self.num_group)

    def _on_column_bottom_changed(self) -> None:
        if self._updating_lock: return
        b = self.bottom_level_spin.value()
        t = self.top_level_spin.value()
        h = max(0.0, t - b)
        self._updating_lock = True
        self.col_height_spin.setValue(h)
        self._updating_lock = False
        self._on_field_edited("bottom_level")
        self._on_field_edited("col_height")

    def _on_column_top_changed(self) -> None:
        if self._updating_lock: return
        b = self.bottom_level_spin.value()
        t = self.top_level_spin.value()
        h = max(0.0, t - b)
        self._updating_lock = True
        self.col_height_spin.setValue(h)
        self._updating_lock = False
        self._on_field_edited("top_level")
        self._on_field_edited("col_height")

    def _on_column_height_changed(self) -> None:
        if self._updating_lock: return
        b = self.bottom_level_spin.value()
        h = self.col_height_spin.value()
        self._updating_lock = True
        self.top_level_spin.setValue(b + h)
        self._updating_lock = False
        self._on_field_edited("top_level")
        self._on_field_edited("col_height")

    def _on_beam_level_changed(self) -> None:
        if self._updating_lock: return
        z1 = self.start_level_spin.value()
        z2 = self.end_level_spin.value()
        dz = z2 - z1
        if self.active_object_data:
            sp = self.active_object_data.get("start_point", (0.0, 0.0, z1))
            ep = self.active_object_data.get("end_point", (6000.0, 0.0, z2))
            dxy = math.hypot(ep[0] - sp[0], ep[1] - sp[1])
            new_len = math.hypot(dxy, dz)
            self._updating_lock = True
            self.beam_length_spin.setValue(new_len)
            self._updating_lock = False
            if dxy > 1e-4:
                angle_deg = math.degrees(math.atan2(abs(dz), dxy))
                pitch = abs(dz) / dxy
                if abs(dz) < 1e-3:
                    self.slope_display.setText("0.00\u00b0 (Level)")
                else:
                    self.slope_display.setText(f"{angle_deg:.2f}\u00b0 (1:{1.0/pitch:.1f})")
            else:
                self.slope_display.setText("90.00\u00b0 (Vertical)")
        self._on_field_edited("start_level")
        self._on_field_edited("end_level")

    def _on_beam_length_changed(self) -> None:
        if self._updating_lock: return
        self._on_field_edited("beam_length")

    def _setup_position_group(self) -> None:
        self.pos_group = QGroupBox("Position & Sizing Levels")
        form = QFormLayout(self.pos_group)

        # 1. Column Vertical Levels (Bottom / Top / Height)
        self.col_levels_widget = QWidget()
        col_form = QFormLayout(self.col_levels_widget)
        col_form.setContentsMargins(0, 0, 0, 0)
        col_form.setSpacing(4)

        self.bottom_level_spin = QDoubleSpinBox()
        self.bottom_level_spin.setRange(-100000, 100000)
        self.bottom_level_spin.setSingleStep(100)
        self.bottom_level_spin.setDecimals(2)
        self.bottom_level_spin.valueChanged.connect(self._on_column_bottom_changed)
        self._add_checked_row(col_form, "bottom_level", "Bottom Level (Z):", self.bottom_level_spin)

        self.top_level_spin = QDoubleSpinBox()
        self.top_level_spin.setRange(-100000, 100000)
        self.top_level_spin.setSingleStep(100)
        self.top_level_spin.setDecimals(2)
        self.top_level_spin.valueChanged.connect(self._on_column_top_changed)
        self._add_checked_row(col_form, "top_level", "Top Level (Z):", self.top_level_spin)

        self.col_height_spin = QDoubleSpinBox()
        self.col_height_spin.setRange(0, 100000)
        self.col_height_spin.setSingleStep(100)
        self.col_height_spin.setDecimals(2)
        self.col_height_spin.valueChanged.connect(self._on_column_height_changed)
        self._add_checked_row(col_form, "col_height", "Height (dz):", self.col_height_spin)

        form.addRow(self.col_levels_widget)

        # 2. Beam Points & Sizing (Start / End / Length / Slope)
        self.beam_levels_widget = QWidget()
        beam_form = QFormLayout(self.beam_levels_widget)
        beam_form.setContentsMargins(0, 0, 0, 0)
        beam_form.setSpacing(4)

        self.start_level_spin = QDoubleSpinBox()
        self.start_level_spin.setRange(-100000, 100000)
        self.start_level_spin.setSingleStep(100)
        self.start_level_spin.setDecimals(2)
        self.start_level_spin.valueChanged.connect(self._on_beam_level_changed)
        self._add_checked_row(beam_form, "start_level", "Start Level (Z1):", self.start_level_spin)

        self.end_level_spin = QDoubleSpinBox()
        self.end_level_spin.setRange(-100000, 100000)
        self.end_level_spin.setSingleStep(100)
        self.end_level_spin.setDecimals(2)
        self.end_level_spin.valueChanged.connect(self._on_beam_level_changed)
        self._add_checked_row(beam_form, "end_level", "End Level (Z2):", self.end_level_spin)

        self.beam_length_spin = QDoubleSpinBox()
        self.beam_length_spin.setRange(0, 1000000)
        self.beam_length_spin.setSingleStep(100)
        self.beam_length_spin.setDecimals(2)
        self.beam_length_spin.valueChanged.connect(self._on_beam_length_changed)
        self._add_checked_row(beam_form, "beam_length", "Length (L):", self.beam_length_spin)

        slope_row = QHBoxLayout()
        self.slope_display = QLabel("0.00\u00b0 (Level)")
        self.slope_display.setStyleSheet("font-weight: bold; color: #0284c7;")
        slope_row.addWidget(QLabel("Slope / Pitch:"))
        slope_row.addWidget(self.slope_display)
        slope_row.addStretch()
        slope_cont = QWidget()
        slope_cont.setLayout(slope_row)
        beam_form.addRow(slope_cont)

        form.addRow(self.beam_levels_widget)

        # On plane
        on_plane_layout = QHBoxLayout()
        self.on_plane_combo = QComboBox()
        self.on_plane_combo.addItems(["Middle", "Left", "Right"])
        self.on_plane_combo.currentTextChanged.connect(lambda: self._on_field_edited("on_plane"))
        self.plane_offset = QDoubleSpinBox()
        self.plane_offset.setRange(-10000, 10000)
        self.plane_offset.setSingleStep(25)
        self.plane_offset.valueChanged.connect(lambda: self._on_field_edited("plane_offset"))
        on_plane_layout.addWidget(self.on_plane_combo)
        on_plane_layout.addWidget(self.plane_offset)
        
        on_plane_cont = QWidget()
        on_plane_cont.setLayout(on_plane_layout)
        self._add_checked_row(form, "on_plane", "On Plane:", on_plane_cont)

        # Rotation
        rot_layout = QHBoxLayout()
        self.rotation_combo = QComboBox()
        self.rotation_combo.addItems(["Top", "Front", "Back", "Below"])
        self.rotation_combo.currentTextChanged.connect(lambda: self._on_field_edited("rotation_type"))
        self.rotation = QDoubleSpinBox()
        self.rotation.setRange(-360, 360)
        self.rotation.setSingleStep(15)
        self.rotation.valueChanged.connect(lambda: self._on_field_edited("rotation"))
        rot_layout.addWidget(self.rotation_combo)
        rot_layout.addWidget(self.rotation)

        rot_cont = QWidget()
        rot_cont.setLayout(rot_layout)
        self._add_checked_row(form, "rotation", "Rotation (\u00b0):", rot_cont)

        # At depth
        depth_layout = QHBoxLayout()
        self.at_depth_combo = QComboBox()
        self.at_depth_combo.addItems(["Front", "Middle", "Behind"])
        self.at_depth_combo.currentTextChanged.connect(lambda: self._on_field_edited("at_depth"))
        self.depth_offset = QDoubleSpinBox()
        self.depth_offset.setRange(-10000, 10000)
        self.depth_offset.setSingleStep(25)
        self.depth_offset.valueChanged.connect(lambda: self._on_field_edited("depth_offset"))
        depth_layout.addWidget(self.at_depth_combo)
        depth_layout.addWidget(self.depth_offset)

        depth_cont = QWidget()
        depth_cont.setLayout(depth_layout)
        self._add_checked_row(form, "at_depth", "At Depth:", depth_cont)

        # 3D End Offsets (Start: Dx1, Dy1, Dz1; End: Dx2, Dy2, Dz2)
        start_offsets_layout = QHBoxLayout()
        self.end_dx_spin = QDoubleSpinBox()
        self.end_dx_spin.setRange(-5000, 5000)
        self.end_dx_spin.setSingleStep(10)
        self.end_dx_spin.valueChanged.connect(lambda: self._on_field_edited("dx_start"))
        self.end_dy_spin = QDoubleSpinBox()
        self.end_dy_spin.setRange(-5000, 5000)
        self.end_dy_spin.setSingleStep(10)
        self.end_dy_spin.valueChanged.connect(lambda: self._on_field_edited("dy_start"))
        self.end_dz_spin = QDoubleSpinBox()
        self.end_dz_spin.setRange(-5000, 5000)
        self.end_dz_spin.setSingleStep(10)
        self.end_dz_spin.valueChanged.connect(lambda: self._on_field_edited("dz_start"))
        start_offsets_layout.addWidget(QLabel("Dx1:"))
        start_offsets_layout.addWidget(self.end_dx_spin)
        start_offsets_layout.addWidget(QLabel("Dy1:"))
        start_offsets_layout.addWidget(self.end_dy_spin)
        start_offsets_layout.addWidget(QLabel("Dz1:"))
        start_offsets_layout.addWidget(self.end_dz_spin)
        start_cont = QWidget()
        start_cont.setLayout(start_offsets_layout)
        self._add_checked_row(form, "start_offsets", "Start Offsets:", start_cont)

        end_offsets_layout = QHBoxLayout()
        self.end_dx2_spin = QDoubleSpinBox()
        self.end_dx2_spin.setRange(-5000, 5000)
        self.end_dx2_spin.setSingleStep(10)
        self.end_dx2_spin.valueChanged.connect(lambda: self._on_field_edited("dx_end"))
        self.end_dy2_spin = QDoubleSpinBox()
        self.end_dy2_spin.setRange(-5000, 5000)
        self.end_dy2_spin.setSingleStep(10)
        self.end_dy2_spin.valueChanged.connect(lambda: self._on_field_edited("dy_end"))
        self.end_dz2_spin = QDoubleSpinBox()
        self.end_dz2_spin.setRange(-5000, 5000)
        self.end_dz2_spin.setSingleStep(10)
        self.end_dz2_spin.valueChanged.connect(lambda: self._on_field_edited("dz_end"))
        end_offsets_layout.addWidget(QLabel("Dx2:"))
        end_offsets_layout.addWidget(self.end_dx2_spin)
        end_offsets_layout.addWidget(QLabel("Dy2:"))
        end_offsets_layout.addWidget(self.end_dy2_spin)
        end_offsets_layout.addWidget(QLabel("Dz2:"))
        end_offsets_layout.addWidget(self.end_dz2_spin)
        end_cont = QWidget()
        end_cont.setLayout(end_offsets_layout)
        self._add_checked_row(form, "end_offsets", "End Offsets:", end_cont)

        # 3D Coordinates Centers (World)
        self.pos_x_spin = QDoubleSpinBox()
        self.pos_x_spin.setRange(-100000, 100000)
        self.pos_x_spin.setSingleStep(100)
        self.pos_x_spin.valueChanged.connect(lambda: self._on_field_edited("cx"))
        self._add_checked_row(form, "cx", "Coord X:", self.pos_x_spin)

        self.pos_y_spin = QDoubleSpinBox()
        self.pos_y_spin.setRange(-100000, 100000)
        self.pos_y_spin.setSingleStep(100)
        self.pos_y_spin.valueChanged.connect(lambda: self._on_field_edited("cy"))
        self._add_checked_row(form, "cy", "Coord Y:", self.pos_y_spin)

        self.pos_z_spin = QDoubleSpinBox()
        self.pos_z_spin.setRange(-100000, 100000)
        self.pos_z_spin.setSingleStep(100)
        self.pos_z_spin.valueChanged.connect(lambda: self._on_field_edited("cz"))
        self._add_checked_row(form, "cz", "Coord Z:", self.pos_z_spin)

        self.scroll_layout.addWidget(self.pos_group)

    def _setup_deforming_group(self) -> None:
        self.deforming_group = QGroupBox("Deforming & Camber")
        form = QFormLayout(self.deforming_group)

        self.camber_spin = QDoubleSpinBox()
        self.camber_spin.setRange(0, 1000)
        self.camber_spin.setSingleStep(5)
        self.camber_spin.setValue(0.0)
        self.camber_spin.valueChanged.connect(lambda: self._on_field_edited("camber"))
        self._add_checked_row(form, "camber", "Camber (mm):", self.camber_spin)

        self.shortening_spin = QDoubleSpinBox()
        self.shortening_spin.setRange(-500, 500)
        self.shortening_spin.setSingleStep(5)
        self.shortening_spin.setValue(0.0)
        self.shortening_spin.valueChanged.connect(lambda: self._on_field_edited("shortening"))
        self._add_checked_row(form, "shortening", "Shortening (mm):", self.shortening_spin)

        warp_layout = QHBoxLayout()
        self.warp_start_spin = QDoubleSpinBox()
        self.warp_start_spin.setRange(-360, 360)
        self.warp_start_spin.setValue(0.0)
        self.warp_start_spin.valueChanged.connect(lambda: self._on_field_edited("warp_start"))
        self.warp_end_spin = QDoubleSpinBox()
        self.warp_end_spin.setRange(-360, 360)
        self.warp_end_spin.setValue(0.0)
        self.warp_end_spin.valueChanged.connect(lambda: self._on_field_edited("warp_end"))
        warp_layout.addWidget(QLabel("Start \u00b0:"))
        warp_layout.addWidget(self.warp_start_spin)
        warp_layout.addWidget(QLabel("End \u00b0:"))
        warp_layout.addWidget(self.warp_end_spin)
        warp_cont = QWidget()
        warp_cont.setLayout(warp_layout)
        self._add_checked_row(form, "warping", "Warping (\u00b0):", warp_cont)

        self.scroll_layout.addWidget(self.deforming_group)

    def _setup_analysis_group(self) -> None:
        self.analysis_group = QGroupBox("Analysis & End Releases")
        form = QFormLayout(self.analysis_group)

        self.start_release_combo = QComboBox()
        self.start_release_combo.addItems(["FIXED", "PINNED (My, Mz)", "SLIDING", "FREE"])
        self.start_release_combo.currentTextChanged.connect(lambda: self._on_field_edited("start_release"))
        self._add_checked_row(form, "start_release", "Start Release:", self.start_release_combo)

        self.end_release_combo = QComboBox()
        self.end_release_combo.addItems(["FIXED", "PINNED (My, Mz)", "SLIDING", "FREE"])
        self.end_release_combo.currentTextChanged.connect(lambda: self._on_field_edited("end_release"))
        self._add_checked_row(form, "end_release", "End Release:", self.end_release_combo)

        self.unbraced_len_spin = QDoubleSpinBox()
        self.unbraced_len_spin.setRange(0, 100000)
        self.unbraced_len_spin.setSingleStep(500)
        self.unbraced_len_spin.setValue(0.0)
        self.unbraced_len_spin.valueChanged.connect(lambda: self._on_field_edited("unbraced_length"))
        self._add_checked_row(form, "unbraced_length", "Unbraced Lb (mm):", self.unbraced_len_spin)

        self.effective_k_spin = QDoubleSpinBox()
        self.effective_k_spin.setRange(0.1, 10.0)
        self.effective_k_spin.setSingleStep(0.1)
        self.effective_k_spin.setValue(1.0)
        self.effective_k_spin.valueChanged.connect(lambda: self._on_field_edited("effective_k"))
        self._add_checked_row(form, "effective_k", "Effective K Factor:", self.effective_k_spin)

        self.scroll_layout.addWidget(self.analysis_group)

    def _setup_cast_unit_group(self) -> None:
        self.cast_unit_group = QGroupBox("Cast Unit & Concrete")
        form = QFormLayout(self.cast_unit_group)

        self.cast_unit_combo = QComboBox()
        self.cast_unit_combo.addItems(["PRECAST", "CAST_IN_PLACE"])
        self.cast_unit_combo.currentTextChanged.connect(lambda: self._on_field_edited("cast_unit_type"))
        self._add_checked_row(form, "cast_unit_type", "Cast Unit Type:", self.cast_unit_combo)

        self.pour_phase_spin = QDoubleSpinBox()
        self.pour_phase_spin.setRange(1, 999)
        self.pour_phase_spin.setDecimals(0)
        self.pour_phase_spin.setValue(1)
        self.pour_phase_spin.valueChanged.connect(lambda: self._on_field_edited("pour_phase"))
        self._add_checked_row(form, "pour_phase", "Pour Phase:", self.pour_phase_spin)

        self.cover_spin = QDoubleSpinBox()
        self.cover_spin.setRange(0, 200)
        self.cover_spin.setValue(40.0)
        self.cover_spin.valueChanged.connect(lambda: self._on_field_edited("concrete_cover"))
        self._add_checked_row(form, "concrete_cover", "Cover (mm):", self.cover_spin)

        self.cast_unit_group.setVisible(False)
        self.scroll_layout.addWidget(self.cast_unit_group)

    def _setup_plate_group(self) -> None:
        self.plate_group = QGroupBox("Contour Plate Details")
        form = QFormLayout(self.plate_group)

        self.plate_th_spin = QDoubleSpinBox()
        self.plate_th_spin.setRange(1, 200)
        self.plate_th_spin.setValue(20.0)
        self.plate_th_spin.valueChanged.connect(lambda: self._on_field_edited("plate_thickness"))
        self._add_checked_row(form, "plate_thickness", "Thickness (t):", self.plate_th_spin)

        self.plate_w_spin = QDoubleSpinBox()
        self.plate_w_spin.setRange(10, 5000)
        self.plate_w_spin.setValue(300.0)
        self.plate_w_spin.valueChanged.connect(lambda: self._on_field_edited("plate_width"))
        self._add_checked_row(form, "plate_width", "Width (B):", self.plate_w_spin)

        self.plate_l_spin = QDoubleSpinBox()
        self.plate_l_spin.setRange(10, 5000)
        self.plate_l_spin.setValue(400.0)
        self.plate_l_spin.valueChanged.connect(lambda: self._on_field_edited("plate_length"))
        self._add_checked_row(form, "plate_length", "Length (L):", self.plate_l_spin)

        self.plate_group.setVisible(False)
        self.scroll_layout.addWidget(self.plate_group)

    def _setup_bolt_group(self) -> None:
        self.bolt_group = QGroupBox("Bolt Group Details (Tekla 2022 Parity)")
        form = QFormLayout(self.bolt_group)

        self.bolt_diam_combo = QComboBox()
        self.bolt_diam_combo.addItems(["M12", "M16", "M20", "M22", "M24", "M27", "M30", "M36", "1/2\"", "3/4\"", "1\""])
        self.bolt_diam_combo.setCurrentText("M20")
        self.bolt_diam_combo.currentTextChanged.connect(lambda: self._on_field_edited("bolt_diameter"))
        self._add_checked_row(form, "bolt_diameter", "Bolt Size:", self.bolt_diam_combo)

        self.bolt_std_combo = QComboBox()
        self.bolt_std_combo.addItems(["8.8", "8.8X", "10.9", "10.9X", "A325", "A490", "F1554-36"])
        self.bolt_std_combo.setCurrentText("8.8")
        self.bolt_std_combo.currentTextChanged.connect(lambda: self._on_field_edited("bolt_standard"))
        self._add_checked_row(form, "bolt_standard", "Standard / Grade:", self.bolt_std_combo)

        self.bolt_type_combo = QComboBox()
        self.bolt_type_combo.addItems(["Workshop (Shop)", "Site (Field)"])
        self.bolt_type_combo.currentTextChanged.connect(lambda: self._on_field_edited("bolt_type"))
        self._add_checked_row(form, "bolt_type", "Bolt Type:", self.bolt_type_combo)

        self.bolt_thread_combo = QComboBox()
        self.bolt_thread_combo.addItems(["Yes", "No"])
        self.bolt_thread_combo.currentTextChanged.connect(lambda: self._on_field_edited("thread_in_material"))
        self._add_checked_row(form, "thread_in_material", "Thread in Material:", self.bolt_thread_combo)

        self.bolt_dist_x_edit = QLineEdit("70.0 70.0")
        self.bolt_dist_x_edit.setToolTip("Bolt Spacing Pitch X (e.g. '70 70' or '2*70')")
        self.bolt_dist_x_edit.textChanged.connect(lambda: self._on_field_edited("bolt_dist_x"))
        self._add_checked_row(form, "bolt_dist_x", "Distance X (mm):", self.bolt_dist_x_edit)

        self.bolt_dist_y_edit = QLineEdit("100.0")
        self.bolt_dist_y_edit.setToolTip("Bolt Spacing Gauge Y (e.g. '100' or '60 60')")
        self.bolt_dist_y_edit.textChanged.connect(lambda: self._on_field_edited("bolt_dist_y"))
        self._add_checked_row(form, "bolt_dist_y", "Distance Y (mm):", self.bolt_dist_y_edit)

        self.bolt_tol_spin = QDoubleSpinBox()
        self.bolt_tol_spin.setRange(0, 10)
        self.bolt_tol_spin.setValue(2.0)
        self.bolt_tol_spin.valueChanged.connect(lambda: self._on_field_edited("bolt_tolerance"))
        self._add_checked_row(form, "bolt_tolerance", "Tolerance (mm):", self.bolt_tol_spin)

        self.bolt_hole_type_combo = QComboBox()
        self.bolt_hole_type_combo.addItems(["Std Round", "Slotted X", "Slotted Y", "Oversized", "No hole"])
        self.bolt_hole_type_combo.currentTextChanged.connect(lambda: self._on_field_edited("hole_type"))
        self._add_checked_row(form, "hole_type", "Hole Type:", self.bolt_hole_type_combo)

        self.bolt_slot_len_spin = QDoubleSpinBox()
        self.bolt_slot_len_spin.setRange(10, 150)
        self.bolt_slot_len_spin.setValue(30.0)
        self.bolt_slot_len_spin.valueChanged.connect(lambda: self._on_field_edited("slot_length"))
        self._add_checked_row(form, "slot_length", "Slot Length (mm):", self.bolt_slot_len_spin)

        hw_layout = QHBoxLayout()
        self.chk_washer1 = QCheckBox("Washer 1")
        self.chk_washer1.setChecked(True)
        self.chk_washer2 = QCheckBox("Washer 2")
        self.chk_nut1 = QCheckBox("Nut 1")
        self.chk_nut1.setChecked(True)
        self.chk_nut2 = QCheckBox("Nut 2")
        hw_layout.addWidget(self.chk_washer1)
        hw_layout.addWidget(self.chk_washer2)
        hw_layout.addWidget(self.chk_nut1)
        hw_layout.addWidget(self.chk_nut2)
        form.addRow("Hardware:", hw_layout)

        # Keep legacy compatibility references
        self.bolt_pitch_spin = self.bolt_slot_len_spin
        self.bolt_slotted_chk = QCheckBox("Slotted Holes")

        self.bolt_group.setVisible(False)
        self.scroll_layout.addWidget(self.bolt_group)

    def _setup_weld_group(self) -> None:
        self.weld_group = QGroupBox("Weld Details (Tekla 2022 Parity)")
        form = QFormLayout(self.weld_group)

        self.weld_size_spin = QDoubleSpinBox()
        self.weld_size_spin.setRange(1, 50)
        self.weld_size_spin.setValue(6.0)
        self.weld_size_spin.valueChanged.connect(lambda: self._on_field_edited("weld_size"))
        self._add_checked_row(form, "weld_size", "Size Above (mm):", self.weld_size_spin)

        self.weld_size_below_spin = QDoubleSpinBox()
        self.weld_size_below_spin.setRange(0, 50)
        self.weld_size_below_spin.setValue(0.0)
        self.weld_size_below_spin.valueChanged.connect(lambda: self._on_field_edited("weld_size_below"))
        self._add_checked_row(form, "weld_size_below", "Size Below (mm):", self.weld_size_below_spin)

        self.weld_type_combo = QComboBox()
        self.weld_type_combo.addItems(["FILLET", "BEVEL", "SQUARE", "V_GROOVE"])
        self.weld_type_combo.currentTextChanged.connect(lambda: self._on_field_edited("weld_type"))
        self._add_checked_row(form, "weld_type", "Type Above:", self.weld_type_combo)

        self.weld_type_below_combo = QComboBox()
        self.weld_type_below_combo.addItems(["NONE", "FILLET", "BEVEL", "SQUARE", "V_GROOVE"])
        self.weld_type_below_combo.currentTextChanged.connect(lambda: self._on_field_edited("weld_type_below"))
        self._add_checked_row(form, "weld_type_below", "Type Below:", self.weld_type_below_combo)

        self.weld_shop_combo = QComboBox()
        self.weld_shop_combo.addItems(["SHOP (Shop Weld)", "SITE (Erection Weld)"])
        self.weld_shop_combo.currentTextChanged.connect(lambda: self._on_field_edited("shop_weld"))
        self._add_checked_row(form, "shop_weld", "Location:", self.weld_shop_combo)

        self.weld_all_around_chk = QCheckBox("All-Around Contour")
        self.weld_all_around_chk.toggled.connect(lambda: self._on_field_edited("is_all_around"))
        self._add_checked_row(form, "is_all_around", "Contour:", self.weld_all_around_chk)

        self.weld_len_spin = QDoubleSpinBox()
        self.weld_len_spin.setRange(5, 50000)
        self.weld_len_spin.setValue(100.0)
        self.weld_len_spin.valueChanged.connect(lambda: self._on_field_edited("weld_length"))
        self._add_checked_row(form, "weld_length", "Length (mm):", self.weld_len_spin)

        self.weld_throat_spin = QDoubleSpinBox()
        self.weld_throat_spin.setRange(0, 50)
        self.weld_throat_spin.setValue(4.2)
        self.weld_throat_spin.valueChanged.connect(lambda: self._on_field_edited("effective_throat"))
        self._add_checked_row(form, "effective_throat", "Effective Throat:", self.weld_throat_spin)

        self.weld_tail_edit = QLineEdit("AWS D1.1")
        self.weld_tail_edit.textChanged.connect(lambda: self._on_field_edited("tail_info"))
        self._add_checked_row(form, "tail_info", "Tail Reference:", self.weld_tail_edit)

        self.weld_group.setVisible(False)
        self.scroll_layout.addWidget(self.weld_group)

    def _setup_uda_group(self) -> None:
        self.uda_group = QGroupBox("User Defined Attributes (UDAs)")
        form = QFormLayout(self.uda_group)

        self.comment_edit = QLineEdit()
        self.comment_edit.textChanged.connect(lambda: self._on_field_edited("comment"))
        self._add_checked_row(form, "comment", "Comment:", self.comment_edit)

        self.fabricator_edit = QLineEdit()
        self.fabricator_edit.textChanged.connect(lambda: self._on_field_edited("fabricator"))
        self._add_checked_row(form, "fabricator", "Fabricator:", self.fabricator_edit)

        self.phase_spin = QDoubleSpinBox()
        self.phase_spin.setRange(1, 999)
        self.phase_spin.setDecimals(0)
        self.phase_spin.setValue(1)
        self.phase_spin.valueChanged.connect(lambda: self._on_field_edited("phase"))
        self._add_checked_row(form, "phase", "Phase:", self.phase_spin)

        self.lot_edit = QLineEdit("LOT-01")
        self.lot_edit.textChanged.connect(lambda: self._on_field_edited("lot"))
        self._add_checked_row(form, "lot", "Lot / Bundle:", self.lot_edit)

        self.btn_more_udas = QPushButton("More UDAs (Design, IFC, Erection)...")
        self.btn_more_udas.clicked.connect(self._open_more_udas)
        form.addRow(self.btn_more_udas)

        self.scroll_layout.addWidget(self.uda_group)

    def _setup_bottom_actions(self) -> None:
        bottom_widget = QWidget()
        bottom_layout = QVBoxLayout(bottom_widget)
        bottom_layout.setContentsMargins(6, 4, 6, 6)
        bottom_layout.setSpacing(4)

        # Check All / Uncheck All row
        sel_row = QHBoxLayout()
        btn_check_all = QPushButton("Check All")
        btn_check_all.clicked.connect(lambda: self._set_all_checkboxes(True))
        btn_uncheck_all = QPushButton("Uncheck All")
        btn_uncheck_all.clicked.connect(lambda: self._set_all_checkboxes(False))
        sel_row.addWidget(btn_check_all)
        sel_row.addWidget(btn_uncheck_all)
        bottom_layout.addLayout(sel_row)

        # Modify & Get row (Tekla Structures 2022 Parity)
        action_row = QHBoxLayout()
        self.btn_modify = QPushButton("Modify")
        self.btn_modify.setToolTip("Modify selected objects with checked properties (Enter)")
        self.btn_modify.setStyleSheet("""
            QPushButton {
                background-color: #0057a8;
                color: #ffffff;
                font-weight: bold;
                font-size: 13px;
                padding: 8px;
                border-radius: 4px;
                border: 1px solid #0284c7;
            }
            QPushButton:hover {
                background-color: #0369a1;
            }
            QPushButton:disabled {
                background-color: #64748b;
                border-color: #475569;
            }
        """)
        self.btn_modify.clicked.connect(self._on_modify_clicked)

        self.btn_get = QPushButton("Get")
        self.btn_get.setToolTip("Get properties from selected object")
        self.btn_get.setStyleSheet("""
            QPushButton {
                background-color: #e2e8f0;
                color: #0f172a;
                font-weight: bold;
                font-size: 13px;
                padding: 8px 16px;
                border-radius: 4px;
                border: 1px solid #cbd5e1;
            }
            QPushButton:hover {
                background-color: #cbd5e1;
            }
        """)
        self.btn_get.clicked.connect(self._on_get_clicked)

        action_row.addWidget(self.btn_modify, 3)
        action_row.addWidget(self.btn_get, 1)
        bottom_layout.addLayout(action_row)

        # Delete Button
        self.btn_delete = QPushButton("Delete Selected Member")
        self.btn_delete.setIcon(RibbonIconPainter.get_icon("delete"))
        self.btn_delete.setIconSize(QSize(16, 16))
        self.btn_delete.setObjectName("btn_del")
        self.btn_delete.clicked.connect(lambda: self.delete_requested.emit())
        bottom_layout.addWidget(self.btn_delete)

        self.layout.addWidget(bottom_widget)

    def set_theme_mode(self, mode: str = "light") -> None:
        """Applies light or dark stylesheet to PropertyPanel and all inner controls."""
        if mode == "light":
            self.setStyleSheet("""
                QScrollArea { background-color: #f8fafc; border: none; }
                QWidget { background-color: #f8fafc; color: #0f172a; }
                QLabel { color: #475569; font-size: 11px; font-weight: 500; }
                QGroupBox {
                    font-weight: bold; border: 1px solid #cbd5e1; border-radius: 6px;
                    margin-top: 10px; padding-top: 14px; color: #0057a8; background-color: #ffffff;
                }
                QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 4px; background-color: #ffffff; }
                QLineEdit, QComboBox, QDoubleSpinBox {
                    background-color: #ffffff; color: #0f172a; border: 1px solid #cbd5e1;
                    border-radius: 4px; padding: 3px 5px; font-size: 11px;
                }
                QLineEdit:focus, QComboBox:focus, QDoubleSpinBox:focus { border: 1px solid #0057a8; }
                QPushButton#btn_del { background-color: #ef4444; color: #ffffff; font-weight: bold; padding: 6px; border-radius: 4px; border: none; }
                QPushButton#btn_del:hover { background-color: #dc2626; }
            """)
        else:
            self.setStyleSheet("""
                QScrollArea { background-color: #12141a; border: none; }
                QWidget { background-color: #12141a; color: #e2e8f0; }
                QGroupBox {
                    font-weight: bold; border: 1px solid rgba(255,255,255,0.1); border-radius: 6px;
                    margin-top: 10px; padding-top: 14px; color: #06b6d4;
                }
                QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 4px; }
                QLineEdit, QComboBox, QDoubleSpinBox {
                    background-color: #1e293b; color: #ffffff; border: 1px solid rgba(255,255,255,0.15);
                    border-radius: 4px; padding: 3px; font-size: 11px;
                }
                QPushButton#btn_del { background-color: #ef4444; color: #ffffff; font-weight: bold; padding: 6px; border-radius: 4px; }
                QPushButton#btn_del:hover { background-color: #dc2626; }
            """)

    def _on_field_edited(self, key: str) -> None:
        """Automatically checks the checkbox for this property and applies Tekla change tracking highlight."""
        if self._updating_lock:
            return
        if key in self.checkboxes:
            self.checkboxes[key].setChecked(True)
        self._highlight_modified_field(key, True)

    def _highlight_modified_field(self, key: str, modified: bool) -> None:
        """Highlights changed fields in yellow (Tekla Change Tracking parity)."""
        if not hasattr(self, "_modified_keys"):
            self._modified_keys = set()
        widget = getattr(self, "property_widgets", {}).get(key)
        if modified:
            self._modified_keys.add(key)
            if widget:
                widget.setStyleSheet("background-color: #fef9c3; border: 1.5px solid #eab308; color: #0f172a;")
        else:
            self._modified_keys.discard(key)
            if widget:
                widget.setStyleSheet("")

    def clear_all_modified_highlights(self) -> None:
        """Clears all yellow change tracking highlights upon Modify or Get."""
        if not hasattr(self, "_modified_keys"):
            self._modified_keys = set()
        for k in list(self._modified_keys):
            widget = getattr(self, "property_widgets", {}).get(k)
            if widget:
                widget.setStyleSheet("")
        self._modified_keys.clear()

    def _on_get_clicked(self) -> None:
        """Reads and reloads properties from current selection (Tekla Get parity)."""
        if self.selected_objects:
            self.update_selection(self.selected_objects)
        elif self.active_object_data:
            self.update_properties(self.active_object_data)
        self.clear_all_modified_highlights()

    def _set_all_checkboxes(self, checked: bool) -> None:
        for chk in self.checkboxes.values():
            chk.setChecked(checked)

    def _on_filter_changed(self, text: str) -> None:
        query = text.strip().lower()
        for form, chk, widget, label_text in self.property_rows:
            visible = (not query) or (query in label_text)
            form.setRowVisible(chk, visible)

    def _open_profile_catalog(self) -> None:
        dlg = ProfilePickerDialog(current_profile=self.profile_combo.currentText(), parent=self)
        if dlg.exec():
            selected = dlg.get_selected_profile()
            if selected:
                idx = self.profile_combo.findText(selected)
                if idx < 0:
                    self.profile_combo.addItem(selected)
                self.profile_combo.setCurrentText(selected)
                self._on_field_edited("profile")

    def _open_material_catalog(self) -> None:
        dlg = MaterialPickerDialog(current_material=self.material_combo.currentText(), parent=self)
        if dlg.exec():
            selected = dlg.get_selected_material()
            if selected:
                idx = self.material_combo.findText(selected)
                if idx < 0:
                    self.material_combo.addItem(selected)
                self.material_combo.setCurrentText(selected)
                self._on_field_edited("material")

    def _toggle_mark_freeze(self) -> None:
        self.is_frozen = not self.is_frozen
        if self.is_frozen:
            self.btn_freeze_mark.setText("Mark Frozen (Locked)")
            self.btn_freeze_mark.setStyleSheet("background-color: #a855f7; color: white; font-weight: bold;")
        else:
            self.btn_freeze_mark.setText("Freeze Mark (Unlocked)")
            self.btn_freeze_mark.setStyleSheet("")
        self._on_field_edited("mark_frozen")

    def _open_more_udas(self) -> None:
        QMessageBox.information(
            self,
            "User Defined Attributes (UDAs)",
            f"UDAs for Active Element:\n"
            f"- Fabrication Status: Shop Released\n"
            f"- Erection Tier: Tier-01\n"
            f"- AISC Design Code: AISC 360-16 LRFD\n"
            f"- IFC Entity Override: IfcBeam [BEAM_STANDARD]"
        )

    def set_model_dir(self, path: Optional[str]) -> None:
        """
        Sets the active model directory for attribute presets.
        """
        self.model_dir = path
        self._refresh_presets_for_active_type()

    def _refresh_presets_for_active_type(self, select_name: Optional[str] = None) -> None:
        """
        Refreshes the preset combo box with available attribute files for the active object type.
        """
        obj_type = getattr(self, "active_object_type", "BEAM")
        presets = TeklaAttributeIO.list_presets(obj_type, self.model_dir)
        self.preset_combo.blockSignals(True)
        self.preset_combo.clear()
        self.preset_combo.addItems(presets)
        target = select_name or (presets[0] if presets else "standard")
        idx = self.preset_combo.findText(target)
        if idx >= 0:
            self.preset_combo.setCurrentIndex(idx)
        else:
            self.preset_combo.setEditText(target)
        self.preset_combo.blockSignals(False)

    def _on_save_preset(self) -> None:
        name = self.preset_combo.currentText().strip()
        if not name:
            name = "standard"
        obj_type = getattr(self, "active_object_type", "BEAM")
        attrs = self._collect_current_ui_attributes(obj_type)
        saved_file = TeklaAttributeIO.save_preset(name, obj_type, attrs, self.model_dir)
        self._refresh_presets_for_active_type(select_name=name)
        if not os.environ.get("PYTEST_CURRENT_TEST"):
            QMessageBox.information(
                self,
                "Preset Saved",
                f"Property preset '{name}' saved successfully.\nFile: {saved_file}"
            )

    def _on_save_as_preset(self) -> None:
        from PySide6.QtWidgets import QInputDialog
        curr = self.preset_combo.currentText().strip() or "my_preset"
        name, ok = QInputDialog.getText(self, "Save Preset As", "Enter preset name:", text=curr)
        if ok and name.strip():
            self.preset_combo.setEditText(name.strip())
            self._on_save_preset()

    def _on_load_preset(self) -> None:
        name = self.preset_combo.currentText().strip()
        if not name:
            return
        obj_type = getattr(self, "active_object_type", "BEAM")
        data = TeklaAttributeIO.load_preset(name, obj_type, self.model_dir)
        if not data:
            if not os.environ.get("PYTEST_CURRENT_TEST"):
                QMessageBox.warning(
                    self,
                    "Preset Not Found",
                    f"Could not find attribute preset '{name}' for {obj_type}."
                )
            return
        self._apply_preset_data_to_ui(data)
        self._set_all_checkboxes(True)

    def _collect_current_ui_attributes(self, obj_type: str) -> Dict[str, Any]:
        ot = obj_type.upper()
        attrs: Dict[str, Any] = {}

        if hasattr(self, "name_edit"):
            attrs["name"] = self.name_edit.text()
        if hasattr(self, "profile_combo"):
            attrs["profile"] = self.profile_combo.currentText()
        if hasattr(self, "material_combo"):
            attrs["material"] = self.material_combo.currentText()
        if hasattr(self, "class_edit"):
            attrs["class_color"] = self.class_edit.text()
        if hasattr(self, "finish_edit"):
            attrs["finish"] = self.finish_edit.text()
        if hasattr(self, "part_prefix_edit"):
            attrs["part_prefix"] = self.part_prefix_edit.text()
        if hasattr(self, "ass_prefix_edit"):
            attrs["assembly_prefix"] = self.ass_prefix_edit.text()
            attrs["ass_prefix"] = self.ass_prefix_edit.text()
        if hasattr(self, "part_start_spin"):
            attrs["part_start_number"] = int(self.part_start_spin.value())
            attrs["part_start"] = int(self.part_start_spin.value())
        if hasattr(self, "ass_start_spin"):
            attrs["assembly_start_number"] = int(self.ass_start_spin.value())
            attrs["ass_start"] = int(self.ass_start_spin.value())
        if hasattr(self, "assembly_mark_edit"):
            attrs["assembly_mark"] = self.assembly_mark_edit.text()
            attrs["assembly_number"] = self.assembly_mark_edit.text()
        if hasattr(self, "part_mark_edit"):
            attrs["part_mark"] = self.part_mark_edit.text()

        # Position mappings
        if hasattr(self, "on_plane_combo"):
            txt = self.on_plane_combo.currentText()
            rev_map = {"Middle": 0, "Right": 1, "Left": 2}
            attrs["position_plane"] = rev_map.get(txt, 0)
        if hasattr(self, "plane_offset"):
            attrs["offset_plane"] = self.plane_offset.value()

        if hasattr(self, "rotation_combo"):
            txt = self.rotation_combo.currentText()
            rev_map = {"Front": 0, "Top": 1, "Back": 2, "Below": 3}
            attrs["rotation"] = rev_map.get(txt, 1 if "BEAM" in ot else 0)
        if hasattr(self, "rotation"):
            attrs["rotation_angle"] = self.rotation.value()

        if hasattr(self, "at_depth_combo"):
            txt = self.at_depth_combo.currentText()
            rev_map = {"Middle": 0, "Front": 1, "Behind": 2}
            attrs["position_depth"] = rev_map.get(txt, 0)
        if hasattr(self, "depth_offset"):
            attrs["offset_depth"] = self.depth_offset.value()

        if hasattr(self, "end_dx_spin"):
            attrs["dx1"] = self.end_dx_spin.value()
        if hasattr(self, "end_dy_spin"):
            attrs["dy1"] = self.end_dy_spin.value()
        if hasattr(self, "end_dz_spin"):
            attrs["dz1"] = self.end_dz_spin.value()
        if hasattr(self, "end_dx2_spin"):
            attrs["dx2"] = self.end_dx2_spin.value()
        if hasattr(self, "end_dy2_spin"):
            attrs["dy2"] = self.end_dy2_spin.value()
        if hasattr(self, "end_dz2_spin"):
            attrs["dz2"] = self.end_dz2_spin.value()

        # Bolt specifics
        if hasattr(self, "bolt_diam_combo"):
            dia_str = self.bolt_diam_combo.currentText().lstrip("M")
            attrs["bolt_size"] = dia_str
        if hasattr(self, "bolt_std_combo"):
            attrs["bolt_standard"] = self.bolt_std_combo.currentText()
        if hasattr(self, "bolt_tol_spin"):
            attrs["tolerance"] = self.bolt_tol_spin.value()
        if hasattr(self, "bolt_pitch_spin"):
            attrs["distx"] = str(self.bolt_pitch_spin.value())
            attrs["disty"] = str(self.bolt_pitch_spin.value())

        # Weld specifics
        if hasattr(self, "weld_size_spin"):
            attrs["size_above"] = self.weld_size_spin.value()
        if hasattr(self, "weld_type_combo"):
            attrs["type_above"] = self.weld_type_combo.currentIndex() + 1
        if hasattr(self, "weld_shop_combo"):
            attrs["workshop_weld"] = 1 if self.weld_shop_combo.currentIndex() == 0 else 0

        return attrs

    def _apply_preset_data_to_ui(self, data: Dict[str, Any]) -> None:
        self._updating_lock = True
        try:
            if "name" in data and hasattr(self, "name_edit"):
                self.name_edit.setText(str(data["name"]))
            if "profile" in data and hasattr(self, "profile_combo"):
                self.profile_combo.setCurrentText(str(data["profile"]))
            if "material" in data and hasattr(self, "material_combo"):
                self.material_combo.setCurrentText(str(data["material"]))
            if "class_color" in data and hasattr(self, "class_edit"):
                self.class_edit.setText(str(data["class_color"]))
            if "finish" in data and hasattr(self, "finish_edit"):
                self.finish_edit.setText(str(data["finish"]))
            if "part_prefix" in data and hasattr(self, "part_prefix_edit"):
                self.part_prefix_edit.setText(str(data["part_prefix"]))

            pref = data.get("assembly_prefix") or data.get("ass_prefix")
            if pref and hasattr(self, "ass_prefix_edit"):
                self.ass_prefix_edit.setText(str(pref))

            part_num = data.get("part_start_number") or data.get("part_start")
            if part_num is not None and hasattr(self, "part_start_spin"):
                try:
                    self.part_start_spin.setValue(float(part_num))
                except (ValueError, TypeError):
                    pass

            ass_num = data.get("assembly_start_number") or data.get("ass_start_number") or data.get("ass_start")
            if ass_num is not None and hasattr(self, "ass_start_spin"):
                try:
                    self.ass_start_spin.setValue(float(ass_num))
                except (ValueError, TypeError):
                    pass

            # Explicit Assembly & Part Marks Display
            asm_mark = str(data.get("assembly_mark") or data.get("assembly_number") or "").strip()
            if asm_mark and hasattr(self, "assembly_mark_edit"):
                self.assembly_mark_edit.setText(asm_mark)

            pt_mark = str(data.get("part_mark") or data.get("name") or "").strip()
            if pt_mark and hasattr(self, "part_mark_edit"):
                self.part_mark_edit.setText(pt_mark)

            if hasattr(self, "assembly_role_label"):
                is_main = data.get("is_main_part", False) or (data.get("main_part_id") == data.get("id"))
                if is_main:
                    self.assembly_role_label.setText("Main Part (Primary Member)")
                else:
                    parent_id = data.get("main_part_id", "Unassigned")
                    self.assembly_role_label.setText(f"Secondary Part (Main: #{parent_id})")

            if hasattr(self, "fastener_count_label"):
                b_count = len(data.get("bolts", [])) if isinstance(data.get("bolts"), list) else (1 if data.get("bolts") else 0)
                w_count = len(data.get("welds", [])) if isinstance(data.get("welds"), list) else (1 if data.get("welds") else 0)
                self.fastener_count_label.setText(f"{b_count} Bolt Group(s) | {w_count} Weld(s)")

            # Position mappings
            if "position_plane" in data and hasattr(self, "on_plane_combo"):
                mapping = {0: "Middle", 1: "Right", 2: "Left"}
                self.on_plane_combo.setCurrentText(mapping.get(int(data["position_plane"]), "Middle"))
            if "offset_plane" in data and hasattr(self, "plane_offset"):
                self.plane_offset.setValue(float(data["offset_plane"]))

            if "rotation" in data and hasattr(self, "rotation_combo"):
                mapping = {0: "Front", 1: "Top", 2: "Back", 3: "Below"}
                self.rotation_combo.setCurrentText(mapping.get(int(data["rotation"]), "Top"))
            if "rotation_angle" in data and hasattr(self, "rotation"):
                self.rotation.setValue(float(data["rotation_angle"]))

            if "position_depth" in data and hasattr(self, "at_depth_combo"):
                mapping = {0: "Middle", 1: "Front", 2: "Behind"}
                self.at_depth_combo.setCurrentText(mapping.get(int(data["position_depth"]), "Middle"))
            if "offset_depth" in data and hasattr(self, "depth_offset"):
                self.depth_offset.setValue(float(data["offset_depth"]))

            # Bolt specifics
            if "bolt_size" in data and hasattr(self, "bolt_diam_combo"):
                val = str(data["bolt_size"])
                if not val.startswith("M") and val.isdigit():
                    val = f"M{val}"
                self.bolt_diam_combo.setCurrentText(val)
            if "bolt_standard" in data and hasattr(self, "bolt_std_combo"):
                self.bolt_std_combo.setCurrentText(str(data["bolt_standard"]))
            if "tolerance" in data and hasattr(self, "bolt_tol_spin"):
                self.bolt_tol_spin.setValue(float(data["tolerance"]))

            # Weld specifics
            if "size_above" in data and hasattr(self, "weld_size_spin"):
                self.weld_size_spin.setValue(float(data["size_above"]))
            if "workshop_weld" in data and hasattr(self, "weld_shop_combo"):
                idx = 0 if int(data["workshop_weld"]) == 1 else 1
                self.weld_shop_combo.setCurrentIndex(idx)

        finally:
            self._updating_lock = False

        if self.selected_objects or self.active_object_data:
            self._on_modify_clicked()

    def update_selection(self, objects: List[Dict[str, Any]]) -> None:
        """
        Tekla Structures Bulk Modification Multi-Selection Engine.
        Compares attributes: identical attributes show uniform values; divergent attributes show *varies*.
        """
        self.clear_all_modified_highlights()
        self.selected_objects = [o for o in objects if isinstance(o, dict)]
        if not self.selected_objects:
            self.selection_label.setText("No Object Selected")
            self.active_object_data = None
            self.btn_modify.setEnabled(False)
            return

        self.btn_modify.setEnabled(True)
        if len(self.selected_objects) == 1:
            self.selection_label.setText(f"Selected: 1 Element (#{self.selected_objects[0].get('id', '')})")
            self.update_properties(self.selected_objects[0])
            return

        # Multi-selection mode
        count = len(self.selected_objects)
        self.selection_label.setText(f"Multiple Selected: {count} Elements")
        self._updating_lock = True
        self.active_object_data = self.selected_objects[0]

        # Check polymorphism
        types = {str(o.get("type", "BEAM")).upper() for o in self.selected_objects}
        common_type = list(types)[0] if len(types) == 1 else "BEAM"
        self._adapt_polymorphic_groups(common_type)

        def get_common_or_varies(key: str, default: str = "") -> str:
            vals = {str(o.get(key, "")) for o in self.selected_objects if o.get(key) is not None}
            if len(vals) == 1:
                return list(vals)[0]
            elif len(vals) > 1:
                return "*varies*"
            return default

        # General
        self.name_edit.setText(get_common_or_varies("name", "BEAM"))
        prof_val = get_common_or_varies("profile", "IPE200")
        if prof_val == "*varies*":
            if self.profile_combo.findText("*varies*") < 0:
                self.profile_combo.addItem("*varies*")
            self.profile_combo.setCurrentText("*varies*")
        else:
            self.profile_combo.setCurrentText(prof_val)

        mat_val = get_common_or_varies("material", "S235JR")
        if mat_val == "*varies*":
            if self.material_combo.findText("*varies*") < 0:
                self.material_combo.addItem("*varies*")
            self.material_combo.setCurrentText("*varies*")
        else:
            self.material_combo.setCurrentText(mat_val)

        self.class_edit.setText(get_common_or_varies("class", "1"))
        self.finish_edit.setText(get_common_or_varies("finish", "PAINT"))

        # Position / Sizing / Offsets
        bot_val = get_common_or_varies("bottom_level", "")
        if bot_val != "*varies*" and bot_val != "":
            self.bottom_level_spin.setValue(self._safe_float(bot_val))
        top_val = get_common_or_varies("top_level", "")
        if top_val != "*varies*" and top_val != "":
            self.top_level_spin.setValue(self._safe_float(top_val))
        h_val = get_common_or_varies("col_height", "") or get_common_or_varies("height", "")
        if h_val != "*varies*" and h_val != "":
            self.col_height_spin.setValue(self._safe_float(h_val))

        z1_val = get_common_or_varies("start_level", "")
        if z1_val != "*varies*" and z1_val != "":
            self.start_level_spin.setValue(self._safe_float(z1_val))
        z2_val = get_common_or_varies("end_level", "")
        if z2_val != "*varies*" and z2_val != "":
            self.end_level_spin.setValue(self._safe_float(z2_val))
        l_val = get_common_or_varies("beam_length", "") or get_common_or_varies("length", "")
        if l_val != "*varies*" and l_val != "":
            self.beam_length_spin.setValue(self._safe_float(l_val))

        # Offsets
        dxs = get_common_or_varies("dx_start", "0.0")
        if dxs != "*varies*": self.end_dx_spin.setValue(self._safe_float(dxs))
        dys = get_common_or_varies("dy_start", "0.0")
        if dys != "*varies*": self.end_dy_spin.setValue(self._safe_float(dys))
        dzs = get_common_or_varies("dz_start", "0.0")
        if dzs != "*varies*": self.end_dz_spin.setValue(self._safe_float(dzs))

        dxe = get_common_or_varies("dx_end", "0.0")
        if dxe != "*varies*": self.end_dx2_spin.setValue(self._safe_float(dxe))
        dye = get_common_or_varies("dy_end", "0.0")
        if dye != "*varies*": self.end_dy2_spin.setValue(self._safe_float(dye))
        dze = get_common_or_varies("dz_end", "0.0")
        if dze != "*varies*": self.end_dz2_spin.setValue(self._safe_float(dze))

        # Deforming
        cam = get_common_or_varies("camber", "0.0")
        if cam != "*varies*": self.camber_spin.setValue(self._safe_float(cam))
        sho = get_common_or_varies("shortening", "0.0")
        if sho != "*varies*": self.shortening_spin.setValue(self._safe_float(sho))

        # Analysis
        sr = get_common_or_varies("start_release", "FIXED")
        if sr != "*varies*": self.start_release_combo.setCurrentText(sr)
        er = get_common_or_varies("end_release", "PINNED (My, Mz)")
        if er != "*varies*": self.end_release_combo.setCurrentText(er)

        # Cast Unit
        cu = get_common_or_varies("cast_unit_type", "PRECAST")
        if cu != "*varies*": self.cast_unit_combo.setCurrentText(cu)
        pp = get_common_or_varies("pour_phase", "1")
        if pp != "*varies*": self.pour_phase_spin.setValue(self._safe_float(pp, 1.0))
        cov = get_common_or_varies("concrete_cover", "40.0")
        if cov != "*varies*": self.cover_spin.setValue(self._safe_float(cov, 40.0))

        # Uncheck all checkboxes so user explicitly checks what to apply
        self._set_all_checkboxes(False)
        self._updating_lock = False

    @staticmethod
    def _safe_float(val: Any, default: float = 0.0) -> float:
        if val is None:
            return default
        try:
            return float(val)
        except (ValueError, TypeError):
            return default

    @staticmethod
    def _safe_str(val: Any, default: str = "") -> str:
        return str(val) if val is not None else default

    def update_properties(self, data: Optional[Dict[str, Any]]) -> None:
        """Loads single 3D object properties into the panel safely."""
        self.clear_all_modified_highlights()
        self._updating_lock = True
        self.active_object_data = data
        if not self.selected_objects and data:
            self.selected_objects = [data]

        if not data or not isinstance(data, dict):
            self._updating_lock = False
            self.selection_label.setText("No Object Selected")
            self.btn_modify.setEnabled(False)
            return

        self.btn_modify.setEnabled(True)
        elem_name = str(data.get("name", "MEMBER"))
        elem_id = data.get("id", "")
        self.selection_label.setText(f"Selected: {elem_name} (#{elem_id})")

        obj_type = str(data.get("type", "BEAM")).upper()
        self._adapt_polymorphic_groups(obj_type)

        # General
        self.name_edit.setText(self._safe_str(data.get("name"), "BEAM"))
        
        prof = self._safe_str(data.get("profile"), "IPE200")
        if self.profile_combo.findText(prof) < 0:
            self.profile_combo.addItem(prof)
        self.profile_combo.setCurrentText(prof)

        mat = self._safe_str(data.get("material"), "S235JR")
        if self.material_combo.findText(mat) < 0:
            self.material_combo.addItem(mat)
        self.material_combo.setCurrentText(mat)

        self.class_edit.setText(self._safe_str(data.get("class"), "1"))
        self.finish_edit.setText(self._safe_str(data.get("finish"), "PAINT"))

        # Numbering
        pref_part = data.get("part_prefix") or "w"
        start_part = data.get("part_start_number") or data.get("part_start") or 1.0
        self.part_prefix_edit.setText(self._safe_str(pref_part, "w"))
        self.part_start_spin.setValue(self._safe_float(start_part, 1.0))

        pref_ass = data.get("assembly_prefix") or data.get("ass_prefix") or "B"
        start_ass = data.get("assembly_start_number") or data.get("ass_start_number") or data.get("ass_start") or 101.0
        self.ass_prefix_edit.setText(self._safe_str(pref_ass, "B"))
        self.ass_start_spin.setValue(self._safe_float(start_ass, 101.0))

        # Explicit Assembly & Part Marks Display
        asm_mark = str(data.get("assembly_mark") or data.get("assembly_number") or "").strip()
        if asm_mark and hasattr(self, "assembly_mark_edit"):
            self.assembly_mark_edit.setText(asm_mark)
        elif hasattr(self, "assembly_mark_edit"):
            self.assembly_mark_edit.setText(f"{pref_ass}{int(self._safe_float(start_ass, 1.0))}")

        pt_mark = str(data.get("part_mark") or data.get("name") or "").strip()
        if pt_mark and hasattr(self, "part_mark_edit"):
            self.part_mark_edit.setText(pt_mark)
        elif hasattr(self, "part_mark_edit"):
            self.part_mark_edit.setText(f"{pref_part}{int(self._safe_float(start_part, 1.0))}")

        if hasattr(self, "assembly_role_label"):
            is_main = data.get("is_main_part", False) or (data.get("main_part_id") == data.get("id"))
            if is_main:
                self.assembly_role_label.setText("Main Part (Primary Member)")
            else:
                parent_id = data.get("main_part_id", "Unassigned")
                self.assembly_role_label.setText(f"Secondary Part (Main: #{parent_id})")

        if hasattr(self, "fastener_count_label"):
            b_count = len(data.get("bolts", [])) if isinstance(data.get("bolts"), list) else (1 if data.get("bolts") else 0)
            w_count = len(data.get("welds", [])) if isinstance(data.get("welds"), list) else (1 if data.get("welds") else 0)
            self.fastener_count_label.setText(f"{b_count} Bolt Group(s) | {w_count} Weld(s)")

        self.is_frozen = bool(data.get("mark_frozen") or data.get("frozen", False))
        if self.is_frozen:
            self.btn_freeze_mark.setText("Mark Frozen (Locked)")
            self.btn_freeze_mark.setStyleSheet("background-color: #a855f7; color: white; font-weight: bold;")
        else:
            self.btn_freeze_mark.setText("Freeze Mark (Unlocked)")
            self.btn_freeze_mark.setStyleSheet("")

        # Column Vertical Sizing (Bottom / Top / Height)
        if data.get("bottom_level") is not None:
            bot_lvl = self._safe_float(data.get("bottom_level"))
        elif data.get("start_point") is not None and len(data["start_point"]) >= 3:
            bot_lvl = self._safe_float(data["start_point"][2])
        else:
            bot_lvl = self._safe_float(data.get("cz", 0.0)) - self._safe_float(data.get("dz", 3000.0)) / 2.0

        if data.get("top_level") is not None:
            top_lvl = self._safe_float(data.get("top_level"))
        elif data.get("end_point") is not None and len(data["end_point"]) >= 3:
            top_lvl = self._safe_float(data["end_point"][2])
        else:
            top_lvl = self._safe_float(data.get("cz", 0.0)) + self._safe_float(data.get("dz", 3000.0)) / 2.0

        col_h = self._safe_float(data.get("col_height") or data.get("height") or data.get("dz") or (top_lvl - bot_lvl), 3000.0)

        self.bottom_level_spin.setValue(bot_lvl)
        self.top_level_spin.setValue(top_lvl)
        self.col_height_spin.setValue(col_h)

        # Beam Points & Sizing (Start / End / Length / Slope)
        if data.get("start_level") is not None:
            st_lvl = self._safe_float(data.get("start_level"))
        elif data.get("start_point") is not None and len(data["start_point"]) >= 3:
            st_lvl = self._safe_float(data["start_point"][2])
        else:
            st_lvl = self._safe_float(data.get("cz", 0.0))

        if data.get("end_level") is not None:
            en_lvl = self._safe_float(data.get("end_level"))
        elif data.get("end_point") is not None and len(data["end_point"]) >= 3:
            en_lvl = self._safe_float(data["end_point"][2])
        else:
            en_lvl = self._safe_float(data.get("cz", 0.0))

        if data.get("beam_length") is not None:
            bm_len = self._safe_float(data.get("beam_length"))
        elif data.get("length") is not None:
            bm_len = self._safe_float(data.get("length"))
        elif data.get("start_point") is not None and data.get("end_point") is not None:
            sp = data["start_point"]
            ep = data["end_point"]
            bm_len = math.dist(sp, ep)
        else:
            bm_len = self._safe_float(data.get("dx", 6000.0))

        self.start_level_spin.setValue(st_lvl)
        self.end_level_spin.setValue(en_lvl)
        self.beam_length_spin.setValue(bm_len)

        # Slope calculation
        sp = data.get("start_point", (0.0, 0.0, st_lvl))
        ep = data.get("end_point", (bm_len, 0.0, en_lvl))
        dz_diff = en_lvl - st_lvl
        dxy = math.hypot(ep[0] - sp[0], ep[1] - sp[1])
        if dxy > 1e-4:
            angle_deg = math.degrees(math.atan2(abs(dz_diff), dxy))
            pitch = abs(dz_diff) / dxy
            if abs(dz_diff) < 1e-3:
                self.slope_display.setText("0.00\u00b0 (Level)")
            else:
                self.slope_display.setText(f"{angle_deg:.2f}\u00b0 (1:{1.0/pitch:.1f})")
        else:
            self.slope_display.setText("90.00\u00b0 (Vertical)")

        # Position alignment & rotation
        self.on_plane_combo.setCurrentText(self._safe_str(data.get("on_plane"), "Middle"))
        self.plane_offset.setValue(self._safe_float(data.get("plane_offset"), 0.0))
        self.rotation_combo.setCurrentText(self._safe_str(data.get("rotation_type"), "Top"))
        self.rotation.setValue(self._safe_float(data.get("rotation"), 0.0))
        self.at_depth_combo.setCurrentText(self._safe_str(data.get("at_depth"), "Middle"))
        self.depth_offset.setValue(self._safe_float(data.get("depth_offset"), 0.0))

        # 3D End Offsets
        self.end_dx_spin.setValue(self._safe_float(data.get("dx_start"), 0.0))
        self.end_dy_spin.setValue(self._safe_float(data.get("dy_start"), 0.0))
        self.end_dz_spin.setValue(self._safe_float(data.get("dz_start"), 0.0))

        self.end_dx2_spin.setValue(self._safe_float(data.get("dx_end"), 0.0))
        self.end_dy2_spin.setValue(self._safe_float(data.get("dy_end"), 0.0))
        self.end_dz2_spin.setValue(self._safe_float(data.get("dz_end"), 0.0))

        self.pos_x_spin.setValue(self._safe_float(data.get("cx"), 0.0))
        self.pos_y_spin.setValue(self._safe_float(data.get("cy"), 0.0))
        self.pos_z_spin.setValue(self._safe_float(data.get("cz"), 0.0))

        # Deforming & Camber
        self.camber_spin.setValue(self._safe_float(data.get("camber"), 0.0))
        self.shortening_spin.setValue(self._safe_float(data.get("shortening"), 0.0))
        self.warp_start_spin.setValue(self._safe_float(data.get("warp_start"), 0.0))
        self.warp_end_spin.setValue(self._safe_float(data.get("warp_end"), 0.0))

        # Analysis & End Releases
        st_rel = self._safe_str(data.get("start_release"), "FIXED")
        if self.start_release_combo.findText(st_rel) < 0:
            self.start_release_combo.addItem(st_rel)
        self.start_release_combo.setCurrentText(st_rel)

        en_rel = self._safe_str(data.get("end_release"), "PINNED (My, Mz)" if "BEAM" in obj_type else "FIXED")
        if self.end_release_combo.findText(en_rel) < 0:
            self.end_release_combo.addItem(en_rel)
        self.end_release_combo.setCurrentText(en_rel)

        self.unbraced_len_spin.setValue(self._safe_float(data.get("unbraced_length"), 0.0))
        self.effective_k_spin.setValue(self._safe_float(data.get("effective_k"), 1.0))

        # Cast Unit & Concrete
        cu_val = self._safe_str(data.get("cast_unit_type"), "PRECAST")
        if self.cast_unit_combo.findText(cu_val) < 0:
            self.cast_unit_combo.addItem(cu_val)
        self.cast_unit_combo.setCurrentText(cu_val)

        self.pour_phase_spin.setValue(self._safe_float(data.get("pour_phase"), 1.0))
        self.cover_spin.setValue(self._safe_float(data.get("concrete_cover"), 40.0))

        # Plate / Bolt / Weld
        self.plate_th_spin.setValue(self._safe_float(data.get("plate_thickness") or data.get("dz"), 20.0))
        self.plate_w_spin.setValue(self._safe_float(data.get("plate_width") or data.get("dy"), 300.0))
        self.plate_l_spin.setValue(self._safe_float(data.get("plate_length") or data.get("dx"), 400.0))

        # Fasteners & Welds (Tekla 2022 Parity)
        b_size = self._safe_str(data.get("bolt_size") or data.get("bolt_diameter") or data.get("size") or data.get("diameter"), "M20")
        if not b_size.startswith("M") and not '"' in b_size:
            try:
                b_size = f"M{int(float(b_size))}"
            except ValueError:
                pass
        if self.bolt_diam_combo.findText(b_size) < 0:
            self.bolt_diam_combo.addItem(b_size)
        self.bolt_diam_combo.setCurrentText(b_size)

        b_std = self._safe_str(data.get("bolt_standard") or data.get("standard"), "8.8")
        if self.bolt_std_combo.findText(b_std) < 0:
            self.bolt_std_combo.addItem(b_std)
        self.bolt_std_combo.setCurrentText(b_std)

        self.bolt_tol_spin.setValue(self._safe_float(data.get("tolerance") or data.get("bolt_tolerance"), 2.0))
        self.bolt_pitch_spin.setValue(self._safe_float(data.get("bolt_pitch") or data.get("slot_length"), 70.0))
        if hasattr(self, "bolt_dist_x_edit"):
            self.bolt_dist_x_edit.setText(self._safe_str(data.get("dist_x"), "70.0 70.0"))
        if hasattr(self, "bolt_dist_y_edit"):
            self.bolt_dist_y_edit.setText(self._safe_str(data.get("dist_y"), "100.0"))
        if hasattr(self, "bolt_hole_type_combo"):
            htype = self._safe_str(data.get("hole_type"), "Std Round")
            idx_ht = self.bolt_hole_type_combo.findText(htype)
            if idx_ht >= 0:
                self.bolt_hole_type_combo.setCurrentIndex(idx_ht)
        if hasattr(self, "bolt_slot_len_spin"):
            self.bolt_slot_len_spin.setValue(self._safe_float(data.get("slot_length"), 30.0))

        w_sz = self._safe_float(data.get("size") or data.get("weld_size"), 6.0)
        self.weld_size_spin.setValue(w_sz)
        w_type = self._safe_str(data.get("weld_type"), "FILLET").upper()
        idx_wt = self.weld_type_combo.findText(w_type)
        if idx_wt >= 0:
            self.weld_type_combo.setCurrentIndex(idx_wt)
        if hasattr(self, "weld_size_below_spin"):
            self.weld_size_below_spin.setValue(self._safe_float(data.get("weld_size_below"), 0.0))
        if hasattr(self, "weld_type_below_combo"):
            idx_wtb = self.weld_type_below_combo.findText(self._safe_str(data.get("weld_type_below"), "NONE"))
            if idx_wtb >= 0: self.weld_type_below_combo.setCurrentIndex(idx_wtb)
        if hasattr(self, "weld_shop_combo"):
            is_shop = bool(data.get("shop_weld", data.get("is_shop_weld", True)))
            self.weld_shop_combo.setCurrentIndex(0 if is_shop else 1)
        if hasattr(self, "weld_all_around_chk"):
            self.weld_all_around_chk.setChecked(bool(data.get("is_all_around", False)))
        if hasattr(self, "weld_len_spin"):
            self.weld_len_spin.setValue(self._safe_float(data.get("length") or data.get("dx"), 100.0))
        if hasattr(self, "weld_throat_spin"):
            self.weld_throat_spin.setValue(self._safe_float(data.get("effective_throat"), 4.2))
        if hasattr(self, "weld_tail_edit"):
            self.weld_tail_edit.setText(self._safe_str(data.get("tail_info"), "AWS D1.1"))

        # UDAs
        self.comment_edit.setText(self._safe_str(data.get("comment"), ""))
        self.fabricator_edit.setText(self._safe_str(data.get("fabricator"), ""))
        self.phase_spin.setValue(self._safe_float(data.get("phase"), 1.0))
        self.lot_edit.setText(self._safe_str(data.get("lot"), "LOT-01"))

        self._set_all_checkboxes(False)
        self.clearFocus()
        self._updating_lock = False

    def _adapt_polymorphic_groups(self, obj_type: str) -> None:
        ot = obj_type.upper()
        is_col = "COLUMN" in ot
        is_beam = "BEAM" in ot or "PURLIN" in ot or "RAFTER" in ot or "BRACE" in ot
        is_plate = "PLATE" in ot
        is_bolt = "BOLT" in ot
        is_weld = "WELD" in ot
        is_concrete = "CONCRETE" in ot or "SLAB" in ot or "WALL" in ot or "FOOTING" in ot

        if is_col:
            self.active_object_type = "COLUMN"
        elif is_plate:
            self.active_object_type = "PLATE"
        elif is_bolt:
            self.active_object_type = "BOLT"
        elif is_weld:
            self.active_object_type = "WELD"
        elif is_concrete:
            self.active_object_type = "CONCRETE_COLUMN" if "COLUMN" in ot else ("SLAB" if "SLAB" in ot else "CONCRETE_BEAM")
        else:
            self.active_object_type = "BEAM"

        self._refresh_presets_for_active_type()

        if hasattr(self, "col_levels_widget"):
            self.col_levels_widget.setVisible(is_col)
        if hasattr(self, "beam_levels_widget"):
            self.beam_levels_widget.setVisible(is_beam or (not is_col and not is_plate and not is_bolt and not is_weld and not is_concrete))
        if hasattr(self, "deforming_group"):
            self.deforming_group.setVisible(is_beam or is_col)
        if hasattr(self, "analysis_group"):
            self.analysis_group.setVisible(is_beam or is_col)
        if hasattr(self, "cast_unit_group"):
            self.cast_unit_group.setVisible(is_concrete)
        if hasattr(self, "plate_group"):
            self.plate_group.setVisible(is_plate)
        if hasattr(self, "bolt_group"):
            self.bolt_group.setVisible(is_bolt)
        if hasattr(self, "weld_group"):
            self.weld_group.setVisible(is_weld)

    def _on_modify_clicked(self) -> None:
        """
        Signature Tekla Action: Gathers ONLY checked fields and applies them.
        """
        if not self.active_object_data and not self.selected_objects:
            return

        modified_fields: Dict[str, Any] = {}

        if self.checkboxes.get("name", QCheckBox()).isChecked():
            val = self.name_edit.text()
            if val != "*varies*": modified_fields["name"] = val

        if self.checkboxes.get("profile", QCheckBox()).isChecked():
            val = self.profile_combo.currentText()
            if val != "*varies*": modified_fields["profile"] = val

        if self.checkboxes.get("material", QCheckBox()).isChecked():
            val = self.material_combo.currentText()
            if val != "*varies*": modified_fields["material"] = val

        if self.checkboxes.get("class", QCheckBox()).isChecked():
            val = self.class_edit.text()
            if val != "*varies*": modified_fields["class"] = val

        if self.checkboxes.get("finish", QCheckBox()).isChecked():
            val = self.finish_edit.text()
            if val != "*varies*": modified_fields["finish"] = val

        if self.checkboxes.get("part_numbering", QCheckBox()).isChecked():
            modified_fields["part_prefix"] = self.part_prefix_edit.text()
            modified_fields["part_start"] = int(self.part_start_spin.value())

        if self.checkboxes.get("ass_numbering", QCheckBox()).isChecked():
            modified_fields["ass_prefix"] = self.ass_prefix_edit.text()
            modified_fields["assembly_prefix"] = self.ass_prefix_edit.text()
            modified_fields["ass_start"] = int(self.ass_start_spin.value())
            modified_fields["assembly_start_number"] = int(self.ass_start_spin.value())
            if hasattr(self, "assembly_mark_edit") and self.assembly_mark_edit.text():
                modified_fields["assembly_mark"] = self.assembly_mark_edit.text()
                modified_fields["assembly_number"] = self.assembly_mark_edit.text()
            if hasattr(self, "part_mark_edit") and self.part_mark_edit.text():
                modified_fields["part_mark"] = self.part_mark_edit.text()

        # Column Vertical Sizing (Bottom / Top / Height)
        has_bottom = self.checkboxes.get("bottom_level", QCheckBox()).isChecked()
        has_top = self.checkboxes.get("top_level", QCheckBox()).isChecked()
        has_col_h = self.checkboxes.get("col_height", QCheckBox()).isChecked()

        if has_bottom or has_top or has_col_h:
            b_val = self.bottom_level_spin.value()
            t_val = self.top_level_spin.value()
            h_val = self.col_height_spin.value()
            if has_col_h and not has_top:
                t_val = b_val + h_val
            elif has_top or has_bottom:
                h_val = t_val - b_val

            if has_bottom: modified_fields["bottom_level"] = b_val
            if has_top: modified_fields["top_level"] = t_val
            if has_col_h: modified_fields["col_height"] = h_val
            modified_fields["dz"] = h_val
            modified_fields["height"] = h_val
            modified_fields["cz"] = (b_val + t_val) / 2.0

            for o in self.selected_objects:
                if "COLUMN" in str(o.get("type", "")).upper():
                    sp = list(o.get("start_point", (o.get("cx", 0.0), o.get("cy", 0.0), b_val)))
                    ep = list(o.get("end_point", (o.get("cx", 0.0), o.get("cy", 0.0), t_val)))
                    sp[2] = b_val
                    ep[2] = t_val
                    o["start_point"] = tuple(sp)
                    o["end_point"] = tuple(ep)
                    o["cz"] = (b_val + t_val) / 2.0
                    o["dz"] = h_val
            if self.active_object_data and "COLUMN" in str(self.active_object_data.get("type", "")).upper():
                sp = list(self.active_object_data.get("start_point", (self.active_object_data.get("cx", 0.0), self.active_object_data.get("cy", 0.0), b_val)))
                ep = list(self.active_object_data.get("end_point", (self.active_object_data.get("cx", 0.0), self.active_object_data.get("cy", 0.0), t_val)))
                sp[2] = b_val
                ep[2] = t_val
                self.active_object_data["start_point"] = tuple(sp)
                self.active_object_data["end_point"] = tuple(ep)
                self.active_object_data["cz"] = (b_val + t_val) / 2.0
                self.active_object_data["dz"] = h_val
                modified_fields["start_point"] = tuple(sp)
                modified_fields["end_point"] = tuple(ep)

        # Beam Levels (Start Level Z1, End Level Z2)
        has_z1 = self.checkboxes.get("start_level", QCheckBox()).isChecked()
        has_z2 = self.checkboxes.get("end_level", QCheckBox()).isChecked()
        if has_z1 or has_z2:
            z1_val = self.start_level_spin.value()
            z2_val = self.end_level_spin.value()
            if has_z1: modified_fields["start_level"] = z1_val
            if has_z2: modified_fields["end_level"] = z2_val

            for o in self.selected_objects:
                sp = list(o.get("start_point", (0.0, 0.0, 0.0)))
                ep = list(o.get("end_point", (6000.0, 0.0, 0.0)))
                if has_z1: sp[2] = z1_val
                if has_z2: ep[2] = z2_val
                o["start_point"] = tuple(sp)
                o["end_point"] = tuple(ep)
                o["cz"] = (sp[2] + ep[2]) / 2.0
            if self.active_object_data:
                sp = list(self.active_object_data.get("start_point", (0.0, 0.0, 0.0)))
                ep = list(self.active_object_data.get("end_point", (6000.0, 0.0, 0.0)))
                if has_z1: sp[2] = z1_val
                if has_z2: ep[2] = z2_val
                self.active_object_data["start_point"] = tuple(sp)
                self.active_object_data["end_point"] = tuple(ep)
                self.active_object_data["cz"] = (sp[2] + ep[2]) / 2.0
                modified_fields["start_point"] = tuple(sp)
                modified_fields["end_point"] = tuple(ep)
                modified_fields["cz"] = (sp[2] + ep[2]) / 2.0

        # Beam Length Sizing
        if self.checkboxes.get("beam_length", QCheckBox()).isChecked():
            new_len = self.beam_length_spin.value()
            modified_fields["beam_length"] = new_len
            modified_fields["length"] = new_len
            for o in self.selected_objects:
                sp = o.get("start_point", (0.0, 0.0, 0.0))
                ep = o.get("end_point", (6000.0, 0.0, 0.0))
                dx = ep[0] - sp[0]
                dy = ep[1] - sp[1]
                dz = ep[2] - sp[2]
                cur_len = math.sqrt(dx*dx + dy*dy + dz*dz)
                if cur_len > 1e-4:
                    ux = dx / cur_len
                    uy = dy / cur_len
                    uz = dz / cur_len
                    new_ep = (sp[0] + ux * new_len, sp[1] + uy * new_len, sp[2] + uz * new_len)
                else:
                    new_ep = (sp[0] + new_len, sp[1], sp[2])
                o["end_point"] = new_ep
                o["cx"] = (sp[0] + new_ep[0]) / 2.0
                o["cy"] = (sp[1] + new_ep[1]) / 2.0
                o["cz"] = (sp[2] + new_ep[2]) / 2.0
            if self.active_object_data:
                sp = self.active_object_data.get("start_point", (0.0, 0.0, 0.0))
                ep = self.active_object_data.get("end_point", (6000.0, 0.0, 0.0))
                dx = ep[0] - sp[0]
                dy = ep[1] - sp[1]
                dz = ep[2] - sp[2]
                cur_len = math.sqrt(dx*dx + dy*dy + dz*dz)
                if cur_len > 1e-4:
                    ux = dx / cur_len
                    uy = dy / cur_len
                    uz = dz / cur_len
                    new_ep = (sp[0] + ux * new_len, sp[1] + uy * new_len, sp[2] + uz * new_len)
                else:
                    new_ep = (sp[0] + new_len, sp[1], sp[2])
                self.active_object_data["end_point"] = new_ep
                self.active_object_data["cx"] = (sp[0] + new_ep[0]) / 2.0
                self.active_object_data["cy"] = (sp[1] + new_ep[1]) / 2.0
                self.active_object_data["cz"] = (sp[2] + new_ep[2]) / 2.0
                modified_fields["end_point"] = new_ep
                modified_fields["cx"] = self.active_object_data["cx"]
                modified_fields["cy"] = self.active_object_data["cy"]
                modified_fields["cz"] = self.active_object_data["cz"]

        # Position alignment & rotation
        if self.checkboxes.get("on_plane", QCheckBox()).isChecked():
            modified_fields["on_plane"] = self.on_plane_combo.currentText()
            modified_fields["plane_offset"] = self.plane_offset.value()

        if self.checkboxes.get("rotation", QCheckBox()).isChecked():
            modified_fields["rotation_type"] = self.rotation_combo.currentText()
            modified_fields["rotation"] = self.rotation.value()

        if self.checkboxes.get("at_depth", QCheckBox()).isChecked():
            modified_fields["at_depth"] = self.at_depth_combo.currentText()
            modified_fields["depth_offset"] = self.depth_offset.value()

        # 3D End Offsets
        if self.checkboxes.get("start_offsets", QCheckBox()).isChecked():
            modified_fields["dx_start"] = self.end_dx_spin.value()
            modified_fields["dy_start"] = self.end_dy_spin.value()
            modified_fields["dz_start"] = self.end_dz_spin.value()

        if self.checkboxes.get("end_offsets", QCheckBox()).isChecked():
            modified_fields["dx_end"] = self.end_dx2_spin.value()
            modified_fields["dy_end"] = self.end_dy2_spin.value()
            modified_fields["dz_end"] = self.end_dz2_spin.value()

        if self.checkboxes.get("cx", QCheckBox()).isChecked():
            modified_fields["cx"] = self.pos_x_spin.value()
        if self.checkboxes.get("cy", QCheckBox()).isChecked():
            modified_fields["cy"] = self.pos_y_spin.value()
        if self.checkboxes.get("cz", QCheckBox()).isChecked():
            modified_fields["cz"] = self.pos_z_spin.value()

        # Deforming & Camber
        if self.checkboxes.get("camber", QCheckBox()).isChecked():
            modified_fields["camber"] = self.camber_spin.value()
        if self.checkboxes.get("shortening", QCheckBox()).isChecked():
            modified_fields["shortening"] = self.shortening_spin.value()
        if self.checkboxes.get("warping", QCheckBox()).isChecked():
            modified_fields["warp_start"] = self.warp_start_spin.value()
            modified_fields["warp_end"] = self.warp_end_spin.value()

        # Analysis & End Releases
        if self.checkboxes.get("start_release", QCheckBox()).isChecked():
            modified_fields["start_release"] = self.start_release_combo.currentText()
        if self.checkboxes.get("end_release", QCheckBox()).isChecked():
            modified_fields["end_release"] = self.end_release_combo.currentText()
        if self.checkboxes.get("unbraced_length", QCheckBox()).isChecked():
            modified_fields["unbraced_length"] = self.unbraced_len_spin.value()
        if self.checkboxes.get("effective_k", QCheckBox()).isChecked():
            modified_fields["effective_k"] = self.effective_k_spin.value()

        # Cast Unit & Concrete
        if self.checkboxes.get("cast_unit_type", QCheckBox()).isChecked():
            modified_fields["cast_unit_type"] = self.cast_unit_combo.currentText()
        if self.checkboxes.get("pour_phase", QCheckBox()).isChecked():
            modified_fields["pour_phase"] = int(self.pour_phase_spin.value())
        if self.checkboxes.get("concrete_cover", QCheckBox()).isChecked():
            modified_fields["concrete_cover"] = self.cover_spin.value()

        # Plate / Bolt / Weld
        if self.checkboxes.get("plate_thickness", QCheckBox()).isChecked():
            modified_fields["plate_thickness"] = self.plate_th_spin.value()
            modified_fields["dz"] = self.plate_th_spin.value()
        if self.checkboxes.get("plate_width", QCheckBox()).isChecked():
            modified_fields["plate_width"] = self.plate_w_spin.value()
            modified_fields["dy"] = self.plate_w_spin.value()
        if self.checkboxes.get("plate_length", QCheckBox()).isChecked():
            modified_fields["plate_length"] = self.plate_l_spin.value()
            modified_fields["dx"] = self.plate_l_spin.value()

        if self.checkboxes.get("bolt_diameter", QCheckBox()).isChecked():
            b_txt = self.bolt_diam_combo.currentText()
            modified_fields["bolt_diameter"] = b_txt
            modified_fields["bolt_size"] = b_txt
            modified_fields["size"] = b_txt
            try:
                modified_fields["diameter"] = float(b_txt.replace("M", "").replace('"', ''))
            except ValueError:
                pass
        if self.checkboxes.get("bolt_standard", QCheckBox()).isChecked():
            modified_fields["bolt_standard"] = self.bolt_std_combo.currentText()
            modified_fields["standard"] = self.bolt_std_combo.currentText()
        if self.checkboxes.get("bolt_type", QCheckBox()).isChecked():
            modified_fields["bolt_type"] = self.bolt_type_combo.currentText()
        if self.checkboxes.get("thread_in_material", QCheckBox()).isChecked():
            modified_fields["thread_in_material"] = self.bolt_thread_combo.currentText()
        if self.checkboxes.get("bolt_dist_x", QCheckBox()).isChecked():
            modified_fields["dist_x"] = self.bolt_dist_x_edit.text()
        if self.checkboxes.get("bolt_dist_y", QCheckBox()).isChecked():
            modified_fields["dist_y"] = self.bolt_dist_y_edit.text()
        if self.checkboxes.get("bolt_tolerance", QCheckBox()).isChecked():
            modified_fields["bolt_tolerance"] = self.bolt_tol_spin.value()
            modified_fields["tolerance"] = self.bolt_tol_spin.value()
        if self.checkboxes.get("hole_type", QCheckBox()).isChecked():
            modified_fields["hole_type"] = self.bolt_hole_type_combo.currentText()
        if self.checkboxes.get("slot_length", QCheckBox()).isChecked():
            modified_fields["slot_length"] = self.bolt_slot_len_spin.value()
        if self.checkboxes.get("bolt_pitch", QCheckBox()).isChecked():
            modified_fields["bolt_pitch"] = self.bolt_pitch_spin.value()

        if self.checkboxes.get("weld_size", QCheckBox()).isChecked():
            modified_fields["weld_size"] = self.weld_size_spin.value()
            modified_fields["size"] = self.weld_size_spin.value()
        if self.checkboxes.get("weld_size_below", QCheckBox()).isChecked():
            modified_fields["weld_size_below"] = self.weld_size_below_spin.value()
        if self.checkboxes.get("weld_type", QCheckBox()).isChecked():
            modified_fields["weld_type"] = self.weld_type_combo.currentText()
        if self.checkboxes.get("weld_type_below", QCheckBox()).isChecked():
            modified_fields["weld_type_below"] = self.weld_type_below_combo.currentText()
        if self.checkboxes.get("shop_weld", QCheckBox()).isChecked():
            is_sh = "SHOP" in self.weld_shop_combo.currentText().upper()
            modified_fields["is_shop_weld"] = is_sh
            modified_fields["shop_weld"] = is_sh
        if self.checkboxes.get("is_all_around", QCheckBox()).isChecked():
            modified_fields["is_all_around"] = self.weld_all_around_chk.isChecked()
        if self.checkboxes.get("weld_length", QCheckBox()).isChecked():
            modified_fields["weld_length"] = self.weld_len_spin.value()
            modified_fields["length"] = self.weld_len_spin.value()
            modified_fields["dx"] = self.weld_len_spin.value()
        if self.checkboxes.get("effective_throat", QCheckBox()).isChecked():
            modified_fields["effective_throat"] = self.weld_throat_spin.value()
        if self.checkboxes.get("tail_info", QCheckBox()).isChecked():
            modified_fields["tail_info"] = self.weld_tail_edit.text()

        # UDAs
        if self.checkboxes.get("comment", QCheckBox()).isChecked():
            modified_fields["comment"] = self.comment_edit.text()
        if self.checkboxes.get("fabricator", QCheckBox()).isChecked():
            modified_fields["fabricator"] = self.fabricator_edit.text()
        if self.checkboxes.get("phase", QCheckBox()).isChecked():
            modified_fields["phase"] = int(self.phase_spin.value())
        if self.checkboxes.get("lot", QCheckBox()).isChecked():
            modified_fields["lot"] = self.lot_edit.text()

        # Mark freeze
        modified_fields["mark_frozen"] = self.is_frozen

        target_ids = [o.get("id") for o in self.selected_objects if o.get("id") is not None]
        if not target_ids and self.active_object_data and self.active_object_data.get("id"):
            target_ids = [self.active_object_data.get("id")]

        # Update local objects
        for o in self.selected_objects:
            o.update(modified_fields)
        if self.active_object_data:
            self.active_object_data.update(modified_fields)

        # Emit bulk signal
        self.properties_applied.emit(modified_fields, target_ids)
        # Emit legacy single-object signal for full backward compatibility
        if self.active_object_data:
            self.property_changed.emit(self.active_object_data)

        self.clear_all_modified_highlights()

    def _on_input_changed(self) -> None:
        """Legacy compatibility hook."""
        if self._updating_lock or not self.active_object_data:
            return
        self.active_object_data["name"] = self.name_edit.text()
        self.active_object_data["profile"] = self.profile_combo.currentText()
        self.active_object_data["material"] = self.material_combo.currentText()
        self.active_object_data["class"] = self.class_edit.text()
        self.active_object_data["cx"] = self.pos_x_spin.value()
        self.active_object_data["cy"] = self.pos_y_spin.value()
        self.active_object_data["cz"] = self.pos_z_spin.value()
        self.property_changed.emit(self.active_object_data)

    def keyPressEvent(self, event) -> None:
        key = event.key()
        modifiers = event.modifiers()
        if key == Qt.Key.Key_Z and (modifiers & Qt.KeyboardModifier.ControlModifier):
            win = self.window()
            if hasattr(win, '_undo_action'):
                win._undo_action()
                return
        elif key == Qt.Key.Key_Y and (modifiers & Qt.KeyboardModifier.ControlModifier):
            win = self.window()
            if hasattr(win, '_redo_action'):
                win._redo_action()
                return
        elif key == Qt.Key.Key_Delete:
            self.delete_requested.emit()
            return
        elif key == Qt.Key.Key_Return or key == Qt.Key.Key_Enter:
            self._on_modify_clicked()
            return
        super().keyPressEvent(event)

    # 100% API alias parity
    set_properties = update_properties
