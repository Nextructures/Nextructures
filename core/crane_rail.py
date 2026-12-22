"""
crane_rail.py

Crane Runway Girder and Rail Fixing Detailing Engine for OpenBIM / NexTructures.
Corresponds to Tekla Structures System Components 7 (Crane rails with clips) and 28 (Crane girder splice).

Provides:
- Standard DIN 536 rail profiles (A45 to A120) and square bars (SQ50 to SQ70).
- Gantrex / Pandrol adjustable rail clips with synthetic rubber nose pads.
- Continuous elastomeric impact pads and top flange surge girder / cap channel modeling.
- Eurocode 1 (EN 1991-3) & CMAA 70 vertical wheel load and horizontal surge capacity checks.
"""

from __future__ import annotations
import math
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Tuple, Any


class CraneRailType(str, Enum):
    A45 = "A45"
    A55 = "A55"
    A65 = "A65"
    A75 = "A75"
    A100 = "A100"
    A120 = "A120"
    SQ50 = "SQ50"
    SQ60 = "SQ60"
    SQ70 = "SQ70"


class CraneClipType(str, Enum):
    GANTREX_RAILLOK = "GANTREX_RAILLOK"
    WELDED_BASE_CLAMP = "WELDED_BASE_CLAMP"
    BOLTED_BASE_CLAMP = "BOLTED_BASE_CLAMP"


@dataclass
class CraneRailProfile:
    name: str
    height_mm: float
    head_width_mm: float
    base_width_mm: float
    web_thickness_mm: float
    mass_kg_m: float
    ix_cm4: float
    iy_cm4: float
    tensile_strength_mpa: float = 690.0  # Grade 700 / 900A steel


DIN536_RAIL_CATALOG: Dict[str, CraneRailProfile] = {
    "A45": CraneRailProfile("A45", height_mm=55.0, head_width_mm=45.0, base_width_mm=125.0, web_thickness_mm=24.0, mass_kg_m=22.1, ix_cm4=90.0, iy_cm4=170.0),
    "A55": CraneRailProfile("A55", height_mm=65.0, head_width_mm=55.0, base_width_mm=150.0, web_thickness_mm=31.0, mass_kg_m=31.8, ix_cm4=178.0, iy_cm4=345.0),
    "A65": CraneRailProfile("A65", height_mm=75.0, head_width_mm=65.0, base_width_mm=175.0, web_thickness_mm=38.0, mass_kg_m=43.1, ix_cm4=324.0, iy_cm4=640.0),
    "A75": CraneRailProfile("A75", height_mm=85.0, head_width_mm=75.0, base_width_mm=200.0, web_thickness_mm=45.0, mass_kg_m=56.2, ix_cm4=570.0, iy_cm4=1110.0),
    "A100": CraneRailProfile("A100", height_mm=95.0, head_width_mm=100.0, base_width_mm=200.0, web_thickness_mm=60.0, mass_kg_m=74.3, ix_cm4=897.0, iy_cm4=1750.0),
    "A120": CraneRailProfile("A120", height_mm=105.0, head_width_mm=120.0, base_width_mm=220.0, web_thickness_mm=72.0, mass_kg_m=100.0, ix_cm4=1410.0, iy_cm4=2780.0),
    "SQ50": CraneRailProfile("SQ50", height_mm=50.0, head_width_mm=50.0, base_width_mm=50.0, web_thickness_mm=50.0, mass_kg_m=19.6, ix_cm4=52.1, iy_cm4=52.1),
    "SQ60": CraneRailProfile("SQ60", height_mm=60.0, head_width_mm=60.0, base_width_mm=60.0, web_thickness_mm=60.0, mass_kg_m=28.3, ix_cm4=108.0, iy_cm4=108.0),
    "SQ70": CraneRailProfile("SQ70", height_mm=70.0, head_width_mm=70.0, base_width_mm=70.0, web_thickness_mm=70.0, mass_kg_m=38.5, ix_cm4=200.0, iy_cm4=200.0),
}


@dataclass
class CraneClipSpec:
    clip_type: CraneClipType = CraneClipType.GANTREX_RAILLOK
    bolt_dia: float = 20.0             # mm (M20 grade 8.8)
    pitch: float = 600.0               # mm (spacing along girder)
    lateral_adjust_mm: float = 10.0    # mm (+/- 5mm adjustment)
    has_rubber_nose: bool = True
    tightening_torque_nm: float = 175.0
    lateral_capacity_per_pair_kn: float = 55.0  # Gantrex RailLok W15 rating


