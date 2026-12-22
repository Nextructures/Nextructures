"""
gui.dialogs.dimension_rules_dialog

Tekla Structures 2022 Rule-Based Drawing Dimensioning dialog.
Allows configuring automated dimension rules, offsets, hole chain dimensioning,
and previewing generated drawing dimension chains.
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
    QDoubleSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QGroupBox,
)

from core.rule_based_dimension_engine import (
    RuleBasedDimensionEngine,
    DimensionRuleType,
    DimensionChain2D,
)


class DimensionRulesDialog(QDialog):
    """Dialog for editing automated drawing dimensioning rules."""

    rules_applied = Signal(list)

    def __init__(self, engine: Optional[RuleBasedDimensionEngine] = None, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Automated Dimensioning Rules (Drawing Studio)")
        self.resize(720, 500)

        self.engine = engine or RuleBasedDimensionEngine()
        self.generated_chains: List[DimensionChain2D] = []
        self._init_ui()

    def _init_ui(self) -> None:
        layout = QVBoxLayout(self)

        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)

        self._setup_rules_tab()
        self._setup_preview_tab()

        # Bottom Controls
        bottom_bar = QHBoxLayout()
        self.btn_apply = QPushButton("Generate & Apply Dimensions")
        self.btn_apply.clicked.connect(self._on_apply_rules)
        bottom_bar.addWidget(self.btn_apply)

        bottom_bar.addStretch()

        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.accept)
        bottom_bar.addWidget(self.btn_close)

        layout.addLayout(bottom_bar)

    def _setup_rules_tab(self) -> None:
        tab = QWidget()
        lay = QVBoxLayout(tab)

        grp_rules = QGroupBox("Active Dimensioning Rule Types")
        r_lay = QVBoxLayout(grp_rules)

        self.chk_overall = QCheckBox("Overall Bounding Dimensions (Outer Length & Depth)")
        self.chk_overall.setChecked(True)
        r_lay.addWidget(self.chk_overall)

        self.chk_holes = QCheckBox("Bolt Hole Chain Dimensions (Datum to Holes)")
        self.chk_holes.setChecked(True)
        r_lay.addWidget(self.chk_holes)

        self.chk_secondaries = QCheckBox("Secondary Part Attachment Dimensions (Cleats & Haunches)")
        self.chk_secondaries.setChecked(True)
        r_lay.addWidget(self.chk_secondaries)

        self.chk_grid = QCheckBox("Grid Line Associative Dimensions")
        self.chk_grid.setChecked(True)
        r_lay.addWidget(self.chk_grid)

        lay.addWidget(grp_rules)

        grp_spacing = QGroupBox("Dimension Stacking Offsets")
        s_lay = QVBoxLayout(grp_spacing)

        h1 = QHBoxLayout()
        h1.addWidget(QLabel("Base Offset from Part Edge (mm):"))
        self.spn_base_offset = QDoubleSpinBox()
        self.spn_base_offset.setRange(5.0, 200.0)
        self.spn_base_offset.setValue(self.engine.base_offset)
        h1.addWidget(self.spn_base_offset)
        s_lay.addLayout(h1)

        h2 = QHBoxLayout()
        h2.addWidget(QLabel("Stack Spacing between Lines (mm):"))
        self.spn_stack_spacing = QDoubleSpinBox()
        self.spn_stack_spacing.setRange(5.0, 100.0)
        self.spn_stack_spacing.setValue(self.engine.stack_spacing)
        h2.addWidget(self.spn_stack_spacing)
        s_lay.addLayout(h2)

        lay.addWidget(grp_spacing)
        lay.addStretch()
        self.tabs.addTab(tab, "Rule Options")

    def _setup_preview_tab(self) -> None:
        tab = QWidget()
        lay = QVBoxLayout(tab)

        lay.addWidget(QLabel("Generated Dimension Chains:"))
        self.tbl_chains = QTableWidget(0, 5)
        self.tbl_chains.setHorizontalHeaderLabels(["Rule Type", "Direction", "Points", "Segments (mm)", "Total (mm)"])
        self.tbl_chains.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        lay.addWidget(self.tbl_chains)

        self.tabs.addTab(tab, "Chains Preview")

    def _on_apply_rules(self) -> None:
        # Sample standard member to demonstrate dimension generation
        part = {
            "id": 101,
            "start_point": (0.0, 0.0, 0.0),
            "end_point": (6000.0, 0.0, 0.0),
            "height": 300.0,
        }
        self.generated_chains.clear()

        self.engine.base_offset = self.spn_base_offset.value()
        self.engine.stack_spacing = self.spn_stack_spacing.value()

        if self.chk_overall.isChecked():
            self.generated_chains.extend(self.engine.create_overall_dimensions(part))

        if self.chk_holes.isChecked():
            c_holes = self.engine.create_hole_chain_dimensions(part, [100.0, 180.0, 5820.0, 5900.0])
            if c_holes:
                self.generated_chains.append(c_holes)

        if self.chk_secondaries.isChecked():
            c_sec = self.engine.create_secondary_part_dimensions(part, [3000.0])
            if c_sec:
                self.generated_chains.append(c_sec)

        # Populate Table
        self.tbl_chains.setRowCount(0)
        for ch in self.generated_chains:
            r = self.tbl_chains.rowCount()
            self.tbl_chains.insertRow(r)
            self.tbl_chains.setItem(r, 0, QTableWidgetItem(ch.rule_type.value))
            dir_str = "Horizontal" if ch.direction == (1.0, 0.0) else "Vertical"
            self.tbl_chains.setItem(r, 1, QTableWidgetItem(dir_str))
            self.tbl_chains.setItem(r, 2, QTableWidgetItem(str(len(ch.points))))
            self.tbl_chains.setItem(r, 3, QTableWidgetItem(", ".join(ch.dimension_texts)))
            self.tbl_chains.setItem(r, 4, QTableWidgetItem(f"{ch.total_length():.0f}"))

        self.tabs.setCurrentIndex(1)
        self.rules_applied.emit(self.generated_chains)
