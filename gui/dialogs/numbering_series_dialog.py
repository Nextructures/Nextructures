"""
numbering_series_dialog.py

Tekla Structures 2024/2025 Parity Interactive Dialog for:
- Advanced Numbering Series Prefix & Range Allocation Manager
- Multi-Model Numbering Coordination & Collision Reconciliation
- Organizer-Driven Production BOM Takeoff & Fabrication Status Tracking
Strict Zero-Emoji Policy across all controls, HUDs, tables, and dialog titles.
"""

import os
from typing import Dict, List, Optional, Any
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QTabWidget, QWidget,
    QLabel, QPushButton, QTableWidget, QTableWidgetItem, QHeaderView,
    QGroupBox, QComboBox, QRadioButton, QButtonGroup, QDoubleSpinBox,
    QSpinBox, QLineEdit, QMessageBox, QFileDialog, QFrame, QSplitter
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QFont

from core.numbering.numbering_series import (
    NumberingPolicy, NumberingRange, RangeAllocationManager, AdvancedNumberingSeries
)
from core.numbering.cross_model_numbering import (
    ConflictType, ModelNumberingRecord, CrossModelConflict,
    CrossModelNumberingLedger, CrossModelSyncEngine
)
from core.numbering.production_reports import (
    FabricationStatus, ProductionBOMRecord, OrganizerFilter, ProductionReportEngine
)


