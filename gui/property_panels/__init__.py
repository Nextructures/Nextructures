"""
OpenBIM Property Panels Package.
Tekla Structures 2022+ Parity Element Property Panels.
"""

from .tekla_element_panel_base import TeklaElementPanelBase, TEKLA_CLASS_COLORS
from .tekla_beam_column_panel import TeklaBeamColumnPanel
from .tekla_bolt_panel import TeklaBoltPanel
from .tekla_weld_panel import TeklaWeldPanel
from .tekla_plate_panel import TeklaPlatePanel
from .tekla_polybeam_panel import TeklaPolybeamPanel
from .tekla_property_inspector import TeklaPropertyInspector

__all__ = [
    "TeklaElementPanelBase",
    "TEKLA_CLASS_COLORS",
    "TeklaBeamColumnPanel",
    "TeklaBoltPanel",
    "TeklaWeldPanel",
    "TeklaPlatePanel",
    "TeklaPolybeamPanel",
    "TeklaPropertyInspector",
]
