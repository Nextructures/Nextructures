"""
numbering_settings_dialog.py

Tekla Structures 2022 Style Numbering Setup & Settings Dialog for NexTructures.
Allows configuring:
- Part numbering series prefixes and start numbers (w, p, f, br, tr, pb, m)
- Assembly numbering series prefixes and start numbers (C, B, PL, BR, TR, A)
- Geometric tolerances (length tolerance mm)
- Comparison criteria and numbering options (reuse old numbers, check duplicates)
"""

from typing import Dict, Any, Optional
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QLineEdit,
    QSpinBox, QDoubleSpinBox, QCheckBox, QPushButton, QGroupBox, QTabWidget,
    QWidget, QMessageBox
)
from PySide6.QtCore import Qt


class NumberingSettingsDialog(QDialog):
    """
    Tekla Structures 2022 Numbering Setup Dialog.
    """
    DEFAULT_SETTINGS = {
        "part_prefixes": {
            "BEAM": "w",
            "COLUMN": "w",
            "PLATE": "p",
            "STIFFENER": "f",
            "FITTING": "f",
            "BRACE": "br",
            "TRUSS": "tr",
            "POLYBEAM": "pb",
            "MISC": "m",
        },
        "part_start_numbers": {
            "BEAM": 1,
            "COLUMN": 1,
            "PLATE": 1,
            "STIFFENER": 1,
            "FITTING": 1,
            "BRACE": 1,
            "TRUSS": 1,
            "POLYBEAM": 1,
            "MISC": 1,
        },
        "assembly_prefixes": {
            "COLUMN": "C",
            "BEAM": "B",
            "PLATE": "PL",
            "BRACE": "BR",
            "TRUSS": "TR",
            "WALL": "W",
            "FOOTING": "F",
            "MISC": "A",
        },
        "assembly_start_numbers": {
            "COLUMN": 1,
            "BEAM": 1,
            "PLATE": 1,
            "BRACE": 1,
            "TRUSS": 1,
            "WALL": 1,
            "FOOTING": 1,
            "MISC": 1,
        },
        "length_tolerance": 1.0,
        "reuse_numbers": True,
        "check_duplicates": True,
        "compare_holes": True,
        "compare_cuts": True,
        "compare_material": True,
        "compare_orientation": True,
    }

    def __init__(self, current_settings: Optional[Dict[str, Any]] = None, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Numbering Setup -- Tekla Structures")
        self.resize(520, 560)
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowContextHelpButtonHint)

        # Merge defaults with provided settings
        self.settings: Dict[str, Any] = dict(self.DEFAULT_SETTINGS)
        if current_settings:
            for k, v in current_settings.items():
                if isinstance(v, dict) and k in self.settings:
                    self.settings[k] = {**self.settings[k], **v}
                else:
                    self.settings[k] = v

        self._part_prefix_inputs: Dict[str, QLineEdit] = {}
        self._part_start_inputs: Dict[str, QSpinBox] = {}
        self._assembly_prefix_inputs: Dict[str, QLineEdit] = {}
        self._assembly_start_inputs: Dict[str, QSpinBox] = {}

        self._setup_ui()
        self._load_values()

    def _setup_ui(self) -> None:
        self.setStyleSheet("""
            QDialog {
                background-color: #1e293b;
                color: #f1f5f9;
                font-family: 'Segoe UI', -apple-system, sans-serif;
                font-size: 12px;
            }
            QTabWidget::pane {
                border: 1px solid #334155;
                background-color: #1e293b;
                border-radius: 4px;
            }
            QTabBar::tab {
                background-color: #0f172a;
                color: #94a3b8;
                padding: 7px 16px;
                border-top-left-radius: 4px;
                border-top-right-radius: 4px;
                margin-right: 2px;
            }
            QTabBar::tab:selected {
                background-color: #1e293b;
                color: #38bdf8;
                font-weight: bold;
                border-top: 2px solid #38bdf8;
            }
            QGroupBox {
                border: 1px solid #475569;
                border-radius: 6px;
                margin-top: 10px;
                padding-top: 12px;
                font-weight: bold;
                color: #38bdf8;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                subcontrol-position: top left;
                padding: 0 6px;
            }
            QLabel {
                color: #cbd5e1;
            }
            QLineEdit, QSpinBox, QDoubleSpinBox {
                background-color: #0f172a;
                color: #f8fafc;
                border: 1px solid #334155;
                border-radius: 4px;
                padding: 4px 8px;
            }
            QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus {
                border: 1px solid #38bdf8;
            }
            QCheckBox {
                color: #cbd5e1;
                spacing: 6px;
            }
            QCheckBox::indicator {
                width: 16px;
                height: 16px;
                border-radius: 3px;
                border: 1px solid #475569;
                background-color: #0f172a;
            }
            QCheckBox::indicator:checked {
                background-color: #0284c7;
                border-color: #38bdf8;
            }
            QPushButton {
                background-color: #334155;
                color: #f8fafc;
                border: 1px solid #475569;
                border-radius: 4px;
                padding: 6px 14px;
                min-width: 75px;
            }
            QPushButton:hover {
                background-color: #475569;
            }
            QPushButton#btnApply {
                background-color: #0284c7;
                border-color: #38bdf8;
                font-weight: bold;
            }
            QPushButton#btnApply:hover {
                background-color: #0369a1;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(12)

        # Title
        lbl_title = QLabel("[CONFIG] Numbering Setup -- Series, Tolerances & Comparison", self)
        lbl_title.setStyleSheet("font-size: 13px; font-weight: bold; color: #38bdf8; padding-bottom: 2px;")
        layout.addWidget(lbl_title)

        # Tab widget
        self.tabs = QTabWidget(self)
        layout.addWidget(self.tabs)

        # Tab 1: Part Series
        tab_parts = QWidget()
        self._build_parts_tab(tab_parts)
        self.tabs.addTab(tab_parts, "Part Series")

        # Tab 2: Assembly Series
        tab_assemblies = QWidget()
        self._build_assemblies_tab(tab_assemblies)
        self.tabs.addTab(tab_assemblies, "Assembly Series")

        # Tab 3: Tolerances & Comparison
        tab_tolerances = QWidget()
        self._build_tolerances_tab(tab_tolerances)
        self.tabs.addTab(tab_tolerances, "Tolerances & General")

        # Buttons
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        self.btn_reset = QPushButton("Reset Defaults", self)
        self.btn_reset.clicked.connect(self._reset_defaults)
        btn_layout.addWidget(self.btn_reset)

        self.btn_cancel = QPushButton("Cancel", self)
        self.btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(self.btn_cancel)

        self.btn_apply = QPushButton("Apply", self)
        self.btn_apply.setObjectName("btnApply")
        self.btn_apply.clicked.connect(self._apply_and_accept)
        btn_layout.addWidget(self.btn_apply)

        layout.addLayout(btn_layout)

    def _build_parts_tab(self, parent: QWidget) -> None:
        layout = QVBoxLayout(parent)
        layout.setContentsMargins(10, 10, 10, 10)

        group = QGroupBox("Part Series Prefixes & Start Numbers", parent)
        grid = QGridLayout(group)
        grid.setSpacing(8)

        grid.addWidget(QLabel("<b>Part Type</b>"), 0, 0)
        grid.addWidget(QLabel("<b>Prefix</b>"), 0, 1)
        grid.addWidget(QLabel("<b>Start No.</b>"), 0, 2)

        part_types = [
            ("BEAM", "Beam / Girder"),
            ("COLUMN", "Column"),
            ("PLATE", "Plate / Baseplate"),
            ("STIFFENER", "Stiffener / Flange"),
            ("BRACE", "Bracing"),
            ("TRUSS", "Truss Member"),
            ("POLYBEAM", "Polybeam"),
            ("MISC", "Miscellaneous"),
        ]

        for row, (ptype, label_text) in enumerate(part_types, start=1):
            grid.addWidget(QLabel(label_text), row, 0)
            prefix_edit = QLineEdit(group)
            prefix_edit.setMaxLength(30)
            grid.addWidget(prefix_edit, row, 1)
            self._part_prefix_inputs[ptype] = prefix_edit

            start_spin = QSpinBox(group)
            start_spin.setRange(1, 99999)
            grid.addWidget(start_spin, row, 2)
            self._part_start_inputs[ptype] = start_spin

        layout.addWidget(group)
        layout.addStretch()

    def _build_assemblies_tab(self, parent: QWidget) -> None:
        layout = QVBoxLayout(parent)
        layout.setContentsMargins(10, 10, 10, 10)

        group = QGroupBox("Assembly Series Prefixes & Start Numbers", parent)
        grid = QGridLayout(group)
        grid.setSpacing(8)

        grid.addWidget(QLabel("<b>Assembly Type</b>"), 0, 0)
        grid.addWidget(QLabel("<b>Prefix</b>"), 0, 1)
        grid.addWidget(QLabel("<b>Start No.</b>"), 0, 2)

        ass_types = [
            ("COLUMN", "Column Assembly"),
            ("BEAM", "Beam / Girder Assembly"),
            ("PLATE", "Plate Assembly"),
            ("BRACE", "Bracing Assembly"),
            ("TRUSS", "Truss Assembly"),
            ("WALL", "Wall Panel"),
            ("FOOTING", "Footing / Foundation"),
            ("MISC", "Miscellaneous Assembly"),
        ]

        for row, (atype, label_text) in enumerate(ass_types, start=1):
            grid.addWidget(QLabel(label_text), row, 0)
            prefix_edit = QLineEdit(group)
            prefix_edit.setMaxLength(30)
            grid.addWidget(prefix_edit, row, 1)
            self._assembly_prefix_inputs[atype] = prefix_edit

            start_spin = QSpinBox(group)
            start_spin.setRange(1, 99999)
            grid.addWidget(start_spin, row, 2)
            self._assembly_start_inputs[atype] = start_spin

        layout.addWidget(group)
        layout.addStretch()

    def _build_tolerances_tab(self, parent: QWidget) -> None:
        layout = QVBoxLayout(parent)
        layout.setContentsMargins(10, 10, 10, 10)

        # Tolerances
        grp_tol = QGroupBox("Geometric Tolerances", parent)
        tol_layout = QGridLayout(grp_tol)
        tol_layout.addWidget(QLabel("Length / Dimension Tolerance (mm):"), 0, 0)
        self.spin_tol = QDoubleSpinBox(grp_tol)
        self.spin_tol.setRange(0.0, 50.0)
        self.spin_tol.setSingleStep(0.5)
        self.spin_tol.setValue(1.0)
        tol_layout.addWidget(self.spin_tol, 0, 1)
        layout.addWidget(grp_tol)

        # Comparison Options
        grp_comp = QGroupBox("Comparison Criteria", parent)
        comp_layout = QVBoxLayout(grp_comp)
        comp_layout.setSpacing(8)

        self.chk_mat = QCheckBox("Compare Material Grade (e.g. S355JR vs S275JR)", grp_comp)
        self.chk_holes = QCheckBox("Compare Hole Positions & Bolt Patterns", grp_comp)
        self.chk_cuts = QCheckBox("Compare Cuts, Fittings & Chamfers", grp_comp)
        self.chk_orient = QCheckBox("Compare Orientation & Assembly Attachment", grp_comp)

        comp_layout.addWidget(self.chk_mat)
        comp_layout.addWidget(self.chk_holes)
        comp_layout.addWidget(self.chk_cuts)
        comp_layout.addWidget(self.chk_orient)
        layout.addWidget(grp_comp)

        # General Numbering Rules
        grp_rules = QGroupBox("Numbering Rules & Number Reuse", parent)
        rules_layout = QVBoxLayout(grp_rules)
        rules_layout.setSpacing(8)

        self.chk_reuse = QCheckBox("Reuse Old Position Numbers (Preserve Unchanged Parts)", grp_rules)
        self.chk_dups = QCheckBox("Check for Duplicates and Mark Collisions", grp_rules)

        rules_layout.addWidget(self.chk_reuse)
        rules_layout.addWidget(self.chk_dups)
        layout.addWidget(grp_rules)

        layout.addStretch()

    def _load_values(self) -> None:
        # Part prefixes & starts
        part_prefixes = self.settings.get("part_prefixes", {})
        part_starts = self.settings.get("part_start_numbers", {})
        for ptype, edit in self._part_prefix_inputs.items():
            edit.setText(str(part_prefixes.get(ptype, "w" if ptype in ("BEAM", "COLUMN") else "p")))
        for ptype, spin in self._part_start_inputs.items():
            spin.setValue(int(part_starts.get(ptype, 1)))

        # Assembly prefixes & starts
        ass_prefixes = self.settings.get("assembly_prefixes", {})
        ass_starts = self.settings.get("assembly_start_numbers", {})
        for atype, edit in self._assembly_prefix_inputs.items():
            edit.setText(str(ass_prefixes.get(atype, "C" if atype == "COLUMN" else "B")))
        for atype, spin in self._assembly_start_inputs.items():
            spin.setValue(int(ass_starts.get(atype, 1)))

        # Tolerances & checkboxes
        self.spin_tol.setValue(float(self.settings.get("length_tolerance", 1.0)))
        self.chk_reuse.setChecked(bool(self.settings.get("reuse_numbers", True)))
        self.chk_dups.setChecked(bool(self.settings.get("check_duplicates", True)))
        self.chk_mat.setChecked(bool(self.settings.get("compare_material", True)))
        self.chk_holes.setChecked(bool(self.settings.get("compare_holes", True)))
        self.chk_cuts.setChecked(bool(self.settings.get("compare_cuts", True)))
        self.chk_orient.setChecked(bool(self.settings.get("compare_orientation", True)))

    def _reset_defaults(self) -> None:
        self.settings = dict(self.DEFAULT_SETTINGS)
        self._load_values()

    def _apply_and_accept(self) -> None:
        # Collect values
        part_prefixes = {}
        part_starts = {}
        for ptype, edit in self._part_prefix_inputs.items():
            val = edit.text().strip()
            part_prefixes[ptype] = val if val else "w"
        for ptype, spin in self._part_start_inputs.items():
            part_starts[ptype] = spin.value()

        assembly_prefixes = {}
        assembly_starts = {}
        for atype, edit in self._assembly_prefix_inputs.items():
            val = edit.text().strip()
            assembly_prefixes[atype] = val if val else "A"
        for atype, spin in self._assembly_start_inputs.items():
            assembly_starts[atype] = spin.value()

        self.settings["part_prefixes"] = part_prefixes
        self.settings["part_start_numbers"] = part_starts
        self.settings["assembly_prefixes"] = assembly_prefixes
        self.settings["assembly_start_numbers"] = assembly_starts
        self.settings["length_tolerance"] = self.spin_tol.value()
        self.settings["reuse_numbers"] = self.chk_reuse.isChecked()
        self.settings["check_duplicates"] = self.chk_dups.isChecked()
        self.settings["compare_material"] = self.chk_mat.isChecked()
        self.settings["compare_holes"] = self.chk_holes.isChecked()
        self.settings["compare_cuts"] = self.chk_cuts.isChecked()
        self.settings["compare_orientation"] = self.chk_orient.isChecked()

        self.accept()

    def get_settings(self) -> Dict[str, Any]:
        """Returns the current settings dictionary."""
        return dict(self.settings)

    def apply_to_engine(self, engine: Any) -> None:
        """Applies configured settings to an AssemblyNumberingEngine instance."""
        if hasattr(engine, "length_tolerance"):
            engine.length_tolerance = self.settings.get("length_tolerance", 1.0)
        if hasattr(engine, "part_prefixes"):
            engine.part_prefixes.update(self.settings.get("part_prefixes", {}))
        if hasattr(engine, "assembly_prefixes"):
            engine.assembly_prefixes.update(self.settings.get("assembly_prefixes", {}))
