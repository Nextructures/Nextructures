"""gui/dialogs/analysis_model_dialog.py
Tekla Structures 2022 Structural Analysis Model Properties Dialog.
Strictly adheres to Zero-Emoji Policy.
"""

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QTabWidget, QWidget,
    QLabel, QLineEdit, QComboBox, QCheckBox, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView, QRadioButton,
    QButtonGroup, QFormLayout, QGroupBox
)
from typing import Dict, Any, Optional, List

from core.analysis_model_engine import AnalysisModelEngine, analysis_model_engine
from core.load_combination_engine import LoadCombination, load_combination_engine
from core.fea_solver_engine import FeaSolverEngine, MemberAnalysisResult, fea_solver_engine

class AnalysisModelDialog(QDialog):
    """Tekla Structures 2022 Analysis Model Properties & Results Dialog."""

    def __init__(
        self,
        parent=None,
        model_name: str = "Standard Analysis Model",
        results: Optional[Dict[int, MemberAnalysisResult]] = None,
        combinations: Optional[List[LoadCombination]] = None
    ):
        super().__init__(parent)
        self.setWindowTitle("Tekla Structures - Analysis Model Properties")
        self.resize(750, 480)
        self.model_name = model_name
        self.results = results or {}
        self.combinations = combinations or []
        self._init_ui()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)

        self.tab_widget = QTabWidget()
        main_layout.addWidget(self.tab_widget)

        # Tab 1: Analysis Model Settings
        sett_tab = QWidget()
        sett_layout = QFormLayout(sett_tab)
        
        self.edit_name = QLineEdit(self.model_name)
        self.combo_engine = QComboBox()
        self.combo_engine.addItems(["Tekla Structural Analysis", "STAAD.Pro Bridge", "SAP2000 Bridge", "Robot Structural Analysis"])
        self.combo_method = QComboBox()
        self.combo_method.addItems(["1st Order Linear Elastic", "2nd Order P-Delta", "Nonlinear Inelastic"])
        self.edit_iter = QLineEdit("20")
        self.chk_imperfections = QCheckBox("Include Member Imperfections")
        self.chk_imperfections.setChecked(True)
        
        sett_layout.addRow("Analysis Model Name:", self.edit_name)
        sett_layout.addRow("Analysis Engine:", self.combo_engine)
        sett_layout.addRow("Analysis Method:", self.combo_method)
        sett_layout.addRow("Max Iterations:", self.edit_iter)
        sett_layout.addRow(self.chk_imperfections)
        self.tab_widget.addTab(sett_tab, "Model Settings")

        # Tab 2: Load Combinations
        combo_tab = QWidget()
        combo_layout = QVBoxLayout(combo_tab)
        self.table_combos = QTableWidget(0, 4)
        self.table_combos.setHorizontalHeaderLabels(["ID", "Name", "Type", "Formula"])
        self.table_combos.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        combo_layout.addWidget(self.table_combos)
        self.tab_widget.addTab(combo_tab, "Load Combinations")
        self._populate_combinations()

        # Tab 3: Member Results
        res_tab = QWidget()
        res_layout = QVBoxLayout(res_tab)
        self.table_results = QTableWidget(0, 5)
        self.table_results.setHorizontalHeaderLabels(["Bar ID", "Max My [kNm]", "Max Vz [kN]", "Max Axial [kN]", "Max Deflection [mm]"])
        self.table_results.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        res_layout.addWidget(self.table_results)
        self.tab_widget.addTab(res_tab, "Member Results")
        self._populate_results()

        # Tab 4: Diagram Display Options
        diag_tab = QWidget()
        diag_layout = QVBoxLayout(diag_tab)
        grp_diag = QGroupBox("Diagram Visualization")
        grp_layout = QVBoxLayout(grp_diag)
        
        self.radio_none = QRadioButton("None")
        self.radio_moment = QRadioButton("Bending Moment (My)")
        self.radio_shear = QRadioButton("Shear Force (Vz)")
        self.radio_axial = QRadioButton("Axial Force (N)")
        self.radio_moment.setChecked(True)
        
        grp_layout.addWidget(self.radio_none)
        grp_layout.addWidget(self.radio_moment)
        grp_layout.addWidget(self.radio_shear)
        grp_layout.addWidget(self.radio_axial)
        diag_layout.addWidget(grp_diag)
        diag_layout.addStretch()
        self.tab_widget.addTab(diag_tab, "Diagram Display")

        # Bottom Buttons
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        
        self.btn_run_analysis = QPushButton("Run Analysis")
        self.btn_apply = QPushButton("Apply")
        self.btn_ok = QPushButton("OK")
        self.btn_cancel = QPushButton("Cancel")
        
        self.btn_ok.clicked.connect(self.accept)
        self.btn_cancel.clicked.connect(self.reject)
        
        btn_layout.addWidget(self.btn_run_analysis)
        btn_layout.addWidget(self.btn_apply)
        btn_layout.addWidget(self.btn_ok)
        btn_layout.addWidget(self.btn_cancel)
        main_layout.addLayout(btn_layout)

    def _populate_combinations(self):
        self.table_combos.setRowCount(len(self.combinations))
        for row, c in enumerate(self.combinations):
            self.table_combos.setItem(row, 0, QTableWidgetItem(str(c.combo_id)))
            self.table_combos.setItem(row, 1, QTableWidgetItem(c.name))
            self.table_combos.setItem(row, 2, QTableWidgetItem(c.combo_type))
            self.table_combos.setItem(row, 3, QTableWidgetItem(c.get_formula_string()))

    def _populate_results(self):
        self.table_results.setRowCount(len(self.results))
        for row, (bid, r) in enumerate(self.results.items()):
            self.table_results.setItem(row, 0, QTableWidgetItem(str(bid)))
            self.table_results.setItem(row, 1, QTableWidgetItem(f"{r.max_moment_my:.2f}"))
            self.table_results.setItem(row, 2, QTableWidgetItem(f"{r.max_shear_vz:.2f}"))
            self.table_results.setItem(row, 3, QTableWidgetItem(f"{r.max_axial_n:.2f}"))
            self.table_results.setItem(row, 4, QTableWidgetItem(f"{r.max_deflection_mm:.2f}"))
