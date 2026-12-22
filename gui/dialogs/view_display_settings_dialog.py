"""
view_display_settings_dialog.py

Tekla Structures 2022 View Display Settings & Representation Dialog (Ctrl+E).
Controls visibility and representation (Fast vs Exact, Solid vs Symbol)
for structural entities in the 3D model viewport:
- Parts (Fast, Exact)
- Bolts (Fast, ExactSolid, Symbol, DINSymbol)
- Welds (Fast, Exact)
- Construction lines (Fast, Exact)
- Reference objects (Fast, Exact)
- Grids (Visible / Hidden)
- Points (Visible / Hidden)
- Cuts and fittings (Visible / Hidden)
- Component symbols (Visible / Hidden)

Matches Tekla Structures 2022 SP14:
- Tekla.Structures.Ui.WpfKit.Domain.DrawingBolt.BoltRepresentationTypes
- Tekla.Structures.Ui.WpfKit.Domain.DrawingWeld.WeldRepresentationTypes
- Tekla.Structures.Ui.WpfKit.Domain.DrawingPart.RepresentationTypes
- CommonObjects.DrawingView.MoreViewSettingsProperty.ViewSettingsDialogType
"""

from typing import Dict, Any, Optional
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QCheckBox,
    QComboBox, QPushButton, QGroupBox, QFrame, QScrollArea, QWidget
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont, QColor
from core.viewport_lod_engine import (
    BoltRepresentationType, WeldRepresentationType, PartRepresentationType
)


