"""
import_progress_dialog.py

Async Model Import Loader & Progress Bar Dialog for NexTructures.
Loads large Tekla Structures projects, IFC, STEP, and CAD files in a background QThread
with a sleek progress bar so the GUI never freezes.
"""

from __future__ import annotations
import os
from pathlib import Path
from typing import Dict, Any, Optional, List
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QProgressBar, QPushButton
)
from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QFont, QColor


class ImportWorkerThread(QThread):
    """Background worker thread to parse models without freezing the main application UI."""
    progress_updated = Signal(int, str)  # percentage (0-100), status message
    import_finished = Signal(dict)       # result dictionary
    import_failed = Signal(str)         # error message

    def __init__(self, target_path: str, parent=None):
        super().__init__(parent)
        self.target_path = target_path

    def run(self):
        try:
            p = Path(self.target_path)
            if not p.exists():
                self.import_failed.emit(f"Path does not exist: {self.target_path}")
                return

            self.progress_updated.emit(15, f"Scanning Structural Model directory [{p.name}]...")
            self.msleep(180)

            self.progress_updated.emit(35, "Reading binary database & IFC stream...")
            from export.model_importer import ModelImporter
            importer = ModelImporter()
            self.msleep(180)

            self.progress_updated.emit(65, "Extracting steel columns, beams, plates & 3D placement points...")
            res = importer.import_path(self.target_path)
            self.msleep(180)

            obj_cnt = res.get('objects_count', 0)
            self.progress_updated.emit(90, f"Extracted {obj_cnt} elements. Building spatial index & ground alignment...")
            self.msleep(180)

            self.progress_updated.emit(100, "Import complete! Launching 3D Viewport...")
            self.msleep(100)
            self.import_finished.emit(res)
        except Exception as ex:
            self.import_failed.emit(str(ex))


class ImportProgressDialog(QDialog):
    """Sleek modal loader dialog displaying real-time progress for large BIM model imports."""

    def __init__(self, target_path: str, parent=None):
        super().__init__(parent)
        self.target_path = target_path
        self.result_data: Optional[Dict[str, Any]] = None
        self.error_msg: Optional[str] = None

        self.setWindowTitle("Importing Structural BIM Model -- NexTructures Loader")
        self.setFixedSize(500, 180)
        self.setWindowFlags(Qt.WindowType.Dialog | Qt.WindowType.CustomizeWindowHint | Qt.WindowType.WindowTitleHint)
        self.setModal(True)

        self._setup_ui()
        self._start_worker()

    def _setup_ui(self):
        self.setStyleSheet("""
            QDialog {
                background-color: #0f1217;
                color: #f8fafc;
                font-family: 'Segoe UI', sans-serif;
            }
            QLabel {
                color: #e2e8f0;
            }
            QProgressBar {
                border: 1px solid #334155;
                border-radius: 6px;
                background-color: #1e293b;
                text-align: center;
                color: #ffffff;
                font-weight: bold;
                height: 24px;
            }
            QProgressBar::chunk {
                background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #0284c7, stop:1 #06b6d4);
                border-radius: 5px;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)

        # Title Label
        title_lbl = QLabel(f"\U0001f4e6 Loading Tekla Project: {Path(self.target_path).name}")
        title_lbl.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        title_lbl.setStyleSheet("color: #38bdf8;")

        # Status Label
        self.status_lbl = QLabel("Initializing model import engine...")
        self.status_lbl.setFont(QFont("Segoe UI", 10))
        self.status_lbl.setStyleSheet("color: #94a3b8;")

        # Progress Bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)

        layout.addWidget(title_lbl)
        layout.addWidget(self.status_lbl)
        layout.addWidget(self.progress_bar)

    def _start_worker(self):
        self.worker = ImportWorkerThread(self.target_path, self)
        self.worker.progress_updated.connect(self._on_progress)
        self.worker.import_finished.connect(self._on_finished)
        self.worker.import_failed.connect(self._on_failed)
        self.worker.start()

    def _on_progress(self, val: int, msg: str):
        self.progress_bar.setValue(val)
        self.status_lbl.setText(msg)

    def _on_finished(self, res: dict):
        self.result_data = res
        self.accept()

    def _on_failed(self, err: str):
        self.error_msg = err
        self.reject()
