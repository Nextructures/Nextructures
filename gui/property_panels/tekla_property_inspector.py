"""
tekla_property_inspector.py

Tekla Structures 2022+ Parity Property Inspector Dock for OpenBIM.
Features:
- Polymorphic adaptation for Column, Beam, Bolt Group, Weld, Contour Plate, and Polybeam.
- Dynamic panel switching based on 3D selection events.
- Multi-selection aggregation with '*varies*' detection.
- Signature Tekla checkbox-driven selective bulk modification.
- Emits 'properties_applied(modified_dict, target_ids)' signal to update 3D model engine.
"""

from __future__ import annotations
from typing import Optional, Dict, Any, List
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QStackedWidget, QLabel, QFrame
)
from PySide6.QtCore import Qt, Signal

from .tekla_element_panel_base import TeklaElementPanelBase
from .tekla_beam_column_panel import TeklaBeamColumnPanel
from .tekla_bolt_panel import TeklaBoltPanel
from .tekla_weld_panel import TeklaWeldPanel
from .tekla_plate_panel import TeklaPlatePanel
from .tekla_polybeam_panel import TeklaPolybeamPanel


class TeklaPropertyInspector(QWidget):
    """
    Master dockable Property Inspector for OpenBIM / NexTructures.
    Maintains synchronized polymorphic panels matching Tekla Structures 2022.
    """
    properties_applied = Signal(dict, list)  # (modified_fields, target_ids)
    property_modified = Signal(str, object)  # (key, value)
    property_changed = Signal(dict)
    delete_requested = Signal()

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.model_dir: Optional[str] = None
        self.selected_objects: List[Dict[str, Any]] = []
        self.active_type: str = "BEAM"

        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(2, 2, 2, 2)
        self.layout.setSpacing(4)

        # Status summary bar
        self.summary_bar = QWidget()
        s_layout = QHBoxLayout(self.summary_bar)
        s_layout.setContentsMargins(6, 4, 6, 4)
        self.lbl_selection = QLabel("No Object Selected")
        self.lbl_selection.setStyleSheet("font-weight: bold; color: #38bdf8; font-size: 11px;")
        s_layout.addWidget(self.lbl_selection)
        self.layout.addWidget(self.summary_bar)

        # Stacked container holding polymorphic panels
        self.stacked_widget = QStackedWidget(self)

        # Instantiate panels
        self.panel_beam = TeklaBeamColumnPanel(element_type="BEAM", parent=self)
        self.panel_column = TeklaBeamColumnPanel(element_type="COLUMN", parent=self)
        self.panel_bolt = TeklaBoltPanel(parent=self)
        self.panel_weld = TeklaWeldPanel(parent=self)
        self.panel_plate = TeklaPlatePanel(parent=self)
        self.panel_polybeam = TeklaPolybeamPanel(parent=self)

        self.panel_map: Dict[str, TeklaElementPanelBase] = {
            "BEAM": self.panel_beam,
            "COLUMN": self.panel_column,
            "BOLT": self.panel_bolt,
            "BOLT_GROUP": self.panel_bolt,
            "FASTENER": self.panel_bolt,
            "WELD": self.panel_weld,
            "PLATE": self.panel_plate,
            "CONTOUR_PLATE": self.panel_plate,
            "POLYBEAM": self.panel_polybeam,
        }

        # Wire signals from all panels
        for panel in set(self.panel_map.values()):
            self.stacked_widget.addWidget(panel)
            panel.apply_requested.connect(self._on_panel_apply)
            panel.property_modified.connect(self.property_modified.emit)

        # Standby empty widget
        self.standby_widget = QWidget()
        standby_layout = QVBoxLayout(self.standby_widget)
        standby_layout.addStretch()
        lbl_empty = QLabel("Select an element in 3D Viewport or Model Tree to inspect properties.")
        lbl_empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_empty.setStyleSheet("color: #64748b; font-size: 12px; padding: 20px;")
        lbl_empty.setWordWrap(True)
        standby_layout.addWidget(lbl_empty)
        standby_layout.addStretch()
        self.stacked_widget.addWidget(self.standby_widget)

        self.layout.addWidget(self.stacked_widget, 1)
        self.stacked_widget.setCurrentWidget(self.standby_widget)

    def set_model_dir(self, model_dir: str) -> None:
        self.model_dir = model_dir
        for panel in set(self.panel_map.values()):
            panel.model_dir = model_dir

    def set_selected_objects(self, objects: List[Dict[str, Any]]) -> None:
        """Sets active objects and automatically switches to the matching polymorphic panel."""
        self.selected_objects = list(objects or [])
        if not self.selected_objects:
            self.lbl_selection.setText("No Object Selected")
            self.stacked_widget.setCurrentWidget(self.standby_widget)
            return

        count = len(self.selected_objects)
        first_obj = self.selected_objects[0]
        obj_type = self._determine_object_type(first_obj)
        self.active_type = obj_type

        panel = self.panel_map.get(obj_type, self.panel_beam)
        self.stacked_widget.setCurrentWidget(panel)

        if count == 1:
            name = first_obj.get("name") or first_obj.get("profile") or f"Object #{first_obj.get('id', '')}"
            self.lbl_selection.setText(f"{obj_type}: {name}")
            panel.load_from_dict(first_obj, varies_keys=[])
        else:
            self.lbl_selection.setText(f"{obj_type} ({count} objects selected)")
            merged_dict, varies_keys = self._merge_multi_properties(self.selected_objects)
            panel.load_from_dict(merged_dict, varies_keys=varies_keys)

    def _determine_object_type(self, obj: Dict[str, Any]) -> str:
        raw_type = str(obj.get("type", "")).upper()
        name = str(obj.get("name", "")).upper()
        prof = str(obj.get("profile", "")).upper()

        if "BOLT" in raw_type or "FASTENER" in raw_type or "SCREW" in raw_type or "bolt_size" in obj:
            return "BOLT"
        if ("WELD" in raw_type or "WELD" in name or "FILLET" in raw_type or "GROOVE" in raw_type
                or "shop_weld" in obj or "size_above" in obj or "weld_type" in obj):
            return "WELD"
        if "COLUMN" in raw_type or ("COL" in name and "WELD" not in name and "BOLT" not in name):
            return "COLUMN"
        if "PLATE" in raw_type or "CONTOUR_PLATE" in raw_type or "SLAB" in raw_type or prof.startswith("PL"):
            return "PLATE"
        if "POLYBEAM" in raw_type:
            return "POLYBEAM"
        return "BEAM"

    def _merge_multi_properties(self, objects: List[Dict[str, Any]]) -> tuple[Dict[str, Any], List[str]]:
        if not objects:
            return {}, []
        first = objects[0]
        common: Dict[str, Any] = dict(first)
        varies_keys: List[str] = []

        all_keys = set(first.keys())
        for obj in objects[1:]:
            all_keys.update(obj.keys())

        for k in all_keys:
            val0 = first.get(k)
            for obj in objects[1:]:
                if obj.get(k) != val0:
                    varies_keys.append(k)
                    break

        return common, list(set(varies_keys))

    def _on_panel_apply(self, checked_data: Dict[str, Any]) -> None:
        if not self.selected_objects:
            return
        target_ids = [obj.get("id") for obj in self.selected_objects if obj.get("id") is not None]
        self.properties_applied.emit(checked_data, target_ids)
        if target_ids:
            merged_data = dict(checked_data)
            merged_data["id"] = target_ids[0]
            self.property_changed.emit(merged_data)

    def update_selection(self, objects: List[Dict[str, Any]]) -> None:
        """Alias for set_selected_objects for MainWindow API compatibility."""
        self.set_selected_objects(objects)

    def update_properties(self, obj: Optional[Dict[str, Any]]) -> None:
        """Alias for set_selected_objects([obj]) for MainWindow API compatibility."""
        if obj:
            self.set_selected_objects([obj])
        else:
            self.set_selected_objects([])

    def get_active_panel(self) -> Optional[TeklaElementPanelBase]:
        widget = self.stacked_widget.currentWidget()
        if isinstance(widget, TeklaElementPanelBase):
            return widget
        return None

    def get_active_object_type(self) -> str:
        return self.active_type
