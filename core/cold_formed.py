"""
cold_formed.py

Cold-Formed Purlin & Girt Overlap Splice Detailing Engine for OpenBIM / NexTructures.
Corresponds to Tekla Structures System Components 1 (Purlin connection / Overlap)
and 75 (Purlin splice / Sleeve connection).

Provides:
- Standard cold-formed Z-sections (Z150 to Z300) and C-sections (C150 to C250).
- Continuous overlap nested joints and sleeve connector splices over rafter cleats.
- Anti-sag sag rods (mid-span and third-points) and bridging strut calculations.
- Structural moment resistance and continuity checks per EN 1993-1-3 / AISI S100.
"""

from __future__ import annotations
import math
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Tuple, Any


class ColdFormedSectionType(str, Enum):
    Z_SECTION = "Z_SECTION"
    C_SECTION = "C_SECTION"
    SIGMA_SECTION = "SIGMA_SECTION"


class PurlinJointType(str, Enum):
    CONTINUOUS_OVERLAP_1 = "CONTINUOUS_OVERLAP_1"
    SLEEVE_SPLICE_75 = "SLEEVE_SPLICE_75"
    BUTT_CLEAT = "BUTT_CLEAT"


class CleatType(str, Enum):
    ANGLE_CLEAT = "ANGLE_CLEAT"
    PLATE_CLEAT = "PLATE_CLEAT"


@dataclass
class ColdFormedProfile:
    name: str
    section_type: ColdFormedSectionType
    depth_mm: float
    top_flange_mm: float
    bottom_flange_mm: float
    lip_mm: float
    thickness_mm: float
    mass_kg_m: float
    weff_cm3: float          # Effective section modulus per EN 1993-1-3
    ix_cm4: float
    iy_cm4: float
    yield_strength_mpa: float = 350.0  # Grade S350GD / S450GD


COLD_FORMED_CATALOG: Dict[str, ColdFormedProfile] = {
    "Z150/15": ColdFormedProfile("Z150/15", ColdFormedSectionType.Z_SECTION, 150.0, 65.0, 60.0, 18.0, 1.5, 3.61, 16.8, 185.0, 24.0),
    "Z150/20": ColdFormedProfile("Z150/20", ColdFormedSectionType.Z_SECTION, 150.0, 65.0, 60.0, 18.0, 2.0, 4.78, 22.5, 242.0, 31.0),
    "Z200/15": ColdFormedProfile("Z200/15", ColdFormedSectionType.Z_SECTION, 200.0, 75.0, 70.0, 20.0, 1.5, 4.67, 27.2, 410.0, 38.0),
    "Z200/20": ColdFormedProfile("Z200/20", ColdFormedSectionType.Z_SECTION, 200.0, 75.0, 70.0, 20.0, 2.0, 6.20, 36.8, 545.0, 50.0),
    "Z250/20": ColdFormedProfile("Z250/20", ColdFormedSectionType.Z_SECTION, 250.0, 80.0, 75.0, 22.0, 2.0, 7.45, 53.4, 960.0, 64.0),
    "Z300/25": ColdFormedProfile("Z300/25", ColdFormedSectionType.Z_SECTION, 300.0, 90.0, 85.0, 25.0, 2.5, 11.20, 98.5, 1950.0, 115.0),
    "C150/15": ColdFormedProfile("C150/15", ColdFormedSectionType.C_SECTION, 150.0, 65.0, 65.0, 18.0, 1.5, 3.70, 17.5, 192.0, 26.0),
    "C200/15": ColdFormedProfile("C200/15", ColdFormedSectionType.C_SECTION, 200.0, 75.0, 75.0, 20.0, 1.5, 4.80, 28.5, 425.0, 42.0),
    "C200/20": ColdFormedProfile("C200/20", ColdFormedSectionType.C_SECTION, 200.0, 75.0, 75.0, 20.0, 2.0, 6.35, 38.5, 565.0, 55.0),
    "C250/20": ColdFormedProfile("C250/20", ColdFormedSectionType.C_SECTION, 250.0, 80.0, 80.0, 22.0, 2.0, 7.60, 55.8, 990.0, 70.0),
}


