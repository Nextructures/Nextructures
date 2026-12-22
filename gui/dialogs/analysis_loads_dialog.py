"""
gui/dialogs/analysis_loads_dialog.py

Interactive Structural Analysis & Load Modeling Manager Dialog for NexTructures OpenBIM.
Provides comprehensive CAD management for:
1. Structural Load Cases & Applied Loads (Point, Line, Area, Wind & Seismic Generators)
2. Automated Load Combination Generation (AISC 360 LRFD / ASD and Eurocode 0)
3. Analytical Wireframe Model, 6-DOF Boundary Supports, and Member End Releases
4. Multi-package FEA Export (STAAD.Pro .std, Autodesk Robot .str, CSI ETABS .e2k)
5. Built-in Static Frame Solver, AISC/EC3 Utilization Ratios & 3D Viewport Heat-Map Shader

Strict zero-emoji compliance across all CAD controls, tabs, tables, buttons, and HUD labels.
"""

from __future__ import annotations
import os
from pathlib import Path
from typing import List, Dict, Any, Optional

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton,
    QTabWidget, QWidget, QGroupBox, QCheckBox, QComboBox, QDoubleSpinBox,
    QSpinBox, QFileDialog, QProgressBar, QMessageBox, QFrame, QTableWidget,
    QTableWidgetItem, QHeaderView, QSplitter
)
from PySide6.QtCore import Qt, Signal as pyqtSignal
from PySide6.QtGui import QColor, QBrush

from core.analysis.load_engine import (
    LoadCase,
    LoadCaseType,
    LoadDirection,
    PointLoad,
    LineLoad,
    AreaLoad,
    LoadCombination,
    CombinationStandard,
    WindLoadGenerator,
    SeismicLoadGenerator,
    LoadManager,
)
from core.analysis.analysis_model import (
    AnalyticalModel,
    AnalyticalNode,
    AnalyticalMember,
    BoundaryCondition,
    MemberRelease,
)
from core.analysis.fea_exporter import FEAExporter
from core.analysis.analysis_results import (
    AnalysisResults,
    MemberUtilization,
)


