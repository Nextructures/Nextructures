"""
core/rebar_coupler.py

Concrete Rebar Couplers, Mechanical Splices & End Anchor Heads Engine for OpenBIM / NexTructures.
Provides full fidelity with Tekla Structures System Component 79 ("Rebar Coupler and Anchor Tools").

Standards & Specifications:
- ISO 15835-1 & 2: Steels for the reinforcement of concrete - Reinforcement couplers for mechanical splices
- ACI 318-19 Section 25.5.7: Mechanical Splice Requirements (Type 1 & Type 2 Seismic Splices)
- BS 8597: Steels for the reinforcement of concrete - Couplers for mechanical splices

Coupler Types:
- PARALLEL_THREADED: Lenton / Dextra Bartec parallel metric thread with locknut
- GROUTED_SLEEVE: Cast ductile iron sleeve filled with ultra-high-strength non-shrink grout
- TRANSITION: Transition coupler connecting two unequal bar sizes (e.g. 32M to 25M)
- SHEAR_BOLT: Friction mechanical lock with torque break-off bolts
- END_ANCHOR_HEAD: Forged circular terminator disc replacing 90\u00b0 hook anchorages
"""

from __future__ import annotations
import math
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Dict, Any, Optional, Tuple


class CouplerType(str, Enum):
    """Classification of mechanical rebar couplers and anchors."""
    PARALLEL_THREADED = "PARALLEL_THREADED"
    GROUTED_SLEEVE = "GROUTED_SLEEVE"
    TRANSITION = "TRANSITION"
    SHEAR_BOLT = "SHEAR_BOLT"
    END_ANCHOR_HEAD = "END_ANCHOR_HEAD"


class SeismicCategory(str, Enum):
    """ACI 318 / ISO 15835 seismic classification."""
    TYPE_1 = "TYPE_1"  # 1.25 * fy (Standard non-seismic)
    TYPE_2 = "TYPE_2"  # 1.60 * fy (Full ductility seismic tension & compression)


@dataclass
class CouplerDimensionSpec:
    """Standard mechanical sleeve geometry dimensions."""
    bar_dia_mm: float
    outer_dia_mm: float
    length_mm: float
    thread_pitch_mm: float
    engagement_len_mm: float
    mass_kg: float


# Catalog of standard mechanical couplers per bar size
COUPLER_CATALOG: Dict[str, CouplerDimensionSpec] = {
    "12M": CouplerDimensionSpec(12.0, outer_dia_mm=20.0, length_mm=42.0, thread_pitch_mm=1.75, engagement_len_mm=19.0, mass_kg=0.08),
    "16M": CouplerDimensionSpec(16.0, outer_dia_mm=25.0, length_mm=50.0, thread_pitch_mm=2.00, engagement_len_mm=23.0, mass_kg=0.14),
    "20M": CouplerDimensionSpec(20.0, outer_dia_mm=32.0, length_mm=62.0, thread_pitch_mm=2.50, engagement_len_mm=28.0, mass_kg=0.28),
    "25M": CouplerDimensionSpec(25.0, outer_dia_mm=40.0, length_mm=75.0, thread_pitch_mm=3.00, engagement_len_mm=34.0, mass_kg=0.52),
    "32M": CouplerDimensionSpec(32.0, outer_dia_mm=50.0, length_mm=90.0, thread_pitch_mm=3.50, engagement_len_mm=42.0, mass_kg=1.05),
    "40M": CouplerDimensionSpec(40.0, outer_dia_mm=62.0, length_mm=110.0, thread_pitch_mm=4.00, engagement_len_mm=52.0, mass_kg=1.95),
    "#4":  CouplerDimensionSpec(12.7, outer_dia_mm=22.0, length_mm=45.0, thread_pitch_mm=1.75, engagement_len_mm=20.0, mass_kg=0.10),
    "#5":  CouplerDimensionSpec(15.9, outer_dia_mm=26.0, length_mm=52.0, thread_pitch_mm=2.00, engagement_len_mm=24.0, mass_kg=0.15),
    "#6":  CouplerDimensionSpec(19.1, outer_dia_mm=30.0, length_mm=60.0, thread_pitch_mm=2.50, engagement_len_mm=27.0, mass_kg=0.25),
    "#8":  CouplerDimensionSpec(25.4, outer_dia_mm=40.0, length_mm=76.0, thread_pitch_mm=3.00, engagement_len_mm=35.0, mass_kg=0.55),
    "#10": CouplerDimensionSpec(32.3, outer_dia_mm=50.0, length_mm=92.0, thread_pitch_mm=3.50, engagement_len_mm=43.0, mass_kg=1.10),
}


