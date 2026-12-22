"""core/diagram_visualizer_engine.py
Tekla Structures 2022 3D Moment, Shear, and Axial Force Diagram Visualizer.
Generates 3D polygonal vertices and peak callouts for viewport overlay.
Strictly adheres to Zero-Emoji Policy.
"""

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional, Tuple
import math

from core.fea_solver_engine import MemberAnalysisResult, MemberInternalForces

@dataclass
class DiagramPolyline:
    """3D diagram outline and filled polygon for viewport rendering."""
    bar_id: int
    diagram_type: str                  # "MOMENT_MY", "SHEAR_VZ", "AXIAL_N"
    color: str                         # Hex or rgba
    baseline_pts: List[Tuple[float, float, float]]
    diagram_pts: List[Tuple[float, float, float]]
    max_value_callout: str
    max_value_pos: Tuple[float, float, float]

class DiagramVisualizerEngine:
    """Computes 3D vertices for analytical force diagram overlays in viewport."""

    def __init__(self, scale_m: float = 2.0, scale_v: float = 1.0, scale_n: float = 0.5):
        self.scale_m = scale_m  # mm drawing height per kNm
        self.scale_v = scale_v  # mm drawing height per kN
        self.scale_n = scale_n  # mm drawing height per kN

    def generate_moment_diagram(
        self,
        bar_start: Tuple[float, float, float],
        bar_end: Tuple[float, float, float],
        result: MemberAnalysisResult,
        normal_offset: Tuple[float, float, float] = (0.0, 0.0, 1.0)
    ) -> DiagramPolyline:
        """Generates bending moment My diagram polygon along bar axis."""
        baseline = []
        diagram = []
        
        dx = bar_end[0] - bar_start[0]
        dy = bar_end[1] - bar_start[1]
        dz = bar_end[2] - bar_start[2]
        L = math.sqrt(dx*dx + dy*dy + dz*dz)
        if L <= 0:
            L = 1.0
        dir_x, dir_y, dir_z = dx/L, dy/L, dz/L
        
        # Up-vector perpendicular to bar
        nx, ny, nz = normal_offset
        
        max_val = 0.0
        max_pt = bar_start

        for st in result.stations:
            t = st.station_x / L
            bx = bar_start[0] + t * dx
            by = bar_start[1] + t * dy
            bz = bar_start[2] + t * dz
            baseline.append((bx, by, bz))
            
            # Offset height proportional to moment value
            offset_h = st.moment_my_knm * self.scale_m
            px = bx + nx * offset_h
            py = by + ny * offset_h
            pz = bz + nz * offset_h
            diagram.append((px, py, pz))
            
            if abs(st.moment_my_knm) > abs(max_val):
                max_val = st.moment_my_knm
                max_pt = (px, py, pz)

        return DiagramPolyline(
            bar_id=result.bar_id,
            diagram_type="MOMENT_MY",
            color="#22c55e",  # Green
            baseline_pts=baseline,
            diagram_pts=diagram,
            max_value_callout=f"Max M = {max_val:.1f} kNm",
            max_value_pos=max_pt,
        )

    def generate_shear_diagram(
        self,
        bar_start: Tuple[float, float, float],
        bar_end: Tuple[float, float, float],
        result: MemberAnalysisResult,
        normal_offset: Tuple[float, float, float] = (0.0, 0.0, 1.0)
    ) -> DiagramPolyline:
        """Generates shear force Vz diagram polygon along bar axis."""
        baseline = []
        diagram = []
        
        dx = bar_end[0] - bar_start[0]
        dy = bar_end[1] - bar_start[1]
        dz = bar_end[2] - bar_start[2]
        L = math.sqrt(dx*dx + dy*dy + dz*dz) or 1.0
        nx, ny, nz = normal_offset
        
        max_val = 0.0
        max_pt = bar_start

        for st in result.stations:
            t = st.station_x / L
            bx = bar_start[0] + t * dx
            by = bar_start[1] + t * dy
            bz = bar_start[2] + t * dz
            baseline.append((bx, by, bz))
            
            offset_h = st.shear_vz_kn * self.scale_v
            px = bx + nx * offset_h
            py = by + ny * offset_h
            pz = bz + nz * offset_h
            diagram.append((px, py, pz))
            
            if abs(st.shear_vz_kn) > abs(max_val):
                max_val = st.shear_vz_kn
                max_pt = (px, py, pz)

        return DiagramPolyline(
            bar_id=result.bar_id,
            diagram_type="SHEAR_VZ",
            color="#f97316",  # Orange
            baseline_pts=baseline,
            diagram_pts=diagram,
            max_value_callout=f"Max V = {max_val:.1f} kN",
            max_value_pos=max_pt,
        )

diagram_visualizer_engine = DiagramVisualizerEngine()
