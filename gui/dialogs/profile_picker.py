"""
Profile Picker Dialog for OpenBIM.
Wires directly to core.profiles.ProfileCatalog for real-time AISC/Eurocode section selection.
"""

from typing import Optional, List
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLineEdit, QListWidget,
    QPushButton, QLabel, QSplitter, QWidget, QGroupBox, QFormLayout,
    QFileDialog
)
from PySide6.QtCore import Qt
from core.profiles import ProfileCatalog, ParametricProfile
from core.tekla_catalog_manager import TeklaCatalogManager


class ProfilePickerDialog(QDialog):
    """
    Tekla Structures equivalent Profile Catalog Browser Dialog.
    """
    def __init__(self, current_profile: str = "", parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Profile Catalog - Tekla Structures Parity")
        self.resize(680, 480)
        
        self.catalog = ProfileCatalog()
        self.tekla_mgr = TeklaCatalogManager.instance()
        tekla_names = self.tekla_mgr.get_all_profile_names()
        all_set = set(self.catalog._profiles.keys())
        all_set.update(tekla_names)
        self.all_profiles: List[str] = sorted(list(all_set))
        self.selected_profile_name: str = current_profile or "IPE200"

        layout = QVBoxLayout(self)

        # Search Bar & Import Tekla .lis File
        search_layout = QHBoxLayout()
        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText("Search profile (e.g. W14X90, HEA300, HL920*342, IPE200)...")
        self.search_box.textChanged.connect(self._on_search_changed)
        search_layout.addWidget(self.search_box)

        self.btn_import_lis = QPushButton("Import Tekla .lis...")
        self.btn_import_lis.setToolTip("Import custom Tekla profile database (.lis)")
        self.btn_import_lis.clicked.connect(self._import_lis_file)
        search_layout.addWidget(self.btn_import_lis)

        layout.addLayout(search_layout)

        # Splitter: List on Left, Section Details on Right
        splitter = QSplitter(Qt.Orientation.Horizontal)

        self.profile_list = QListWidget()
        self.profile_list.addItems(self.all_profiles)
        self.profile_list.currentTextChanged.connect(self._on_profile_selected)
        self.profile_list.itemDoubleClicked.connect(lambda: self.accept())
        splitter.addWidget(self.profile_list)

        # Details Pane
        details_box = QGroupBox("Section Properties")
        details_layout = QFormLayout(details_box)

        self.lbl_name = QLabel("--")
        self.lbl_standard = QLabel("--")
        self.lbl_h = QLabel("--")
        self.lbl_b = QLabel("--")
        self.lbl_tw = QLabel("--")
        self.lbl_tf = QLabel("--")
        self.lbl_weight = QLabel("--")
        self.lbl_area = QLabel("--")

        details_layout.addRow("Profile:", self.lbl_name)
        details_layout.addRow("Standard:", self.lbl_standard)
        details_layout.addRow("Depth (d):", self.lbl_h)
        details_layout.addRow("Flange Width (bf):", self.lbl_b)
        details_layout.addRow("Web Thickness (tw):", self.lbl_tw)
        details_layout.addRow("Flange Thickness (tf):", self.lbl_tf)
        details_layout.addRow("Weight:", self.lbl_weight)
        details_layout.addRow("Area:", self.lbl_area)

        splitter.addWidget(details_box)
        splitter.setSizes([380, 300])
        layout.addWidget(splitter)

        # Action Buttons
        btn_layout = QHBoxLayout()
        btn_ok = QPushButton("OK")
        btn_cancel = QPushButton("Cancel")
        btn_layout.addStretch()
        btn_layout.addWidget(btn_ok)
        btn_layout.addWidget(btn_cancel)
        layout.addLayout(btn_layout)

        btn_ok.clicked.connect(self.accept)
        btn_cancel.clicked.connect(self.reject)

        # Pre-select initial profile if provided
        self.set_selected_profile(self.selected_profile_name)

    def _import_lis_file(self) -> None:
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Import Tekla Profile Database",
            "",
            "Tekla Profile Files (*.lis *.dat);;All Files (*.*)"
        )
        if file_path:
            self.tekla_mgr.load_profile_lis(file_path)
            tekla_names = self.tekla_mgr.get_all_profile_names()
            all_set = set(self.catalog._profiles.keys())
            all_set.update(tekla_names)
            self.all_profiles = sorted(list(all_set))
            self._on_search_changed(self.search_box.text())

    def _on_search_changed(self, text: str) -> None:
        query = text.strip().upper()
        self.profile_list.clear()
        if not query:
            self.profile_list.addItems(self.all_profiles)
        else:
            filtered = [p for p in self.all_profiles if query in p]
            self.profile_list.addItems(filtered)

        if self.profile_list.count() > 0:
            self.profile_list.setCurrentRow(0)

    def _on_profile_selected(self, prof_name: str) -> None:
        if not prof_name:
            return
        self.selected_profile_name = prof_name
        prof = self.catalog.get_profile(prof_name)
        if prof and hasattr(prof, 'dimensions') and prof.dimensions:
            dims = prof.dimensions
            self.lbl_name.setText(prof.name)
            self.lbl_standard.setText(getattr(prof, 'standard', 'Standard'))
            self.lbl_h.setText(f"{getattr(dims, 'd', 0.0):.1f} mm")
            self.lbl_b.setText(f"{getattr(dims, 'bf', 0.0):.1f} mm")
            self.lbl_tw.setText(f"{getattr(dims, 'tw', 0.0):.1f} mm")
            self.lbl_tf.setText(f"{getattr(dims, 'tf', 0.0):.1f} mm")
            self.lbl_weight.setText(f"{getattr(dims, 'weight_per_meter', 0.0):.1f} kg/m")
            self.lbl_area.setText(f"{getattr(dims, 'A', 0.0):.1f} mm2")
        elif prof:
            self.lbl_name.setText(prof.name)
            self.lbl_standard.setText(getattr(prof, 'standard', 'Parametric'))
            self.lbl_h.setText(f"{getattr(prof, 'h', getattr(prof, 'd', 0.0)):.1f} mm")
            self.lbl_b.setText(f"{getattr(prof, 'b', getattr(prof, 'bf', 0.0)):.1f} mm")
            self.lbl_tw.setText(f"{getattr(prof, 't', getattr(prof, 'tw', 0.0)):.1f} mm")
            self.lbl_tf.setText(f"{getattr(prof, 'tf', getattr(prof, 't', 0.0)):.1f} mm")
            self.lbl_weight.setText("--")
            self.lbl_area.setText(f"{prof.area():.1f} mm2" if hasattr(prof, 'area') else "--")
        else:
            tekla_rec = self.tekla_mgr.get_profile(prof_name)
            if tekla_rec:
                self.lbl_name.setText(tekla_rec.get("profile_name", prof_name))
                self.lbl_standard.setText("Tekla Structures")
                self.lbl_h.setText(f"{tekla_rec.get('height', 0.0):.1f} mm")
                self.lbl_b.setText(f"{tekla_rec.get('width', 0.0):.1f} mm")
                self.lbl_tw.setText(f"{tekla_rec.get('web_thickness', 0.0):.1f} mm")
                self.lbl_tf.setText(f"{tekla_rec.get('flange_thickness', 0.0):.1f} mm")
                self.lbl_weight.setText(f"{tekla_rec.get('weight_per_unit_length', 0.0):.1f} kg/m")
                self.lbl_area.setText(f"{tekla_rec.get('cross_section_area', 0.0):.1f} mm2")
            else:
                self.lbl_name.setText(prof_name)
                self.lbl_standard.setText("Parametric")
                self.lbl_h.setText("--")
                self.lbl_b.setText("--")
                self.lbl_tw.setText("--")
                self.lbl_tf.setText("--")
                self.lbl_weight.setText("--")
                self.lbl_area.setText("--")

    def set_selected_profile(self, prof_name: str) -> None:
        if not prof_name:
            return
        prof_upper = prof_name.upper()
        matches = self.profile_list.findItems(prof_upper, Qt.MatchFlag.MatchFixedString)
        if matches:
            self.profile_list.setCurrentItem(matches[0])
        else:
            self._on_profile_selected(prof_name)

    def get_selected_profile(self) -> str:
        current_item = self.profile_list.currentItem()
        if current_item and current_item.text():
            return current_item.text()
        return self.selected_profile_name