class NumberingSeriesDialog(QDialog):
    """
    Advanced Numbering Series & Production Takeoff Manager Dialog.
    """
    numbering_applied = Signal(object)  # Emits updated marks mapping

    def __init__(
        self,
        scene_objects: Optional[List[Dict[str, Any]]] = None,
        series_engine: Optional[AdvancedNumberingSeries] = None,
        parent: Optional[QWidget] = None
    ):
        super().__init__(parent)
        self.setWindowTitle("Advanced Numbering Series and Production Takeoff Manager")
        self.resize(1120, 720)

        self.scene_objects = scene_objects or []
        self.series_engine = series_engine or AdvancedNumberingSeries()
        self.cross_model_ledger = CrossModelNumberingLedger(project_id="PROJECT_MASTER")
        self.production_engine = ProductionReportEngine()

        self._init_mock_or_real_data()
        self._init_ui()
        self._refresh_ranges_table()
        self._refresh_cross_model_view()
        self._refresh_production_view()

    def _init_mock_or_real_data(self):
        """Populate initial production records and multi-model ledger from scene_objects or defaults."""
        if self.scene_objects:
            for obj in self.scene_objects:
                name = obj.get("name", "MEMBER")
                elem_type = obj.get("type", "BEAM")
                profile = obj.get("profile", "HEA300")
                material = obj.get("material", "S355JR")
                length = float(obj.get("dz", 3000.0) if elem_type == "COLUMN" else obj.get("dx", 6000.0))
                # Approximate weight ~ 50 kg/m
                wt = round(length / 1000.0 * 50.0, 1)
                mark = obj.get("part_mark", obj.get("assembly_mark", f"M{obj.get('id', 1)}"))

                rec = ProductionBOMRecord(
                    mark=mark,
                    mark_type="ASSEMBLY" if elem_type in ("COLUMN", "BEAM") else "PART",
                    name=name,
                    profile=profile,
                    material=material,
                    quantity=1,
                    length_mm=length,
                    width_mm=float(obj.get("dy", 200.0)),
                    height_mm=float(obj.get("dz", 300.0)),
                    unit_weight_kg=wt,
                    paint_code="PRIMER_60UM",
                    phase=int(obj.get("phase", 1)),
                    level="Level 00 (+0.000)",
                    status=FabricationStatus.PLANNED
                )
                self.production_engine.add_record(rec)
        else:
            # High-fidelity realistic standard structural elements
            defaults = [
                ProductionBOMRecord("C101", "ASSEMBLY", "Corner Column", "W14X90", "A992", 4, 4200.0, 370.0, 356.0, 562.8, 11.2, 0.071, "FIREPROOF_120MIN", 1, "Level 00 (+0.000)", status=FabricationStatus.FABRICATED),
                ProductionBOMRecord("C102", "ASSEMBLY", "Interior Column", "W14X132", "A992", 8, 4200.0, 373.0, 371.0, 825.4, 12.5, 0.105, "FIREPROOF_120MIN", 1, "Level 00 (+0.000)", status=FabricationStatus.ERECTED),
                ProductionBOMRecord("B501", "ASSEMBLY", "Primary Girder", "W24X68", "A992", 12, 9000.0, 227.0, 603.0, 911.7, 29.8, 0.116, "PRIMER_60UM", 1, "Level 01 (+4.200)", status=FabricationStatus.IN_SHOP),
                ProductionBOMRecord("B502", "ASSEMBLY", "Secondary Infill Beam", "W16X31", "A992", 24, 6000.0, 140.0, 403.0, 276.6, 13.0, 0.035, "PRIMER_60UM", 1, "Level 01 (+4.200)", status=FabricationStatus.APPROVED),
                ProductionBOMRecord("BR1001", "ASSEMBLY", "Vertical Chevron Brace", "HSS8X8X1/2", "A500_GR_B", 6, 7500.0, 203.2, 203.2, 532.5, 12.2, 0.068, "GALV", 2, "Level 00-01", status=FabricationStatus.PLANNED),
                ProductionBOMRecord("PL2001", "PART", "Column Base Plate", "PL30X450", "A36", 12, 500.0, 450.0, 30.0, 53.0, 0.51, 0.007, "GALV", 1, "Level 00 (+0.000)", status=FabricationStatus.COATED),
                ProductionBOMRecord("PL2002", "PART", "Shear Fin Tab", "PL12X150", "A36", 48, 320.0, 150.0, 12.0, 4.52, 0.11, 0.0006, "PRIMER_60UM", 1, "Level 01 (+4.200)", status=FabricationStatus.SHIPPED),
            ]
            self.production_engine.add_records(defaults)

        # Seed sample cross-model records for multi-model tab demonstration
        rec_a = [
            ModelNumberingRecord("BLD_A", "Tower Building A", "C101", "ASSEMBLY", "hash_w14x90_4200", "COLUMN", "W14X90", "A992", 4200.0, 562.8, 4),
            ModelNumberingRecord("BLD_A", "Tower Building A", "B501", "ASSEMBLY", "hash_w24x68_9000", "BEAM", "W24X68", "A992", 9000.0, 911.7, 12),
        ]
        rec_b = [
            # Intentionally create SAME_MARK_DIFFERENT_GEOMETRY conflict on B501
            ModelNumberingRecord("BLD_B", "Podium Building B", "B501", "ASSEMBLY", "hash_w21x50_7500", "BEAM", "W21X50", "A992", 7500.0, 558.0, 8),
            # Intentionally create DIFFERENT_MARK_SAME_GEOMETRY conflict on C101
            ModelNumberingRecord("BLD_B", "Podium Building B", "C205", "ASSEMBLY", "hash_w14x90_4200", "COLUMN", "W14X90", "A992", 4200.0, 562.8, 6),
        ]
        self.cross_model_ledger.register_model("BLD_A", "Tower Building A", rec_a)
        self.cross_model_ledger.register_model("BLD_B", "Podium Building B", rec_b)

    def _init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(12, 12, 12, 12)
        main_layout.setSpacing(10)

        # Header Title Banner
        hdr_frame = QFrame()
        hdr_frame.setStyleSheet("background-color: #1e293b; border-radius: 6px; padding: 6px 12px;")
        hdr_layout = QHBoxLayout(hdr_frame)
        hdr_layout.setContentsMargins(8, 6, 8, 6)

        title_lbl = QLabel("Tekla Commercial Numbering Series and Production Reports Studio")
        title_lbl.setStyleSheet("color: #ffffff; font-size: 15px; font-weight: bold;")
        hdr_layout.addWidget(title_lbl)
        hdr_layout.addStretch()

        std_lbl = QLabel("ISO 19650 / Tekla Structures 2024 Parity")
        std_lbl.setStyleSheet("color: #94a3b8; font-size: 11px;")
        hdr_layout.addWidget(std_lbl)
        main_layout.addWidget(hdr_frame)

        # Tabs
        self.tabs = QTabWidget()
        self.tab_ranges = QWidget()
        self.tab_cross_model = QWidget()
        self.tab_production = QWidget()

        self._build_ranges_tab()
        self._build_cross_model_tab()
        self._build_production_tab()

        self.tabs.addTab(self.tab_ranges, "Numbering Series and Ranges")
        self.tabs.addTab(self.tab_cross_model, "Multi-Model Coordination")
        self.tabs.addTab(self.tab_production, "Production BOM and Takeoff")
        main_layout.addWidget(self.tabs)

        # Bottom Dialog Control Bar
        btm_layout = QHBoxLayout()
        self.status_lbl = QLabel("Ready.")
        self.status_lbl.setStyleSheet("color: #475569; font-size: 12px;")
        btm_layout.addWidget(self.status_lbl)
        btm_layout.addStretch()

        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.accept)
        btm_layout.addWidget(self.btn_close)
        main_layout.addLayout(btm_layout)

    # -------------------------------------------------------------------------
    # TAB 1: Numbering Series & Ranges
    # -------------------------------------------------------------------------
    def _build_ranges_tab(self):
        layout = QVBoxLayout(self.tab_ranges)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)

        # Settings Group
        grp_settings = QGroupBox("Numbering Rules and Renumbering Policies")
        set_layout = QHBoxLayout(grp_settings)

        self.btn_policy_group = QButtonGroup(self)
        self.rb_keep = QRadioButton("Keep Existing Numbers (Recommended)")
        self.rb_reuse = QRadioButton("Reuse Old / Released Numbers")
        self.rb_seq = QRadioButton("Force Sequential Renumbering")
        self.rb_keep.setChecked(True)

        self.btn_policy_group.addButton(self.rb_keep)
        self.btn_policy_group.addButton(self.rb_reuse)
        self.btn_policy_group.addButton(self.rb_seq)

        set_layout.addWidget(self.rb_keep)
        set_layout.addWidget(self.rb_reuse)
        set_layout.addWidget(self.rb_seq)
        set_layout.addSpacing(20)

        set_layout.addWidget(QLabel("Length Tolerance (mm):"))
        self.spn_tol = QDoubleSpinBox()
        self.spn_tol.setRange(0.1, 50.0)
        self.spn_tol.setValue(1.0)
        self.spn_tol.setSingleStep(0.5)
        set_layout.addWidget(self.spn_tol)
        set_layout.addStretch()
        layout.addWidget(grp_settings)

        # Range Blocks Table
        grp_ranges = QGroupBox("Series Prefixes and Reserved Allocation Ranges")
        r_layout = QVBoxLayout(grp_ranges)

        self.table_ranges = QTableWidget()
        self.table_ranges.setColumnCount(9)
        self.table_ranges.setHorizontalHeaderLabels([
            "Prefix", "Range ID", "Start No", "End No", "Current No",
            "Capacity", "Used", "Utilization", "Assigned To"
        ])
        self.table_ranges.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.table_ranges.horizontalHeader().setSectionResizeMode(8, QHeaderView.ResizeMode.Stretch)
        self.table_ranges.setAlternatingRowColors(True)
        r_layout.addWidget(self.table_ranges)

        # Range Actions
        btn_bar = QHBoxLayout()
        self.btn_add_range = QPushButton("Add Reserved Range...")
        self.btn_add_range.clicked.connect(self._on_add_range_dialog)
        self.btn_remove_range = QPushButton("Remove Selected Range")
        self.btn_remove_range.clicked.connect(self._on_remove_range)
        self.btn_check_collisions = QPushButton("Validate Ranges for Collisions")
        self.btn_check_collisions.clicked.connect(self._on_check_range_collisions)
        self.btn_run_numbering = QPushButton("Execute Advanced Numbering")
        self.btn_run_numbering.setStyleSheet("background-color: #2563eb; color: white; font-weight: bold; padding: 5px 15px;")
        self.btn_run_numbering.clicked.connect(self._on_execute_numbering)

        btn_bar.addWidget(self.btn_add_range)
        btn_bar.addWidget(self.btn_remove_range)
        btn_bar.addWidget(self.btn_check_collisions)
        btn_bar.addStretch()
        btn_bar.addWidget(self.btn_run_numbering)
        r_layout.addLayout(btn_bar)

        layout.addWidget(grp_ranges)

    def _refresh_ranges_table(self):
        ranges = self.series_engine.range_manager.get_all_ranges()
        ranges_sorted = sorted(ranges, key=lambda r: (r.prefix, r.start_number))
        self.table_ranges.setRowCount(len(ranges_sorted))

        for row, r in enumerate(ranges_sorted):
            pct = r.utilization_ratio * 100.0
            self.table_ranges.setItem(row, 0, QTableWidgetItem(r.prefix))
            self.table_ranges.setItem(row, 1, QTableWidgetItem(r.range_id))
            self.table_ranges.setItem(row, 2, QTableWidgetItem(str(r.start_number)))
            self.table_ranges.setItem(row, 3, QTableWidgetItem(str(r.end_number)))
            self.table_ranges.setItem(row, 4, QTableWidgetItem(str(r.current_number)))
            self.table_ranges.setItem(row, 5, QTableWidgetItem(str(r.capacity)))
            self.table_ranges.setItem(row, 6, QTableWidgetItem(str(r.used_count)))

            util_item = QTableWidgetItem(f"{pct:.1f}%")
            if pct > 90.0:
                util_item.setForeground(QColor("#dc2626"))
            elif pct > 75.0:
                util_item.setForeground(QColor("#d97706"))
            else:
                util_item.setForeground(QColor("#16a34a"))
            self.table_ranges.setItem(row, 7, util_item)
            self.table_ranges.setItem(row, 8, QTableWidgetItem(f"{r.assigned_to} - {r.description}"))

    def _on_add_range_dialog(self):
        # Quick inline default range creation
        mgr = self.series_engine.range_manager
        count = len(mgr.get_all_ranges()) + 1
        rid = f"RANGE-CUSTOM-{count:02d}"
        mgr.reserve_range(rid, "C", 500, 799, "Sub-Contractor Yard", "Secondary column lot")
        self._refresh_ranges_table()
        self.status_lbl.setText(f"Added custom range: {rid}")

    def _on_remove_range(self):
        row = self.table_ranges.currentRow()
        if row >= 0:
            rid = self.table_ranges.item(row, 1).text()
            self.series_engine.range_manager.remove_range(rid)
            self._refresh_ranges_table()
            self.status_lbl.setText(f"Removed range: {rid}")

    def _on_check_range_collisions(self):
        collisions = self.series_engine.range_manager.detect_range_collisions()
        if not collisions:
            QMessageBox.information(self, "Range Validation", "All numbering ranges are non-overlapping and valid.")
            self.status_lbl.setText("Range validation passed: Zero collisions detected.")
        else:
            msg = "\n\n".join(c["description"] for c in collisions)
            QMessageBox.warning(self, "Range Collisions Detected", f"Found {len(collisions)} range overlaps:\n\n{msg}")
            self.status_lbl.setText(f"Range validation: {len(collisions)} collision(s) detected.")

    def _on_execute_numbering(self):
        policy = NumberingPolicy.KEEP_EXISTING_NUMBERS
        if self.rb_reuse.isChecked():
            policy = NumberingPolicy.REUSE_OLD_NUMBERS
        elif self.rb_seq.isChecked():
            policy = NumberingPolicy.FORCE_SEQUENTIAL

        self.series_engine.policy = policy
        self.series_engine.length_tolerance = self.spn_tol.value()
        res = self.series_engine.renumber_all()

        self._refresh_ranges_table()
        self._refresh_production_view()
        self.status_lbl.setText(f"Numbering executed ({policy.value}). Assigned marks to {len(res)} elements.")
        self.numbering_applied.emit(res)

    # -------------------------------------------------------------------------
    # TAB 2: Multi-Model Coordination
    # -------------------------------------------------------------------------
    def _build_cross_model_tab(self):
        layout = QVBoxLayout(self.tab_cross_model)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)

        # Registered Models Info Bar
        info_grp = QGroupBox("Federated Project Models")
        info_layout = QHBoxLayout(info_grp)
        self.lbl_models_summary = QLabel("Registered Sub-Models: 0")
        info_layout.addWidget(self.lbl_models_summary)
        info_layout.addStretch()

        self.btn_export_ledger = QPushButton("Export Federated Ledger JSON...")
        self.btn_export_ledger.clicked.connect(self._on_export_ledger)
        self.btn_import_ledger = QPushButton("Import Model Ledger JSON...")
        self.btn_import_ledger.clicked.connect(self._on_import_ledger)
        info_layout.addWidget(self.btn_export_ledger)
        info_layout.addWidget(self.btn_import_ledger)
        layout.addWidget(info_grp)

        # Conflict Table
        conf_grp = QGroupBox("Cross-Model Numbering Collisions and Inconsistencies")
        conf_layout = QVBoxLayout(conf_grp)

        self.table_conflicts = QTableWidget()
        self.table_conflicts.setColumnCount(7)
        self.table_conflicts.setHorizontalHeaderLabels([
            "Conflict ID", "Severity", "Conflict Type", "Mark",
            "Models Involved", "Details", "Suggested Resolution"
        ])
        self.table_conflicts.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.table_conflicts.horizontalHeader().setSectionResizeMode(5, QHeaderView.ResizeMode.Stretch)
        self.table_conflicts.setAlternatingRowColors(True)
        conf_layout.addWidget(self.table_conflicts)

        # Reconciliation Action Bar
        act_bar = QHBoxLayout()
        self.btn_scan_conflicts = QPushButton("Scan for Conflicts")
        self.btn_scan_conflicts.clicked.connect(self._refresh_cross_model_view)
        self.btn_reconcile_prefix = QPushButton("Reconcile with Model Prefixes (e.g. BLD_A-B101)")
        self.btn_reconcile_prefix.clicked.connect(self._on_reconcile_prefixes)
        self.btn_unify_identical = QPushButton("Unify Identical Geometry Marks")
        self.btn_unify_identical.clicked.connect(self._on_unify_geometry)

        act_bar.addWidget(self.btn_scan_conflicts)
        act_bar.addWidget(self.btn_reconcile_prefix)
        act_bar.addWidget(self.btn_unify_identical)
        act_bar.addStretch()
        conf_layout.addLayout(act_bar)

        layout.addWidget(conf_grp)

    def _refresh_cross_model_view(self):
        models = self.cross_model_ledger.get_registered_models()
        self.lbl_models_summary.setText(f"Registered Models: {len(models)} ({', '.join(models.values())})")

        conflicts = self.cross_model_ledger.detect_conflicts()
        self.table_conflicts.setRowCount(len(conflicts))

        for row, c in enumerate(conflicts):
            self.table_conflicts.setItem(row, 0, QTableWidgetItem(c.conflict_id))

            sev_item = QTableWidgetItem(c.severity)
            if c.severity == "CRITICAL":
                sev_item.setForeground(QColor("#dc2626"))
            elif c.severity == "WARNING":
                sev_item.setForeground(QColor("#d97706"))
            else:
                sev_item.setForeground(QColor("#2563eb"))
            self.table_conflicts.setItem(row, 1, sev_item)

            self.table_conflicts.setItem(row, 2, QTableWidgetItem(c.conflict_type.value))
            self.table_conflicts.setItem(row, 3, QTableWidgetItem(c.mark))
            self.table_conflicts.setItem(row, 4, QTableWidgetItem(", ".join(c.models_involved)))
            self.table_conflicts.setItem(row, 5, QTableWidgetItem(c.details))
            self.table_conflicts.setItem(row, 6, QTableWidgetItem(c.suggested_resolution))

        self.status_lbl.setText(f"Cross-model scan complete: {len(conflicts)} conflict(s) detected across {len(models)} models.")

    def _on_reconcile_prefixes(self):
        engine = CrossModelSyncEngine(self.cross_model_ledger)
        modified = engine.reconcile_with_model_prefix()
        self._refresh_cross_model_view()
        QMessageBox.information(self, "Reconciliation Complete", f"Applied model prefixes to {modified} conflicting record(s).")

    def _on_unify_geometry(self):
        engine = CrossModelSyncEngine(self.cross_model_ledger)
        unified = engine.unify_identical_geometry()
        self._refresh_cross_model_view()
        QMessageBox.information(self, "Unification Complete", f"Standardized {unified} mark(s) across identical geometry.")

    def _on_export_ledger(self):
        path, _ = QFileDialog.getSaveFileName(self, "Export Cross-Model Ledger", "cross_model_ledger.json", "JSON Files (*.json)")
        if path:
            with open(path, "w", encoding="utf-8") as f:
                f.write(self.cross_model_ledger.to_json())
            self.status_lbl.setText(f"Ledger exported to {os.path.basename(path)}")

    def _on_import_ledger(self):
        path, _ = QFileDialog.getOpenFileName(self, "Import Cross-Model Ledger", "", "JSON Files (*.json)")
        if path and os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                imported = CrossModelNumberingLedger.from_json(f.read())
                for m_id, m_name in imported._models.items():
                    self.cross_model_ledger.register_model(m_id, m_name, imported._records.get(m_id, []))
            self._refresh_cross_model_view()
            self.status_lbl.setText(f"Imported models from {os.path.basename(path)}")

    # -------------------------------------------------------------------------
    # TAB 3: Production BOM & Takeoff
    # -------------------------------------------------------------------------
    def _build_production_tab(self):
        layout = QVBoxLayout(self.tab_production)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)

        # Filter Bar
        flt_grp = QGroupBox("Organizer Filters")
        flt_layout = QHBoxLayout(flt_grp)

        flt_layout.addWidget(QLabel("Phase:"))
        self.cmb_phase = QComboBox()
        self.cmb_phase.addItems(["All Phases", "Phase 1", "Phase 2", "Phase 3"])
        self.cmb_phase.currentIndexChanged.connect(self._refresh_production_view)
        flt_layout.addWidget(self.cmb_phase)

        flt_layout.addWidget(QLabel("Status:"))
        self.cmb_status = QComboBox()
        self.cmb_status.addItem("All Statuses")
        for s in FabricationStatus:
            self.cmb_status.addItem(s.value)
        self.cmb_status.currentIndexChanged.connect(self._refresh_production_view)
        flt_layout.addWidget(self.cmb_status)
        flt_layout.addStretch()

        self.btn_export_csv = QPushButton("Export CSV Report...")
        self.btn_export_csv.clicked.connect(self._on_export_csv)
        self.btn_export_html = QPushButton("Export HTML Report...")
        self.btn_export_html.clicked.connect(self._on_export_html)
        self.btn_export_txt = QPushButton("Export Text Report...")
        self.btn_export_txt.clicked.connect(self._on_export_txt)

        flt_layout.addWidget(self.btn_export_csv)
        flt_layout.addWidget(self.btn_export_html)
        flt_layout.addWidget(self.btn_export_txt)
        layout.addWidget(flt_grp)

        # KPI Metrics Cards
        kpi_layout = QHBoxLayout()
        self.card_tonnage = self._create_kpi_card("Total Tonnage", "0.00 t", "0 kg")
        self.card_count = self._create_kpi_card("Total Items", "0 Items", "0 Assemblies")
        self.card_linear = self._create_kpi_card("Total Linear", "0.0 m", "Area: 0.0 m2")
        self.card_progress = self._create_kpi_card("Progress", "0% Fab", "0% Erected")

        kpi_layout.addWidget(self.card_tonnage)
        kpi_layout.addWidget(self.card_count)
        kpi_layout.addWidget(self.card_linear)
        kpi_layout.addWidget(self.card_progress)
        layout.addLayout(kpi_layout)

        # BOM Detail Table
        self.table_bom = QTableWidget()
        self.table_bom.setColumnCount(13)
        self.table_bom.setHorizontalHeaderLabels([
            "Mark", "Type", "Profile", "Grade", "Qty", "Length (mm)",
            "Linear (m)", "Weight (kg)", "Tonnage (t)", "Area (m2)",
            "Coating", "Phase", "Status"
        ])
        self.table_bom.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.table_bom.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.table_bom.setAlternatingRowColors(True)
        layout.addWidget(self.table_bom)

        # Status Update Bar
        upd_bar = QHBoxLayout()
        upd_bar.addWidget(QLabel("Update Status of Selected:"))
        self.cmb_new_status = QComboBox()
        for s in FabricationStatus:
            self.cmb_new_status.addItem(s.value)
        upd_bar.addWidget(self.cmb_new_status)

        self.btn_update_status = QPushButton("Apply Status Transition")
        self.btn_update_status.clicked.connect(self._on_update_selected_status)
        upd_bar.addWidget(self.btn_update_status)
        upd_bar.addStretch()
        layout.addLayout(upd_bar)

    def _create_kpi_card(self, title: str, main_val: str, sub_val: str) -> QFrame:
        frame = QFrame()
        frame.setStyleSheet("background-color: #f1f5f9; border: 1px solid #cbd5e1; border-radius: 6px; padding: 6px;")
        vbox = QVBoxLayout(frame)
        vbox.setContentsMargins(6, 4, 6, 4)
        vbox.setSpacing(2)

        lbl_t = QLabel(title.upper())
        lbl_t.setStyleSheet("font-size: 10px; color: #64748b; font-weight: bold;")
        lbl_m = QLabel(main_val)
        lbl_m.setStyleSheet("font-size: 18px; color: #0f172a; font-weight: bold;")
        lbl_s = QLabel(sub_val)
        lbl_s.setStyleSheet("font-size: 11px; color: #475569;")

        frame.lbl_title = lbl_t
        frame.lbl_main = lbl_m
        frame.lbl_sub = lbl_s

        vbox.addWidget(lbl_t)
        vbox.addWidget(lbl_m)
        vbox.addWidget(lbl_s)
        return frame

    def _get_active_filter(self) -> OrganizerFilter:
        flt = OrganizerFilter()
        ph_idx = self.cmb_phase.currentIndex()
        if ph_idx > 0:
            flt.phases = {ph_idx}
        st_idx = self.cmb_status.currentIndex()
        if st_idx > 0:
            s_name = self.cmb_status.currentText()
            flt.statuses = {FabricationStatus[s_name]}
        return flt

    def _refresh_production_view(self):
        criteria = self._get_active_filter()
        summary = self.production_engine.compute_takeoff_summary(criteria)
        recs = self.production_engine.filter_records(criteria)

        # Update KPI Cards
        self.card_tonnage.lbl_main.setText(f"{summary['total_tonnes']:.2f} t")
        self.card_tonnage.lbl_sub.setText(f"{summary['total_weight_kg']:,.0f} kg")

        self.card_count.lbl_main.setText(f"{summary['total_elements']} Items")
        self.card_count.lbl_sub.setText(f"{summary['total_assemblies']} Ass / {summary['total_parts']} Parts")

        self.card_linear.lbl_main.setText(f"{summary['total_linear_meters']:,.1f} m")
        self.card_linear.lbl_sub.setText(f"Area: {summary['total_surface_area_m2']:,.1f} m2")

        self.card_progress.lbl_main.setText(f"{summary['percent_fabricated']}% Fab")
        self.card_progress.lbl_sub.setText(f"{summary['percent_erected']}% Erected ({summary['percent_shipped']}% Shipped)")

        # Update Table
        self.table_bom.setRowCount(len(recs))
        for row, r in enumerate(recs):
            self.table_bom.setItem(row, 0, QTableWidgetItem(r.mark))
            self.table_bom.setItem(row, 1, QTableWidgetItem(r.mark_type))
            self.table_bom.setItem(row, 2, QTableWidgetItem(r.profile))
            self.table_bom.setItem(row, 3, QTableWidgetItem(r.material))
            self.table_bom.setItem(row, 4, QTableWidgetItem(str(r.quantity)))
            self.table_bom.setItem(row, 5, QTableWidgetItem(f"{r.length_mm:.0f}"))
            self.table_bom.setItem(row, 6, QTableWidgetItem(f"{r.linear_meters_m:.2f}"))
            self.table_bom.setItem(row, 7, QTableWidgetItem(f"{r.total_weight_kg:.1f}"))
            self.table_bom.setItem(row, 8, QTableWidgetItem(f"{r.total_weight_tonnes:.3f}"))
            self.table_bom.setItem(row, 9, QTableWidgetItem(f"{r.surface_area_m2:.1f}"))
            self.table_bom.setItem(row, 10, QTableWidgetItem(r.paint_code))
            self.table_bom.setItem(row, 11, QTableWidgetItem(str(r.phase)))

            st_item = QTableWidgetItem(r.status.value)
            if r.status == FabricationStatus.ERECTED:
                st_item.setForeground(QColor("#16a34a"))
            elif r.status in (FabricationStatus.FABRICATED, FabricationStatus.SHIPPED):
                st_item.setForeground(QColor("#2563eb"))
            elif r.status == FabricationStatus.IN_SHOP:
                st_item.setForeground(QColor("#d97706"))
            self.table_bom.setItem(row, 12, st_item)

        self.status_lbl.setText(f"Production takeoff loaded: {len(recs)} items ({summary['total_tonnes']:.2f} t).")

    def _on_update_selected_status(self):
        row = self.table_bom.currentRow()
        if row >= 0:
            mark = self.table_bom.item(row, 0).text()
            new_st = FabricationStatus[self.cmb_new_status.currentText()]
            updated = self.production_engine.update_status(mark, new_st, sign_off_by="QC_Inspector")
            self._refresh_production_view()
            self.status_lbl.setText(f"Updated status for mark {mark} to {new_st.value} ({updated} record(s)).")

    def _on_export_csv(self):
        path, _ = QFileDialog.getSaveFileName(self, "Export Production CSV", "production_bom_takeoff.csv", "CSV Files (*.csv)")
        if path:
            self.production_engine.export_csv(path, self._get_active_filter())
            self.status_lbl.setText(f"Exported CSV to {os.path.basename(path)}")

    def _on_export_html(self):
        path, _ = QFileDialog.getSaveFileName(self, "Export Production HTML Report", "production_report.html", "HTML Files (*.html)")
        if path:
            self.production_engine.export_html(path, self._get_active_filter())
            self.status_lbl.setText(f"Exported HTML report to {os.path.basename(path)}")

    def _on_export_txt(self):
        path, _ = QFileDialog.getSaveFileName(self, "Export Production Text Report", "production_report.txt", "Text Files (*.txt)")
        if path:
            self.production_engine.export_txt(path, self._get_active_filter())
            self.status_lbl.setText(f"Exported Text report to {os.path.basename(path)}")
