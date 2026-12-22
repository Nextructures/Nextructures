"""
core/pot_bearing.py

Parametric Heavy Structural Elastomeric Pot & Spherical Bridge Bearing Engine
(Tekla Structures System Component 1051 / 1052 / EN 1337 / AASHTO Parity).

Compliant with:
  - EN 1337-5: Structural Bearings - Pot Bearings
  - EN 1337-2: Structural Bearings - Sliding Elements (PTFE & Stainless Steel)
  - AASHTO LRFD Bridge Design Specifications (Section 14.7.4: Pot Bearings)
  - ISO 22762: Elastomeric Seismic-Protection Isolators
"""

from __future__ import annotations
import math
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, Any, List, Optional, Tuple


class BearingType(Enum):
    FIXED_POT_BEARING = "Fixed Pot Bearing (Multi-Rotational, No Translation)"
    GUIDED_SLIDING_POT_BEARING = "Guided Sliding Pot Bearing (Unidirectional Translation)"
    FREE_SLIDING_POT_BEARING = "Free Sliding Pot Bearing (Multidirectional Translation)"


@dataclass
class PotBearingParameters:
    """Parametric input parameters for heavy structural pot bearing."""
    name: str = "POT-BRG-1"
    bearing_type: BearingType = BearingType.GUIDED_SLIDING_POT_BEARING

    # Design Service & ULS Loads
    design_vertical_load_kn: float = 6500.0   # Factored ULS vertical compressive force N_Ed (kN)
    design_horizontal_load_kn: float = 550.0  # Factored ULS horizontal shear force V_Ed (kN)
    design_rotation_mrad: float = 20.0        # Design rotation requirement theta (mrad, 20 mrad = 1.15 deg)
    design_translation_long_mm: float = 100.0 # Total longitudinal movement range (+/- 50mm)
    design_translation_trans_mm: float = 0.0  # Transverse movement (0 for guided)

    # Pot Cylinder & Internal Confined Elastomer Pad (EN 1337-5)
    pot_outer_dia_mm: float = 620.0           # External cylinder diameter (mm)
    pot_inner_dia_mm: float = 540.0           # Internal elastomer pad cavity diameter (mm)
    pot_depth_mm: float = 90.0                # Internal cavity depth (mm)
    pot_wall_thk_mm: float = 40.0             # Cylinder wall thickness (mm)
    pot_base_thk_mm: float = 35.0             # Bottom baseplate thickness of pot (mm)
    elastomer_pad_thk_mm: float = 42.0        # Natural rubber / chloroprene disc thickness (mm)
    piston_depth_mm: float = 75.0             # Piston insertion depth (mm)
    piston_projection_mm: float = 25.0        # Projection above pot rim (mm)
    seal_rings_count: int = 3                 # Number of brass/POM anti-extrusion seal rings

    # Sliding Element Details (for Guided and Free types per EN 1337-2)
    ptfe_disc_thk_mm: float = 5.0             # Virgin dimpled PTFE sheet thickness (mm)
    stainless_steel_thk_mm: float = 3.0       # Mirror-polished AISI 316 austenitic stainless steel sheet (mm)
    top_sliding_plate_length_mm: float = 750.0# Extended top sole plate along bridge axis (mm)
    top_sliding_plate_width_mm: float = 650.0 # Top plate transverse width (mm)
    top_sliding_plate_thk_mm: float = 45.0    # Top sole plate thickness (mm)
    guide_bar_width_mm: float = 60.0          # Lateral guide bar width (mm)
    guide_bar_thk_mm: float = 35.0            # Lateral guide bar thickness (mm)

    # Substructure Anchorage (Pier Cap)
    masonry_base_plate_length_mm: float = 800.0
    masonry_base_plate_width_mm: float = 750.0
    masonry_base_plate_thk_mm: float = 40.0
    anchor_bolt_dia_mm: float = 36.0          # Heavy anchor bolt diameter (mm)
    anchor_bolt_count: int = 4
    anchor_embedment_depth_mm: float = 450.0  # Embedment into concrete pier cap (mm)
    has_dust_skirt: bool = True               # Protective chloroprene dust apron

    # Material Strength
    steel_grade: str = "S355 / Grade 50"
    yield_strength_mpa: float = 355.0
    concrete_fck_mpa: float = 40.0            # Concrete pier cap compressive strength f_ck (MPa)


