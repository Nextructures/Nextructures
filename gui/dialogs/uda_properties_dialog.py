"""
gui/dialogs/uda_properties_dialog.py

Tekla Structures 2022-grade User-Defined Attributes (UDAs) Dialog (Alt+Enter / Shift+P Parity).
Provides standard multi-tab management of BIM, fabrication, structural design,
and erection attributes for structural elements.
"""

from __future__ import annotations
import os
from typing import Dict, Any, Optional

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QTabWidget, QWidget, QLabel,
    QLineEdit, QComboBox, QCheckBox, QPushButton, QFormLayout,
    QGroupBox, QTextEdit, QSpinBox, QDoubleSpinBox, QTableWidget,
    QTableWidgetItem, QHeaderView
)
from PySide6.QtCore import Qt, Signal


class UdaPropertiesDialog(QDialog):
    """User-Defined Attributes (UDAs) Dialog matching Tekla Structures 2022."""

    uda_applied = Signal(object, dict)  # obj_id, udas_dict

    def __init__(
        self,
        target_obj: Optional[Dict[str, Any]] = None,
        parent=None,
        model_dir: Optional[str] = None,
        enable_inp_tabs: bool = False
    ) -> None:
        super().__init__(parent)
        self.target_obj = target_obj or {}
        self.obj_id = self.target_obj.get("id")
        self.model_dir = model_dir
        self.dynamic_widgets: Dict[str, QWidget] = {}
        self.dynamic_attributes: Dict[str, Any] = {}

        self.setWindowTitle(f"User-Defined Attributes - {self.target_obj.get('name', 'Selected Object')} (Alt+Enter)")
        self.resize(700, 580)

        self._setup_dark_theme()
        self._init_ui()
        if enable_inp_tabs:
            self.load_dynamic_inp()
        self._load_from_object()

    def _setup_dark_theme(self) -> None:
        self.setStyleSheet("""
            QDialog {
                background-color: #0f172a;
                color: #f1f5f9;
                font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
            }
            QTabWidget::pane {
                border: 1px solid #334155;
                background-color: #1e293b;
                border-radius: 4px;
                top: -1px;
            }
            QTabBar::tab {
                background-color: #0f172a;
                color: #94a3b8;
                padding: 8px 16px;
                border-top-left-radius: 4px;
                border-top-right-radius: 4px;
                border: 1px solid #334155;
                border-bottom: none;
                margin-right: 2px;
                font-size: 12px;
            }
            QTabBar::tab:selected {
                background-color: #1e293b;
                color: #38bdf8;
                font-weight: bold;
                border-color: #0284c7;
            }
            QTabBar::tab:hover:!selected {
                background-color: #1e293b;
                color: #f8fafc;
            }
            QLabel {
                color: #cbd5e1;
                font-size: 12px;
            }
            QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox, QTextEdit {
                background-color: #0f172a;
                border: 1px solid #334155;
                border-radius: 4px;
                color: #f8fafc;
                padding: 5px 8px;
                font-size: 12px;
            }
            QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus {
                border-color: #0284c7;
            }
            QCheckBox {
                color: #f1f5f9;
                font-size: 12px;
                spacing: 6px;
            }
            QPushButton {
                background-color: #1e293b;
                border: 1px solid #475569;
                border-radius: 4px;
                color: #f8fafc;
                padding: 6px 16px;
                font-weight: 500;
                font-size: 12px;
            }
            QPushButton:hover {
                background-color: #334155;
                border-color: #0284c7;
            }
            QPushButton#btnPrimary {
                background-color: #0284c7;
                border-color: #0369a1;
                font-weight: 600;
            }
            QPushButton#btnPrimary:hover {
                background-color: #0369a1;
            }
            QTableWidget {
                background-color: #0f172a;
                border: 1px solid #334155;
                border-radius: 4px;
                color: #f8fafc;
                gridline-color: #334155;
            }
            QHeaderView::section {
                background-color: #1e293b;
                color: #cbd5e1;
                padding: 4px;
                border: 1px solid #334155;
                font-size: 11px;
            }
        """)

    def _init_ui(self) -> None:
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(16, 16, 16, 16)
        main_layout.setSpacing(12)

        # Header Info Banner
        header = QHBoxLayout()
        name_lbl = QLabel(f"<b>Element:</b> {self.target_obj.get('name', 'Element')} | <b>Type:</b> {self.target_obj.get('type', 'STEEL')}")
        header.addWidget(name_lbl)
        header.addStretch()
        prof_lbl = QLabel(f"<b>Profile:</b> {self.target_obj.get('profile', 'W12X26')} | <b>Material:</b> {self.target_obj.get('material', 'S355JR')}")
        prof_lbl.setStyleSheet("color: #38bdf8;")
        header.addWidget(prof_lbl)

        self.btn_import_inp = QPushButton("Import objects.inp...")
        self.btn_import_inp.setToolTip("Import custom Tekla objects.inp definitions")
        self.btn_import_inp.clicked.connect(self._on_import_inp_clicked)
        header.addWidget(self.btn_import_inp)

        main_layout.addLayout(header)

        # Tab Widget
        self.tabs = QTabWidget()

        # Tab 1: Parameters
        self.tab_params = QWidget()
        layout_params = QFormLayout(self.tab_params)
        layout_params.setContentsMargins(14, 14, 14, 14)
        layout_params.setSpacing(10)

        self.txt_comment = QLineEdit()
        self.txt_user_phase = QLineEdit("Phase 1")
        self.txt_lot_number = QLineEdit()
        self.spn_erection_seq = QSpinBox()
        self.spn_erection_seq.setRange(1, 9999)
        self.spn_erection_seq.setValue(1)
        self.txt_prelim_mark = QLineEdit()
        self.cmb_coating = QComboBox()
        self.cmb_coating.addItems(["Standard Primer", "Hot-Dip Galvanized (HDG)", "Epoxy Paint (120\u00b5m)", "Intumescent Fireproof Coating", "Bare / Unpainted"])

        layout_params.addRow("Comment / Note:", self.txt_comment)
        layout_params.addRow("User Phase:", self.txt_user_phase)
        layout_params.addRow("Lot / Pour Number:", self.txt_lot_number)
        layout_params.addRow("Erection Sequence:", self.spn_erection_seq)
        layout_params.addRow("Preliminary Mark:", self.txt_prelim_mark)
        layout_params.addRow("Surface Treatment / Coating:", self.cmb_coating)
        self.tabs.addTab(self.tab_params, "Parameters")

        # Tab 2: Fabrication & Erection
        self.tab_fab = QWidget()
        layout_fab = QFormLayout(self.tab_fab)
        layout_fab.setContentsMargins(14, 14, 14, 14)
        layout_fab.setSpacing(10)

        self.txt_fabricator = QLineEdit("SteelFabricator Corp")
        self.txt_barcode = QLineEdit()
        self.cmb_shop_status = QComboBox()
        self.cmb_shop_status.addItems(["Draft", "Issued for Construction", "Cut & Fitted", "Welded", "Inspected (QC Pass)", "Painted", "Shipped to Site", "Erected"])
        self.cmb_approval = QComboBox()
        self.cmb_approval.addItems(["Not Submitted", "Submitted for Approval", "Approved (Code 1)", "Approved as Noted (Code 2)", "Revise & Resubmit (Code 3)"])
        self.txt_delivery_batch = QLineEdit("BATCH-01")

        layout_fab.addRow("Fabricator:", self.txt_fabricator)
        layout_fab.addRow("Barcode / RFID Tag:", self.txt_barcode)
        layout_fab.addRow("Shop Status:", self.cmb_shop_status)
        layout_fab.addRow("Engineering Approval:", self.cmb_approval)
        layout_fab.addRow("Delivery Batch / Truck:", self.txt_delivery_batch)
        self.tabs.addTab(self.tab_fab, "Fabrication & Erection")

        # Tab 3: Structural Design
        self.tab_design = QWidget()
        layout_design = QFormLayout(self.tab_design)
        layout_design.setContentsMargins(14, 14, 14, 14)
        layout_design.setSpacing(10)

        self.cmb_design_code = QComboBox()
        self.cmb_design_code.addItems(["AISC 360-16 (LRFD)", "Eurocode 3 (EN 1993-1-1)", "BS 5950", "IS 800:2007", "AS 4100"])
        self.spn_camber = QDoubleSpinBox()
        self.spn_camber.setRange(0.0, 500.0)
        self.spn_camber.setSuffix(" mm")
        self.spn_moment_cap = QDoubleSpinBox()
        self.spn_moment_cap.setRange(0.0, 10000.0)
        self.spn_moment_cap.setSuffix(" kNm")
        self.spn_moment_cap.setValue(250.0)
        self.spn_shear_cap = QDoubleSpinBox()
        self.spn_shear_cap.setRange(0.0, 5000.0)
        self.spn_shear_cap.setSuffix(" kN")
        self.spn_shear_cap.setValue(180.0)
        self.cmb_fire_rating = QComboBox()
        self.cmb_fire_rating.addItems(["None (R0)", "30 Minutes (R30)", "60 Minutes (R60)", "90 Minutes (R90)", "120 Minutes (R120)"])

        layout_design.addRow("Design Standard:", self.cmb_design_code)
        layout_design.addRow("Fabrication Camber:", self.spn_camber)
        layout_design.addRow("Design Moment Capacity (MRd):", self.spn_moment_cap)
        layout_design.addRow("Design Shear Capacity (VRd):", self.spn_shear_cap)
        layout_design.addRow("Fire Resistance Rating:", self.cmb_fire_rating)
        self.tabs.addTab(self.tab_design, "Structural Design")

        # Tab 4: IFC & BIM Export
        self.tab_ifc = QWidget()
        layout_ifc = QFormLayout(self.tab_ifc)
        layout_ifc.setContentsMargins(14, 14, 14, 14)
        layout_ifc.setSpacing(10)

        self.chk_export_ifc = QCheckBox("Export this member to IFC / OpenBIM")
        self.chk_export_ifc.setChecked(True)
        self.cmb_ifc_entity = QComboBox()
        self.cmb_ifc_entity.addItems(["IfcBeam", "IfcColumn", "IfcMember", "IfcPlate", "IfcFooting", "IfcSlab", "IfcReinforcingBar"])
        self.txt_guid = QLineEdit(f"NEXT-{abs(hash(str(self.obj_id))):08x}")
        self.txt_guid.setReadOnly(True)

        layout_ifc.addRow("", self.chk_export_ifc)
        layout_ifc.addRow("IFC Entity Type:", self.cmb_ifc_entity)
        layout_ifc.addRow("BIM GUID:", self.txt_guid)

        # Custom Psets Table
        layout_ifc.addRow(QLabel("Custom Property Sets (Pset):"))
        self.tbl_psets = QTableWidget(3, 2)
        self.tbl_psets.setHorizontalHeaderLabels(["Property Name", "Value"])
        self.tbl_psets.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.tbl_psets.setItem(0, 0, QTableWidgetItem("Pset_BeamCommon.LoadBearing"))
        self.tbl_psets.setItem(0, 1, QTableWidgetItem("TRUE"))
        self.tbl_psets.setItem(1, 0, QTableWidgetItem("Pset_SteelFabrication.HeatNumber"))
        self.tbl_psets.setItem(1, 1, QTableWidgetItem("HT-992-8412"))
        self.tbl_psets.setItem(2, 0, QTableWidgetItem("Pset_Environmental.CO2Intensity"))
        self.tbl_psets.setItem(2, 1, QTableWidgetItem("1.42 kg/kg"))
        layout_ifc.addRow(self.tbl_psets)

        self.tabs.addTab(self.tab_ifc, "IFC & BIM Export")

        main_layout.addWidget(self.tabs)

        # Bottom Buttons
        btn_row = QHBoxLayout()
        self.btn_modify = QPushButton("Modify")
        self.btn_modify.setObjectName("btnPrimary")
        self.btn_modify.clicked.connect(self._on_modify)
        btn_row.addWidget(self.btn_modify)

        self.btn_apply = QPushButton("Apply")
        self.btn_apply.clicked.connect(self._on_apply)
        btn_row.addWidget(self.btn_apply)

        btn_row.addStretch()

        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.accept)
        btn_row.addWidget(self.btn_close)

        main_layout.addLayout(btn_row)

    def _load_from_object(self) -> None:
        udas = self.target_obj.get("udas", {})
        if not udas:
            # Map object type to default IFC entity
            t = self.target_obj.get("type", "").upper()
            if t == "COLUMN":
                self.cmb_ifc_entity.setCurrentText("IfcColumn")
            elif t == "BEAM":
                self.cmb_ifc_entity.setCurrentText("IfcBeam")
            elif t == "PAD_FOOTING":
                self.cmb_ifc_entity.setCurrentText("IfcFooting")
            elif t == "SLAB":
                self.cmb_ifc_entity.setCurrentText("IfcSlab")
            return

        self.txt_comment.setText(udas.get("comment", ""))
        self.txt_user_phase.setText(udas.get("user_phase", "Phase 1"))
        self.txt_lot_number.setText(udas.get("lot_number", ""))
        self.spn_erection_seq.setValue(udas.get("erection_sequence", 1))
        self.txt_prelim_mark.setText(udas.get("prelim_mark", ""))
        self.cmb_coating.setCurrentText(udas.get("coating", "Standard Primer"))

        self.txt_fabricator.setText(udas.get("fabricator", "SteelFabricator Corp"))
        self.txt_barcode.setText(udas.get("barcode", ""))
        self.cmb_shop_status.setCurrentText(udas.get("shop_status", "Draft"))
        self.cmb_approval.setCurrentText(udas.get("approval_status", "Not Submitted"))
        self.txt_delivery_batch.setText(udas.get("delivery_batch", "BATCH-01"))

        self.cmb_design_code.setCurrentText(udas.get("design_code", "AISC 360-16 (LRFD)"))
        self.spn_camber.setValue(udas.get("camber", 0.0))
        self.spn_moment_cap.setValue(udas.get("moment_cap", 250.0))
        self.spn_shear_cap.setValue(udas.get("shear_cap", 180.0))
        self.cmb_fire_rating.setCurrentText(udas.get("fire_rating", "None (R0)"))

        self.chk_export_ifc.setChecked(udas.get("export_ifc", True))
        self.cmb_ifc_entity.setCurrentText(udas.get("ifc_entity", "IfcBeam"))

        # Populate dynamic widgets
        for name, widget in self.dynamic_widgets.items():
            if name in udas:
                val = udas[name]
                if isinstance(widget, QComboBox):
                    idx = widget.findData(val)
                    if idx >= 0:
                        widget.setCurrentIndex(idx)
                    else:
                        widget.setCurrentText(str(val))
                elif isinstance(widget, (QSpinBox, QDoubleSpinBox)):
                    try:
                        widget.setValue(float(val))
                    except (ValueError, TypeError):
                        pass
                elif isinstance(widget, QCheckBox):
                    widget.setChecked(bool(val))
                elif isinstance(widget, QLineEdit):
                    widget.setText(str(val))

    def get_udas(self) -> Dict[str, Any]:
        """Collects all dialog field values into standard UDA dictionary."""
        udas = {
            "comment": self.txt_comment.text(),
            "user_phase": self.txt_user_phase.text(),
            "lot_number": self.txt_lot_number.text(),
            "erection_sequence": self.spn_erection_seq.value(),
            "prelim_mark": self.txt_prelim_mark.text(),
            "coating": self.cmb_coating.currentText(),
            "fabricator": self.txt_fabricator.text(),
            "barcode": self.txt_barcode.text(),
            "shop_status": self.cmb_shop_status.currentText(),
            "approval_status": self.cmb_approval.currentText(),
            "delivery_batch": self.txt_delivery_batch.text(),
            "design_code": self.cmb_design_code.currentText(),
            "camber": self.spn_camber.value(),
            "moment_cap": self.spn_moment_cap.value(),
            "shear_cap": self.spn_shear_cap.value(),
            "fire_rating": self.cmb_fire_rating.currentText(),
            "export_ifc": self.chk_export_ifc.isChecked(),
            "ifc_entity": self.cmb_ifc_entity.currentText(),
            "guid": self.txt_guid.text(),
        }

        # Dynamic attributes
        for name, widget in self.dynamic_widgets.items():
            if isinstance(widget, QComboBox):
                udas[name] = widget.currentData() if widget.currentData() is not None else widget.currentText()
            elif isinstance(widget, (QSpinBox, QDoubleSpinBox)):
                udas[name] = widget.value()
            elif isinstance(widget, QCheckBox):
                udas[name] = widget.isChecked()
            elif isinstance(widget, QLineEdit):
                udas[name] = widget.text()

        return udas

    def _on_import_inp_clicked(self) -> None:
        from PySide6.QtWidgets import QFileDialog, QMessageBox
        f, _ = QFileDialog.getOpenFileName(
            self,
            "Import Tekla Objects UDA Definition",
            "",
            "Tekla INP Files (*.inp);;All Files (*.*)"
        )
        if f:
            count = self.load_dynamic_inp(f)
            QMessageBox.information(
                self,
                "UDAs Loaded",
                f"Successfully loaded {count} user-defined attributes from:\n{f}"
            )

    def load_dynamic_inp(self, inp_path_or_model_dir: Optional[str] = None) -> int:
        """
        Loads objects.inp definitions and dynamically adds tab pages and typed fields.
        Returns the number of dynamic attributes loaded.
        """
        from export.tekla_objects_inp_parser import TeklaObjectsInpParser
        target = inp_path_or_model_dir or self.model_dir
        if target and os.path.isfile(target):
            sections = TeklaObjectsInpParser.parse_file(target)
        else:
            sections = TeklaObjectsInpParser.find_and_load_environment_objects_inp(model_dir=target)

        obj_type = self.target_obj.get("type", "part").lower()
        if "bolt" in obj_type:
            sec = sections.get("bolt") or sections.get("part")
        elif "weld" in obj_type:
            sec = sections.get("welding") or sections.get("part")
        else:
            sec = sections.get("part") or sections.get("beam")

        if not sec:
            return 0

        existing_tabs = {self.tabs.tabText(i).lower(): i for i in range(self.tabs.count())}
        added_count = 0

        for tp in sec.tab_pages:
            tab_key = tp.name.lower()
            target_widget = None
            layout = None

            if tab_key in existing_tabs:
                idx = existing_tabs[tab_key]
                target_widget = self.tabs.widget(idx)
                layout = target_widget.layout()
            elif "param" in tab_key and "parameters" in existing_tabs:
                idx = existing_tabs["parameters"]
                target_widget = self.tabs.widget(idx)
                layout = target_widget.layout()
            elif "ifc" in tab_key and any("ifc" in t for t in existing_tabs):
                for t_name, t_idx in existing_tabs.items():
                    if "ifc" in t_name:
                        target_widget = self.tabs.widget(t_idx)
                        layout = target_widget.layout()
                        break

            if target_widget is None:
                from PySide6.QtWidgets import QScrollArea
                scroll = QScrollArea()
                scroll.setWidgetResizable(True)
                scroll_content = QWidget()
                layout = QFormLayout(scroll_content)
                layout.setContentsMargins(14, 14, 14, 14)
                layout.setSpacing(10)
                scroll.setWidget(scroll_content)
                self.tabs.addTab(scroll, tp.title)
                existing_tabs[tab_key] = self.tabs.count() - 1

            for attr in tp.attributes:
                if attr.name in self.dynamic_widgets:
                    continue
                w = self._create_widget_for_attribute(attr)
                if w and layout:
                    self.dynamic_widgets[attr.name] = w
                    self.dynamic_attributes[attr.name] = attr
                    layout.addRow(f"{attr.label}:", w)
                    added_count += 1

        return added_count

    def _create_widget_for_attribute(self, attr: Any) -> QWidget:
        vt = attr.value_type.lower()
        if vt == "option" and attr.options:
            cmb = QComboBox()
            for opt in attr.options:
                cmb.addItem(opt.label, opt.value)
            idx = cmb.findData(attr.default_value)
            if idx >= 0:
                cmb.setCurrentIndex(idx)
            return cmb
        elif vt in ("integer", "int"):
            spn = QSpinBox()
            min_v = int(attr.min_value) if attr.min_value is not None else -999999
            max_v = int(attr.max_value) if attr.max_value is not None else 999999
            spn.setRange(min_v, max_v)
            if isinstance(attr.default_value, (int, float)):
                spn.setValue(int(attr.default_value))
            return spn
        elif vt in ("float", "distance", "dimension", "weight", "angle", "ratio", "deformation"):
            dspn = QDoubleSpinBox()
            min_v = attr.min_value if attr.min_value is not None else -999999.0
            max_v = attr.max_value if attr.max_value is not None else 999999.0
            dspn.setRange(min_v, max_v)
            dspn.setDecimals(2)
            if isinstance(attr.default_value, (int, float)):
                dspn.setValue(float(attr.default_value))
            return dspn
        elif vt == "yes_no":
            chk = QCheckBox()
            chk.setChecked(bool(attr.default_value in (1, "1", "yes", True)))
            return chk
        else:
            txt = QLineEdit(str(attr.default_value or ""))
            return txt

    def _on_apply(self) -> None:
        udas = self.get_udas()
        if self.target_obj:
            self.target_obj["udas"] = udas
        self.uda_applied.emit(self.obj_id, udas)

    def _on_modify(self) -> None:
        self._on_apply()
        self.accept()