@dataclass
class PurlinOverlapSpec:
    profile_name: str = "Z200/20"
    span_length_mm: float = 6000.0
    overlap_length_mm: float = 900.0   # 15% overlap across rafter
    joint_type: PurlinJointType = PurlinJointType.CONTINUOUS_OVERLAP_1
    cleat_type: CleatType = CleatType.ANGLE_CLEAT
    cleat_profile: str = "L100x75x8"
    cleat_height_mm: float = 170.0
    cleat_thickness_mm: float = 8.0
    bolt_dia: float = 12.0             # M12 Grade 8.8
    bolt_rows: int = 2
    bolt_pitch_mm: float = 80.0
    sag_rods_count: int = 1            # 0, 1 (midspan), 2 (third points)
    sag_rod_dia: float = 12.0
    has_bridging_strut: bool = False
    design_load_kn_m: float = 2.5      # Total UDL (gravity / uplift)


@dataclass
class PurlinCapacityResult:
    effective_weff_cm3: float
    moment_capacity_single_kNm: float
    moment_capacity_overlap_kNm: float
    applied_moment_kNm: float
    utilization: float
    is_acceptable: bool
    summary: str


def get_cold_formed_profile(name: str) -> ColdFormedProfile:
    """Retrieve cold-formed section from catalog with fallback."""
    return COLD_FORMED_CATALOG.get(name, COLD_FORMED_CATALOG["Z200/20"])


def calculate_purlin_capacity(spec: PurlinOverlapSpec) -> PurlinCapacityResult:
    """
    Evaluate cold-formed purlin section moment resistance and overlap continuity
    per EN 1993-1-3 / AISI S100.
    """
    prof = get_cold_formed_profile(spec.profile_name)
    gamma_m0 = 1.0
    
    # Single-span section elastic-effective bending resistance:
    # M_c,Rd = W_eff * f_y / gamma_M0 (kNm)
    m_single_rd = round((prof.weff_cm3 * 1e3 * prof.yield_strength_mpa * 1e-6) / gamma_m0, 2)
    
    # Overlap continuity factor:
    # Continuous overlapping Z-sections provide nested double web/flange stiffness over the support
    if spec.joint_type == PurlinJointType.CONTINUOUS_OVERLAP_1:
        continuity_factor = 1.35
    elif spec.joint_type == PurlinJointType.SLEEVE_SPLICE_75:
        continuity_factor = 1.20
    else:
        continuity_factor = 1.00
    
    # Sag rods reduce lateral torsional buckling:
    if spec.sag_rods_count == 0:
        ltb_factor = 0.85
    elif spec.sag_rods_count == 1:
        ltb_factor = 0.96
    else:
        ltb_factor = 1.00
        
    m_overlap_rd = round(m_single_rd * continuity_factor * ltb_factor, 2)
    
    # Applied maximum moment for 2-span continuous member under UDL:
    # M_Ed = w * L^2 / 10
    span_m = spec.span_length_mm / 1000.0
    m_ed = round((spec.design_load_kn_m * (span_m ** 2)) / 10.0, 2)
    
    util = round(m_ed / max(0.1, m_overlap_rd), 3)
    acceptable = util <= 1.0
    status_str = "PASS" if acceptable else "OVERSTRESSED"
    
    summary = (
        f"Purlin {spec.profile_name} (Span {span_m:.1f}m): Applied M_Ed={m_ed} kNm, "
        f"Overlap M_Rd={m_overlap_rd} kNm (Single={m_single_rd} kNm, Factor={continuity_factor*ltb_factor:.2f}), "
        f"Util={util*100:.1f}% -> {status_str}"
    )
    
    return PurlinCapacityResult(
        effective_weff_cm3=prof.weff_cm3,
        moment_capacity_single_kNm=m_single_rd,
        moment_capacity_overlap_kNm=m_overlap_rd,
        applied_moment_kNm=m_ed,
        utilization=util,
        is_acceptable=acceptable,
        summary=summary
    )