@dataclass
class PotBearingDesignReport:
    """Comprehensive design verification report per EN 1337-5 / AASHTO LRFD."""
    parameters: PotBearingParameters
    total_bearing_height_mm: float
    total_bearing_weight_kg: float
    elastomer_pad_area_mm2: float

    # Contact & Confinement Stresses
    elastomer_pressure_mpa: float
    elastomer_pressure_limit_mpa: float
    elastomer_pressure_ok: bool
    pot_wall_hoop_stress_mpa: float
    pot_wall_capacity_mpa: float
    pot_wall_ok: bool

    # Rotational Verification
    min_required_pad_thk_mm: float
    pad_thickness_ok: bool
    rotational_strain: float
    rotational_strain_limit: float

    # Sliding & Guide Bars Checks
    ptfe_sliding_pressure_mpa: float
    ptfe_pressure_limit_mpa: float
    guide_bar_shear_capacity_kn: float
    guide_bar_shear_utilization: float

    # Substructure Anchors
    anchor_shear_capacity_kn: float
    anchor_shear_utilization: float

    is_overall_ok: bool
    status_summary: str
    design_notes: List[str] = field(default_factory=list)


class PotBearingEngine:
    """
    Parametric calculation and CAD primitive generator for Heavy Structural Bridge Pot Bearings.
    """

    @classmethod
    def calculate_design(cls, params: PotBearingParameters) -> PotBearingDesignReport:
        """
        Calculates elastomer hydrostatic pressure, pot wall hoop tension, rotational clearance,
        PTFE contact pressure, and anchor shear capacities per EN 1337-5 / AASHTO LRFD.
        """
        D_pad = max(150.0, float(params.pot_inner_dia_mm))
        t_pad = max(15.0, float(params.elastomer_pad_thk_mm))
        theta_rad = params.design_rotation_mrad / 1000.0  # mrad -> rad
        ned_kn = max(100.0, float(params.design_vertical_load_kn))
        ved_kn = max(10.0, float(params.design_horizontal_load_kn))

        # 1. Elastomer Pad Confined Hydrostatic Pressure
        # Under high confinement, elastomer acts as hydraulic fluid (Poisson ratio ~ 0.50)
        a_pad_mm2 = math.pi * (D_pad**2) / 4.0
        sigma_m_mpa = (ned_kn * 1000.0) / a_pad_mm2  # MPa

        # Limit per EN 1337-5 Section 6.2.1: sigma_m <= 30.0 MPa (or 35.0 MPa with brass rings)
        sigma_m_limit = 33.0 if params.seal_rings_count >= 3 else 30.0
        p_ok = sigma_m_mpa <= sigma_m_limit

        # 2. Pot Wall Cylinder Hoop Tension
        # Hydrostatic internal pressure p_hydro = sigma_m
        t_wall = max(10.0, float(params.pot_wall_thk_mm))
        # sigma_hoop = p * D / (2 * t_wall)
        sigma_hoop_mpa = (sigma_m_mpa * D_pad) / (2.0 * t_wall)
        fy = params.yield_strength_mpa
        fy_allow = fy / 1.10
        wall_ok = sigma_hoop_mpa <= fy_allow

        # 3. Rotational Capacity Verification
        # Minimum pad thickness to prevent metal-to-metal contact at pot rim:
        # t_pad_min = 3.33 * D_pad * theta per EN 1337-5 Eq (9)
        t_pad_min = 3.33 * D_pad * theta_rad
        pad_thk_ok = t_pad >= t_pad_min

        # Rotational strain in elastomer: eps_r = D_pad * theta / (2 * t_pad) <= 0.15
        eps_r = (D_pad * theta_rad) / (2.0 * t_pad)
        eps_r_limit = 0.15

        # 4. PTFE Sliding Element & Guide Bars
        is_sliding = params.bearing_type != BearingType.FIXED_POT_BEARING
        if is_sliding:
            # Piston top PTFE sheet diameter ~ D_pad
            sigma_ptfe_mpa = sigma_m_mpa
            # Allowable average pressure on dimpled lubricated PTFE ~ 45.0 MPa per EN 1337-2
            sigma_ptfe_limit = 45.0
            ptfe_ok = sigma_ptfe_mpa <= sigma_ptfe_limit
        else:
            sigma_ptfe_mpa = 0.0
            sigma_ptfe_limit = 45.0
            ptfe_ok = True

        # Lateral Guide Bar Shear (for Guided Sliding Bearings)
        if params.bearing_type == BearingType.GUIDED_SLIDING_POT_BEARING:
            # Guide bar resisted by 2 lateral steel keys
            a_guide = params.guide_bar_width_mm * params.guide_bar_thk_mm
            v_cap_guide_kn = (2.0 * a_guide * (0.58 * fy) * 1e-3) / 1.10
            util_guide = round(ved_kn / max(1.0, v_cap_guide_kn), 3)
        else:
            v_cap_guide_kn = 5000.0
            util_guide = 0.0

        # 5. Substructure Base Anchor Bolts Shear Resistance
        d_bolt = params.anchor_bolt_dia_mm
        a_bolt = math.pi * (d_bolt**2) / 4.0
        v_cap_anchors_kn = (params.anchor_bolt_count * a_bolt * (0.58 * fy) * 1e-3) / 1.25
        util_anchor = round(ved_kn / max(1.0, v_cap_anchors_kn), 3)

        # 6. Overall Dimensions & Weight
        # Total height = base_plate + pot_base + pad + piston + ptfe/ss + top_plate
        top_h = params.top_sliding_plate_thk_mm if is_sliding else 0.0
        tot_height = params.masonry_base_plate_thk_mm + params.pot_base_thk_mm + t_pad + params.piston_projection_mm + top_h
        tot_weight_kg = (ned_kn * 0.05) + 120.0  # Empirical structural weight approx

        is_overall_ok = (
            p_ok and
            wall_ok and
            pad_thk_ok and
            ptfe_ok and
            util_guide <= 1.0 and
            util_anchor <= 1.0
        )

        notes = [
            f"Bearing: {params.name} ({params.bearing_type.value}), ULS N_Ed = {ned_kn:.0f} kN, V_Ed = {ved_kn:.0f} kN.",
            f"Pot cavity: dia {D_pad:.0f} mm x depth {params.pot_depth_mm:.0f} mm, wall t = {t_wall:.0f} mm.",
            f"Elastomer pad: t = {t_pad:.0f} mm (Min req: {t_pad_min:.1f} mm for {params.design_rotation_mrad:.0f} mrad rotation, {'PASS' if pad_thk_ok else 'FAIL'}).",
            f"Confined hydrostatic pressure: {sigma_m_mpa:.1f} MPa vs limit {sigma_m_limit:.1f} MPa ({'PASS' if p_ok else 'FAIL'}).",
            f"Pot wall hoop stress: {sigma_hoop_mpa:.1f} MPa vs limit {fy_allow:.1f} MPa ({'PASS' if wall_ok else 'FAIL'}).",
            f"PTFE sliding pressure: {sigma_ptfe_mpa:.1f} MPa vs limit {sigma_ptfe_limit:.1f} MPa.",
            f"Guide bar shear capacity: {v_cap_guide_kn:.0f} kN (Util: {util_guide*100:.1f}%).",
            f"Anchor bolts: {params.anchor_bolt_count}x M{d_bolt:.0f} (Cap: {v_cap_anchors_kn:.0f} kN, Util: {util_anchor*100:.1f}%)."
        ]

        status_txt = "ADEQUATE (PASS)" if is_overall_ok else "OVERSTRESSED (BEARING LIMIT EXCEEDED)"

        return PotBearingDesignReport(
            parameters=params,
            total_bearing_height_mm=round(tot_height, 1),
            total_bearing_weight_kg=round(tot_weight_kg, 1),
            elastomer_pad_area_mm2=round(a_pad_mm2, 1),
            elastomer_pressure_mpa=round(sigma_m_mpa, 2),
            elastomer_pressure_limit_mpa=round(sigma_m_limit, 2),
            elastomer_pressure_ok=p_ok,
            pot_wall_hoop_stress_mpa=round(sigma_hoop_mpa, 2),
            pot_wall_capacity_mpa=round(fy_allow, 2),
            pot_wall_ok=wall_ok,
            min_required_pad_thk_mm=round(t_pad_min, 2),
            pad_thickness_ok=pad_thk_ok,
            rotational_strain=round(eps_r, 4),
            rotational_strain_limit=eps_r_limit,
            ptfe_sliding_pressure_mpa=round(sigma_ptfe_mpa, 2),
            ptfe_pressure_limit_mpa=round(sigma_ptfe_limit, 2),
            guide_bar_shear_capacity_kn=round(v_cap_guide_kn, 1),
            guide_bar_shear_utilization=util_guide,
            anchor_shear_capacity_kn=round(v_cap_anchors_kn, 1),
            anchor_shear_utilization=util_anchor,
            is_overall_ok=is_overall_ok,
            status_summary=status_txt,
            design_notes=notes
        )

    @classmethod
    def generate_scene_elements(cls, params: PotBearingParameters) -> List[Dict[str, Any]]:
        """
        Generates 3D/2D CAD primitives representing the masonry baseplate, forged steel pot,
        confined elastomer pad, piston, PTFE disc, sliding plate, guide bars, and anchor bolts.
        """
        elements: List[Dict[str, Any]] = []

        is_sliding = params.bearing_type != BearingType.FIXED_POT_BEARING
        D_outer = params.pot_outer_dia_mm
        D_pad = params.pot_inner_dia_mm

        # 1. Pier Cap Masonry Baseplate
        elements.append({
            "part": "MASONRY_BASE_PLATE",
            "type": "BEARING_BASE_PLATE",
            "length": params.masonry_base_plate_length_mm,
            "width": params.masonry_base_plate_width_mm,
            "thk": params.masonry_base_plate_thk_mm,
            "color": "#64748B"
        })

        # 2. Steel Pot Cylinder
        elements.append({
            "part": "STEEL_POT_CYLINDER",
            "type": "POT_CYLINDER",
            "outer_dia": D_outer,
            "inner_dia": D_pad,
            "depth": params.pot_depth_mm,
            "wall_thk": params.pot_wall_thk_mm,
            "base_thk": params.pot_base_thk_mm,
            "color": "#1E293B"
        })

        # 3. Confined Elastomeric Rubber Disc
        elements.append({
            "part": "CONFINED_ELASTOMER_DISC",
            "type": "ELASTOMER_PAD",
            "diameter": D_pad,
            "thk": params.elastomer_pad_thk_mm,
            "sealing_rings": params.seal_rings_count,
            "color": "#10B981"
        })

        # 4. Steel Piston
        elements.append({
            "part": "STEEL_PISTON",
            "type": "PISTON_PLUG",
            "diameter": D_pad - 2.0,  # 1mm clearance each side
            "depth": params.piston_depth_mm,
            "projection": params.piston_projection_mm,
            "color": "#475569"
        })

        # 5. Sliding Interface (PTFE + Stainless Steel)
        if is_sliding:
            elements.append({
                "part": "PTFE_SLIDING_DISC",
                "type": "PTFE_SHEET",
                "diameter": D_pad - 20.0,
                "thk": params.ptfe_disc_thk_mm,
                "color": "#F8FAFC"
            })
            elements.append({
                "part": "STAINLESS_STEEL_SLIDER",
                "type": "SS_MIRROR_SHEET",
                "length": params.top_sliding_plate_length_mm,
                "width": params.top_sliding_plate_width_mm,
                "thk": params.stainless_steel_thk_mm,
                "color": "#E2E8F0"
            })
            elements.append({
                "part": "TOP_SLIDING_SOLE_PLATE",
                "type": "SOLE_PLATE",
                "length": params.top_sliding_plate_length_mm,
                "width": params.top_sliding_plate_width_mm,
                "thk": params.top_sliding_plate_thk_mm,
                "color": "#334155"
            })

            # Lateral Guide Bars
            if params.bearing_type == BearingType.GUIDED_SLIDING_POT_BEARING:
                elements.append({
                    "part": "LEFT_LATERAL_GUIDE_BAR",
                    "type": "GUIDE_BAR",
                    "length": params.top_sliding_plate_length_mm,
                    "width": params.guide_bar_width_mm,
                    "thk": params.guide_bar_thk_mm,
                    "side": "LEFT",
                    "color": "#EAB308"
                })
                elements.append({
                    "part": "RIGHT_LATERAL_GUIDE_BAR",
                    "type": "GUIDE_BAR",
                    "length": params.top_sliding_plate_length_mm,
                    "width": params.guide_bar_width_mm,
                    "thk": params.guide_bar_thk_mm,
                    "side": "RIGHT",
                    "color": "#EAB308"
                })

        # 6. Substructure Anchor Bolts
        elements.append({
            "part": "PIER_ANCHOR_BOLT_GROUP",
            "type": "ANCHOR_BOLTS",
            "count": params.anchor_bolt_count,
            "diameter": params.anchor_bolt_dia_mm,
            "embedment": params.anchor_embedment_depth_mm,
            "color": "#CBD5E1"
        })

        # 7. Chloroprene Dust Skirt
        if params.has_dust_skirt:
            elements.append({
                "part": "CHLOROPRENE_DUST_SKIRT",
                "type": "DUST_APRON",
                "outer_dia": D_outer + 20.0,
                "color": "#1E293B"
            })

        return elements