class ViewDisplaySettingsDialog(QDialog):
    """
    Tekla Structures 2022 'Display' Settings Dialog (Ctrl+E).
    Provides dual-column visibility and representation configuration:
    - In Model
    - In Components
    """
    settings_changed = Signal(dict)
    applied = Signal(dict)

    DEFAULT_SETTINGS: Dict[str, Any] = {
        "parts_model_visible": True,
        "parts_model_repr": "Exact",
        "parts_comp_visible": True,
        "parts_comp_repr": "Exact",

        "bolts_model_visible": True,
        "bolts_model_repr": "ExactSolid",
        "bolts_comp_visible": True,
        "bolts_comp_repr": "ExactSolid",

        "welds_model_visible": True,
        "welds_model_repr": "Exact",
        "welds_comp_visible": True,
        "welds_comp_repr": "Exact",

        "construction_model_visible": True,
        "construction_model_repr": "Fast",
        "construction_comp_visible": True,
        "construction_comp_repr": "Fast",

        "reference_model_visible": True,
        "reference_model_repr": "Fast",
        "reference_comp_visible": True,
        "reference_comp_repr": "Fast",

        "grids_visible": True,
        "points_visible": True,
        "cuts_visible": True,
        "component_symbols_visible": True,
        "part_marks_visible": False,
        "assembly_marks_visible": False,
    }

    def __init__(self, parent: Optional[QWidget] = None, initial_settings: Optional[Dict[str, Any]] = None):
        super().__init__(parent)
        self.setWindowTitle("Display - View Display Settings (Tekla 2022 Parity)")
        self.resize(560, 520)
        self.setMinimumSize(500, 460)

        self.current_settings = dict(self.DEFAULT_SETTINGS)
        if initial_settings:
            self.current_settings.update(initial_settings)

        self._controls: Dict[str, Any] = {}
        self._init_ui()

    def _init_ui(self) -> None:
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(12, 12, 12, 12)
        main_layout.setSpacing(10)

        # 1. Preset Header Bar
        preset_bar = QHBoxLayout()
        preset_lbl = QLabel("Settings:")
        preset_lbl.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        self.preset_combo = QComboBox()
        self.preset_combo.addItems(["standard", "steel_detailing", "concrete_modeling", "erection_view"])
        self.preset_combo.setCurrentText("standard")
        self.preset_combo.currentIndexChanged.connect(self._on_preset_selected)

        btn_load = QPushButton("Load")
        btn_load.clicked.connect(self._load_preset)
        btn_save = QPushButton("Save")
        btn_save.clicked.connect(self._save_preset)

        preset_bar.addWidget(preset_lbl)
        preset_bar.addWidget(self.preset_combo, 1)
        preset_bar.addWidget(btn_load)
        preset_bar.addWidget(btn_save)
        main_layout.addLayout(preset_bar)

        # 2. Representation Table GroupBox
        group = QGroupBox("Representation and Visibility")
        group.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        grid = QGridLayout(group)
        grid.setContentsMargins(10, 14, 10, 10)
        grid.setHorizontalSpacing(14)
        grid.setVerticalSpacing(8)

        # Headers
        h_item = QLabel("Item")
        h_item.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        h_model_vis = QLabel("In Model")
        h_model_vis.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        h_model_rep = QLabel("Representation")
        h_model_rep.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        h_comp_vis = QLabel("In Components")
        h_comp_vis.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        h_comp_rep = QLabel("Representation")
        h_comp_rep.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))

        grid.addWidget(h_item, 0, 0)
        grid.addWidget(h_model_vis, 0, 1, Qt.AlignmentFlag.AlignCenter)
        grid.addWidget(h_model_rep, 0, 2)
        grid.addWidget(h_comp_vis, 0, 3, Qt.AlignmentFlag.AlignCenter)
        grid.addWidget(h_comp_rep, 0, 4)

        # Separator line
        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setFrameShadow(QFrame.Shadow.Sunken)
        grid.addWidget(sep, 1, 0, 1, 5)

        # Rows Configuration
        row_defs = [
            ("parts", "Parts", ["Exact", "Fast", "WorkshopForm", "BoundingBox"]),
            ("bolts", "Bolts", ["ExactSolid", "Solid", "Fast", "Symbol", "DINSymbol"]),
            ("welds", "Welds", ["Exact", "Fast"]),
            ("construction", "Construction lines", ["Fast", "Exact"]),
            ("reference", "Reference objects", ["Fast", "Exact"]),
        ]

        row_idx = 2
        for key, label_text, rep_options in row_defs:
            lbl = QLabel(label_text)
            lbl.setFont(QFont("Segoe UI", 9))

            # Model visible checkbox
            cb_m = QCheckBox()
            cb_m.setChecked(bool(self.current_settings.get(f"{key}_model_visible", True)))
            self._controls[f"{key}_model_visible"] = cb_m

            # Model representation combo
            cmb_m = QComboBox()
            cmb_m.addItems(rep_options)
            cur_m = str(self.current_settings.get(f"{key}_model_repr", rep_options[0]))
            if cur_m in rep_options:
                cmb_m.setCurrentText(cur_m)
            self._controls[f"{key}_model_repr"] = cmb_m

            # Component visible checkbox
            cb_c = QCheckBox()
            cb_c.setChecked(bool(self.current_settings.get(f"{key}_comp_visible", True)))
            self._controls[f"{key}_comp_visible"] = cb_c

            # Component representation combo
            cmb_c = QComboBox()
            cmb_c.addItems(rep_options)
            cur_c = str(self.current_settings.get(f"{key}_comp_repr", rep_options[0]))
            if cur_c in rep_options:
                cmb_c.setCurrentText(cur_c)
            self._controls[f"{key}_comp_repr"] = cmb_c

            grid.addWidget(lbl, row_idx, 0)
            grid.addWidget(cb_m, row_idx, 1, Qt.AlignmentFlag.AlignCenter)
            grid.addWidget(cmb_m, row_idx, 2)
            grid.addWidget(cb_c, row_idx, 3, Qt.AlignmentFlag.AlignCenter)
            grid.addWidget(cmb_c, row_idx, 4)
            row_idx += 1

        # Additional Visibility Toggles
        sep2 = QFrame()
        sep2.setFrameShape(QFrame.Shape.HLine)
        sep2.setFrameShadow(QFrame.Shadow.Sunken)
        grid.addWidget(sep2, row_idx, 0, 1, 5)
        row_idx += 1

        simple_toggles = [
            ("grids_visible", "Grids"),
            ("points_visible", "Points"),
            ("cuts_visible", "Cuts and fittings"),
            ("component_symbols_visible", "Component symbols"),
            ("part_marks_visible", "Part marks (Shift+M)"),
            ("assembly_marks_visible", "Assembly marks (Shift+A)"),
        ]

        sub_grid = QGridLayout()
        sub_grid.setHorizontalSpacing(16)
        sub_grid.setVerticalSpacing(6)
        for i, (t_key, t_lbl) in enumerate(simple_toggles):
            cb = QCheckBox(t_lbl)
            cb.setFont(QFont("Segoe UI", 9))
            cb.setChecked(bool(self.current_settings.get(t_key, True)))
            self._controls[t_key] = cb
            r_i = i // 2
            c_i = (i % 2) * 2
            sub_grid.addWidget(cb, r_i, c_i, 1, 2)

        grid.addLayout(sub_grid, row_idx, 0, 1, 5)
        main_layout.addWidget(group, 1)

        # 3. Action Buttons Bar (Modify, Apply, OK, Cancel)
        btn_bar = QHBoxLayout()
        btn_bar.addStretch()

        self.btn_modify = QPushButton("Modify")
        self.btn_modify.setStyleSheet("font-weight: bold; padding: 5px 15px;")
        self.btn_modify.clicked.connect(self._on_modify)

        self.btn_apply = QPushButton("Apply")
        self.btn_apply.setStyleSheet("padding: 5px 15px;")
        self.btn_apply.clicked.connect(self._on_apply)

        self.btn_ok = QPushButton("OK")
        self.btn_ok.setStyleSheet("padding: 5px 15px;")
        self.btn_ok.clicked.connect(self._on_ok)

        self.btn_cancel = QPushButton("Cancel")
        self.btn_cancel.setStyleSheet("padding: 5px 15px;")
        self.btn_cancel.clicked.connect(self.reject)

        btn_bar.addWidget(self.btn_modify)
        btn_bar.addWidget(self.btn_apply)
        btn_bar.addWidget(self.btn_ok)
        btn_bar.addWidget(self.btn_cancel)
        main_layout.addLayout(btn_bar)

    def _collect_current_settings(self) -> Dict[str, Any]:
        result = {}
        for k, ctrl in self._controls.items():
            if isinstance(ctrl, QCheckBox):
                result[k] = ctrl.isChecked()
            elif isinstance(ctrl, QComboBox):
                result[k] = ctrl.currentText()
        return result

    def _on_modify(self) -> None:
        self.current_settings = self._collect_current_settings()
        self.settings_changed.emit(self.current_settings)

    def _on_apply(self) -> None:
        self.current_settings = self._collect_current_settings()
        self.applied.emit(self.current_settings)

    def _on_ok(self) -> None:
        self._on_modify()
        self.accept()

    def _on_preset_selected(self, index: int) -> None:
        preset_name = self.preset_combo.currentText()
        if preset_name == "steel_detailing":
            self._set_setting("parts_model_repr", "Exact")
            self._set_setting("bolts_model_repr", "ExactSolid")
            self._set_setting("welds_model_repr", "Exact")
            self._set_setting("cuts_visible", True)
        elif preset_name == "concrete_modeling":
            self._set_setting("parts_model_repr", "Exact")
            self._set_setting("bolts_model_visible", False)
            self._set_setting("welds_model_visible", False)
        elif preset_name == "erection_view":
            self._set_setting("parts_model_repr", "Fast")
            self._set_setting("bolts_model_repr", "Fast")
            self._set_setting("welds_model_visible", False)
            self._set_setting("part_marks_visible", True)

    def _set_setting(self, key: str, val: Any) -> None:
        if key in self._controls:
            ctrl = self._controls[key]
            if isinstance(ctrl, QCheckBox):
                ctrl.setChecked(bool(val))
            elif isinstance(ctrl, QComboBox):
                ctrl.setCurrentText(str(val))

    def _load_preset(self) -> None:
        self._on_preset_selected(self.preset_combo.currentIndex())

    def _save_preset(self) -> None:
        pass
