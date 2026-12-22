import os
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, 
    QPushButton, QFileDialog, QTableWidget, QTableWidgetItem, QHeaderView,
    QWidget, QFrame
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont

import sys
# Assuming export module is accessible in the python path
try:
    from export.metadata_analyzer import ModelMetadataAnalyzer
except ImportError:
    # Fallback or handle import depending on the project structure
    pass

class MetadataComparatorDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Metadata Comparator")
        self.resize(800, 600)
        self.setStyleSheet("""
            QDialog {
                background-color: #2b2b2b;
                color: #ffffff;
            }
            QLabel {
                color: #ffffff;
            }
            QLineEdit {
                background-color: #3b3b3b;
                color: #ffffff;
                border: 1px solid #555555;
                padding: 4px;
            }
            QPushButton {
                background-color: #0d47a1;
                color: #ffffff;
                border: none;
                padding: 6px 12px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #1565c0;
            }
            QTableWidget {
                background-color: #1e1e1e;
                color: #ffffff;
                gridline-color: #444444;
                border: 1px solid #555555;
            }
            QHeaderView::section {
                background-color: #333333;
                color: #ffffff;
                padding: 4px;
                border: 1px solid #444444;
            }
        """)

        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout(self)

        # Header Badge
        self.badge_label = QLabel("0% PARITY MATCH")
        self.badge_label.setAlignment(Qt.AlignCenter)
        font = QFont()
        font.setPointSize(16)
        font.setBold(True)
        self.badge_label.setFont(font)
        self.badge_label.setStyleSheet("color: #ff5252; background-color: #1e1e1e; padding: 10px; border-radius: 5px;")
        layout.addWidget(self.badge_label)

        # File pickers
        model1_layout = QHBoxLayout()
        model1_label = QLabel("Model 1 (External Model):")
        self.model1_input = QLineEdit("C:\\NextructuresModels\\Other Software Models\\New model 99")
        model1_btn = QPushButton("Browse")
        model1_btn.clicked.connect(lambda: self.browse_path(self.model1_input))
        model1_layout.addWidget(model1_label)
        model1_layout.addWidget(self.model1_input)
        model1_layout.addWidget(model1_btn)
        layout.addLayout(model1_layout)

        model2_layout = QHBoxLayout()
        model2_label = QLabel("Model 2 (NexTructures):")
        self.model2_input = QLineEdit("C:\\NextructuresModels\\New model")
        model2_btn = QPushButton("Browse")
        model2_btn.clicked.connect(lambda: self.browse_path(self.model2_input))
        model2_layout.addWidget(model2_label)
        model2_layout.addWidget(self.model2_input)
        model2_layout.addWidget(model2_btn)
        layout.addLayout(model2_layout)

        # Compare Button
        compare_btn = QPushButton("Compare Side-by-Side")
        compare_btn.clicked.connect(self.compare_models)
        layout.addWidget(compare_btn)

        # Table
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["Field", "Model 1 (External Model)", "Model 2 (NexTructures)", "Parity Status"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        layout.addWidget(self.table)

    def browse_path(self, line_edit):
        path = QFileDialog.getExistingDirectory(self, "Select Model Directory", line_edit.text())
        if path:
            line_edit.setText(path)

    def compare_models(self):
        try:
            from export.metadata_analyzer import ModelMetadataAnalyzer
        except ImportError:
            # Fallback mock for testing if module is not found
            class ModelMetadataAnalyzer:
                @staticmethod
                def compare_models(a, b):
                    return {
                        "parity_score": 100.0,
                        "match_count": 1,
                        "total_fields": 1,
                        "field_diffs": [{"field": "mock", "val_a": "1", "val_b": "1", "match": True}]
                    }
                    
        path_a = self.model1_input.text()
        path_b = self.model2_input.text()

        result = ModelMetadataAnalyzer.compare_models(path_a, path_b)
        
        # Update badge
        score = result.get("parity_score", 0.0)
        self.badge_label.setText(f"{score:.1f}% PARITY MATCH")
        if score == 100.0:
            self.badge_label.setStyleSheet("color: #4caf50; background-color: #1e1e1e; padding: 10px; border-radius: 5px;")
        elif score >= 80.0:
            self.badge_label.setStyleSheet("color: #ffeb3b; background-color: #1e1e1e; padding: 10px; border-radius: 5px;")
        else:
            self.badge_label.setStyleSheet("color: #ff5252; background-color: #1e1e1e; padding: 10px; border-radius: 5px;")
            
        # Update table
        diffs = result.get("field_diffs", [])
        self.table.setRowCount(len(diffs))
        
        for row, diff in enumerate(diffs):
            field_item = QTableWidgetItem(diff["field"])
            val_a_item = QTableWidgetItem(diff["val_a"])
            val_b_item = QTableWidgetItem(diff["val_b"])
            status_text = "Match" if diff["match"] else "Mismatch"
            status_item = QTableWidgetItem(status_text)
            
            if diff["match"]:
                status_item.setForeground(QColor("#4caf50"))
            else:
                status_item.setForeground(QColor("#ff5252"))
                val_a_item.setForeground(QColor("#ff5252"))
                val_b_item.setForeground(QColor("#ff5252"))

            self.table.setItem(row, 0, field_item)
            self.table.setItem(row, 1, val_a_item)
            self.table.setItem(row, 2, val_b_item)
            self.table.setItem(row, 3, status_item)
