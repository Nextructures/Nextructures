"""
floating_mini_toolbar.py

Compact Floating Mini Toolbar (PySide6 QWidget) for OpenBIM / NexTructures.
Attaches next to selected 3D BIM elements in Viewport3D for instant property tweaks
and quick direct manipulation operations.

Features:
- Profile dropdown combo box
- Material dropdown combo box
- Class selector (Class 1-14)
- Quick Actions: Delete, Rotate 90\u00b0, Flip Orientation
- Emits real-time signals to update 3D Viewport canvas instantly.
"""

from typing import Optional, Dict, Any
from PySide6.QtWidgets import (
    QWidget, QHBoxLayout, QComboBox, QPushButton, QGraphicsDropShadowEffect, QLabel, QDoubleSpinBox, QLineEdit
)
from PySide6.QtCore import Qt, Signal, QPoint, QSize
from PySide6.QtGui import QColor, QFont
from gui.ribbon_icons import RibbonIconPainter


class FloatingMiniToolbar(QWidget):
    """
    Compact floating context toolbar for 3D element editing with dynamic mode morphing:
    - Member Mode (Profiles, Materials, Classes, Dx offset, Rotate, Flip, Cuts)
    - Bolt Group Mode (Diameter M12-M36, Standard, Tolerance, Hole Type, Dist X/Y, Props)
    - Weld Mode (Size 1-50mm, Type, Shop/Site flag, All-around contour, Length, Props)
    - Two-Element Gap Mode (Clearance inspection, 10mm gap, Inquire)
    """
    profile_changed = Signal(str)
    material_changed = Signal(str)
    class_changed = Signal(str)
    delete_requested = Signal()
    rotate_requested = Signal()
    flip_requested = Signal()
    dx_changed = Signal(float)
    gap_applied = Signal(float)
    inquire_gap_requested = Signal()
    fit_end_requested = Signal()
    line_cut_requested = Signal()
    work_plane_requested = Signal()

    # Fastener Contextual Signals (Tekla Structures 2022 Parity)
    bolt_size_changed = Signal(str)
    bolt_standard_changed = Signal(str)
    bolt_tolerance_changed = Signal(float)
    bolt_hole_type_changed = Signal(str)
    bolt_dist_x_changed = Signal(str)
    bolt_dist_y_changed = Signal(str)
    bolt_hardware_changed = Signal(dict)
    bolt_properties_requested = Signal()

    weld_size_changed = Signal(float)
    weld_type_changed = Signal(str)
    weld_shop_toggled = Signal(bool)
    weld_all_around_toggled = Signal(bool)
    weld_length_changed = Signal(float)
    weld_intermittent_toggled = Signal(bool)
    weld_ndt_changed = Signal(str, str)
    weld_properties_requested = Signal()

    # Tekla 2022 Contextual Toolbar Parity Signals
    direct_modification_toggled = Signal(bool)
    representation_mode_changed = Signal(int)
    inquire_requested = Signal()

    DEFAULT_PROFILES = [
        "W14X82", "HEA300", "HEA100", "IPE200", "IPE300", 
        "HEB200", "PL25*500*500", "SHS100x100x5", "UB203x133x25"
    ]

    DEFAULT_MATERIALS = [
        "A992", "A36", "S355JR", "S235JR", "S355J2", "C25/30", "A572-50"
    ]

    CLASSES = [str(i) for i in range(1, 15)]

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setObjectName("FloatingMiniToolbar")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        
        self._blocking_signals: bool = False

        self.layout = QHBoxLayout(self)
        self.layout.setContentsMargins(8, 6, 8, 6)
        self.layout.setSpacing(6)

        # Grip handle for dragging Contextual Toolbar (Tekla 2022 parity)
        self.grip_handle = QLabel("\u22ee\u22ee", self)
        self.grip_handle.setStyleSheet("color: #64748b; font-size: 13px; font-weight: bold; padding: 0 4px;")
        self.grip_handle.setToolTip("Drag Contextual Toolbar (Tekla parity)")
        self.grip_handle.setCursor(Qt.CursorShape.SizeAllCursor)

        # -------------------------------------------------------------
        # A. Structural Member Mode Sub-Widget
        # -------------------------------------------------------------
        self.member_widget = QWidget(self)
        self.member_layout = QHBoxLayout(self.member_widget)
        self.member_layout.setContentsMargins(0, 0, 0, 0)
        self.member_layout.setSpacing(6)

        self.lbl_profile = QLabel("Profile:", self.member_widget)
        self.lbl_profile.hide()
        self.profile_combo = QComboBox(self.member_widget)
        self.profile_combo.setEditable(True)
        self.profile_combo.setPlaceholderText("Profile")
        self.profile_combo.setFixedWidth(90)
        self.profile_combo.addItems(self.DEFAULT_PROFILES)
        self.profile_combo.currentTextChanged.connect(self._on_profile_changed)

        self.lbl_material = QLabel("Mat:", self.member_widget)
        self.lbl_material.hide()
        self.material_combo = QComboBox(self.member_widget)
        self.material_combo.setEditable(True)
        self.material_combo.setPlaceholderText("Material")
        self.material_combo.setFixedWidth(75)
        self.material_combo.addItems(self.DEFAULT_MATERIALS)
        self.material_combo.currentTextChanged.connect(self._on_material_changed)

        self.lbl_class = QLabel("Class:", self.member_widget)
        self.lbl_class.hide()
        self.class_combo = QComboBox(self.member_widget)
        self.class_combo.addItems([f"Class {c}" for c in self.CLASSES])
        self.class_combo.setFixedWidth(80)
        self.class_combo.currentTextChanged.connect(self._on_class_changed)

        self.lbl_dx = QLabel("Dx:", self.member_widget)
        self.lbl_dx.hide()
        self.spin_dx = QDoubleSpinBox(self.member_widget)
        self.spin_dx.setRange(-50000.0, 50000.0)
        self.spin_dx.setSingleStep(10.0)
        self.spin_dx.setDecimals(1)
        self.spin_dx.setSuffix(" mm")
        self.spin_dx.setFixedWidth(80)
        self.spin_dx.setToolTip("Member End Cutback / Offset (Dx)")
        self.spin_dx.valueChanged.connect(self._on_dx_changed)

        self.btn_rotate = QPushButton("90\u00b0", self.member_widget)
        self.btn_rotate.setIcon(RibbonIconPainter.get_icon("rotate"))
        self.btn_rotate.setIconSize(QSize(14, 14))
        self.btn_rotate.setToolTip("Rotate 90\u00b0")
        self.btn_rotate.clicked.connect(lambda: self.rotate_requested.emit())

        self.btn_flip = QPushButton("Flip", self.member_widget)
        self.btn_flip.setIcon(RibbonIconPainter.get_icon("Move/Copy"))
        self.btn_flip.setIconSize(QSize(14, 14))
        self.btn_flip.setToolTip("Flip Member Start/End Orientation")
        self.btn_flip.clicked.connect(lambda: self.flip_requested.emit())

        self.btn_fit_end = QPushButton("Fit", self.member_widget)
        self.btn_fit_end.setIcon(RibbonIconPainter.get_icon("Trim/Extend"))
        self.btn_fit_end.setIconSize(QSize(14, 14))
        self.btn_fit_end.setToolTip("Fit Part End to Plane (Tekla Fit Part End)")
        self.btn_fit_end.clicked.connect(lambda: self.fit_end_requested.emit())

        self.btn_line_cut = QPushButton("Cut", self.member_widget)
        self.btn_line_cut.setIcon(RibbonIconPainter.get_icon("Split"))
        self.btn_line_cut.setIconSize(QSize(14, 14))
        self.btn_line_cut.setToolTip("Cut Part with Line (Tekla Cut Part with Line)")
        self.btn_line_cut.clicked.connect(lambda: self.line_cut_requested.emit())

        self.btn_work_plane = QPushButton("Plane", self.member_widget)
        self.btn_work_plane.setIcon(RibbonIconPainter.get_icon("custom component"))
        self.btn_work_plane.setIconSize(QSize(14, 14))
        self.btn_work_plane.setToolTip("Set Work Plane by 3 Points")
        self.btn_work_plane.clicked.connect(lambda: self.work_plane_requested.emit())

        self.member_layout.addWidget(self.lbl_profile)
        self.member_layout.addWidget(self.profile_combo)
        self.member_layout.addWidget(self.lbl_material)
        self.member_layout.addWidget(self.material_combo)
        self.member_layout.addWidget(self.lbl_class)
        self.member_layout.addWidget(self.class_combo)
        self.member_layout.addWidget(self.lbl_dx)
        self.member_layout.addWidget(self.spin_dx)
        self.member_layout.addWidget(self.btn_rotate)
        self.member_layout.addWidget(self.btn_flip)
        self.member_layout.addWidget(self.btn_fit_end)
        self.member_layout.addWidget(self.btn_line_cut)
        self.member_layout.addWidget(self.btn_work_plane)

        # -------------------------------------------------------------
        # B. Bolt Group Mode Sub-Widget (Tekla 2022 Parity)
        # -------------------------------------------------------------
        self.bolt_widget = QWidget(self)
        self.bolt_layout = QHBoxLayout(self.bolt_widget)
        self.bolt_layout.setContentsMargins(0, 0, 0, 0)
        self.bolt_layout.setSpacing(6)

        self.lbl_bolt_tag = QLabel("Bolt:", self.bolt_widget)
        self.lbl_bolt_tag.setStyleSheet("color: #38bdf8; font-weight: bold;")

        self.cb_bolt_size = QComboBox(self.bolt_widget)
        self.cb_bolt_size.setFixedWidth(70)
        self.cb_bolt_size.addItems(["M12", "M16", "M20", "M22", "M24", "M27", "M30", "M36", "1/2\"", "3/4\"", "1\""])
        self.cb_bolt_size.setCurrentText("M20")
        self.cb_bolt_size.setToolTip("Bolt Size / Diameter")
        self.cb_bolt_size.currentTextChanged.connect(self._on_bolt_size_changed)

        self.cb_bolt_std = QComboBox(self.bolt_widget)
        self.cb_bolt_std.setFixedWidth(75)
        self.cb_bolt_std.addItems(["8.8", "8.8X", "10.9", "10.9X", "A325", "A490", "F1554-36"])
        self.cb_bolt_std.setCurrentText("8.8")
        self.cb_bolt_std.setToolTip("Bolt Standard / Grade")
        self.cb_bolt_std.currentTextChanged.connect(self._on_bolt_std_changed)

        self.spin_bolt_tol = QDoubleSpinBox(self.bolt_widget)
        self.spin_bolt_tol.setRange(0.0, 10.0)
        self.spin_bolt_tol.setValue(2.0)
        self.spin_bolt_tol.setSuffix("mm")
        self.spin_bolt_tol.setFixedWidth(65)
        self.spin_bolt_tol.setToolTip("Hole Tolerance (Clearance)")
        self.spin_bolt_tol.valueChanged.connect(self._on_bolt_tol_changed)

        self.cb_bolt_hole = QComboBox(self.bolt_widget)
        self.cb_bolt_hole.setFixedWidth(85)
        self.cb_bolt_hole.addItems(["Std Round", "Slotted X", "Slotted Y", "Oversized"])
        self.cb_bolt_hole.setToolTip("Hole Type")
        self.cb_bolt_hole.currentTextChanged.connect(self._on_bolt_hole_changed)

        self.lbl_dist_x = QLabel("Dx:", self.bolt_widget)
        self.edit_dist_x = QLineEdit("70.0 70.0", self.bolt_widget)
        self.edit_dist_x.setFixedWidth(70)
        self.edit_dist_x.setToolTip("Bolt Spacing Pitch X (e.g. '70 70' or '2*70')")
        self.edit_dist_x.editingFinished.connect(self._on_bolt_dist_x_changed)

        self.lbl_dist_y = QLabel("Dy:", self.bolt_widget)
        self.edit_dist_y = QLineEdit("100.0", self.bolt_widget)
        self.edit_dist_y.setFixedWidth(60)
        self.edit_dist_y.setToolTip("Bolt Spacing Gauge Y (e.g. '100' or '60 60')")
        self.edit_dist_y.editingFinished.connect(self._on_bolt_dist_y_changed)

        # Hardware Assembly Toggles (Tekla Structures 2022 Parity: W1, W2, N1, N2)
        self.btn_washer1 = QPushButton("W1", self.bolt_widget)
        self.btn_washer1.setCheckable(True)
        self.btn_washer1.setChecked(True)
        self.btn_washer1.setFixedWidth(28)
        self.btn_washer1.setToolTip("Washer 1 (Under Head)")
        self.btn_washer1.toggled.connect(self._on_bolt_hardware_toggled)

        self.btn_washer2 = QPushButton("W2", self.bolt_widget)
        self.btn_washer2.setCheckable(True)
        self.btn_washer2.setChecked(True)
        self.btn_washer2.setFixedWidth(28)
        self.btn_washer2.setToolTip("Washer 2 (Under Nut)")
        self.btn_washer2.toggled.connect(self._on_bolt_hardware_toggled)

        self.btn_nut1 = QPushButton("N1", self.bolt_widget)
        self.btn_nut1.setCheckable(True)
        self.btn_nut1.setChecked(True)
        self.btn_nut1.setFixedWidth(28)
        self.btn_nut1.setToolTip("Primary Nut 1")
        self.btn_nut1.toggled.connect(self._on_bolt_hardware_toggled)

        self.btn_nut2 = QPushButton("N2", self.bolt_widget)
        self.btn_nut2.setCheckable(True)
        self.btn_nut2.setChecked(False)
        self.btn_nut2.setFixedWidth(28)
        self.btn_nut2.setToolTip("Lock Nut 2")
        self.btn_nut2.toggled.connect(self._on_bolt_hardware_toggled)

        self.btn_bolt_props = QPushButton("Props...", self.bolt_widget)
        self.btn_bolt_props.setToolTip("Open Full Bolt Properties Dialog")
        self.btn_bolt_props.clicked.connect(lambda: self.bolt_properties_requested.emit())

        self.bolt_layout.addWidget(self.lbl_bolt_tag)
        self.bolt_layout.addWidget(self.cb_bolt_size)
        self.bolt_layout.addWidget(self.cb_bolt_std)
        self.bolt_layout.addWidget(self.spin_bolt_tol)
        self.bolt_layout.addWidget(self.cb_bolt_hole)
        self.bolt_layout.addWidget(self.lbl_dist_x)
        self.bolt_layout.addWidget(self.edit_dist_x)
        self.bolt_layout.addWidget(self.lbl_dist_y)
        self.bolt_layout.addWidget(self.edit_dist_y)
        self.bolt_layout.addWidget(self.btn_washer1)
        self.bolt_layout.addWidget(self.btn_washer2)
        self.bolt_layout.addWidget(self.btn_nut1)
        self.bolt_layout.addWidget(self.btn_nut2)
        self.bolt_layout.addWidget(self.btn_bolt_props)
        self.bolt_widget.hide()

        # -------------------------------------------------------------
        # C. Weld Mode Sub-Widget (Tekla 2022 Parity)
        # -------------------------------------------------------------
        self.weld_widget = QWidget(self)
        self.weld_layout = QHBoxLayout(self.weld_widget)
        self.weld_layout.setContentsMargins(0, 0, 0, 0)
        self.weld_layout.setSpacing(6)

        self.lbl_weld_tag = QLabel("Weld:", self.weld_widget)
        self.lbl_weld_tag.setStyleSheet("color: #00bcd4; font-weight: bold;")

        self.spin_weld_size = QDoubleSpinBox(self.weld_widget)
        self.spin_weld_size.setRange(1.0, 50.0)
        self.spin_weld_size.setValue(6.0)
        self.spin_weld_size.setSuffix("mm")
        self.spin_weld_size.setFixedWidth(70)
        self.spin_weld_size.setToolTip("Weld Throat / Leg Size")
        self.spin_weld_size.valueChanged.connect(self._on_weld_size_changed)

        self.cb_weld_type = QComboBox(self.weld_widget)
        self.cb_weld_type.setFixedWidth(85)
        self.cb_weld_type.addItems(["FILLET", "BEVEL", "SQUARE", "V_GROOVE"])
        self.cb_weld_type.setToolTip("Weld Type")
        self.cb_weld_type.currentTextChanged.connect(self._on_weld_type_changed)

        self.btn_weld_shop = QPushButton("Shop", self.weld_widget)
        self.btn_weld_shop.setCheckable(True)
        self.btn_weld_shop.setChecked(True)
        self.btn_weld_shop.setToolTip("Toggle Workshop Weld vs Site/Field Weld")
        self.btn_weld_shop.toggled.connect(self._on_weld_shop_toggled)

        self.btn_weld_all_around = QPushButton("All-Around", self.weld_widget)
        self.btn_weld_all_around.setCheckable(True)
        self.btn_weld_all_around.setToolTip("Toggle All-Around Contour Weld")
        self.btn_weld_all_around.toggled.connect(self._on_weld_all_around_toggled)

        self.btn_weld_stitch = QPushButton("Stitch", self.weld_widget)
        self.btn_weld_stitch.setCheckable(True)
        self.btn_weld_stitch.setChecked(False)
        self.btn_weld_stitch.setToolTip("Toggle Intermittent Stitch Weld (Chain / Staggered)")
        self.btn_weld_stitch.toggled.connect(self._on_weld_intermittent_toggled)

        self.cb_ndt_type = QComboBox(self.weld_widget)
        self.cb_ndt_type.setFixedWidth(65)
        self.cb_ndt_type.addItems(["NONE", "VT", "MT", "UT", "RT"])
        self.cb_ndt_type.setToolTip("NDT Inspection Method")
        self.cb_ndt_type.currentTextChanged.connect(self._on_weld_ndt_changed)

        self.cb_ndt_status = QComboBox(self.weld_widget)
        self.cb_ndt_status.setFixedWidth(75)
        self.cb_ndt_status.addItems(["UNTESTED", "PASS", "REJECT", "REPAIR"])
        self.cb_ndt_status.setToolTip("NDT Inspection Status (Heatmap Coloring)")
        self.cb_ndt_status.currentTextChanged.connect(self._on_weld_ndt_changed)

        self.spin_weld_len = QDoubleSpinBox(self.weld_widget)
        self.spin_weld_len.setRange(5.0, 50000.0)
        self.spin_weld_len.setValue(100.0)
        self.spin_weld_len.setSuffix("mm")
        self.spin_weld_len.setFixedWidth(80)
        self.spin_weld_len.setToolTip("Weld Bead Length")
        self.spin_weld_len.valueChanged.connect(self._on_weld_length_changed)

        self.btn_weld_props = QPushButton("Props...", self.weld_widget)
        self.btn_weld_props.setToolTip("Open Full Weld Properties Dialog & Symbol Preview")
        self.btn_weld_props.clicked.connect(lambda: self.weld_properties_requested.emit())

        self.weld_layout.addWidget(self.lbl_weld_tag)
        self.weld_layout.addWidget(self.spin_weld_size)
        self.weld_layout.addWidget(self.cb_weld_type)
        self.weld_layout.addWidget(self.btn_weld_shop)
        self.weld_layout.addWidget(self.btn_weld_all_around)
        self.weld_layout.addWidget(self.btn_weld_stitch)
        self.weld_layout.addWidget(self.cb_ndt_type)
        self.weld_layout.addWidget(self.cb_ndt_status)
        self.weld_layout.addWidget(self.spin_weld_len)
        self.weld_layout.addWidget(self.btn_weld_props)
        self.weld_widget.hide()

        # -------------------------------------------------------------
        # D. Two-Element Gap Mode Sub-Widget
        # -------------------------------------------------------------
        self.gap_widget = QWidget(self)
        self.gap_layout = QHBoxLayout(self.gap_widget)
        self.gap_layout.setContentsMargins(0, 0, 0, 0)
        self.gap_layout.setSpacing(4)

        self.lbl_gap_title = QLabel("Gap:", self.gap_widget)
        self.lbl_gap_dist = QLabel("0.0 mm", self.gap_widget)
        self.lbl_gap_dist.setStyleSheet("color: #f59e0b; font-weight: bold;")
        self.btn_gap_10 = QPushButton("10mm", self.gap_widget)
        self.btn_gap_10.setIcon(RibbonIconPainter.get_icon("custom component"))
        self.btn_gap_10.setIconSize(QSize(14, 14))
        self.btn_gap_10.setToolTip("Set Standard Tekla 10mm Erection Clearance Gap")
        self.btn_gap_10.clicked.connect(lambda: self.gap_applied.emit(10.0))
        self.btn_inquire_gap = QPushButton("Inquire", self.gap_widget)
        self.btn_inquire_gap.setIcon(RibbonIconPainter.get_icon("Measure"))
        self.btn_inquire_gap.setIconSize(QSize(14, 14))
        self.btn_inquire_gap.setToolTip("Inquire 3D Orthogonal Distances (dx, dy, dz)")
        self.btn_inquire_gap.clicked.connect(lambda: self.inquire_gap_requested.emit())

        self.gap_layout.addWidget(self.lbl_gap_title)
        self.gap_layout.addWidget(self.lbl_gap_dist)
        self.gap_layout.addWidget(self.btn_gap_10)
        self.gap_layout.addWidget(self.btn_inquire_gap)
        self.gap_widget.hide()

        # Direct Modification (DM) Toggle Button (Tekla 2022 Parity: Shortcut D)
        self.btn_dm = QPushButton("DM", self)
        self.btn_dm.setCheckable(True)
        self.btn_dm.setChecked(False)
        self.btn_dm.setToolTip("Direct Modification (D)")
        self.btn_dm.setFixedWidth(32)
        self.btn_dm.toggled.connect(lambda b: self.direct_modification_toggled.emit(b))

        # Representation Mode (Wireframe to Rendered Solid, Ctrl+1..5)
        self.cb_rep = QComboBox(self)
        self.cb_rep.setFixedWidth(82)
        self.cb_rep.addItems(["Rendered", "Wireframe", "Shaded", "Grayscale", "Selected"])
        self.cb_rep.setToolTip("Representation Display Mode (Ctrl+1..5)")
        self.cb_rep.currentIndexChanged.connect(lambda idx: self.representation_mode_changed.emit(idx + 1))

        # Inquire Object Diagnostics Shortcut (Tekla 2022 Parity: Shift+I)
        self.btn_inquire = QPushButton("?", self)
        self.btn_inquire.setFixedWidth(24)
        self.btn_inquire.setToolTip("Inquire Object Diagnostics (Shift+I)")
        self.btn_inquire.clicked.connect(lambda: self.inquire_requested.emit())

        # Pin Button (Tekla 2022 Contextual Toolbar Pin parity)
        self.is_pinned: bool = False
        self.btn_pin = QPushButton(self)
        self.btn_pin.setIcon(RibbonIconPainter.get_icon("pin"))
        self.btn_pin.setIconSize(QSize(14, 14))
        self.btn_pin.setCheckable(True)
        self.btn_pin.setChecked(False)
        self.btn_pin.setToolTip("Pin Contextual Toolbar position")
        self.btn_pin.toggled.connect(self._on_pin_toggled)

        self.btn_delete = QPushButton(self)
        self.btn_delete.setIcon(RibbonIconPainter.get_icon("delete"))
        self.btn_delete.setIconSize(QSize(16, 16))
        self.btn_delete.setObjectName("btn_mini_delete")
        self.btn_delete.setToolTip("Delete Selected Element")
        self.btn_delete.clicked.connect(lambda: self.delete_requested.emit())

        # Main Layout Assembly
        self.layout.addWidget(self.grip_handle)
        self.layout.addWidget(self.member_widget)
        self.layout.addWidget(self.bolt_widget)
        self.layout.addWidget(self.weld_widget)
        self.layout.addWidget(self.gap_widget)
        self.layout.addWidget(self.btn_dm)
        self.layout.addWidget(self.cb_rep)
        self.layout.addWidget(self.btn_inquire)
        self.layout.addWidget(self.btn_pin)
        self.layout.addWidget(self.btn_delete)

        # Apply Proximity Opacity Effect
        from PySide6.QtWidgets import QGraphicsOpacityEffect
        self.opacity_effect = QGraphicsOpacityEffect(self)
        self.setGraphicsEffect(self.opacity_effect)
        self.opacity_effect.setOpacity(1.0)
        self._is_mouse_over: bool = False

        self.set_theme_mode("dark")
        self.hide()

    def set_proximity_opacity(self, opacity: float) -> None:
        """Sets the opacity based on cursor distance unless the mouse is directly hovering over the toolbar."""
        if getattr(self, '_is_mouse_over', False):
            self.opacity_effect.setOpacity(1.0)
            return
        clamped = max(0.35, min(1.0, float(opacity)))
        self.opacity_effect.setOpacity(clamped)

    def enterEvent(self, event) -> None:
        super().enterEvent(event)
        self._is_mouse_over = True
        self.opacity_effect.setOpacity(1.0)

    def leaveEvent(self, event) -> None:
        super().leaveEvent(event)
        self._is_mouse_over = False

    def _on_pin_toggled(self, checked: bool) -> None:
        self.is_pinned = checked

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_start_pos = event.globalPosition().toPoint() - self.pos()
            event.accept()
        else:
            super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        if getattr(self, "_drag_start_pos", None) and (event.buttons() & Qt.MouseButton.LeftButton):
            new_pos = event.globalPosition().toPoint() - self._drag_start_pos
            if self.parent():
                pw = max(0, self.parent().width() - self.width())
                ph = max(0, self.parent().height() - self.height())
                new_pos.setX(max(0, min(pw, new_pos.x())))
                new_pos.setY(max(0, min(ph, new_pos.y())))
            self.move(new_pos)
            self.is_pinned = True
            if hasattr(self, "btn_pin") and not self.btn_pin.isChecked():
                self.btn_pin.blockSignals(True)
                self.btn_pin.setChecked(True)
                self.btn_pin.blockSignals(False)
            event.accept()
        else:
            super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        self._drag_start_pos = None
        super().mouseReleaseEvent(event)


    def set_theme_mode(self, mode: str = "dark") -> None:
        """Applies stylesheet for dark or light viewport floating theme with modern UI/UX."""
        is_light = (mode == "light")
        bg_color = "rgba(255, 255, 255, 0.98)" if is_light else "rgba(15, 23, 42, 0.96)"
        border_color = "#cbd5e1" if is_light else "rgba(56, 189, 248, 0.45)"
        text_color = "#0f172a" if is_light else "#f8fafc"
        ctrl_bg = "#f1f5f9" if is_light else "#1e293b"
        ctrl_border = "#cbd5e1" if is_light else "#334155"

        self.setStyleSheet(f"""
            QWidget#FloatingMiniToolbar {{
                background-color: {bg_color};
                border: 1px solid {border_color};
                border-radius: 8px;
            }}
            QLabel {{
                color: {text_color};
                font-weight: 600;
                font-size: 11px;
                background: transparent;
            }}
            QComboBox {{
                background-color: {ctrl_bg};
                color: {text_color};
                border: 1px solid {ctrl_border};
                border-radius: 5px;
                padding: 4px 8px;
                font-size: 11px;
                font-weight: 500;
                min-width: 72px;
                min-height: 22px;
            }}
            QComboBox:hover {{
                border-color: #0284c7;
                background-color: {"#e2e8f0" if is_light else "#243247"};
            }}
            QDoubleSpinBox {{
                background-color: {ctrl_bg};
                color: {text_color};
                border: 1px solid {ctrl_border};
                border-radius: 5px;
                padding: 3px 6px;
                font-size: 11px;
                font-weight: 500;
                max-width: 85px;
                min-height: 22px;
            }}
            QDoubleSpinBox:hover, QDoubleSpinBox:focus {{
                border-color: #0284c7;
            }}
            QPushButton {{
                background-color: {ctrl_bg};
                color: {text_color};
                border: 1px solid {ctrl_border};
                border-radius: 5px;
                padding: 4px 9px;
                font-size: 11px;
                font-weight: 600;
                min-height: 22px;
            }}
            QPushButton:hover {{
                background-color: #0284c7;
                color: #ffffff;
                border-color: #38bdf8;
            }}
            QPushButton:pressed {{
                background-color: #0369a1;
            }}
            QPushButton#btn_mini_delete {{
                background-color: #ef4444;
                color: #ffffff;
                border: 1px solid #dc2626;
                padding: 4px 8px;
            }}
            QPushButton#btn_mini_delete:hover {{
                background-color: #dc2626;
                border-color: #b91c1c;
            }}
            QPushButton#btn_mini_delete:pressed {{
                background-color: #991b1b;
            }}
        """)

    def set_element(self, element_dict: Optional[Dict[str, Any]]) -> None:
        """
        Populates toolbar control values to match the given element dictionary
        without emitting change signals recursively.
        Dynamically morphs the HUD between Member, Bolt Group, and Weld modes.
        """
        if not element_dict:
            self.hide()
            return

        self._blocking_signals = True
        try:
            raw_type = str(element_dict.get("type", "")).upper()

            # 1. Bolt Group / Fastener Mode
            if "BOLT" in raw_type or raw_type == "BOLT_GROUP":
                self.member_widget.hide()
                self.weld_widget.hide()
                self.gap_widget.hide()
                self.bolt_widget.show()

                b_size = str(element_dict.get("bolt_size") or element_dict.get("diameter") or "M20")
                if not b_size.startswith("M") and not '"' in b_size:
                    try:
                        b_size = f"M{int(float(b_size))}"
                    except ValueError:
                        pass
                idx_size = self.cb_bolt_size.findText(b_size)
                if idx_size >= 0:
                    self.cb_bolt_size.setCurrentIndex(idx_size)
                else:
                    self.cb_bolt_size.setEditText(b_size)

                b_std = str(element_dict.get("bolt_standard", "8.8"))
                idx_std = self.cb_bolt_std.findText(b_std)
                if idx_std >= 0:
                    self.cb_bolt_std.setCurrentIndex(idx_std)
                else:
                    self.cb_bolt_std.setEditText(b_std)

                tol = float(element_dict.get("tolerance", 2.0) or 2.0)
                self.spin_bolt_tol.setValue(tol)

                htype = str(element_dict.get("hole_type", "Std Round"))
                idx_h = self.cb_bolt_hole.findText(htype)
                if idx_h >= 0:
                    self.cb_bolt_hole.setCurrentIndex(idx_h)

                dist_x = str(element_dict.get("dist_x", "70.0 70.0"))
                dist_y = str(element_dict.get("dist_y", "100.0"))
                self.edit_dist_x.setText(dist_x)
                self.edit_dist_y.setText(dist_y)

                self.btn_washer1.setChecked(bool(element_dict.get("washer1", element_dict.get("has_washer1", True))))
                self.btn_washer2.setChecked(bool(element_dict.get("washer2", element_dict.get("has_washer2", True))))
                self.btn_nut1.setChecked(bool(element_dict.get("nut1", element_dict.get("has_nut1", True))))
                self.btn_nut2.setChecked(bool(element_dict.get("nut2", element_dict.get("has_nut2", False))))

            # 2. Weld Mode
            elif raw_type == "WELD" or "WELD" in raw_type or "WELD" in str(element_dict.get("name", "")).upper() or "shop_weld" in element_dict or raw_type == "FILLET":
                self.member_widget.hide()
                self.bolt_widget.hide()
                self.gap_widget.hide()
                self.weld_widget.show()

                w_size = float(element_dict.get("size", 6.0) or 6.0)
                self.spin_weld_size.setValue(w_size)

                w_type = str(element_dict.get("weld_type", "FILLET")).upper()
                idx_wt = self.cb_weld_type.findText(w_type)
                if idx_wt >= 0:
                    self.cb_weld_type.setCurrentIndex(idx_wt)

                is_shop = bool(element_dict.get("shop_weld", element_dict.get("is_shop_weld", True)))
                self.btn_weld_shop.setChecked(is_shop)
                self.btn_weld_shop.setText("Shop" if is_shop else "Site")

                is_all = bool(element_dict.get("is_all_around", False))
                self.btn_weld_all_around.setChecked(is_all)

                is_stitch = bool(element_dict.get("is_intermittent", element_dict.get("stitch_weld", False)))
                self.btn_weld_stitch.setChecked(is_stitch)

                ndt_t = str(element_dict.get("ndt_type", element_dict.get("ndt_inspection", "NONE"))).upper()
                idx_ndt_t = self.cb_ndt_type.findText(ndt_t)
                if idx_ndt_t >= 0:
                    self.cb_ndt_type.setCurrentIndex(idx_ndt_t)

                ndt_s = str(element_dict.get("ndt_status", "NOT_INSPECTED")).upper()
                idx_ndt_s = self.cb_ndt_status.findText(ndt_s)
                if idx_ndt_s >= 0:
                    self.cb_ndt_status.setCurrentIndex(idx_ndt_s)

                dx = float(element_dict.get("dx", 100.0) or 100.0)
                self.spin_weld_len.setValue(dx)

            # 3. Structural Member Mode (Columns, Beams, Plates, Braces)
            else:
                self.bolt_widget.hide()
                self.weld_widget.hide()
                self.gap_widget.hide()
                self.member_widget.show()

                profile = str(element_dict.get("profile", ""))
                material = str(element_dict.get("material", ""))
                cls_val = str(element_dict.get("class", "1"))
                dx_val = float(element_dict.get("dx_offset", 0.0))

                if profile:
                    idx = self.profile_combo.findText(profile)
                    if idx >= 0:
                        self.profile_combo.setCurrentIndex(idx)
                    else:
                        self.profile_combo.setEditText(profile)

                if material:
                    idx = self.material_combo.findText(material)
                    if idx >= 0:
                        self.material_combo.setCurrentIndex(idx)
                    else:
                        self.material_combo.setEditText(material)

                class_str = f"Class {cls_val}" if not cls_val.startswith("Class ") else cls_val
                idx = self.class_combo.findText(class_str)
                if idx >= 0:
                    self.class_combo.setCurrentIndex(idx)
                else:
                    idx_num = self.class_combo.findText(f"Class {cls_val}")
                    if idx_num >= 0:
                        self.class_combo.setCurrentIndex(idx_num)

                self.spin_dx.setValue(dx_val)

        finally:
            self._blocking_signals = False

    def set_gap_info(self, gap_info: Optional[Dict[str, Any]]) -> None:
        """
        Configures toolbar for 2-element gap inspection / adjustment.
        """
        if not gap_info:
            self.gap_widget.hide()
            self._set_single_element_controls_visible(True)
            return

        dist = gap_info.get("gap_distance", 0.0)
        is_clash = gap_info.get("is_clashing", False)
        if is_clash:
            pen = gap_info.get("penetration", 0.0)
            self.lbl_gap_dist.setText(f"CLASH ({pen:.1f}mm)")
            self.lbl_gap_dist.setStyleSheet("color: #ef4444; font-weight: bold;")
        else:
            self.lbl_gap_dist.setText(f"{dist:.1f} mm")
            self.lbl_gap_dist.setStyleSheet("color: #f59e0b; font-weight: bold;")

        self.gap_widget.show()

    def _set_single_element_controls_visible(self, visible: bool) -> None:
        self.member_widget.setVisible(visible)

    def _on_profile_changed(self, text: str) -> None:
        if not self._blocking_signals and text:
            self.profile_changed.emit(text)

    def _on_material_changed(self, text: str) -> None:
        if not self._blocking_signals and text:
            self.material_changed.emit(text)

    def _on_class_changed(self, text: str) -> None:
        if not self._blocking_signals and text:
            cls_val = text.replace("Class ", "").strip()
            self.class_changed.emit(cls_val)

    def _on_dx_changed(self, val: float) -> None:
        if not self._blocking_signals:
            self.dx_changed.emit(val)

    # -------------------------------------------------------------
    # Fastener Event Handlers (Tekla Structures 2022 Parity)
    # -------------------------------------------------------------
    def _on_bolt_size_changed(self, text: str) -> None:
        if not self._blocking_signals and text:
            self.bolt_size_changed.emit(text)

    def _on_bolt_std_changed(self, text: str) -> None:
        if not self._blocking_signals and text:
            self.bolt_standard_changed.emit(text)

    def _on_bolt_tol_changed(self, val: float) -> None:
        if not self._blocking_signals:
            self.bolt_tolerance_changed.emit(val)

    def _on_bolt_hole_changed(self, text: str) -> None:
        if not self._blocking_signals and text:
            self.bolt_hole_type_changed.emit(text)

    def _on_bolt_dist_x_changed(self) -> None:
        if not self._blocking_signals:
            self.bolt_dist_x_changed.emit(self.edit_dist_x.text().strip())

    def _on_bolt_dist_y_changed(self) -> None:
        if not self._blocking_signals:
            self.bolt_dist_y_changed.emit(self.edit_dist_y.text().strip())

    def _on_weld_size_changed(self, val: float) -> None:
        if not self._blocking_signals:
            self.weld_size_changed.emit(val)

    def _on_weld_type_changed(self, text: str) -> None:
        if not self._blocking_signals and text:
            self.weld_type_changed.emit(text)

    def _on_weld_shop_toggled(self, checked: bool) -> None:
        self.btn_weld_shop.setText("Shop" if checked else "Site")
        if not self._blocking_signals:
            self.weld_shop_toggled.emit(checked)

    def _on_weld_all_around_toggled(self, checked: bool) -> None:
        if not self._blocking_signals:
            self.weld_all_around_toggled.emit(checked)

    def _on_weld_length_changed(self, val: float) -> None:
        if not self._blocking_signals:
            self.weld_length_changed.emit(val)

    def _on_bolt_hardware_toggled(self, _checked: bool) -> None:
        if not self._blocking_signals:
            hw_dict = {
                "has_washer1": self.btn_washer1.isChecked(),
                "washer1": self.btn_washer1.isChecked(),
                "has_washer2": self.btn_washer2.isChecked(),
                "washer2": self.btn_washer2.isChecked(),
                "has_nut1": self.btn_nut1.isChecked(),
                "nut1": self.btn_nut1.isChecked(),
                "has_nut2": self.btn_nut2.isChecked(),
                "nut2": self.btn_nut2.isChecked(),
            }
            self.bolt_hardware_changed.emit(hw_dict)

    def _on_weld_intermittent_toggled(self, checked: bool) -> None:
        if not self._blocking_signals:
            self.weld_intermittent_toggled.emit(checked)

    def _on_weld_ndt_changed(self, _val: str) -> None:
        if not self._blocking_signals:
            self.weld_ndt_changed.emit(
                self.cb_ndt_type.currentText().strip(),
                self.cb_ndt_status.currentText().strip()
            )