class AnalysisLoadsDialog(QDialog):
    """
    Main Structural Analysis & Load Management Dialog for NexTructures.
    """

    analysis_completed = pyqtSignal(object)  # AnalysisResults
    heat_map_toggled = pyqtSignal(bool, object)  # (enabled, AnalysisResults)
    export_completed = pyqtSignal(str, str)  # (filepath, format_name)

    def __init__(
        self,
        parent=None,
        scene_elements: Optional[List[Dict[str, Any]]] = None,
        load_manager: Optional[LoadManager] = None,
        analytical_model: Optional[AnalyticalModel] = None,
    ):
        super().__init__(parent)
        self.setWindowTitle("Structural Analysis & Load Modeling Manager")
        self.resize(880, 680)
        self.setMinimumSize(780, 580)

        self.scene_elements = scene_elements or []
        self.load_manager = load_manager or LoadManager()
        self.analytical_model = analytical_model or AnalyticalModel()
        self.results = AnalysisResults()

        # If analytical model is empty, extract from physical scene elements
        if not self.analytical_model.members and self.scene_elements:
            self.analytical_model.extract_from_physical_elements(self.scene_elements)

        self._init_ui()
        self._refresh_all_tables()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(14, 14, 14, 14)
        main_layout.setSpacing(10)

        # Header Info Banner
        header_frame = QFrame()
        header_frame.setStyleSheet("background-color: #f0f4f8; border: 1px solid #d0dbe5; border-radius: 4px;")
        header_layout = QVBoxLayout(header_frame)
        header_layout.setContentsMargins(10, 8, 10, 8)
        header_title = QLabel("Structural Analysis & FEA Integration Engine")
        header_title.setStyleSheet("font-weight: bold; font-size: 13px; color: #1e3a5f;")
        header_desc = QLabel("Define structural loads, automated AISC/EC0 combinations, analytical wireframe, and export to FEA solvers.")
        header_desc.setStyleSheet("font-size: 11px; color: #4a5568;")
        header_layout.addWidget(header_title)
        header_layout.addWidget(header_desc)
        main_layout.addWidget(header_frame)

        # Main Tab Widget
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

        # 4 Tabs
        self.tab_loads = self._build_loads_tab()
        self.tab_combos = self._build_combos_tab()
        self.tab_model = self._build_model_tab()
        self.tab_fea = self._build_fea_results_tab()

        self.tab_widget.addTab(self.tab_loads, "Loads & Cases")
        self.tab_widget.addTab(self.tab_combos, "Combinations")
        self.tab_widget.addTab(self.tab_model, "Analytical Model")
        self.tab_widget.addTab(self.tab_fea, "FEA Export & Utilization")
        main_layout.addWidget(self.tab_widget)

        # Bottom Action Bar
        bottom_layout = QHBoxLayout()
        self.status_label = QLabel("Ready")
        self.status_label.setStyleSheet("color: #4a5568; font-size: 11px;")
        bottom_layout.addWidget(self.status_label)
        bottom_layout.addStretch()

        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.close)
        bottom_layout.addWidget(self.btn_close)
        main_layout.addLayout(bottom_layout)

    # =========================================================================
    # TAB 1: LOADS & LOAD CASES
    # =========================================================================
    def _build_loads_tab(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(8)

        splitter = QSplitter(Qt.Orientation.Vertical)

        # 1. Load Cases Box
        cases_box = QGroupBox("Structural Load Cases")
        cases_layout = QVBoxLayout(cases_box)
        self.table_cases = QTableWidget(0, 4)
        self.table_cases.setHorizontalHeaderLabels(["Case ID", "Case Name", "Nature / Type", "Self-Weight"])
        self.table_cases.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        cases_layout.addWidget(self.table_cases)

        btn_cases_layout = QHBoxLayout()
        self.btn_add_case = QPushButton("Add Load Case")
        self.btn_add_case.clicked.connect(self._on_add_case_clicked)
        self.btn_remove_case = QPushButton("Remove Case")
        self.btn_remove_case.clicked.connect(self._on_remove_case_clicked)
        btn_cases_layout.addWidget(self.btn_add_case)
        btn_cases_layout.addWidget(self.btn_remove_case)
        btn_cases_layout.addStretch()
        cases_layout.addLayout(btn_cases_layout)
        splitter.addWidget(cases_box)

        # 2. Applied Member Loads Box
        loads_box = QGroupBox("Applied Member & Joint Loads")
        loads_layout = QVBoxLayout(loads_box)
        self.table_loads = QTableWidget(0, 6)
        self.table_loads.setHorizontalHeaderLabels(["Load ID", "Case", "Target Member", "Type", "Magnitude (kN or kN/m)", "Direction"])
        self.table_loads.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        loads_layout.addWidget(self.table_loads)

        btn_loads_layout = QHBoxLayout()
        self.btn_add_line_load = QPushButton("Add Distributed Line Load...")
        self.btn_add_line_load.clicked.connect(self._on_add_line_load_clicked)
        self.btn_add_point_load = QPushButton("Add Point Load...")
        self.btn_add_point_load.clicked.connect(self._on_add_point_load_clicked)
        self.btn_gen_wind = QPushButton("ASCE 7 Wind Generator...")
        self.btn_gen_wind.clicked.connect(self._on_generate_wind_clicked)
        self.btn_gen_seismic = QPushButton("ASCE 7 Seismic Generator...")
        self.btn_gen_seismic.clicked.connect(self._on_generate_seismic_clicked)

        btn_loads_layout.addWidget(self.btn_add_line_load)
        btn_loads_layout.addWidget(self.btn_add_point_load)
        btn_loads_layout.addWidget(self.btn_gen_wind)
        btn_loads_layout.addWidget(self.btn_gen_seismic)
        loads_layout.addLayout(btn_loads_layout)
        splitter.addWidget(loads_box)

        layout.addWidget(splitter)
        return widget

    # =========================================================================
    # TAB 2: LOAD COMBINATIONS
    # =========================================================================
    def _build_combos_tab(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(8)

        combos_box = QGroupBox("Design Load Combinations")
        combos_layout = QVBoxLayout(combos_box)

        self.table_combos = QTableWidget(0, 5)
        self.table_combos.setHorizontalHeaderLabels(["Combo ID", "Name / Expression", "Design Type", "Standard", "Factored Cases"])
        self.table_combos.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        combos_layout.addWidget(self.table_combos)

        btn_bar = QHBoxLayout()
        self.btn_gen_lrfd = QPushButton("Generate AISC LRFD")
        self.btn_gen_lrfd.clicked.connect(self._on_gen_lrfd_clicked)
        self.btn_gen_asd = QPushButton("Generate AISC ASD")
        self.btn_gen_asd.clicked.connect(self._on_gen_asd_clicked)
        self.btn_gen_ec0 = QPushButton("Generate Eurocode 0")
        self.btn_gen_ec0.clicked.connect(self._on_gen_ec0_clicked)
        self.btn_clear_combos = QPushButton("Clear Combinations")
        self.btn_clear_combos.clicked.connect(self._on_clear_combos_clicked)

        btn_bar.addWidget(self.btn_gen_lrfd)
        btn_bar.addWidget(self.btn_gen_asd)
        btn_bar.addWidget(self.btn_gen_ec0)
        btn_bar.addWidget(self.btn_clear_combos)
        btn_bar.addStretch()
        combos_layout.addLayout(btn_bar)

        layout.addWidget(combos_box)
        return widget

    # =========================================================================
    # TAB 3: ANALYTICAL MODEL & RELEASES
    # =========================================================================
    def _build_model_tab(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(8)

        # Summary strip
        self.summary_label = QLabel("Nodes: 0 | Members: 0 | Supports: 0 | Columns: 0 | Beams: 0")
        self.summary_label.setStyleSheet("font-weight: bold; padding: 4px; background: #e8eef5; border-radius: 3px;")
        layout.addWidget(self.summary_label)

        splitter = QSplitter(Qt.Orientation.Horizontal)

        # Nodes table
        nodes_box = QGroupBox("Analytical Nodes & Boundary Conditions")
        nodes_layout = QVBoxLayout(nodes_box)
        self.table_nodes = QTableWidget(0, 5)
        self.table_nodes.setHorizontalHeaderLabels(["Node ID", "X (m)", "Y (m)", "Z (m)", "Support Restraint"])
        self.table_nodes.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        nodes_layout.addWidget(self.table_nodes)
        splitter.addWidget(nodes_box)

        # Members table
        members_box = QGroupBox("Analytical Frame Members & Releases")
        members_layout = QVBoxLayout(members_box)
        self.table_members = QTableWidget(0, 6)
        self.table_members.setHorizontalHeaderLabels(["Member ID", "Type", "Profile", "Length (m)", "Start Release", "End Release"])
        self.table_members.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        members_layout.addWidget(self.table_members)
        splitter.addWidget(members_box)

        layout.addWidget(splitter)

        # Regeneration bar
        btn_bar = QHBoxLayout()
        self.btn_regen_model = QPushButton("Regenerate Analytical Wireframe")
        self.btn_regen_model.clicked.connect(self._on_regen_model_clicked)
        btn_bar.addWidget(self.btn_regen_model)
        btn_bar.addStretch()
        layout.addLayout(btn_bar)

        return widget

    # =========================================================================
    # TAB 4: FEA EXPORT & UTILIZATION RESULTS
    # =========================================================================
    def _build_fea_results_tab(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(8)

        # Exporters Group
        export_box = QGroupBox("FEA Structural Analysis Interchange")
        export_layout = QHBoxLayout(export_box)

        self.btn_exp_staad = QPushButton("Export STAAD.Pro (.std)")
        self.btn_exp_staad.clicked.connect(self._on_export_staad_clicked)
        self.btn_exp_robot = QPushButton("Export Autodesk Robot (.str)")
        self.btn_exp_robot.clicked.connect(self._on_export_robot_clicked)
        self.btn_exp_etabs = QPushButton("Export CSI ETABS (.e2k)")
        self.btn_exp_etabs.clicked.connect(self._on_export_etabs_clicked)

        export_layout.addWidget(self.btn_exp_staad)
        export_layout.addWidget(self.btn_exp_robot)
        export_layout.addWidget(self.btn_exp_etabs)
        layout.addWidget(export_box)

        # Solver & Results Group
        solver_box = QGroupBox("Structural Design Check & Member Utilization Ratios")
        solver_layout = QVBoxLayout(solver_box)

        ctrl_bar = QHBoxLayout()
        ctrl_bar.addWidget(QLabel("Governing Combination:"))
        self.combo_selector = QComboBox()
        self.combo_selector.setMinimumWidth(200)
        ctrl_bar.addWidget(self.combo_selector)

        self.btn_solve = QPushButton("Run Static Analysis & Design Check")
        self.btn_solve.setStyleSheet("font-weight: bold; background: #0057a8; color: white; padding: 5px 12px;")
        self.btn_solve.clicked.connect(self._on_solve_clicked)
        ctrl_bar.addWidget(self.btn_solve)

        self.chk_heatmap = QCheckBox("Display 3D Utilization Heat-Map in Viewport")
        self.chk_heatmap.toggled.connect(self._on_heatmap_toggled)
        ctrl_bar.addWidget(self.chk_heatmap)
        ctrl_bar.addStretch()
        solver_layout.addLayout(ctrl_bar)

        # Results Summary Banner
        self.results_banner = QLabel("Analysis Results: No analysis run yet.")
        self.results_banner.setStyleSheet("padding: 6px; background: #f8fafc; border: 1px solid #cbd5e1; border-radius: 3px; font-weight: 500;")
        solver_layout.addWidget(self.results_banner)

        # Results Table
        self.table_results = QTableWidget(0, 8)
        self.table_results.setHorizontalHeaderLabels([
            "Member ID", "Type", "Profile", "Length (m)", "Axial UR", "Flexure UR", "Max UR", "Status"
        ])
        self.table_results.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        solver_layout.addWidget(self.table_results)

        layout.addWidget(solver_box)
        return widget

    # =========================================================================
    # REFRESH & DATA POPULATION
    # =========================================================================
    def _refresh_all_tables(self):
        self._refresh_cases_table()
        self._refresh_loads_table()
        self._refresh_combos_table()
        self._refresh_model_tables()
        self._refresh_combos_dropdown()

    def _refresh_cases_table(self):
        cases = self.load_manager.list_cases()
        self.table_cases.setRowCount(len(cases))
        for row, c in enumerate(cases):
            self.table_cases.setItem(row, 0, QTableWidgetItem(c.case_id))
            self.table_cases.setItem(row, 1, QTableWidgetItem(c.name))
            self.table_cases.setItem(row, 2, QTableWidgetItem(c.case_type.value))
            sw_text = f"Yes ({c.self_weight_factor:.1f})" if c.self_weight else "No"
            self.table_cases.setItem(row, 3, QTableWidgetItem(sw_text))

    def _refresh_loads_table(self):
        line_loads = list(self.load_manager._line_loads.values())
        point_loads = list(self.load_manager._point_loads.values())
        total_loads = len(line_loads) + len(point_loads)
        self.table_loads.setRowCount(total_loads)

        row = 0
        for ll in line_loads:
            self.table_loads.setItem(row, 0, QTableWidgetItem(ll.load_id))
            self.table_loads.setItem(row, 1, QTableWidgetItem(ll.case_id))
            self.table_loads.setItem(row, 2, QTableWidgetItem(str(ll.member_id or "General")))
            self.table_loads.setItem(row, 3, QTableWidgetItem("Distributed Line"))
            self.table_loads.setItem(row, 4, QTableWidgetItem(f"{ll.w_start:.2f} kN/m"))
            self.table_loads.setItem(row, 5, QTableWidgetItem(ll.direction.value))
            row += 1

        for pl in point_loads:
            self.table_loads.setItem(row, 0, QTableWidgetItem(pl.load_id))
            self.table_loads.setItem(row, 1, QTableWidgetItem(pl.case_id))
            self.table_loads.setItem(row, 2, QTableWidgetItem(str(pl.member_id or f"Pt {pl.position}")))
            self.table_loads.setItem(row, 3, QTableWidgetItem("Nodal Point"))
            mag = pl.fz if pl.fz != 0.0 else (pl.fx if pl.fx != 0.0 else pl.fy)
            self.table_loads.setItem(row, 4, QTableWidgetItem(f"{mag:.2f} kN"))
            self.table_loads.setItem(row, 5, QTableWidgetItem(pl.direction.value))
            row += 1

    def _refresh_combos_table(self):
        combos = self.load_manager.list_combinations()
        self.table_combos.setRowCount(len(combos))
        for row, cb in enumerate(combos):
            factors_str = " + ".join(f"{factor:.2f}*{cid}" for cid, factor in cb.factors.items())
            self.table_combos.setItem(row, 0, QTableWidgetItem(cb.combo_id))
            self.table_combos.setItem(row, 1, QTableWidgetItem(cb.name))
            self.table_combos.setItem(row, 2, QTableWidgetItem(cb.combo_type))
            self.table_combos.setItem(row, 3, QTableWidgetItem(cb.standard.value))
            self.table_combos.setItem(row, 4, QTableWidgetItem(factors_str))

    def _refresh_combos_dropdown(self):
        self.combo_selector.clear()
        combos = self.load_manager.list_combinations()
        if not combos:
            self.load_manager.generate_aisc_lrfd_combinations()
            combos = self.load_manager.list_combinations()
        for cb in combos:
            self.combo_selector.addItem(f"{cb.combo_id}: {cb.name}", cb.combo_id)

    def _refresh_model_tables(self):
        summary = self.analytical_model.get_summary()
        self.summary_label.setText(
            f"Nodes: {summary['total_nodes']} | Members: {summary['total_members']} | "
            f"Supports: {summary['total_supports']} | Columns: {summary['columns']} | "
            f"Beams: {summary['beams']} | Frame Length: {summary['total_frame_length_m']} m"
        )

        # Nodes
        nodes = list(self.analytical_model.nodes.values())
        self.table_nodes.setRowCount(len(nodes))
        for row, n in enumerate(nodes):
            x, y, z = n.coords_m
            bc_str = "Free"
            if n.boundary_condition:
                bc_str = "Fixed Base" if n.boundary_condition.rx else "Pinned Base"
            self.table_nodes.setItem(row, 0, QTableWidgetItem(str(n.node_id)))
            self.table_nodes.setItem(row, 1, QTableWidgetItem(f"{x:.3f}"))
            self.table_nodes.setItem(row, 2, QTableWidgetItem(f"{y:.3f}"))
            self.table_nodes.setItem(row, 3, QTableWidgetItem(f"{z:.3f}"))
            self.table_nodes.setItem(row, 4, QTableWidgetItem(bc_str))

        # Members
        members = list(self.analytical_model.members.values())
        self.table_members.setRowCount(len(members))
        for row, m in enumerate(members):
            start_rel = "Pinned" if (m.release.start_ry and m.release.start_rz) else "Rigid"
            end_rel = "Pinned" if (m.release.end_ry and m.release.end_rz) else "Rigid"
            self.table_members.setItem(row, 0, QTableWidgetItem(str(m.member_id)))
            self.table_members.setItem(row, 1, QTableWidgetItem(m.member_type))
            self.table_members.setItem(row, 2, QTableWidgetItem(m.profile))
            self.table_members.setItem(row, 3, QTableWidgetItem(f"{m.length_m:.2f}"))
            self.table_members.setItem(row, 4, QTableWidgetItem(start_rel))
            self.table_members.setItem(row, 5, QTableWidgetItem(end_rel))

    # =========================================================================
    # ACTION HANDLERS
    # =========================================================================
    def _on_add_case_clicked(self):
        num = len(self.load_manager.list_cases()) + 1
        new_case = LoadCase(f"LC{num}", f"Custom Load Case {num}", LoadCaseType.LIVE, False)
        self.load_manager.add_case(new_case)
        self._refresh_cases_table()
        self.status_label.setText(f"Added load case {new_case.case_id}.")

    def _on_remove_case_clicked(self):
        curr_row = self.table_cases.currentRow()
        if curr_row >= 0:
            case_id = self.table_cases.item(curr_row, 0).text()
            self.load_manager.remove_case(case_id)
            self._refresh_cases_table()
            self._refresh_loads_table()
            self.status_label.setText(f"Removed load case {case_id}.")

    def _on_add_line_load_clicked(self):
        # Add distributed floor load on beams
        beams = [m for m in self.analytical_model.members.values() if m.member_type == "BEAM"]
        target_mid = beams[0].physical_element_id if beams else "beam_1"
        lid = f"LL_{len(self.load_manager._line_loads)+1}"
        load = LineLoad(lid, "DL", target_mid, (0,0,0), (6000,0,0), -15.0, -15.0, LoadDirection.GLOBAL_Z)
        self.load_manager.add_line_load(load)
        self._refresh_loads_table()
        self.status_label.setText(f"Added distributed line load {lid} on {target_mid}.")

    def _on_add_point_load_clicked(self):
        pid = f"PL_{len(self.load_manager._point_loads)+1}"
        load = PointLoad(pid, "LL", (0, 0, 4000), fz=-50.0, direction=LoadDirection.GLOBAL_Z)
        self.load_manager.add_point_load(load)
        self._refresh_loads_table()
        self.status_label.setText(f"Added point load {pid} (-50.0 kN).")

    def _on_generate_wind_clicked(self):
        # Automated ASCE 7 wind generator
        wg = WindLoadGenerator(basic_wind_speed=45.0, exposure_category="C", building_height=18.0)
        cols = [m.to_dict() for m in self.analytical_model.members.values() if m.member_type == "COLUMN"]
        loads = wg.generate_perimeter_wind_loads("WL", cols, bay_width=6.0)
        for l in loads:
            self.load_manager.add_line_load(l)
        self._refresh_loads_table()
        self.status_label.setText(f"Generated {len(loads)} ASCE 7 wind loads on perimeter frames.")

    def _on_generate_seismic_clicked(self):
        # Automated ASCE 7 seismic ELF generator
        sg = SeismicLoadGenerator(ss_spectral_accel=1.2, s1_spectral_accel=0.5, building_height=18.0)
        stories = [{"level": 1, "height_m": 4.0, "weight_kN": 4000.0}, {"level": 2, "height_m": 8.0, "weight_kN": 3500.0}]
        results = sg.distribute_story_forces(stories)
        for r in results:
            pid = f"EQ_L{r['level']}"
            pl = PointLoad(pid, "EL", (0.0, 0.0, r['height_m'] * 1000.0), fx=r['Fx_kN'], direction=LoadDirection.GLOBAL_X)
            self.load_manager.add_point_load(pl)
        self._refresh_loads_table()
        self.status_label.setText(f"Generated ASCE 7 seismic story forces (Base shear: {sum(r['Fx_kN'] for r in results):.1f} kN).")

    def _on_gen_lrfd_clicked(self):
        self.load_manager.clear_combinations()
        self.load_manager.generate_aisc_lrfd_combinations()
        self._refresh_combos_table()
        self._refresh_combos_dropdown()
        self.status_label.setText("Generated 6 AISC 360 LRFD load combinations.")

    def _on_gen_asd_clicked(self):
        self.load_manager.clear_combinations()
        self.load_manager.generate_aisc_asd_combinations()
        self._refresh_combos_table()
        self._refresh_combos_dropdown()
        self.status_label.setText("Generated 7 AISC 360 ASD load combinations.")

    def _on_gen_ec0_clicked(self):
        self.load_manager.clear_combinations()
        self.load_manager.generate_eurocode_combinations()
        self._refresh_combos_table()
        self._refresh_combos_dropdown()
        self.status_label.setText("Generated 6 Eurocode 0 STR/SLS combinations.")

    def _on_clear_combos_clicked(self):
        self.load_manager.clear_combinations()
        self._refresh_combos_table()
        self._refresh_combos_dropdown()
        self.status_label.setText("Cleared load combinations.")

    def _on_regen_model_clicked(self):
        if self.scene_elements:
            self.analytical_model.extract_from_physical_elements(self.scene_elements)
            self._refresh_model_tables()
            self.status_label.setText("Regenerated analytical wireframe from physical elements.")
        else:
            self.status_label.setText("No physical scene elements available for extraction.")

    # =========================================================================
    # FEA EXPORTS
    # =========================================================================
    def _on_export_staad_clicked(self):
        path, _ = QFileDialog.getSaveFileName(self, "Export STAAD.Pro Text Model", "model.std", "STAAD.Pro Files (*.std)")
        if path:
            FEAExporter.export_staad(self.analytical_model, self.load_manager, filepath=path)
            self.status_label.setText(f"Exported STAAD.Pro model: {Path(path).name}")
            self.export_completed.emit(path, "STAAD.Pro")

    def _on_export_robot_clicked(self):
        path, _ = QFileDialog.getSaveFileName(self, "Export Autodesk Robot Text Model", "model.str", "Autodesk Robot Files (*.str)")
        if path:
            FEAExporter.export_robot(self.analytical_model, self.load_manager, filepath=path)
            self.status_label.setText(f"Exported Autodesk Robot model: {Path(path).name}")
            self.export_completed.emit(path, "Autodesk Robot")

    def _on_export_etabs_clicked(self):
        path, _ = QFileDialog.getSaveFileName(self, "Export CSI ETABS Text Model", "model.e2k", "ETABS Input Files (*.e2k)")
        if path:
            FEAExporter.export_etabs(self.analytical_model, self.load_manager, filepath=path)
            self.status_label.setText(f"Exported CSI ETABS model: {Path(path).name}")
            self.export_completed.emit(path, "CSI ETABS")

    # =========================================================================
    # SOLVER & UTILIZATION HEATMAP
    # =========================================================================
    def _on_solve_clicked(self):
        combo_id = self.combo_selector.currentData()
        self.results.solve_static(self.analytical_model, self.load_manager, combo_id)
        self._populate_results_table()
        self.analysis_completed.emit(self.results)
        self.status_label.setText("Static analysis & utilization checks completed.")

    def _populate_results_table(self):
        summary = self.results.get_summary()
        max_ur = summary.get("max_utilization_ratio", 0.0)
        overstressed = summary.get("overstressed_count", 0)
        overall_status = summary.get("overall_status", "PASS")

        badge_color = "#e74c3c" if overall_status == "FAIL" else "#27ae60"
        self.results_banner.setText(
            f"Analyzed: {summary.get('total_members_analyzed', 0)} members | "
            f"Governing Max UR: {max_ur:.3f} | Overstressed (UR > 1.0): {overstressed} | "
            f"Status: {overall_status}"
        )
        self.results_banner.setStyleSheet(
            f"padding: 6px; background: #f8fafc; border: 1px solid {badge_color}; border-left: 5px solid {badge_color}; border-radius: 3px; font-weight: bold;"
        )

        utils = list(self.results.member_utilization.values())
        self.table_results.setRowCount(len(utils))
        for row, u in enumerate(utils):
            mem = self.analytical_model.members.get(u.member_id)
            m_type = mem.member_type if mem else "UNKNOWN"
            prof = mem.profile if mem else "HEA300"
            length_m = mem.length_m if mem else 6.0

            self.table_results.setItem(row, 0, QTableWidgetItem(str(u.member_id)))
            self.table_results.setItem(row, 1, QTableWidgetItem(m_type))
            self.table_results.setItem(row, 2, QTableWidgetItem(prof))
            self.table_results.setItem(row, 3, QTableWidgetItem(f"{length_m:.2f}"))
            self.table_results.setItem(row, 4, QTableWidgetItem(f"{u.axial_ur:.3f}"))
            self.table_results.setItem(row, 5, QTableWidgetItem(f"{u.flexure_ur:.3f}"))

            ur_item = QTableWidgetItem(f"{u.max_ur:.3f}")
            rgb = u.color_rgb
            ur_item.setForeground(QBrush(QColor(rgb[0], rgb[1], rgb[2])))
            ur_item.setBackground(QBrush(QColor(rgb[0], rgb[1], rgb[2], 30)))
            self.table_results.setItem(row, 6, ur_item)

            status_item = QTableWidgetItem(u.status)
            status_item.setForeground(QBrush(QColor(rgb[0], rgb[1], rgb[2])))
            self.table_results.setItem(row, 7, status_item)

    def _on_heatmap_toggled(self, enabled: bool):
        if enabled and not self.results.member_utilization:
            # Auto-solve if not yet run
            self._on_solve_clicked()
        self.heat_map_toggled.emit(enabled, self.results)
        self.status_label.setText("3D Viewport utilization heat-map toggled: " + ("ENABLED" if enabled else "DISABLED"))
