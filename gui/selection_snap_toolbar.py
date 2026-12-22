import sys
from typing import Optional
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QToolButton, QLabel, QFrame,
    QComboBox, QLineEdit, QSizePolicy
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont

class TeklaBottomBar(QWidget):
    """
    Tekla Structures 2022 Two-Tier Bottom Bar.
    Upper Tier: Selection & Snap Switches, Object Properties, Quick Launch.
    Lower Tier: Command Prompt, Phase Info, Selection Count.
    """
    selection_mode_changed = Signal(str, bool)
    selection_switch_toggled = Signal(str, bool)
    snap_mode_changed = Signal(str, bool)
    ortho_mode_toggled = Signal(bool)
    command_prompt_updated = Signal(str)
    work_plane_mode_changed = Signal(str)
    selection_filter_requested = Signal()

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.layout_main = QVBoxLayout(self)
        self.layout_main.setContentsMargins(0, 0, 0, 0)
        self.layout_main.setSpacing(0)

        self._setup_upper_tier()
        self._setup_lower_tier()
        self.set_theme_mode("light")

    def _create_separator(self) -> QFrame:
        sep = QFrame(self)
        sep.setFrameShape(QFrame.VLine)
        sep.setFrameShadow(QFrame.Sunken)
        sep.setStyleSheet("color: #cbd5e1; margin: 2px 4px;")
        return sep

    def _create_icon_toggle(self, icon_char: str, tooltip: str, default_checked: bool = True, slot=None) -> QToolButton:
        btn = QToolButton(self)
        from gui.ribbon_icons import RibbonIconPainter
        from PySide6.QtCore import QSize
        btn.setIcon(RibbonIconPainter.get_icon(tooltip))
        btn.setIconSize(QSize(18, 18))
        btn.setToolTip(tooltip)
        btn.setCheckable(True)
        btn.setChecked(default_checked)
        btn.setFixedSize(26, 26)
        if slot:
            btn.toggled.connect(slot)
        return btn

    def _setup_upper_tier(self) -> None:
        self.upper_tier = QWidget(self)
        self.upper_tier.setFixedHeight(30)
        layout = QHBoxLayout(self.upper_tier)
        layout.setContentsMargins(4, 2, 4, 2)
        layout.setSpacing(4)

        # 1. Work Plane origin combo (Tekla Work Plane Handler parity)
        self.cb_origin = QComboBox()
        self.cb_origin.addItems([
            "Global Origin (0,0,0)",
            "Current View Plane",
            "Work Plane by 3 Points...",
            "Work Plane by Selected Part"
        ])
        self.cb_origin.setFixedWidth(150)
        self.cb_origin.currentIndexChanged.connect(lambda idx: self.work_plane_mode_changed.emit(self.cb_origin.itemText(idx)))
        layout.addWidget(self.cb_origin)

        # 2. [+] button
        self.btn_plus = QToolButton()
        self.btn_plus.setText("+")
        self.btn_plus.setFixedSize(24, 24)
        layout.addWidget(self.btn_plus)

        # 3. Search in model
        self.le_search = QLineEdit()
        self.le_search.setPlaceholderText("Search in model")
        self.le_search.setFixedWidth(150)
        layout.addWidget(self.le_search)

        layout.addWidget(self._create_separator())

        # 5. Selection switch icon buttons (Tekla Structures 2022 full parity)
        self.sel_components = self._create_icon_toggle("C", "Select components (Alt+F1)", False, self._on_components_toggle)
        self.sel_objects_in_components = self._create_icon_toggle("c", "Select objects in components (Shift+Alt+F1)", False, self._on_objects_in_comp_toggle)
        self.sel_assemblies = self._create_icon_toggle("A", "Select assemblies (Alt+F2)", True, self._on_assembly_toggle)
        self.sel_objects_in_assemblies = self._create_icon_toggle("a", "Select objects in assemblies (Alt+F3)", False, self._on_objects_in_assem_toggle)
        self.sel_parts = self._create_icon_toggle("P", "Select parts", True, self._on_parts_toggle)
        self.sel_surfaces = self._create_icon_toggle("S", "Select surface treatments", True, lambda c: self._on_sub_switch_toggled("SURFACES", c))
        self.sel_points = self._create_icon_toggle("Pt", "Select points", True, lambda c: self._on_sub_switch_toggled("POINTS", c))
        self.sel_construction = self._create_icon_toggle("L", "Select construction lines and points", True, lambda c: self._on_sub_switch_toggled("CONSTRUCTION", c))
        self.sel_ref_models = self._create_icon_toggle("R", "Select reference models", True, lambda c: self._on_sub_switch_toggled("REF_MODELS", c))
        self.sel_grids = self._create_icon_toggle("G", "Select grids", True, lambda c: self._on_sub_switch_toggled("GRIDS", c))
        self.sel_cuts = self._create_icon_toggle("X", "Select cuts and fittings", True, lambda c: self._on_sub_switch_toggled("CUTS", c))
        self.sel_welds = self._create_icon_toggle("W", "Select welds", True, lambda c: self._on_sub_switch_toggled("WELDS", c))
        self.sel_rebar = self._create_icon_toggle("Re", "Select reinforcement", True, lambda c: self._on_sub_switch_toggled("REBAR", c))

        layout.addWidget(self.sel_components)
        layout.addWidget(self.sel_objects_in_components)
        layout.addWidget(self.sel_assemblies)
        layout.addWidget(self.sel_objects_in_assemblies)
        layout.addWidget(self.sel_parts)
        layout.addWidget(self.sel_surfaces)
        layout.addWidget(self.sel_points)
        layout.addWidget(self.sel_construction)
        layout.addWidget(self.sel_ref_models)
        layout.addWidget(self.sel_grids)
        layout.addWidget(self.sel_cuts)
        layout.addWidget(self.sel_welds)
        layout.addWidget(self.sel_rebar)

        layout.addWidget(self._create_separator())

        # 6. Snap switches (Tekla Structures 2022 full parity)
        self.snap_ref_points = self._create_icon_toggle("Ref", "Snap to reference lines and points", True, lambda c: self.snap_mode_changed.emit("REF_POINTS", c))
        self.snap_geom_points = self._create_icon_toggle("Geom", "Snap to geometry lines and points", True, lambda c: self.snap_mode_changed.emit("GEOM_POINTS", c))
        self.snap_endpoint = self._create_icon_toggle("End", "Snap to points or end points", True, lambda c: self.snap_mode_changed.emit("ENDPOINT", c))
        self.snap_center = self._create_icon_toggle("Cen", "Snap to center points", True, lambda c: self.snap_mode_changed.emit("CENTER", c))
        self.snap_midpoint = self._create_icon_toggle("Mid", "Snap to mid points", True, lambda c: self.snap_mode_changed.emit("MIDPOINT", c))
        self.snap_intersect = self._create_icon_toggle("Int", "Snap to intersections", True, lambda c: self.snap_mode_changed.emit("INTERSECTION", c))
        self.snap_perp = self._create_icon_toggle("Perp", "Snap to perpendicular points", True, lambda c: self.snap_mode_changed.emit("PERPENDICULAR", c))
        self.snap_ext = self._create_icon_toggle("Ext", "Snap to extension lines", False, lambda c: self.snap_mode_changed.emit("EXTENSION", c))
        self.snap_nearest = self._create_icon_toggle("Near", "Snap to nearest points on line", False, lambda c: self.snap_mode_changed.emit("NEAREST", c))
        self.snap_free = self._create_icon_toggle("Free", "Snap to any position", False, lambda c: self.snap_mode_changed.emit("FREE", c))
        self.snap_grid = self._create_icon_toggle("Grid", "Snap to grid lines", True, lambda c: self.snap_mode_changed.emit("GRID", c))
        self.snap_ortho = self._create_icon_toggle("Ortho", "Toggle Ortho Mode (F8)", False, lambda c: self.ortho_mode_toggled.emit(c))

        # Compatibility alias
        self.snap_geom = self.snap_geom_points

        layout.addWidget(self.snap_ref_points)
        layout.addWidget(self.snap_geom_points)
        layout.addWidget(self.snap_endpoint)
        layout.addWidget(self.snap_center)
        layout.addWidget(self.snap_midpoint)
        layout.addWidget(self.snap_intersect)
        layout.addWidget(self.snap_perp)
        layout.addWidget(self.snap_ext)
        layout.addWidget(self.snap_nearest)
        layout.addWidget(self.snap_free)
        layout.addWidget(self.snap_grid)
        layout.addWidget(self.snap_ortho)

        layout.addWidget(self._create_separator())

        # 9 & 10. Comboboxes
        self.cb_standard = QComboBox()
        self.cb_standard.addItems(["standard", "Selection Filter (Ctrl+G)..."])
        self.cb_standard.setFixedWidth(130)
        self.cb_standard.currentIndexChanged.connect(self._on_standard_combo_changed)
        layout.addWidget(self.cb_standard)

        self.cb_auto = QComboBox()
        self.cb_auto.addItems(["Auto"])
        self.cb_auto.setFixedWidth(60)
        layout.addWidget(self.cb_auto)

        layout.addStretch()
        self.layout_main.addWidget(self.upper_tier)

    def _on_standard_combo_changed(self, idx: int) -> None:
        if idx == 1:
            self.selection_filter_requested.emit()
            self.cb_standard.setCurrentIndex(0)

    def _on_sub_switch_toggled(self, name: str, checked: bool) -> None:
        self.selection_mode_changed.emit(name, checked)
        self.selection_switch_toggled.emit(name, checked)

    def _on_components_toggle(self, checked: bool) -> None:
        if checked:
            for btn in (getattr(self, "sel_assemblies", None), getattr(self, "sel_objects_in_assemblies", None), getattr(self, "sel_objects_in_components", None)):
                if btn:
                    btn.blockSignals(True)
                    btn.setChecked(False)
                    btn.blockSignals(False)
            self.selection_mode_changed.emit("COMPONENTS", True)
        else:
            if not self.sel_parts.isChecked() and not self.sel_assemblies.isChecked():
                self.sel_assemblies.setChecked(True)

    def _on_objects_in_comp_toggle(self, checked: bool) -> None:
        if checked:
            for btn in (getattr(self, "sel_assemblies", None), getattr(self, "sel_components", None), getattr(self, "sel_objects_in_assemblies", None)):
                if btn:
                    btn.blockSignals(True)
                    btn.setChecked(False)
                    btn.blockSignals(False)
            self.selection_mode_changed.emit("OBJECTS_IN_COMPONENTS", True)

    def _on_assembly_toggle(self, checked: bool) -> None:
        if checked:
            for btn in (getattr(self, "sel_components", None), getattr(self, "sel_objects_in_assemblies", None), getattr(self, "sel_objects_in_components", None)):
                if btn:
                    btn.blockSignals(True)
                    btn.setChecked(False)
                    btn.blockSignals(False)
            self.selection_mode_changed.emit("ASSEMBLY", True)
        else:
            if not self.sel_parts.isChecked() and not self.sel_objects_in_assemblies.isChecked():
                self.sel_parts.setChecked(True)

    def _on_objects_in_assem_toggle(self, checked: bool) -> None:
        if checked:
            for btn in (getattr(self, "sel_components", None), getattr(self, "sel_assemblies", None), getattr(self, "sel_objects_in_components", None)):
                if btn:
                    btn.blockSignals(True)
                    btn.setChecked(False)
                    btn.blockSignals(False)
            self.selection_mode_changed.emit("PART", True)

    def _on_parts_toggle(self, checked: bool) -> None:
        self.selection_mode_changed.emit("PARTS", checked)
        self.selection_switch_toggled.emit("PARTS", checked)

    def set_selection_mode_ui(self, mode: str) -> None:
        mode_clean = (mode or "").upper()
        if "OBJ_COMP" in mode_clean or "OBJECTS_IN_COMP" in mode_clean:
            if hasattr(self, "sel_objects_in_components"):
                self.sel_objects_in_components.setChecked(True)
        elif "COMP" in mode_clean:
            if hasattr(self, "sel_components"):
                self.sel_components.setChecked(True)
        elif "OBJ_ASS" in mode_clean or "OBJECTS_IN_ASS" in mode_clean:
            if hasattr(self, "sel_objects_in_assemblies"):
                self.sel_objects_in_assemblies.setChecked(True)
        elif "ASS" in mode_clean:
            if hasattr(self, "sel_assemblies"):
                self.sel_assemblies.setChecked(True)
        else:
            if hasattr(self, "sel_parts"):
                self.sel_parts.setChecked(True)

    def set_assembly_selection(self, enabled: bool) -> None:
        if enabled:
            if hasattr(self, "sel_assemblies"):
                self.sel_assemblies.setChecked(True)
        else:
            if hasattr(self, "sel_parts"):
                self.sel_parts.setChecked(True)

    def _setup_lower_tier(self) -> None:
        self.lower_tier = QWidget(self)
        self.lower_tier.setFixedHeight(24)
        layout = QHBoxLayout(self.lower_tier)
        layout.setContentsMargins(8, 0, 8, 0)
        layout.setSpacing(10)

        # 1. Command prompt
        self.lbl_prompt = QLabel("Ready. Select objects or pick a tool.")
        self.lbl_prompt.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        layout.addWidget(self.lbl_prompt)

        # 2. Phase info
        self.lbl_phase = QLabel("Current phase: 1, Phase 1")
        layout.addWidget(self.lbl_phase)

        # 3. Object count
        self.lbl_count = QLabel("0 objects and 0 handles selected")
        layout.addWidget(self.lbl_count)

        # 4. Live XYZ / UVW coordinates (Tekla parity)
        self.lbl_coords = QLabel("X: 0  Y: 0  Z: 0 mm")
        self.lbl_coords.setFixedWidth(220)
        self.lbl_coords.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        layout.addWidget(self.lbl_coords)

        self.layout_main.addWidget(self.lower_tier)

    def set_coordinates(self, x: float, y: float, z: float, coord_system: str = "XYZ") -> None:
        if coord_system == "UVW":
            self.lbl_coords.setText(f"U: {x:.0f}  V: {y:.0f}  W: {z:.0f} mm")
        else:
            self.lbl_coords.setText(f"X: {x:.0f}  Y: {y:.0f}  Z: {z:.0f} mm")

    def set_command_prompt(self, text: str) -> None:
        self.lbl_prompt.setText(text)
        self.command_prompt_updated.emit(text)

    def set_selection_count(self, objects: int, handles: int) -> None:
        self.lbl_count.setText(f"{objects} objects and {handles} handles selected")

    def set_phase_info(self, phase_num: int, phase_name: str) -> None:
        self.lbl_phase.setText(f"Current phase: {phase_num}, {phase_name}")

    def set_theme_mode(self, mode: str = "light") -> None:
        if mode == "light":
            upper_bg = "#e8ebef"
            lower_bg = "#d4dae3"
            btn_checked = "#0057a8"
            btn_unchecked = "#f0f2f5"
            btn_border = "#cbd5e1"
            text_dark = "#0f172a"
            text_gray = "#475569"
        else:
            upper_bg = "#1e293b"
            lower_bg = "#0f172a"
            btn_checked = "#0ea5e9"
            btn_unchecked = "#334155"
            btn_border = "#475569"
            text_dark = "#f8fafc"
            text_gray = "#94a3b8"

        self.upper_tier.setStyleSheet(f"""
            QWidget {{
                background-color: {upper_bg};
            }}
            QToolButton {{
                background-color: {btn_unchecked};
                color: {text_dark};
                border: 1px solid {btn_border};
                border-radius: 4px;
                padding: 2px;
            }}
            QToolButton:hover {{
                background-color: {"#dbeafe" if mode == "light" else "#38bdf8"};
                color: {"#0284c7" if mode == "light" else "#ffffff"};
                border: 1px solid #38bdf8;
            }}
            QToolButton:checked {{
                background-color: {btn_checked};
                color: #ffffff;
                border: 1px solid {btn_checked};
            }}
            QToolButton:checked:hover {{
                background-color: {"#004b91" if mode == "light" else "#0284c7"};
                border: 1px solid #38bdf8;
            }}
            QComboBox, QLineEdit {{
                background-color: #ffffff;
                color: #0f172a;
                border: 1px solid {btn_border};
                border-radius: 4px;
                padding: 3px 6px;
                font-size: 11px;
            }}
            QComboBox:hover, QLineEdit:focus {{
                border-color: #0284c7;
            }}
        """)

        self.lower_tier.setStyleSheet(f"""
            QWidget {{
                background-color: {lower_bg};
            }}
            QLabel {{
                color: {text_gray};
                font-family: 'Segoe UI';
                font-size: 11px;
            }}
        """)
        self.lbl_prompt.setStyleSheet(f"color: {text_dark}; font-weight: bold;")

        # Compatibility aliases
        self.sel_assemblies = getattr(self, "sel_assemblies", self.sel_components)
        self.sel_main_parts = getattr(self, "sel_main_parts", self.sel_parts)
        self.sel_sec_parts = getattr(self, "sel_sec_parts", self.sel_parts)
        self.sel_ref_models = getattr(self, "sel_ref_models", self.sel_components)
        self.btn_sel_assemblies = self.sel_assemblies
        self.btn_sel_parts = self.sel_main_parts
        self.btn_sel_components = self.sel_components
        self.btn_sel_ref = self.sel_ref_models
        self.btn_ortho = self.snap_ortho
        self.btn_snap_grid = self.snap_grid
        self.btn_snap_end = self.snap_endpoint
        self.btn_snap_mid = self.snap_midpoint
        self.snap_geom = getattr(self, "snap_geom_points", getattr(self, "snap_geom", None))

# Backward compatibility alias
SelectionSnapToolbar = TeklaBottomBar