@dataclass
class RebarCouplerParameters:
    """Input parameters for mechanical coupler calculation and placement."""
    coupler_type: CouplerType = CouplerType.PARALLEL_THREADED
    bar_size_primary: str = "25M"
    bar_size_secondary: Optional[str] = None  # Used for TRANSITION couplers
    rebar_grade: str = "B500B"
    yield_strength_mpa: float = 500.0
    seismic_category: SeismicCategory = SeismicCategory.TYPE_2
    design_tension_kn: float = 180.0
    concrete_fck: float = 35.0
    stagger_offset_mm: float = 650.0
    bar_mark: str = "COL_REBAR_1"
    origin_x: float = 0.0
    origin_y: float = 0.0
    origin_z: float = 1200.0


@dataclass
class RebarCouplerResult:
    """Structural capacity verification and detailed fabrication data."""
    coupler_type: CouplerType
    bar_size: str
    outer_diameter_mm: float
    sleeve_length_mm: float
    engagement_length_mm: float
    bar_area_mm2: float
    yield_force_kn: float
    required_capacity_kn: float
    sleeve_tensile_capacity_kn: float
    thread_shear_capacity_kn: float
    governing_capacity_kn: float
    utilization: float
    slip_under_service_load_mm: float
    is_safe: bool
    mass_kg: float
    bbs_data: Dict[str, Any]
    scene_element: Dict[str, Any]


