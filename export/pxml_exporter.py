"""export/pxml_exporter.py
Tekla Structures 2022 Progress XML (PXML) Precast Carousel Plant Export Engine.
Generates XML machine code for precast circulation carousel shuttering and welding robots.
Strictly adheres to Zero-Emoji Policy.
"""

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional, Tuple
import xml.etree.ElementTree as ET
from xml.dom import minidom

@dataclass
class PrecastPanelPxmlData:
    """Precast wall or slab panel data for PXML carousel fabrication."""
    element_id: int
    piece_mark: str
    element_type: str                  # "SolidWall", "DoubleWall", "FloorSlab", "SandwichWall"
    length: float                      # mm
    width: float                       # mm
    thickness: float                   # mm
    concrete_grade: str = "C30/37"
    contour_points: List[Tuple[float, float]] = field(default_factory=list)
    openings: List[Dict[str, float]] = field(default_factory=list)

class PxmlExporter:
    """Produces standardized Progress XML (.pxml) machine exchange files."""

    def export_pxml_string(
        self,
        order_number: str,
        project_name: str,
        panels: List[PrecastPanelPxmlData]
    ) -> str:
        """Exports PXML string formatted for precast production carousel robots."""
        root = ET.Element("PXML", version="2.4")
        
        # Header
        header = ET.SubElement(root, "Header")
        ET.SubElement(header, "ProjectName").text = project_name
        ET.SubElement(header, "OrderNumber").text = order_number
        ET.SubElement(header, "Generator").text = "OpenBIM Tekla 2022 Parity Engine"
        
        # Product items
        order = ET.SubElement(root, "Order", id=order_number)
        for p in panels:
            product = ET.SubElement(order, "Product", id=str(p.element_id))
            ET.SubElement(product, "PieceMark").text = p.piece_mark
            ET.SubElement(product, "Type").text = p.element_type
            ET.SubElement(product, "ConcreteGrade").text = p.concrete_grade
            
            # Dimensions
            dims = ET.SubElement(product, "Dimensions")
            ET.SubElement(dims, "Length").text = f"{p.length:.1f}"
            ET.SubElement(dims, "Width").text = f"{p.width:.1f}"
            ET.SubElement(dims, "Thickness").text = f"{p.thickness:.1f}"
            
            # Shuttering Outer Contour
            shutter = ET.SubElement(product, "Shuttering")
            contour = ET.SubElement(shutter, "OuterContour")
            pts = p.contour_points or [
                (0.0, 0.0), (p.length, 0.0), (p.length, p.width), (0.0, p.width)
            ]
            for pt in pts:
                ET.SubElement(contour, "Point", x=f"{pt[0]:.1f}", y=f"{pt[1]:.1f}")
                
            # Openings (windows/doors/recesses)
            if p.openings:
                openings_elem = ET.SubElement(product, "Openings")
                for op in p.openings:
                    ET.SubElement(
                        openings_elem,
                        "Opening",
                        x=f"{op.get('x', 0):.1f}",
                        y=f"{op.get('y', 0):.1f}",
                        w=f"{op.get('w', 0):.1f}",
                        h=f"{op.get('h', 0):.1f}"
                    )

        # Pretty print XML
        raw_xml = ET.tostring(root, encoding="utf-8")
        parsed = minidom.parseString(raw_xml)
        return parsed.toprettyxml(indent="  ")

pxml_exporter = PxmlExporter()
