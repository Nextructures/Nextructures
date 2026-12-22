"""
gui.dialogs.solid_cut_dialog

Tekla Structures 2022 Exact B-Rep Solid Cut & Mass Properties dialog.
Provides geometric cut plane application, bolt hole cylinder subtraction,
and exact Divergence-Theorem volume / COG calculation.
Strict Zero-Emoji Policy.
"""

from __future__ import annotations
from typing import Optional, Tuple, Dict, Any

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
    QDoubleSpinBox,
    QGroupBox,
)

from core.brep_boolean_kernel import (
    BrepSolid,
    BrepSolidFactory,
    BooleanCutResolver,
)


class SolidCutDialog(QDialog):
    """Dialog for applying exact B-Rep cuts and computing mass properties."""

    cut_applied = Signal()

    def __init__(self, solid: Optional[BrepSolid] = None, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Solid Cuts & Exact Mass Properties")
        self.resize(650, 480)

        self.solid = solid or BrepSolidFactory.create_box(0.0, 0.0, 0.0, 6000.0, 300.0, 300.0)
        self._init_ui()
        self.update_mass_properties_display()

    def _init_ui(self) -> None:
        layout = QVBoxLayout(self)

        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)

        self._setup_cut_plane_tab()
        self._setup_mass_properties_tab()

        # Bottom Bar
        bottom_bar = QHBoxLayout()
        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.accept)
        bottom_bar.addStretch()
        bottom_bar.addWidget(self.btn_close)

        layout.addLayout(bottom_bar)

    def _setup_cut_plane_tab(self) -> None:
        tab = QWidget()
        lay = QVBoxLayout(tab)

        grp_plane = QGroupBox("Cutting Plane Parameters")
        p_lay = QVBoxLayout(grp_plane)

        h1 = QHBoxLayout()
        h1.addWidget(QLabel("Plane Point X (mm):"))
        self.spn_px = QDoubleSpinBox()
        self.spn_px.setRange(-100000.0, 100000.0)
        self.spn_px.setValue(5500.0)
        h1.addWidget(self.spn_px)
        p_lay.addLayout(h1)

        h2 = QHBoxLayout()
        h2.addWidget(QLabel("Plane Normal (Nx, Ny, Nz):"))
        self.spn_nx = QDoubleSpinBox()
        self.spn_nx.setRange(-1.0, 1.0)
        self.spn_nx.setValue(1.0)
        h2.addWidget(self.spn_nx)

        self.spn_ny = QDoubleSpinBox()
        self.spn_ny.setRange(-1.0, 1.0)
        self.spn_ny.setValue(0.0)
        h2.addWidget(self.spn_ny)

        self.spn_nz = QDoubleSpinBox()
        self.spn_nz.setRange(-1.0, 1.0)
        self.spn_nz.setValue(0.0)
        h2.addWidget(self.spn_nz)
        p_lay.addLayout(h2)

        self.btn_apply_cut = QPushButton("Apply Plane Cut")
        self.btn_apply_cut.clicked.connect(self._on_apply_plane_cut)
        p_lay.addWidget(self.btn_apply_cut)

        lay.addWidget(grp_plane)
        lay.addStretch()
        self.tabs.addTab(tab, "Plane Cut (Fitting)")

    def _setup_mass_properties_tab(self) -> None:
        tab = QWidget()
        lay = QVBoxLayout(tab)

        grp_mass = QGroupBox("Calculated B-Rep Physical Properties")
        m_lay = QVBoxLayout(grp_mass)

        h1 = QHBoxLayout()
        h1.addWidget(QLabel("Net Volume:"))
        self.lbl_volume = QLabel("0.0 mm^3")
        h1.addWidget(self.lbl_volume)
        m_lay.addLayout(h1)

        h2 = QHBoxLayout()
        h2.addWidget(QLabel("Center of Gravity (COG):"))
        self.lbl_cog = QLabel("(0.0, 0.0, 0.0)")
        h2.addWidget(self.lbl_cog)
        m_lay.addLayout(h2)

        h3 = QHBoxLayout()
        h3.addWidget(QLabel("Total Surface Area:"))
        self.lbl_area = QLabel("0.0 mm^2")
        h3.addWidget(self.lbl_area)
        m_lay.addLayout(h3)

        lay.addWidget(grp_mass)
        lay.addStretch()
        self.tabs.addTab(tab, "Mass Properties")

    def update_mass_properties_display(self) -> None:
        vol, cog = self.solid.compute_volume_and_cog()
        area = self.solid.compute_surface_area()

        self.lbl_volume.setText(f"{vol:,.1f} mm^3 ({vol * 1e-9:.4f} m^3)")
        self.lbl_cog.setText(f"({cog[0]:.1f}, {cog[1]:.1f}, {cog[2]:.1f}) mm")
        self.lbl_area.setText(f"{area:,.1f} mm^2")

    def _on_apply_plane_cut(self) -> None:
        pt = (self.spn_px.value(), 0.0, 0.0)
        normal = (self.spn_nx.value(), self.spn_ny.value(), self.spn_nz.value())
        self.solid = BooleanCutResolver.apply_plane_cut(self.solid, pt, normal)
        self.update_mass_properties_display()
        self.cut_applied.emit()