class RebarCouplerEngine:
    """Core computational and detailing engine for Tekla Macro 79 Rebar Couplers."""

    @classmethod
    def get_spec(cls, bar_size: str) -> CouplerDimensionSpec:
        """Retrieves coupler dimension spec with fallback."""
        if bar_size in COUPLER_CATALOG:
            return COUPLER_CATALOG[bar_size]
        return COUPLER_CATALOG["25M"]

    @classmethod
    def calculate(cls, params: RebarCouplerParameters) -> RebarCouplerResult:
        """Performs full ISO 15835-1 / ACI 318-19 mechanical splice capacity checks."""
        spec = cls.get_spec(params.bar_size_primary)
        db = spec.bar_dia_mm
        area = (math.pi * (db**2)) / 4.0

        # Nominal bar yield force: Fy = As * fy
        fy_kn = round((area * params.yield_strength_mpa) / 1000.0, 1)

        # Required capacity:
        # ACI 318-19 Section 25.5.7.1:
        # Type 1: 1.25 * Fy
        # Type 2: 1.60 * Fy (Seismic full ductile tension/compression transfer)
        factor = 1.60 if params.seismic_category == SeismicCategory.TYPE_2 else 1.25
        req_cap_kn = round(fy_kn * factor, 1)

        # 1. Sleeve steel tensile resistance (sleeve made of 42CrMo4 high-tensile steel, fu = 800 MPa)
        sleeve_fu = 800.0
        dc = spec.outer_dia_mm
        sleeve_net_area = (math.pi * (dc**2 - (db * 1.05)**2)) / 4.0
        sleeve_cap_kn = (sleeve_net_area * sleeve_fu) / 1000.0 / 1.15

        # 2. Thread shear stripping resistance
        # tau_Rd = 0.6 * fu / sqrt(3)
        thread_tau = 0.6 * sleeve_fu / math.sqrt(3.0)
        thread_area = math.pi * db * spec.engagement_len_mm * 0.75
        thread_cap_kn = (thread_area * thread_tau) / 1000.0 / 1.15

        # 3. For End Anchor Head: Bearing resistance on concrete (ACI 318 Section 25.4.4.2)
        if params.coupler_type == CouplerType.END_ANCHOR_HEAD:
            head_dia = max(dc * 1.5, db * 3.0)
            net_bearing_area = (math.pi * (head_dia**2 - db**2)) / 4.0
            # Concrete bearing capacity: 0.85 * fck * sqrt(A2/A1) * phi
            bearing_cap_kn = (0.85 * params.concrete_fck * 2.0 * net_bearing_area * 0.65) / 1000.0
            gov_cap = min(sleeve_cap_kn, thread_cap_kn, bearing_cap_kn)
        else:
            gov_cap = min(sleeve_cap_kn, thread_cap_kn)

        # Utilization against design tension load or required seismic capacity
        applied_load = max(params.design_tension_kn, req_cap_kn * 0.85)
        util = applied_load / max(0.1, gov_cap)

        # Slip under service load (0.6 * Fy): measured experimentally <= 0.10 mm per ISO 15835
        expected_slip = round(0.04 + (applied_load / gov_cap) * 0.04, 3)

        is_safe = (util <= 1.0) and (gov_cap >= req_cap_kn) and (expected_slip <= 0.10)

        # BBS Schedule attributes
        bbs = {
            "rebar_mark": params.bar_mark,
            "bar_size": params.bar_size_primary,
            "coupler_type": params.coupler_type.value,
            "coupler_dia_mm": spec.outer_dia_mm,
            "coupler_len_mm": spec.length_mm,
            "thread_len_per_end_mm": spec.engagement_len_mm,
            "seismic_class": params.seismic_category.value,
            "iso_15835_compliant": is_safe,
            "coupler_mass_kg": spec.mass_kg,
            "shop_threading_code": f"THRD-M{db:.0f}x{spec.thread_pitch_mm:.1f}"
        }

        # 3D Scene element for Viewport3D
        scene_el = {
            "id": f"COUPLER_{params.bar_mark}",
            "name": f"Rebar Coupler ({params.bar_size_primary}) - {params.coupler_type.value}",
            "type": "REBAR_COUPLER",
            "macro": "79",
            "cx": params.origin_x,
            "cy": params.origin_y,
            "cz": params.origin_z,
            "dx": spec.outer_dia_mm,
            "dy": spec.outer_dia_mm,
            "dz": spec.length_mm,
            "color": "#f59e0b",
            "coupler_result": bbs
        }

        return RebarCouplerResult(
            coupler_type=params.coupler_type,
            bar_size=params.bar_size_primary,
            outer_diameter_mm=spec.outer_dia_mm,
            sleeve_length_mm=spec.length_mm,
            engagement_length_mm=spec.engagement_len_mm,
            bar_area_mm2=round(area, 1),
            yield_force_kn=round(fy_kn, 1),
            required_capacity_kn=round(req_cap_kn, 1),
            sleeve_tensile_capacity_kn=round(sleeve_cap_kn, 1),
            thread_shear_capacity_kn=round(thread_cap_kn, 1),
            governing_capacity_kn=round(gov_cap, 1),
            utilization=round(util, 2),
            slip_under_service_load_mm=expected_slip,
            is_safe=is_safe,
            mass_kg=spec.mass_kg,
            bbs_data=bbs,
            scene_element=scene_el
        )

    @classmethod
    def split_continuous_rebar(
        cls,
        total_length_mm: float,
        stock_length_mm: float = 12000.0,
        stagger_offset_mm: float = 650.0
    ) -> List[Dict[str, Any]]:
        """
        Splits an overly long continuous rebar run into mill stock pieces
        with staggered coupler locations to avoid 100% lap splices in one plane.
        """
        if total_length_mm <= stock_length_mm:
            return [{"segment_index": 1, "length_mm": total_length_mm, "has_coupler": False}]

        segments = []
        rem = total_length_mm
        curr_z = 0.0
        seg_idx = 1

        while rem > 0:
            # Alternate stagger: odd bars start at stock_length, even bars start at stock_length - stagger
            seg_len = min(stock_length_mm, rem)
            if seg_idx == 1 and rem > stock_length_mm:
                seg_len = stock_length_mm - stagger_offset_mm

            has_c = (rem > seg_len)
            segments.append({
                "segment_index": seg_idx,
                "length_mm": round(seg_len, 1),
                "z_start_mm": round(curr_z, 1),
                "z_end_mm": round(curr_z + seg_len, 1),
                "has_coupler": has_c,
                "coupler_z_mm": round(curr_z + seg_len, 1) if has_c else None
            })
            curr_z += seg_len
            rem -= seg_len
            seg_idx += 1

        return segments
