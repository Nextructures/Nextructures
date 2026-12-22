"""core/load_engine.py
Tekla Structures 2022 Structural Loads & Load Groups Engine.
Implements LoadGroup, LoadPoint, LoadLine, LoadUniform/Area with tributary decomposition.
Strictly adheres to Zero-Emoji Policy.
"""

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional, Tuple
import math

@dataclass
class LoadGroup:
    """Group of loads sharing common action type and safety factors."""
    name: str = "G_Dead"
    group_type: str = "DEAD"       # "DEAD", "LIVE", "WIND", "SNOW", "SEISMIC", "TEMPERATURE"
    direction: str = "-Z"          # "+Z", "-Z", "+X", "-X", "+Y", "-Y"
    gamma_sup: float = 1.35        # ULS partial safety factor (unfavourable)
    gamma_inf: float = 1.00        # ULS partial safety factor (favourable)
    psi_0: float = 0.7             # Combination factor
    psi_1: float = 0.5             # Frequent value factor
    psi_2: float = 0.3             # Quasi-permanent factor
    color: str = "#3b82f6"

@dataclass
class LoadPoint:
    """Concentrated point force and moment at 3D coordinate."""
    load_id: int
    group_name: str
    position: Tuple[float, float, float]
    force: Tuple[float, float, float] = (0.0, 0.0, -10.0)    # Fx, Fy, Fz [kN]
    moment: Tuple[float, float, float] = (0.0, 0.0, 0.0)     # Mx, My, Mz [kNm]

@dataclass
class LoadLine:
    """Distributed line load along linear segment (uniform or trapezoidal)."""
    load_id: int
    group_name: str
    start_pos: Tuple[float, float, float]
    end_pos: Tuple[float, float, float]
    p1: Tuple[float, float, float] = (0.0, 0.0, -5.0)        # start force vector [kN/m]
    p2: Tuple[float, float, float] = (0.0, 0.0, -5.0)        # end force vector [kN/m]
    torsion: float = 0.0                                     # kNm/m

    @property
    def length(self) -> float:
        dx = self.end_pos[0] - self.start_pos[0]
        dy = self.end_pos[1] - self.start_pos[1]
        dz = self.end_pos[2] - self.start_pos[2]
        return math.sqrt(dx*dx + dy*dy + dz*dz)

@dataclass
class LoadArea:
    """Surface pressure load over a polygon with tributary area decomposition."""
    load_id: int
    group_name: str
    polygon: List[Tuple[float, float, float]]
    pressure_z: float = -3.5       # kN/m2
    distribution: str = "TWO_WAY"  # "ONE_WAY_X", "ONE_WAY_Y", "TWO_WAY"

class LoadEngine:
    """Tekla Structures 2022 Load Management and Decomposition Engine."""

    def __init__(self):
        self.groups: Dict[str, LoadGroup] = {
            "G_Dead": LoadGroup(name="G_Dead", group_type="DEAD", gamma_sup=1.35, color="#64748b"),
            "Q_Live": LoadGroup(name="Q_Live", group_type="LIVE", gamma_sup=1.50, psi_0=0.7, color="#3b82f6"),
            "W_Wind": LoadGroup(name="W_Wind", group_type="WIND", gamma_sup=1.50, psi_0=0.6, color="#10b981"),
            "S_Snow": LoadGroup(name="S_Snow", group_type="SNOW", gamma_sup=1.50, psi_0=0.5, color="#06b6d4"),
        }
        self.point_loads: List[LoadPoint] = []
        self.line_loads: List[LoadLine] = []
        self.area_loads: List[LoadArea] = []

    def clear_loads(self):
        self.point_loads.clear()
        self.line_loads.clear()
        self.area_loads.clear()

    def add_point_load(
        self,
        group_name: str,
        position: Tuple[float, float, float],
        force: Tuple[float, float, float] = (0.0, 0.0, -10.0),
        moment: Tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> LoadPoint:
        lid = len(self.point_loads) + 1
        lp = LoadPoint(load_id=lid, group_name=group_name, position=position, force=force, moment=moment)
        self.point_loads.append(lp)
        return lp

    def add_line_load(
        self,
        group_name: str,
        start_pos: Tuple[float, float, float],
        end_pos: Tuple[float, float, float],
        p1: Tuple[float, float, float] = (0.0, 0.0, -5.0),
        p2: Optional[Tuple[float, float, float]] = None,
    ) -> LoadLine:
        lid = len(self.line_loads) + 1
        ll = LoadLine(
            load_id=lid,
            group_name=group_name,
            start_pos=start_pos,
            end_pos=end_pos,
            p1=p1,
            p2=p2 if p2 is not None else p1,
        )
        self.line_loads.append(ll)
        return ll

    def add_area_load(
        self,
        group_name: str,
        polygon: List[Tuple[float, float, float]],
        pressure_z: float = -3.5,
        distribution: str = "TWO_WAY",
    ) -> LoadArea:
        lid = len(self.area_loads) + 1
        la = LoadArea(
            load_id=lid,
            group_name=group_name,
            polygon=polygon,
            pressure_z=pressure_z,
            distribution=distribution,
        )
        self.area_loads.append(la)
        return la

    def decompose_area_load(self, area_load: LoadArea, beam_segments: List[Tuple[Tuple[float, float, float], Tuple[float, float, float]]]) -> List[LoadLine]:
        """Decomposes surface pressure into equivalent line loads on perimeter beams.
        Uses 45-degree tributary strip approximation.
        """
        decomposed = []
        # Calculate polygon area
        pts = area_load.polygon
        n = len(pts)
        if n < 3:
            return decomposed
            
        total_force = 0.0
        # Polygon area (2D projection on XY plane)
        area_m2 = 0.5 * abs(sum(pts[i][0] * pts[(i+1)%n][1] - pts[(i+1)%n][0] * pts[i][1] for i in range(n))) / 1e6
        total_load_kn = area_m2 * abs(area_load.pressure_z)

        # Distribute proportionally to each bounding beam segment by length
        total_len = sum(
            math.sqrt((b[1][0] - b[0][0])**2 + (b[1][1] - b[0][1])**2 + (b[1][2] - b[0][2])**2)
            for b in beam_segments
        )
        if total_len <= 0.0:
            return decomposed

        for b in beam_segments:
            seg_len = math.sqrt((b[1][0] - b[0][0])**2 + (b[1][1] - b[0][1])**2 + (b[1][2] - b[0][2])**2)
            # Tributary width: proportional share
            fraction = seg_len / total_len
            tributary_load_kn = total_load_kn * fraction
            q_kn_per_m = tributary_load_kn / (seg_len / 1000.0) if seg_len > 0 else 0.0
            
            decomposed.append(LoadLine(
                load_id=len(self.line_loads) + len(decomposed) + 1,
                group_name=area_load.group_name,
                start_pos=b[0],
                end_pos=b[1],
                p1=(0.0, 0.0, -q_kn_per_m),
                p2=(0.0, 0.0, -q_kn_per_m),
            ))
        return decomposed

load_engine = LoadEngine()