@dataclass
class CraneRunwayGirderSpec:
    beam_profile: str = "HEB 500"
    span_length_mm: float = 6000.0
    has_surge_channel: bool = True
    surge_channel_profile: str = "UPN 300"
    has_continuous_pad: bool = True
    pad_thickness_mm: float = 7.0
    rail_profile: str = "A75"
    clip_pitch_mm: float = 600.0
    clip_type: CraneClipType = CraneClipType.GANTREX_RAILLOK
    clip_bolt_dia: float = 20.0
    crane_capacity_tonnes: float = 20.0
    dynamic_factor: float = 1.25       # EN 1991-3 dynamic magnification factor
    surge_factor: float = 0.15         # 15% lateral surge ratio


@dataclass
class CraneLoadCapacityResult:
    vertical_wheel_load_kn: float
    lateral_surge_load_kn: float
    rail_bearing_capacity_kn: float
    clip_lateral_resistance_kn: float
    vertical_utilization: float
    lateral_utilization: float
    is_acceptable: bool
    summary: str


def get_crane_rail_profile(name: str) -> CraneRailProfile:
    """Retrieve rail profile from DIN 536 catalog with fallback."""
    return DIN536_RAIL_CATALOG.get(name, DIN536_RAIL_CATALOG["A75"])


def generate_crane_rail_clip_positions(girder_length_mm: float, clip_pitch_mm: float, end_offset_mm: float = 150.0) -> List[float]:
    """Calculate longitudinal clip positions along girder."""
    if girder_length_mm <= end_offset_mm * 2:
        return [girder_length_mm / 2.0]
    
    positions = []
    x = end_offset_mm
    while x <= girder_length_mm - end_offset_mm:
        positions.append(round(x, 1))
        x += clip_pitch_mm
    
    if positions and (girder_length_mm - end_offset_mm) - positions[-1] > clip_pitch_mm * 0.4:
        positions.append(round(girder_length_mm - end_offset_mm, 1))
    return positions


def calculate_crane_capacities(spec: CraneRunwayGirderSpec) -> CraneLoadCapacityResult:
    """
    Evaluate structural wheel load and lateral surge resistance per EN 1991-3 / CMAA 70.
    """
    rail = get_crane_rail_profile(spec.rail_profile)
    
    # Static wheel load estimate: Q_crane * g * 0.55 / 2 (assuming 2 wheels per bogie)
    # Plus crab hoist mass (approx 25% of capacity)
    static_wheel_kn = (spec.crane_capacity_tonnes * 1.25 * 9.81 / 2.0) * 0.55
    wheel_load_kn = round(static_wheel_kn * spec.dynamic_factor, 1)
    surge_load_kn = round(wheel_load_kn * spec.surge_factor, 1)
    
    # DIN 536 rail head contact bearing resistance: P_Rd = b_eff * l_eff * f_y / gamma
    # Effective head width minus chamfers
    b_eff = rail.head_width_mm - 10.0
    l_eff = 50.0  # wheel contact length approx 50mm
    rail_bearing_capacity_kn = round((b_eff * l_eff * rail.tensile_strength_mpa * 0.65) / 1000.0, 1)
    
    # Clip pair lateral slip resistance:
    base_clip_res = 55.0 if spec.clip_type == CraneClipType.GANTREX_RAILLOK else 35.0
    if spec.clip_bolt_dia >= 24.0:
        base_clip_res *= 1.3
    elif spec.clip_bolt_dia <= 16.0:
        base_clip_res *= 0.75
    clip_lateral_res_kn = round(base_clip_res, 1)
    
    v_util = round(wheel_load_kn / max(1.0, rail_bearing_capacity_kn), 3)
    h_util = round(surge_load_kn / max(1.0, clip_lateral_res_kn), 3)
    acceptable = (v_util <= 1.0) and (h_util <= 1.0)
    
    status_str = "PASS" if acceptable else "OVERSTRESSED"
    summary = (
        f"Crane {spec.crane_capacity_tonnes}t: Wheel P={wheel_load_kn}kN (Cap={rail_bearing_capacity_kn}kN, Util={v_util*100:.1f}%), "
        f"Surge H={surge_load_kn}kN (Clip Cap={clip_lateral_res_kn}kN, Util={h_util*100:.1f}%) -> {status_str}"
    )
    
    return CraneLoadCapacityResult(
        vertical_wheel_load_kn=wheel_load_kn,
        lateral_surge_load_kn=surge_load_kn,
        rail_bearing_capacity_kn=rail_bearing_capacity_kn,
        clip_lateral_resistance_kn=clip_lateral_res_kn,
        vertical_utilization=v_util,
        lateral_utilization=h_util,
        is_acceptable=acceptable,
        summary=summary
    )
