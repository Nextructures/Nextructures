import time
import random
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QTabWidget, QWidget, QLabel, 
    QComboBox, QPushButton, QProgressBar, QTableWidget, QTableWidgetItem, 
    QHeaderView, QAbstractItemView
)
from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QColor, QBrush

class AnalysisDialog(QDialog):
    analysis_completed = Signal(dict)  # emits results dict

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Structural Analysis & Design")
        self.resize(800, 600)
        self.setStyleSheet("""
            QDialog { background-color: #0f172a; color: #f8fafc; }
            QLabel { color: #f8fafc; font-weight: bold; }
            QTabWidget::pane { border: 1px solid #334155; border-radius: 4px; }
            QTabBar::tab { background: #1e293b; color: #94a3b8; padding: 10px 20px; border-top-left-radius: 4px; border-top-right-radius: 4px; }
            QTabBar::tab:selected { background: #334155; color: #f8fafc; }
            QComboBox { background: #1e293b; color: #f8fafc; border: 1px solid #334155; border-radius: 4px; padding: 5px; }
            QPushButton { background: #0284c7; color: white; border-radius: 4px; padding: 10px; font-weight: bold; }
            QPushButton:hover { background: #0369a1; }
            QProgressBar { border: 1px solid #334155; border-radius: 4px; text-align: center; color: white; }
            QProgressBar::chunk { background-color: #22c55e; width: 10px; margin: 0.5px; }
            QTableWidget { background-color: #1e293b; color: #f8fafc; gridline-color: #334155; border: 1px solid #334155; }
            QHeaderView::section { background-color: #334155; color: #f8fafc; padding: 5px; border: 1px solid #1e293b; }
        """)

        layout = QVBoxLayout(self)
        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)

        self._setup_tab_loads()
        self._setup_tab_solver()
        self._setup_tab_results()

        close_btn = QPushButton("Close")
        close_btn.setStyleSheet("background: #475569; hover { background: #334155; }")
        close_btn.clicked.connect(self.accept)
        layout.addWidget(close_btn)
        
        self.dummy_results = {}

    def _setup_tab_loads(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        layout.addWidget(QLabel("Dead Load Pattern:"))
        cb_dead = QComboBox()
        cb_dead.addItems(["Self Weight + Superimposed (1.2D)", "Self Weight Only (1.0D)", "None"])
        layout.addWidget(cb_dead)

        layout.addWidget(QLabel("Live Load Pattern:"))
        cb_live = QComboBox()
        cb_live.addItems(["Office Floor (2.4 kPa)", "Roof Live (1.0 kPa)", "None"])
        layout.addWidget(cb_live)

        layout.addWidget(QLabel("Wind Load Pattern:"))
        cb_wind = QComboBox()
        cb_wind.addItems(["ASCE 7-16 (Basic 45 m/s)", "ASCE 7-16 (Basic 50 m/s)", "None"])
        layout.addWidget(cb_wind)

        layout.addWidget(QLabel("AISC LRFD Design Combinations:"))
        cb_combo = QComboBox()
        cb_combo.addItems([
            "Combo 1: 1.4D",
            "Combo 2: 1.2D + 1.6L + 0.5Lr",
            "Combo 3: 1.2D + 1.6W + 1.0L + 0.5Lr",
            "Envelope All LRFD"
        ])
        layout.addWidget(cb_combo)
        
        layout.addStretch()
        self.tabs.addTab(tab, "Load Cases & Combinations")

    def _setup_tab_solver(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        self.btn_run = QPushButton("Run 3D Frame Analysis")
        self.btn_run.clicked.connect(self.run_analysis)
        layout.addWidget(self.btn_run)

        self.progress = QProgressBar()
        self.progress.setValue(0)
        layout.addWidget(self.progress)
        
        self.lbl_status = QLabel("Ready.")
        layout.addWidget(self.lbl_status)
        
        layout.addStretch()
        self.tabs.addTab(tab, "FEA Solver Execution")

    def _setup_tab_results(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(["Member ID", "Profile", "Axial N [kN]", "Moment M [kNm]", "Unity Ratio", "Status"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        layout.addWidget(self.table)
        
        self.tabs.addTab(tab, "Member Design Results")

    def run_analysis(self):
        self.btn_run.setEnabled(False)
        self.progress.setValue(0)
        self.lbl_status.setText("Meshing geometry and generating stiffness matrix...")
        
        self.timer = QTimer(self)
        self.step = 0
        self.timer.timeout.connect(self._analysis_step)
        self.timer.start(50)

    def _analysis_step(self):
        self.step += 2
        self.progress.setValue(self.step)
        if self.step == 30:
            self.lbl_status.setText("Solving linear equations...")
        elif self.step == 70:
            self.lbl_status.setText("Performing AISC member capacity checks...")
        elif self.step >= 100:
            self.timer.stop()
            self.lbl_status.setText("Analysis Complete.")
            self.btn_run.setEnabled(True)
            self._generate_results()

    def _generate_results(self):
        self.dummy_results = {}
        for i in range(1, 15):
            ur = random.uniform(0.5, 1.2)
            axial = random.uniform(50, 500)
            moment = random.uniform(10, 150)
            self.dummy_results[i] = {
                "profile": "W14X82" if i <= 6 else "HEA300",
                "axial": axial,
                "moment": moment,
                "unity_ratio": ur
            }
            
        self._populate_table()
        self.tabs.setCurrentIndex(2)
        self.analysis_completed.emit(self.dummy_results)

    def _populate_table(self):
        self.table.setRowCount(0)
        for mem_id, data in self.dummy_results.items():
            row = self.table.rowCount()
            self.table.insertRow(row)
            
            self.table.setItem(row, 0, QTableWidgetItem(f"Mem-{mem_id}"))
            self.table.setItem(row, 1, QTableWidgetItem(data["profile"]))
            self.table.setItem(row, 2, QTableWidgetItem(f"{data['axial']:.1f}"))
            self.table.setItem(row, 3, QTableWidgetItem(f"{data['moment']:.1f}"))
            self.table.setItem(row, 4, QTableWidgetItem(f"{data['unity_ratio']:.2f}"))
            
            status_item = QTableWidgetItem()
            status_item.setTextAlignment(Qt.AlignCenter)
            if data['unity_ratio'] <= 1.0:
                status_item.setText("PASS")
                status_item.setBackground(QBrush(QColor("#22c55e"))) # Green
                status_item.setForeground(QBrush(QColor("white")))
            else:
                status_item.setText("FAIL")
                status_item.setBackground(QBrush(QColor("#ef4444"))) # Red
                status_item.setForeground(QBrush(QColor("white")))
            self.table.setItem(row, 5, status_item)
