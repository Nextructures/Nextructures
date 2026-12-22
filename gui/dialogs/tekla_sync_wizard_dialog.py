"""
tekla_sync_wizard_dialog.py

Tekla Structures 2022 2-Way Sync & Roundtrip Interoperability Wizard Dialog for NexTructures.
Provides 1-click Import, Detailing Edit, Model Diff Compare, and Export back to Tekla (.db1 / .cs script).
"""

from __future__ import annotations
from core.paths import ws_path
import os
from pathlib import Path
from typing import Dict, Any, List, Optional

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QTabWidget, QLabel, QPushButton,
    QLineEdit, QFileDialog, QListWidget, QListWidgetItem, QGroupBox,
    QTextEdit, QMessageBox, QProgressBar, QCheckBox
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont, QColor

from export.model_importer import ModelImporter
from export.tekla_native_exporter import TeklaNativeExporter
from core.uel_macro_parser import TeklaUELMacroParser


class TeklaSyncWizardDialog(QDialog):
    """
    2-Way Sync Wizard Dialog between NexTructures and Tekla Structures (2016-2025).
    """
    model_synced = Signal(dict)

    def __init__(self, scene_objects: Optional[List[Dict[str, Any]]] = None, parent=None):
        super().__init__(parent)
        self.scene_objects = scene_objects or []
        self.exporter = TeklaNativeExporter()
        self.uel_parser = TeklaUELMacroParser()
        self.importer = ModelImporter()

        self.setWindowTitle("External CAD 2-Way Sync & Interoperability Hub")
        self.resize(700, 520)
        self._setup_ui()

    def _setup_ui(self):
        self.setStyleSheet("""
            QDialog {
                background-color: #0f1217;
                color: #f8fafc;
                font-family: 'Segoe UI', sans-serif;
            }
            QTabWidget::pane {
                border: 1px solid #334155;
                background-color: #181d26;
                border-radius: 8px;
            }
            QTabBar::tab {
                background-color: #1e293b;
                color: #94a3b8;
                padding: 10px 20px;
                font-weight: 600;
                border-top-left-radius: 6px;
                border-top-right-radius: 6px;
                margin-right: 4px;
            }
            QTabBar::tab:selected {
                background-color: #0284c7;
                color: #ffffff;
            }
            QGroupBox {
                border: 1px solid #334155;
                border-radius: 8px;
                margin-top: 12px;
                padding-top: 14px;
                font-weight: bold;
                color: #e2e8f0;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 4px;
            }
            QLineEdit, QTextEdit {
                background-color: #0f1217;
                border: 1px solid #334155;
                border-radius: 6px;
                padding: 8px 12px;
                color: #f8fafc;
                font-family: 'Consolas', monospace;
            }
            QPushButton {
                background-color: #1e293b;
                border: 1px solid #334155;
                border-radius: 6px;
                padding: 8px 16px;
                color: #f8fafc;
                font-weight: 600;
            }
            QPushButton:hover {
                background-color: #334155;
                border-color: #0284c7;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(14)

        tabs = QTabWidget()

        # Tab 1: Export to Industry CAD (.db1 & C# Script)
        tab_export = QWidget()
        ex_layout = QVBoxLayout(tab_export)
        ex_layout.setSpacing(12)

        info_lbl = QLabel(f"\U0001f4e6 Active Model Contains {len(self.scene_objects)} Structural Objects")
        info_lbl.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        info_lbl.setStyleSheet("color: #38bdf8;")

        grp_cs = QGroupBox("1. Export Executable C# Macro Script (.cs)")
        cs_layout = QVBoxLayout(grp_cs)
        self.cs_path_edit = QLineEdit(str(ws_path(r"OpenBIM/demo_output/NexTructures_Detailing_Macro.cs")))
        btn_browse_cs = QPushButton("Browse...")
        btn_browse_cs.clicked.connect(self._browse_cs)
        
        cs_h = QHBoxLayout()
        cs_h.addWidget(self.cs_path_edit)
        cs_h.addWidget(btn_browse_cs)
        
        btn_gen_cs = QPushButton("[ACCEL] Generate C# Detailing Macro Script")
        btn_gen_cs.clicked.connect(self._export_cs_script)
        cs_layout.addLayout(cs_h)
        cs_layout.addWidget(btn_gen_cs)

        grp_db1 = QGroupBox("2. Export Industry Detailing Model Folder Bundle (.db1 / .xml)")
        db1_layout = QVBoxLayout(grp_db1)
        self.folder_path_edit = QLineEdit(str(ws_path(r"OpenBIM/demo_output/NexTructures_Detailing_Project")))
        btn_browse_f = QPushButton("Browse...")
        btn_browse_f.clicked.connect(self._browse_folder)

        f_h = QHBoxLayout()
        f_h.addWidget(self.folder_path_edit)
        f_h.addWidget(btn_browse_f)

        btn_gen_db1 = QPushButton("[BIM] Export Industry Detailing Model Folder Bundle")
        btn_gen_db1.clicked.connect(self._export_tekla_folder)
        db1_layout.addLayout(f_h)
        db1_layout.addWidget(btn_gen_db1)

        ex_layout.addWidget(info_lbl)
        ex_layout.addWidget(grp_cs)
        ex_layout.addWidget(grp_db1)
        ex_layout.addStretch()

        # Tab 2: Custom Component .uel Macro Engine
        tab_uel = QWidget()
        uel_layout = QVBoxLayout(tab_uel)
        uel_layout.setSpacing(12)

        lbl_uel_title = QLabel("\U0001f9e9 Apply Custom Component (.uel) Macros")
        lbl_uel_title.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        lbl_uel_title.setStyleSheet("color: #38bdf8;")

        self.uel_path_edit = QLineEdit(str(ws_path(r"ModelsFromEngineers/PAR113(890-PAR-113)/2451_GratingTread.uel")))
        btn_browse_uel = QPushButton("Select .uel File...")
        btn_browse_uel.clicked.connect(self._browse_uel)

        uel_h = QHBoxLayout()
        uel_h.addWidget(self.uel_path_edit)
        uel_h.addWidget(btn_browse_uel)

        btn_parse_uel = QPushButton("[SEARCH] Parse & Apply Custom Component Macro")
        btn_parse_uel.clicked.connect(self._parse_and_apply_uel)

        self.uel_log = QTextEdit()
        self.uel_log.setReadOnly(True)

        uel_layout.addWidget(lbl_uel_title)
        uel_layout.addLayout(uel_h)
        uel_layout.addWidget(btn_parse_uel)
        uel_layout.addWidget(self.uel_log)

        tabs.addTab(tab_export, "Industry CAD Exporter")
        tabs.addTab(tab_uel, "Custom .uel Macro Engine")

        layout.addWidget(tabs)

    def _browse_cs(self):
        f, _ = QFileDialog.getSaveFileName(self, "Save C# Macro Script", self.cs_path_edit.text(), "C# Files (*.cs)")
        if f:
            self.cs_path_edit.setText(f)

    def _browse_folder(self):
        d = QFileDialog.getExistingDirectory(self, "Select Export Directory", self.folder_path_edit.text())
        if d:
            self.folder_path_edit.setText(d)

    def _browse_uel(self):
        f, _ = QFileDialog.getOpenFileName(self, "Select Custom Component Macro File", "", "Custom Components (*.uel)")
        if f:
            self.uel_path_edit.setText(f)

    def _export_cs_script(self):
        target = self.cs_path_edit.text().strip()
        if not target:
            return
        try:
            res_path = self.exporter.export_to_csharp_script(self.scene_objects, target)
            QMessageBox.information(self, "Export Successful", f"Successfully generated Tekla Open API C# Macro script:\n{res_path}\n\nRun this script in Tekla Structures (Tools -> Macros -> Run) to recreate all members natively!")
        except Exception as ex:
            QMessageBox.critical(self, "Export Failed", f"Failed to export C# macro script:\n{ex}")

    def _export_tekla_folder(self):
        target = self.folder_path_edit.text().strip()
        if not target:
            return
        try:
            res_path = self.exporter.export_to_tekla_folder(self.scene_objects, target)
            QMessageBox.information(self, "Export Successful", f"Successfully exported native Tekla Model Folder bundle:\n{res_path}\n\nOpen this project directory natively in Tekla Structures 2022!")
        except Exception as ex:
            QMessageBox.critical(self, "Export Failed", f"Failed to export Tekla folder bundle:\n{ex}")

    def _parse_and_apply_uel(self):
        target = self.uel_path_edit.text().strip()
        if not target or not Path(target).exists():
            QMessageBox.warning(self, "File Not Found", f"Specified .uel file does not exist: {target}")
            return
        try:
            res = self.uel_parser.parse_uel_file(target)
            self.uel_log.append(f"> Parsed Tekla Custom Component: [{res['component_name']}]")
            self.uel_log.append(f"> Classification: {res['macro_type']}")
            self.uel_log.append(f"> Parameters Count: {res['parameters_count']}")
            for p in res['parameters'][:5]:
                self.uel_log.append(f"  - {p['label']} ({p['param_id']}): {p['type']}")

            # Apply to first selected or default member
            if self.scene_objects:
                target_obj = self.scene_objects[0]
                subs = self.uel_parser.apply_macro_to_member(res, target_obj)
                self.scene_objects.extend(subs)
                self.uel_log.append(f"> SUCCESS: Applied component [{res['component_name']}] generating {len(subs)} sub-elements onto member [{target_obj.get('name')}]!")
                QMessageBox.information(self, "Macro Applied", f"Successfully applied Tekla Custom Component [{res['component_name']}] onto {target_obj.get('name')}!")
        except Exception as ex:
            self.uel_log.append(f"> ERROR: {ex}")
            QMessageBox.critical(self, "Macro Execution Failed", f"Failed to parse or apply .uel macro:\n{ex}")
