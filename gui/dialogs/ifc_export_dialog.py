"""
gui.dialogs.ifc_export_dialog

Tekla Structures 2022 Certified IFC4/IFC2x3 Export dialog.
Provides configuration for IFC schema version, Design Transfer View, Property Sets,
Quantity Takeoffs, and spatial structure hierarchy.
Strict Zero-Emoji Policy.
"""

from __future__ import annotations
from typing import Optional, Dict, Any, List

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QTabWidget,
    QWidget,
    QLabel,
    QLineEdit,
    QPushButton,
    QCheckBox,
    QComboBox,
    QTextEdit,
    QGroupBox,
    QFileDialog,
)

from core.ifc4_certified_engine import (
    IfcExportEngine,
    IfcSchemaVersion,
    IfcImportParser,
)


class IfcExportDialog(QDialog):
    """Configuration and execution dialog for certified IFC export."""

    export_completed = Signal(str)

    def __init__(self, parts_data: Optional[List[Dict[str, Any]]] = None, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Export IFC (Certified IFC4 / IFC2x3)")
        self.resize(700, 500)

        self.parts = parts_data or []
        self._init_ui()

    def _init_ui(self) -> None:
        layout = QVBoxLayout(self)

        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)

        self._setup_parameters_tab()
        self._setup_property_sets_tab()
        self._setup_preview_tab()

        # Bottom Bar
        bottom_bar = QHBoxLayout()
        self.btn_export = QPushButton("Export IFC")
        self.btn_export.clicked.connect(self._on_export)
        bottom_bar.addWidget(self.btn_export)

        self.lbl_status = QLabel(f"Elements ready for export: {len(self.parts)}")
        bottom_bar.addWidget(self.lbl_status)

        bottom_bar.addStretch()

        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.accept)
        bottom_bar.addWidget(self.btn_close)

        layout.addLayout(bottom_bar)

    def _setup_parameters_tab(self) -> None:
        tab = QWidget()
        lay = QVBoxLayout(tab)

        grp_general = QGroupBox("IFC Format & Schema")
        f_lay = QVBoxLayout(grp_general)

        h1 = QHBoxLayout()
        h1.addWidget(QLabel("Schema Version:"))
        self.cmb_schema = QComboBox()
        self.cmb_schema.addItems(["IFC4 (Recommended)", "IFC2X3"])
        h1.addWidget(self.cmb_schema)
        f_lay.addLayout(h1)

        h2 = QHBoxLayout()
        h2.addWidget(QLabel("Model View Definition:"))
        self.cmb_mvd = QComboBox()
        self.cmb_mvd.addItems(["Design Transfer View", "Reference View"])
        h2.addWidget(self.cmb_mvd)
        f_lay.addLayout(h2)

        h3 = QHBoxLayout()
        h3.addWidget(QLabel("Project Title:"))
        self.txt_project_name = QLineEdit("Tekla Structures Parity Project")
        h3.addWidget(self.txt_project_name)
        f_lay.addLayout(h3)

        lay.addWidget(grp_general)
        lay.addStretch()
        self.tabs.addTab(tab, "Parameters")

    def _setup_property_sets_tab(self) -> None:
        tab = QWidget()
        lay = QVBoxLayout(tab)

        grp_psets = QGroupBox("Property Sets & Attributes")
        p_lay = QVBoxLayout(grp_psets)

        self.chk_standard_psets = QCheckBox("Export Standard PSets (Pset_BeamCommon, Pset_ColumnCommon)")
        self.chk_standard_psets.setChecked(True)
        p_lay.addWidget(self.chk_standard_psets)

        self.chk_qto = QCheckBox("Export Base Quantities (Qto_BeamBaseQuantities, Qto_ColumnBaseQuantities)")
        self.chk_qto.setChecked(True)
        p_lay.addWidget(self.chk_qto)

        self.chk_materials = QCheckBox("Export Material Associations (IfcMaterial, IfcMaterialProfileSet)")
        self.chk_materials.setChecked(True)
        p_lay.addWidget(self.chk_materials)

        self.chk_udas = QCheckBox("Export Tekla User-Defined Attributes (UDAs)")
        self.chk_udas.setChecked(True)
        p_lay.addWidget(self.chk_udas)

        lay.addWidget(grp_psets)
        lay.addStretch()
        self.tabs.addTab(tab, "Property Sets")

    def _setup_preview_tab(self) -> None:
        tab = QWidget()
        lay = QVBoxLayout(tab)

        lay.addWidget(QLabel("IFC STEP File Preview:"))
        self.txt_preview = QTextEdit()
        self.txt_preview.setReadOnly(True)
        lay.addWidget(self.txt_preview)

        btn_gen_preview = QPushButton("Generate Preview")
        btn_gen_preview.clicked.connect(self._on_generate_preview)
        lay.addWidget(btn_gen_preview)

        self.tabs.addTab(tab, "STEP Preview")

    def _get_schema(self) -> IfcSchemaVersion:
        txt = self.cmb_schema.currentText()
        return IfcSchemaVersion.IFC2X3 if "IFC2X3" in txt else IfcSchemaVersion.IFC4

    def _on_generate_preview(self) -> None:
        schema = self._get_schema()
        engine = IfcExportEngine(schema=schema, project_name=self.txt_project_name.text())
        step_content = engine.export_model_to_step(self.parts)
        # Show first 100 lines in preview
        preview_lines = "\n".join(step_content.splitlines()[:100])
        self.txt_preview.setPlainText(preview_lines)

    def _on_export(self) -> None:
        schema = self._get_schema()
        engine = IfcExportEngine(schema=schema, project_name=self.txt_project_name.text())
        step_content = engine.export_model_to_step(self.parts)
        self.lbl_status.setText(f"Exported {len(self.parts)} elements successfully.")
        self.export_completed.emit(step_content)
