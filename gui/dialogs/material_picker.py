"""
Material Picker Dialog for OpenBIM.
Wires directly to core.materials.MaterialCatalog for structural material grade selection.
"""

from typing import Optional, Dict
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QListWidget,
    QPushButton, QTabWidget, QWidget, QLabel, QGroupBox, QFormLayout
)
from PySide6.QtCore import Qt
from core.materials import MaterialCatalog, MaterialProperties


class MaterialPickerDialog(QDialog):
    """
    Tekla Structures equivalent Material Catalog Browser Dialog.
    """
    def __init__(self, current_material: str = "", parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Material Catalog -- Tekla Structures Parity")
        self.resize(500, 520)
        
        self.catalog = MaterialCatalog()
        self.selected_material_name: str = current_material or "S235JR"

        layout = QVBoxLayout(self)
        
        self.tabs = QTabWidget()
        
        # Lists for each material category
        self.list_steel = QListWidget()
        self.list_concrete = QListWidget()
        self.list_rebar = QListWidget()

        for name, mat in self.catalog._materials.items():
            mtype = getattr(mat, 'material_type', 'STEEL').upper()
            if 'CONC' in mtype:
                self.list_concrete.addItem(name)
            elif 'REBAR' in mtype:
                self.list_rebar.addItem(name)
            else:
                self.list_steel.addItem(name)

        self.list_steel.currentTextChanged.connect(self._on_material_selected)
        self.list_concrete.currentTextChanged.connect(self._on_material_selected)
        self.list_rebar.currentTextChanged.connect(self._on_material_selected)

        self.list_steel.itemDoubleClicked.connect(lambda: self.accept())
        self.list_concrete.itemDoubleClicked.connect(lambda: self.accept())
        self.list_rebar.itemDoubleClicked.connect(lambda: self.accept())

        self.tabs.addTab(self.list_steel, "Structural Steel")
        self.tabs.addTab(self.list_concrete, "Concrete")
        self.tabs.addTab(self.list_rebar, "Reinforcing Bar")
        layout.addWidget(self.tabs)

        # Details Box
        details_box = QGroupBox("Material Properties")
        details_layout = QFormLayout(details_box)

        self.lbl_mat_name = QLabel("--")
        self.lbl_standard = QLabel("--")
        self.lbl_grade = QLabel("--")
        self.lbl_fy = QLabel("--")
        self.lbl_fu = QLabel("--")
        self.lbl_density = QLabel("--")

        details_layout.addRow("Material:", self.lbl_mat_name)
        details_layout.addRow("Standard:", self.lbl_standard)
        details_layout.addRow("Grade:", self.lbl_grade)
        details_layout.addRow("Yield Strength (Fy):", self.lbl_fy)
        details_layout.addRow("Tensile Strength (Fu):", self.lbl_fu)
        details_layout.addRow("Density:", self.lbl_density)
        layout.addWidget(details_box)
        
        # Buttons
        btn_layout = QHBoxLayout()
        btn_ok = QPushButton("OK")
        btn_cancel = QPushButton("Cancel")
        btn_layout.addStretch()
        btn_layout.addWidget(btn_ok)
        btn_layout.addWidget(btn_cancel)
        layout.addLayout(btn_layout)
        
        btn_ok.clicked.connect(self.accept)
        btn_cancel.clicked.connect(self.reject)

        self.set_selected_material(self.selected_material_name)

    def _on_material_selected(self, mat_name: str) -> None:
        if not mat_name:
            return
        self.selected_material_name = mat_name
        mat = self.catalog._materials.get(mat_name)
        if mat:
            self.lbl_mat_name.setText(mat.name)
            self.lbl_standard.setText(mat.standard)
            self.lbl_grade.setText(mat.grade)
            self.lbl_fy.setText(f"{mat.yield_strength:.1f} MPa")
            self.lbl_fu.setText(f"{mat.tensile_strength:.1f} MPa")
            self.lbl_density.setText(f"{mat.density:.0f} kg/m\u00b3")
        else:
            self.lbl_mat_name.setText(mat_name)
            self.lbl_standard.setText("Custom")
            self.lbl_grade.setText(mat_name)
            self.lbl_fy.setText("--")
            self.lbl_fu.setText("--")
            self.lbl_density.setText("--")

    def set_selected_material(self, mat_name: str) -> None:
        if not mat_name:
            return
        for tab_idx, lst in enumerate([self.list_steel, self.list_concrete, self.list_rebar]):
            matches = lst.findItems(mat_name, Qt.MatchFlag.MatchFixedString)
            if matches:
                self.tabs.setCurrentIndex(tab_idx)
                lst.setCurrentItem(matches[0])
                return
        self._on_material_selected(mat_name)

    def get_selected_material(self) -> str:
        current_lst = self.tabs.currentWidget()
        if isinstance(current_lst, QListWidget) and current_lst.currentItem():
            return current_lst.currentItem().text()
        return self.selected_material_name


