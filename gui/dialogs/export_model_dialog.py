"""
gui/dialogs/export_model_dialog.py

Interactive Model Export Manager Dialog for NexTructures OpenBIM.
Provides 1-click export to IFC 2x3 Coordination View 2.0, IFC4 Reference View,
AISC CIS/2 Steel Detailing (.stp), and German BVBS CNC Rebar Bending (.abs).
Strict zero-emoji compliance across all CAD UI controls, tabs, and status messages.
"""

from __future__ import annotations
import os
from pathlib import Path
from typing import List, Dict, Any, Optional

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton,
    QTabWidget, QWidget, QGroupBox, QCheckBox, QComboBox, QDoubleSpinBox,
    QFileDialog, QProgressBar, QMessageBox, QFrame
)
from PySide6.QtCore import Qt, Signal as pyqtSignal

from export.ifc_model_exporter import IfcModelExporter
from export.cis2_exporter import CIS2Exporter
from export.rebar_bvbs_exporter import RebarBVBSExporter


class ExportModelDialog(QDialog):
    """
    Model Export Manager Dialog supporting IFC 2x3 / IFC4, CIS/2, and BVBS CNC rebar formats.
    """

    export_completed = pyqtSignal(str, str)  # (file_path, format_name)

    def __init__(self, parent=None, scene_objects: Optional[List[Any]] = None):
        super().__init__(parent)
        self.setWindowTitle("Model Export Manager -- IFC, CIS/2 & BVBS")
        self.resize(650, 560)
        self.setMinimumSize(580, 480)

        self.scene_objects = scene_objects or []
        self._init_ui()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(14, 14, 14, 14)
        main_layout.setSpacing(10)

        # Header Info Banner
        header_frame = QFrame()
        header_frame.setStyleSheet("background-color: #f0f4f8; border: 1px solid #d0dbe5; border-radius: 4px;")
        header_layout = QVBoxLayout(header_frame)
        header_layout.setContentsMargins(10, 8, 10, 8)
        header_title = QLabel("OpenBIM Model & Fabrication Export Engine")
        header_title.setStyleSheet("font-weight: bold; font-size: 13px; color: #1e3a5f;")
        header_desc = QLabel("Export physical structural geometry, assemblies, property sets, and CNC fabrication data.")
        header_desc.setStyleSheet("font-size: 11px; color: #4a5568;")
        header_layout.addWidget(header_title)
        header_layout.addWidget(header_desc)
        main_layout.addWidget(header_frame)

        # Main Format Tabs
        self.tab_widget = QTabWidget()
        self.tab_widget.setStyleSheet("""
            QTabBar::tab {
                padding: 6px 14px;
                font-weight: 500;
            }
            QTabBar::tab:selected {
                background: #0057a8;
                color: white;
            }
        """)

        # Tab 1: IFC
        tab_ifc = QWidget()
        lay_ifc = QVBoxLayout(tab_ifc)
        lay_ifc.setContentsMargins(8, 8, 8, 8)
        lay_ifc.setSpacing(8)

        grp_schema = QGroupBox("IFC Schema & View Definition")
        lay_schema = QHBoxLayout(grp_schema)
        lay_schema.addWidget(QLabel("Schema Version:"))
        self.combo_ifc_schema = QComboBox()
        self.combo_ifc_schema.addItems([
            "IFC2X3 (Coordination View 2.0 - buildingSMART)",
            "IFC4 (Reference View 1.2 - ISO 16739-1)",
            "IFC4X3 (Infrastructure & Civil)"
        ])
        lay_schema.addWidget(self.combo_ifc_schema, stretch=1)
        lay_ifc.addWidget(grp_schema)

        grp_spatial = QGroupBox("Spatial Containment Hierarchy")
        lay_spatial = QVBoxLayout(grp_spatial)
        row_proj = QHBoxLayout()
        row_proj.addWidget(QLabel("Project:"))
        self.txt_project = QLineEdit("OpenBIM Project")
        row_proj.addWidget(self.txt_project)
        row_proj.addWidget(QLabel("Site:"))
        self.txt_site = QLineEdit("Default Site")
        row_proj.addWidget(self.txt_site)
        lay_spatial.addLayout(row_proj)

        row_bld = QHBoxLayout()
        row_bld.addWidget(QLabel("Building:"))
        self.txt_building = QLineEdit("Default Building")
        row_bld.addWidget(self.txt_building)
        row_bld.addWidget(QLabel("Storey:"))
        self.txt_storey = QLineEdit("Level 0")
        row_bld.addWidget(self.txt_storey)
        row_bld.addWidget(QLabel("Elev (mm):"))
        self.spn_elevation = QDoubleSpinBox()
        self.spn_elevation.setRange(-100000.0, 100000.0)
        self.spn_elevation.setValue(0.0)
        row_bld.addWidget(self.spn_elevation)
        lay_spatial.addLayout(row_bld)
        lay_ifc.addWidget(grp_spatial)

        grp_ifc_opts = QGroupBox("Property Sets & Metadata")
        lay_ifc_opts = QVBoxLayout(grp_ifc_opts)
        self.chk_psets = QCheckBox("Export Standard Property Sets (Pset_BeamCommon, Pset_ColumnCommon, Pset_PlateCommon)")
        self.chk_psets.setChecked(True)
        self.chk_udas = QCheckBox("Export Tekla User-Defined Attributes (Phase, Class, Marks, GUID)")
        self.chk_udas.setChecked(True)
        self.chk_assemblies = QCheckBox("Export Assemblies Hierarchy (IfcElementAssembly + IfcRelAggregates)")
        self.chk_assemblies.setChecked(True)
        lay_ifc_opts.addWidget(self.chk_psets)
        lay_ifc_opts.addWidget(self.chk_udas)
        lay_ifc_opts.addWidget(self.chk_assemblies)
        lay_ifc.addWidget(grp_ifc_opts)
        self.tab_widget.addTab(tab_ifc, "IFC Model (.ifc)")

        # Tab 2: CIS/2
        tab_cis2 = QWidget()
        lay_cis2 = QVBoxLayout(tab_cis2)
        lay_cis2.setContentsMargins(8, 8, 8, 8)
        lay_cis2.setSpacing(8)

        grp_cis2_info = QGroupBox("AISC / CIMsteel CIS/2 Release 1.1 Specification")
        lay_cis2_info = QVBoxLayout(grp_cis2_info)
        lbl_cis2_desc = QLabel(
            "CIMsteel Integration Standards (CIS/2) enables direct physical frame interchange\n"
            "with AISC detailing engines, automated CNC sawing/drilling machinery, and MIS software."
        )
        lbl_cis2_desc.setStyleSheet("color: #4a5568;")
        lay_cis2_info.addWidget(lbl_cis2_desc)

        row_cis_model = QHBoxLayout()
        row_cis_model.addWidget(QLabel("Model Frame Name:"))
        self.txt_cis_model = QLineEdit("OpenBIM Structural Frame")
        row_cis_model.addWidget(self.txt_cis_model)
        lay_cis2_info.addLayout(row_cis_model)

        row_cis_org = QHBoxLayout()
        row_cis_org.addWidget(QLabel("Organization:"))
        self.txt_cis_org = QLineEdit("K2 OpenBIM")
        row_cis_org.addWidget(self.txt_cis_org)
        row_cis_org.addWidget(QLabel("Author:"))
        self.txt_cis_author = QLineEdit("NexTructures Engineer")
        row_cis_org.addWidget(self.txt_cis_author)
        lay_cis2_info.addLayout(row_cis_org)
        lay_cis2.addWidget(grp_cis2_info)
        lay_cis2.addStretch()
        self.tab_widget.addTab(tab_cis2, "CIS/2 Steel (.stp)")

        # Tab 3: BVBS Rebar
        tab_bvbs = QWidget()
        lay_bvbs = QVBoxLayout(tab_bvbs)
        lay_bvbs.setContentsMargins(8, 8, 8, 8)
        lay_bvbs.setSpacing(8)

        grp_bvbs = QGroupBox("German BVBS CNC Rebar Bending Data")
        lay_bvbs_inner = QVBoxLayout(grp_bvbs)
        lbl_bvbs_desc = QLabel(
            "Bundesvereinigung Bausoftware (BVBS) standard data format for automated\n"
            "CNC rebar cutting and bending lines (MEP, Schnell, Progress, EVG, Pedax)."
        )
        lbl_bvbs_desc.setStyleSheet("color: #4a5568;")
        lay_bvbs_inner.addWidget(lbl_bvbs_desc)

        row_bvbs_job = QHBoxLayout()
        row_bvbs_job.addWidget(QLabel("Job / Project:"))
        self.txt_bvbs_job = QLineEdit("OpenBIM Concrete Project")
        row_bvbs_job.addWidget(self.txt_bvbs_job)
        lay_bvbs_inner.addLayout(row_bvbs_job)

        row_mandrel = QHBoxLayout()
        row_mandrel.addWidget(QLabel("Mandrel Rule:"))
        self.combo_mandrel = QComboBox()
        self.combo_mandrel.addItems([
            "Standard Mandrel (4d for <=16mm, 7d for >16mm)",
            "Strict ACI 318 Mandrel (6d)",
            "Strict Eurocode 2 Mandrel"
        ])
        row_mandrel.addWidget(self.combo_mandrel)
        lay_bvbs_inner.addLayout(row_mandrel)
        lay_bvbs.addWidget(grp_bvbs)
        lay_bvbs.addStretch()
        self.tab_widget.addTab(tab_bvbs, "BVBS Rebar (.abs)")

        main_layout.addWidget(self.tab_widget)

        # Element Filters Group
        grp_filter = QGroupBox("Elements to Export")
        lay_filter = QHBoxLayout(grp_filter)
        self.chk_beams = QCheckBox("Beams")
        self.chk_beams.setChecked(True)
        self.chk_cols = QCheckBox("Columns")
        self.chk_cols.setChecked(True)
        self.chk_plates = QCheckBox("Plates")
        self.chk_plates.setChecked(True)
        self.chk_rebar = QCheckBox("Reinforcing Bars")
        self.chk_rebar.setChecked(True)
        lay_filter.addWidget(self.chk_beams)
        lay_filter.addWidget(self.chk_cols)
        lay_filter.addWidget(self.chk_plates)
        lay_filter.addWidget(self.chk_rebar)
        main_layout.addWidget(grp_filter)

        # Destination File Selector
        grp_dest = QGroupBox("Destination File")
        lay_dest = QHBoxLayout(grp_dest)
        self.txt_dest = QLineEdit()
        self.txt_dest.setText(str(Path("./exports/OpenBIM_Model.ifc").resolve()))
        self.btn_browse = QPushButton("Browse...")
        self.btn_browse.clicked.connect(self._browse_file)
        lay_dest.addWidget(self.txt_dest, stretch=1)
        lay_dest.addWidget(self.btn_browse)
        main_layout.addWidget(grp_dest)

        # Tab change listener to update default extension
        self.tab_widget.currentChanged.connect(self._on_tab_changed)

        # Progress bar & Status HUD
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(True)
        self.progress_bar.setFixedHeight(18)
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                border: 1px solid #c0c0c0;
                border-radius: 3px;
                text-align: center;
                background-color: #f7f9fa;
            }
            QProgressBar::chunk {
                background-color: #0057a8;
            }
        """)
        main_layout.addWidget(self.progress_bar)

        self.lbl_status = QLabel("Ready to export.")
        self.lbl_status.setStyleSheet("font-size: 11px; color: #4a5568;")
        main_layout.addWidget(self.lbl_status)

        # Bottom Action Buttons
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        self.btn_close = QPushButton("Close")
        self.btn_close.setFixedWidth(90)
        self.btn_close.clicked.connect(self.reject)

        self.btn_export = QPushButton("Export Now")
        self.btn_export.setFixedWidth(110)
        self.btn_export.setStyleSheet("""
            QPushButton {
                background-color: #0057a8;
                color: white;
                font-weight: bold;
                padding: 6px;
                border-radius: 4px;
            }
            QPushButton:hover {
                background-color: #004488;
            }
        """)
        self.btn_export.clicked.connect(self.execute_export)

        btn_layout.addWidget(self.btn_close)
        btn_layout.addWidget(self.btn_export)
        main_layout.addLayout(btn_layout)

    def _on_tab_changed(self, idx: int):
        cur_path = self.txt_dest.text()
        p = Path(cur_path)
        stem = p.stem or "OpenBIM_Model"
        parent = p.parent

        if idx == 0:
            new_path = parent / f"{stem}.ifc"
        elif idx == 1:
            new_path = parent / f"{stem}.stp"
        else:
            new_path = parent / f"{stem}.abs"
        self.txt_dest.setText(str(new_path))

    def _browse_file(self):
        idx = self.tab_widget.currentIndex()
        if idx == 0:
            filt = "IFC Files (*.ifc);;All Files (*.*)"
            def_ext = ".ifc"
        elif idx == 1:
            filt = "STEP / CIS/2 Files (*.stp *.step);;All Files (*.*)"
            def_ext = ".stp"
        else:
            filt = "BVBS Rebar Files (*.abs *.txt);;All Files (*.*)"
            def_ext = ".abs"

        path, _ = QFileDialog.getSaveFileName(self, "Select Export File Destination", self.txt_dest.text(), filt)
        if path:
            if not Path(path).suffix:
                path += def_ext
            self.txt_dest.setText(path)

    def _filter_elements(self) -> List[Any]:
        allow_beam = self.chk_beams.isChecked()
        allow_col = self.chk_cols.isChecked()
        allow_plate = self.chk_plates.isChecked()
        allow_rebar = self.chk_rebar.isChecked()

        filtered = []
        for elem in self.scene_objects:
            etype = ""
            if isinstance(elem, dict):
                etype = str(elem.get("type", "BEAM")).upper()
            else:
                raw_t = getattr(elem, "element_type", None)
                etype = str(raw_t.value if hasattr(raw_t, "value") else raw_t or "BEAM").upper()

            if "BEAM" in etype and not allow_beam:
                continue
            if "COLUMN" in etype and not allow_col:
                continue
            if "PLATE" in etype and not allow_plate:
                continue
            if "REBAR" in etype and not allow_rebar:
                continue
            filtered.append(elem)
        return filtered

    def execute_export(self) -> Optional[str]:
        target_path = self.txt_dest.text().strip()
        if not target_path:
            self.lbl_status.setText("Error: Destination file path is required.")
            return None

        filtered_elements = self._filter_elements()
        idx = self.tab_widget.currentIndex()
        self.progress_bar.setValue(20)
        self.lbl_status.setText("Processing geometric entities...")

        try:
            if idx == 0:  # IFC
                schema_choice = self.combo_ifc_schema.currentText()
                schema = "IFC4" if "IFC4" in schema_choice else "IFC2X3"
                exporter = IfcModelExporter(schema=schema)
                self.progress_bar.setValue(50)
                self.lbl_status.setText(f"Generating {schema} STEP physical entities...")
                res = exporter.export_model(
                    filtered_elements,
                    file_path=target_path,
                    schema=schema,
                    project_name=self.txt_project.text(),
                    site_name=self.txt_site.text(),
                    building_name=self.txt_building.text(),
                    storey_name=self.txt_storey.text(),
                    storey_elevation=self.spn_elevation.value(),
                    include_psets=self.chk_psets.isChecked(),
                    include_udas=self.chk_udas.isChecked()
                )
                fmt_name = schema

            elif idx == 1:  # CIS/2
                exporter = CIS2Exporter()
                self.progress_bar.setValue(50)
                self.lbl_status.setText("Generating CIS/2 STRUCTURAL_FRAME_SCHEMA...")
                res = exporter.export_cis2(
                    filtered_elements,
                    file_path=target_path,
                    model_name=self.txt_cis_model.text(),
                    organization=self.txt_cis_org.text(),
                    author=self.txt_cis_author.text()
                )
                fmt_name = "CIS/2"

            else:  # BVBS
                exporter = RebarBVBSExporter()
                self.progress_bar.setValue(50)
                self.lbl_status.setText("Generating BVBS cutting and bending blocks...")
                res = exporter.export_bvbs(
                    filtered_elements,
                    project_name=self.txt_bvbs_job.text(),
                    file_path=target_path
                )
                fmt_name = "BVBS"

            self.progress_bar.setValue(100)
            self.lbl_status.setText(f"Export completed: {target_path}")
            self.export_completed.emit(target_path, fmt_name)

            if not os.environ.get("PYTEST_CURRENT_TEST"):
                QMessageBox.information(
                    self,
                    "Export Complete",
                    f"Successfully exported {fmt_name} model to:\n{target_path}"
                )
            return target_path

        except Exception as ex:
            self.lbl_status.setText(f"Export Error: {str(ex)}")
            if not os.environ.get("PYTEST_CURRENT_TEST"):
                QMessageBox.critical(self, "Export Error", f"Failed to export model:\n{str(ex)}")
            return None
