"""core/drafting_symbols_engine.py
Tekla Structures 2022 Drawing 2D Drafting & Standard Symbols Library Engine.
Implements lines, arcs, revision clouds, text boxes, and standard symbols (North arrow, level datum).
Strictly adheres to Zero-Emoji Policy.
"""

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional, Tuple
import math

@dataclass
class RevisionCloud:
    """Revision cloud bounding polygon with scallop bulges."""
    cloud_id: int
    revision_mark: str                 # "A", "B", "C"
    polygon_pts: List[Tuple[float, float]]
    arc_radius: float = 8.0            # mm
    color: str = "#ef4444"             # Red revision cloud

    def generate_scallop_arcs(self) -> List[Dict[str, Any]]:
        """Generates scallop bulge circular arcs connecting polygon vertices."""
        arcs = []
        n = len(self.polygon_pts)
        for i in range(n):
            p1 = self.polygon_pts[i]
            p2 = self.polygon_pts[(i + 1) % n]
            
            dx = p2[0] - p1[0]
            dy = p2[1] - p1[1]
            seg_len = math.sqrt(dx*dx + dy*dy)
            
            # Subdivide segment into ~15mm scallops
            num_scallops = max(1, int(seg_len / 15.0))
            step_t = 1.0 / num_scallops
            
            for j in range(num_scallops):
                t1 = j * step_t
                t2 = (j + 1) * step_t
                sp1 = (p1[0] + t1 * dx, p1[1] + t1 * dy)
                sp2 = (p1[0] + t2 * dx, p1[1] + t2 * dy)
                
                # Arc bulge outward
                mx = (sp1[0] + sp2[0]) / 2.0
                my = (sp1[1] + sp2[1]) / 2.0
                # Normal vector
                nx = -dy / (seg_len or 1.0)
                ny = dx / (seg_len or 1.0)
                peak = (mx + nx * self.arc_radius, my + ny * self.arc_radius)
                arcs.append({
                    "start": sp1,
                    "peak": peak,
                    "end": sp2,
                })
        return arcs

@dataclass
class SymbolInstance:
    """Standard symbol placed on drawing sheet."""
    symbol_name: str                   # "NORTH_ARROW", "LEVEL_DATUM", "CENTERLINE"
    position: Tuple[float, float]
    rotation_deg: float = 0.0
    scale: float = 1.0

class DraftingSymbolsEngine:
    """Manages 2D drafting entities and standard symbols."""

    def __init__(self):
        self.clouds: Dict[int, RevisionCloud] = {}
        self.symbols: List[SymbolInstance] = []

    def create_revision_cloud(
        self,
        cloud_id: int,
        revision_mark: str,
        polygon: List[Tuple[float, float]],
    ) -> RevisionCloud:
        rc = RevisionCloud(cloud_id=cloud_id, revision_mark=revision_mark, polygon_pts=polygon)
        self.clouds[cloud_id] = rc
        return rc

    def add_north_arrow(self, position: Tuple[float, float], rotation_deg: float = 0.0) -> SymbolInstance:
        sym = SymbolInstance(symbol_name="NORTH_ARROW", position=position, rotation_deg=rotation_deg)
        self.symbols.append(sym)
        return sym

    def add_level_datum(self, position: Tuple[float, float], elevation_m: float) -> Dict[str, Any]:
        """Creates standard level datum triangle symbol and text (+EL. 3.000)."""
        text = f"+EL. {elevation_m:.3f}" if elevation_m >= 0 else f"-EL. {abs(elevation_m):.3f}"
        return {
            "symbol": "LEVEL_DATUM",
            "position": position,
            "triangle_pts": [
                position,
                (position[0] - 5.0, position[1] + 8.0),
                (position[0] + 5.0, position[1] + 8.0),
            ],
            "text": text,
            "text_position": (position[0] + 8.0, position[1] + 4.0),
        }

drafting_symbols_engine = DraftingSymbolsEngine()
