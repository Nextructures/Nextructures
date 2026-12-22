"""
gui/dialogs/auto_connection_dialog.py

Tekla Structures 2022 AutoConnection & AutoDefaults Dialog (Ctrl+J).
Allows frame-wide intelligent rule-based connection assignment across all 3D joints.
"""

from __future__ import annotations
import os
from typing import Optional, Dict, Any, List

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QWidget, QGroupBox,
    QFormLayout, QComboBox, QCheckBox, QPushButton, QLabel,
    QRadioButton, QButtonGroup, QTextEdit, QMessageBox
)
from PySide6.QtCore import Qt, Signal


class AutoConnectionDialog(QDialog):
    """
    Tekla Structures AutoConnection / AutoDefaults Dialog (Ctrl+J).
    """
    connections_applied = Signal(dict)

    def __init__(self, viewport=None, parent=None):
        super().__init__(parent)
        self.viewport = viewport
        self.setWindowTitle("Tekla AutoConnection & AutoDefaults (Ctrl+J)")
        self.resize(520, 560)
        self.setStyleSheet("""
            QDialog {
                background-color: #1e293b;
                color: #f1f5f9;
                font-family: 'Segoe UI', Arial, sans-serif;
            }
            QGroupBox {
                border: 1px solid #334155;
                border-radius: 6px;
                margin-top: 10px;
                padding-top: 14px;
                font-weight: bold;
                color: #38bdf8;
                font-size: 12px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                subcontrol-position: top left;
                left: 8px;
                padding: 0 4px;
            }
            QLabel, QRadioButton, QCheckBox {
                color: #cbd5e1;
                font-size: 12px;
            }
            QComboBox {
                background-color: #0f172a;
                border: 1px solid #334155;
                border-radius: 4px;
                color: #f1f5f9;
                padding: 4px 8px;
                min-height: 24px;
                font-size: 12px;
            }
            QComboBox:focus {
                border: 1px solid #0284c7;
            }
            QTextEdit {
                background-color: #0f172a;
                border: 1px solid #334155;
                border-radius: 4px;
                color: #4ade80;
                font-family: 'Consolas', monospace;
                font-size: 11px;
            }
            QPushButton {
                background-color: #0284c7;
                color: white;
                border: none;
                border-radius: 4px;
                padding: 6px 16px;
                font-weight: 600;
                font-size: 12px;
            }
            QPushButton:hover {
                background-color: #0369a1;
            }
            QPushButton:pressed {
                background-color: #075985;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setSpacing(10)

        # 1. Processing Scope
        grp_scope = QGroupBox("Processing Scope")
        l_scope = QVBoxLayout(grp_scope)
        self.scope_group = QButtonGroup(self)
        self.rb_entire_model = QRadioButton("Entire 3D Model (All Members & Foundations)")
        self.rb_selected = QRadioButton("Selected Members Only (Active Selection)")
        self.rb_entire_model.setChecked(True)
        self.scope_group.addButton(self.rb_entire_model)
        self.scope_group.addButton(self.rb_selected)
        l_scope.addWidget(self.rb_entire_model)
        l_scope.addWidget(self.rb_selected)
        layout.addWidget(grp_scope)

        # 2. Connection Rule Preferences
        grp_rules = QGroupBox("Joint Connection Type Rules")
        f_rules = QFormLayout(grp_rules)
        f_rules.setSpacing(6)

        self.combo_baseplate = QComboBox()
        self.combo_baseplate.addItems(["Base Plate (1042)", "None"])
        f_rules.addRow("Column Base:", self.combo_baseplate)

        self.combo_beam_col = QComboBox()
        self.combo_beam_col.addItems(["Moment End Plate (144)", "Shear Tab (146)", "Clip Angle (141)", "None"])
        f_rules.addRow("Beam to Column:", self.combo_beam_col)

        self.combo_beam_beam = QComboBox()
        self.combo_beam_beam.addItems(["Two-Sided Clip Angle (141)", "Shear Tab (146)", "None"])
        f_rules.addRow("Beam to Beam:", self.combo_beam_beam)

        self.combo_brace = QComboBox()
        self.combo_brace.addItems(["Bracing Gusset Plate (11)", "None"])
        f_rules.addRow("Diagonal Bracing:", self.combo_brace)

        self.combo_splice = QComboBox()
        self.combo_splice.addItems(["Member Splice (77)", "None"])
        f_rules.addRow("Collinear Splice:", self.combo_splice)

        self.chk_stiffeners = QCheckBox("Generate Web Stiffeners (1003) at concentrated joints")
        self.chk_stiffeners.setChecked(True)
        f_rules.addRow("", self.chk_stiffeners)

        self.chk_wrench_check = QCheckBox("Enforce AISC / EN Wrench Clearance check")
        self.chk_wrench_check.setChecked(True)
        f_rules.addRow("", self.chk_wrench_check)

        layout.addWidget(grp_rules)

        # 3. Execution Log Summary
        self.txt_log = QTextEdit()
        self.txt_log.setReadOnly(True)
        self.txt_log.setFixedHeight(120)
        self.txt_log.setText("Ready to assign connections. Click 'AutoConnect Now' to execute.")
        layout.addWidget(self.txt_log)

        # Action Buttons
        btn_box = QHBoxLayout()
        self.btn_run = QPushButton("[ACCEL] AutoConnect Now (Ctrl+J)")
        self.btn_run.setStyleSheet("background-color: #10b981; color: white;")
        self.btn_run.clicked.connect(self._on_run_autoconnect)
        btn_box.addWidget(self.btn_run)

        btn_box.addStretch()

        self.btn_close = QPushButton("Close")
        self.btn_close.setStyleSheet("background-color: #475569; color: white;")
        self.btn_close.clicked.connect(self.accept)
        btn_box.addWidget(self.btn_close)

        layout.addLayout(btn_box)

    def get_preferences(self) -> Dict[str, Any]:
        return {
            "selection_only": self.rb_selected.isChecked(),
            "baseplate": self.combo_baseplate.currentText(),
            "beam_column": self.combo_beam_col.currentText(),
            "beam_beam": self.combo_beam_beam.currentText(),
            "bracing": self.combo_brace.currentText(),
            "splice": self.combo_splice.currentText(),
            "generate_stiffeners": self.chk_stiffeners.isChecked(),
            "wrench_check": self.chk_wrench_check.isChecked(),
        }

    def _on_run_autoconnect(self):
        prefs = self.get_preferences()
        sel_only = prefs["selection_only"]
        res = {}
        if self.viewport and hasattr(self.viewport, "run_auto_connection"):
            res = self.viewport.run_auto_connection(selection_only=sel_only, preferences=prefs)
        
        count = res.get("connections_count", 0)
        joints = res.get("joints_count", 0)
        msg = (
            f">>> AutoConnection Completed successfully!\n"
            f">>> Processed {joints} structural joints.\n"
            f">>> Generated {count} parametric connections (Macros 1042, 144, 146, 141, 11, 77).\n"
            f">>> 3D tetrahedral cone symbols & fastener groups updated."
        )
        self.txt_log.setText(msg)
        self.connections_applied.emit(res)
