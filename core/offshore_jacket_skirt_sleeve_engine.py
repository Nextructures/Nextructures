"""
core/offshore_jacket_skirt_sleeve_engine.py

Design and 3D modeling engine for Offshore Wind Jacket Foundation Leg Skirt Sleeve
Pile Cluster & High-Strength Grout Seal (Tekla Macro S61).
Compliant with DNV-ST-0126, ISO 19902, API RP 2A-WSD, and EN 1993-1-8.
"""

import math
from dataclasses import dataclass
from enum import Enum
from typing import List, Dict, Any, Tuple, Optional


class SkirtSleeveConfiguration(str, Enum):
    SINGLE_SKIRT_SLEEVE = "SINGLE_SKIRT_SLEEVE"         # 1 skirt pile sleeve per jacket corner leg
    TWIN_SKIRT_CLUSTER = "TWIN_SKIRT_CLUSTER"           # 2 skirt pile sleeves clustered per jacket corner leg
    BATTERED_OUTRIGGER = "BATTERED_OUTRIGGER"           # Battered inclination skirt pile sleeve


@dataclass
class OffshoreJacketSkirtSleeveParameters:
    """Design parameters for Offshore Jacket Skirt Sleeve Pile Foundation (Macro S61)."""
    configuration: SkirtSleeveConfiguration = SkirtSleeveConfiguration.SINGLE_SKIRT_SLEEVE
    steel_grade: str = "S355ML (fy=355 MPa)"
    steel_yield_mpa: float = 355.0
    
    # Main Jacket Leg Details
    jacket_leg_od_mm: float = 2000.0                    # Main tubular jacket corner leg OD (mm)
    jacket_leg_wt_mm: float = 50.0                      # Main jacket leg wall thickness (mm)
    jacket_leg_height_mm: float = 9000.0                # Leg modeling height above seabed (mm)

    # Skirt Sleeve Geometry
    sleeve_od_mm: float = 2700.0                        # Skirt sleeve outer cylinder OD (mm)
    sleeve_wt_mm: float = 55.0                          # Skirt sleeve wall thickness (mm)
    sleeve_length_mm: float = 12000.0                   # Vertical length of skirt pile sleeve (mm)
    sleeve_offset_mm: float = 2200.0                    # Radial center-to-center offset from jacket leg (mm)

    # Foundation Driven Pin Pile Geometry
    pile_od_mm: float = 2400.0                          # Foundation driven pin pile OD (mm)
    pile_wt_mm: float = 50.0                            # Driven pin pile wall thickness (mm)
    pile_stickup_mm: float = 1500.0                     # Pile stick-up height above top of sleeve (mm)

    # High-Strength Offshore Grout Connection (DNV-ST-0126)
    grout_fck_mpa: float = 120.0                        # Ultra-high-performance grout characteristic cube strength (MPa)
    grout_modulus_gpa: float = 50.0                     # Grout Young's modulus Eg (GPa)
    grout_density_kg_m3: float = 2450.0                 # Wet grout density (kg/m3)
    
    # Mechanical Shear Keys (ISO 19902)
    has_shear_keys: bool = True                         # Weld bead mechanical shear keys present
    shear_key_height_mm: float = 12.0                   # Shear key bead height h (mm)
    shear_key_width_mm: float = 20.0                    # Shear key bead width w (mm)
    shear_key_spacing_mm: float = 250.0                 # Longitudinal pitch / spacing s (mm)

    # Connecting Yoke Shear Plates (Leg-to-Sleeve)
    yoke_plate_count: int = 4                           # Number of connecting vertical shear diaphragm plates
    yoke_plate_thk_mm: float = 60.0                     # Yoke shear plate thickness (mm)
    yoke_plate_height_mm: float = 6500.0                # Yoke plate vertical extension along sleeve (mm)

    # Top Pile Guide Cone & Bottom Grout Packer
    guide_cone_height_mm: float = 800.0                 # Top chamfered pile guide cone height (mm)
    guide_cone_flair_dia_mm: float = 3100.0             # Top flared diameter of guide funnel (mm)
    packer_seal_rating_bar: float = 25.0                # Bottom inflatable grout packer seal pressure rating (bar)

    # Design ULS Loads (DNV-ST-0126)
    design_axial_load_kn: float = 38000.0               # Ultimate factored axial load on skirt pile (kN)
    design_lateral_shear_kn: float = 4500.0             # Transverse mudline shear force (kN)


@dataclass
class OffshoreJacketSkirtSleeveReport:
    """Calculated engineering checks and capacity ratios for Macro S61."""
    annulus_radial_gap_mm: float
    grout_bond_strength_fbk_mpa: float
    axial_grout_capacity_kn: float
    axial_grout_utilization: float

    shear_key_ratio_hs: float
    shear_key_stress_mpa: float
    shear_key_utilization: float

    sleeve_hoop_burst_stress_mpa: float
    allowable_hoop_stress_mpa: float
    sleeve_hoop_utilization: float

    yoke_shear_stress_mpa: float
    allowable_yoke_shear_mpa: float
    yoke_shear_utilization: float

    grout_hydrostatic_head_bar: float
    packer_seal_utilization: float

    is_adequate: bool
    status_summary: str


class OffshoreJacketSkirtSleeveEngine:
    """
    Offshore Wind Jacket Foundation Leg Skirt Sleeve Pile Cluster & Grout Seal (Tekla Macro S61).
    Performs ISO 19902 / DNV-ST-0126 high-strength grout bond capacity, shear key geometry & stress check,
    sleeve hoop bursting tension, yoke shear transfer, and bottom packer seal pressure verification.
    """

    def __init__(self, params: Optional[OffshoreJacketSkirtSleeveParameters] = None):
        self.params = params or OffshoreJacketSkirtSleeveParameters()

    def calculate(self, params: Optional[OffshoreJacketSkirtSleeveParameters] = None) -> OffshoreJacketSkirtSleeveReport:
        p = params or self.params

        # 1. Annulus Geometry & Radial Gap
        sleeve_id_mm = p.sleeve_od_mm - 2.0 * p.sleeve_wt_mm
        radial_gap_mm = (sleeve_id_mm - p.pile_od_mm) * 0.5

        # 2. ISO 19902 / DNV-ST-0126 Characteristic Grout Bond Strength
        # h/s ratio
        hs_ratio = p.shear_key_height_mm / max(p.shear_key_spacing_mm, 10.0)
        
        # Radial stiffness parameter K
        dp = p.pile_od_mm
        ds = p.sleeve_od_mm
        tp = p.pile_wt_mm
        ts = p.sleeve_wt_mm
        tg = max(radial_gap_mm, 10.0)
        es_gpa = 210.0
        eg_gpa = p.grout_fck_mpa * 0.4  # estimated or explicit
        if p.grout_modulus_gpa > 0:
            eg_gpa = p.grout_modulus_gpa

        k_term = (dp / tp) + (ds / ts) + (es_gpa / eg_gpa) * ((dp + tg) / tg)
        k_factor = 1.0 / max(k_term, 1.0)

        # Length coefficient Cl
        l_over_d = p.sleeve_length_mm / dp
        cl = max(0.65, min(1.0, (l_over_d) ** (-0.15)))

        # Surface coefficient Cs
        cs = 1.0 if p.has_shear_keys else 0.5

        # Characteristic bond strength fbk (MPa)
        fbk_mpa = k_factor * cl * (9.0 * cs + 1100.0 * hs_ratio * math.sqrt(p.grout_fck_mpa))
        fbk_mpa = max(2.5, min(14.0, fbk_mpa))  # Realistic code-governed bound for UHPC grout

        # Factored Axial Grout Capacity (kN)
        gamma_m = 1.30  # Offshore foundation material factor
        area_shear_m2 = (math.pi * (dp / 1000.0) * (p.sleeve_length_mm / 1000.0))
        r_ax_kn = (area_shear_m2 * (fbk_mpa * 1000.0)) / gamma_m
        axial_util = p.design_axial_load_kn / max(r_ax_kn, 1.0)

        # 3. Shear Key Weld Bead Local Stress Check
        key_count = int(p.sleeve_length_mm / p.shear_key_spacing_mm)
        key_shear_area_mm2 = max(key_count, 1) * (math.pi * dp * p.shear_key_width_mm)
        tau_key_mpa = (p.design_axial_load_kn * 1000.0) / max(key_shear_area_mm2, 1.0)
        allow_key_shear = (p.steel_yield_mpa / math.sqrt(3.0)) / 1.15
        key_util = tau_key_mpa / max(allow_key_shear, 1.0)

        # 4. Sleeve Hoop Bursting Tension Under Grout Radial Expansion
        # Radial bursting pressure estimated at ~20% of average bond shear stress
        p_rad_mpa = 0.20 * (fbk_mpa * 1.5)
        sigma_hoop_mpa = (p_rad_mpa * ds) / (2.0 * ts)
        allow_hoop_mpa = p.steel_yield_mpa / 1.10
        hoop_util = sigma_hoop_mpa / max(allow_hoop_mpa, 1.0)

        # 5. Connecting Yoke Plate Shear Stress Under Leg Reaction Transfer
        v_yoke_n = (p.design_axial_load_kn * 1000.0) / max(p.yoke_plate_count, 1)
        # Yoke shear area
        a_yoke_mm2 = p.yoke_plate_height_mm * p.yoke_plate_thk_mm
        tau_yoke_mpa = v_yoke_n / max(a_yoke_mm2, 1.0)
        allow_yoke_shear = (p.steel_yield_mpa / math.sqrt(3.0)) / 1.10
        yoke_util = tau_yoke_mpa / max(allow_yoke_shear, 1.0)

        # 6. Grout Hydrostatic Head & Bottom Packer Seal Pressure Verification
        g = 9.81
        p_hydro_pa = (p.grout_density_kg_m3 * g * (p.sleeve_length_mm / 1000.0))
        p_hydro_bar = p_hydro_pa / 100000.0
        packer_util = (p_hydro_bar * 1.5) / max(p.packer_seal_rating_bar, 1.0)

        is_adequate = (
            axial_util <= 1.0 and
            key_util <= 1.0 and
            hoop_util <= 1.0 and
            yoke_util <= 1.0 and
            packer_util <= 1.0
        )

        status = (
            f"Jacket Skirt S61 Status: Gap={radial_gap_mm:.1f}mm, fbk={fbk_mpa:.2f}MPa, "
            f"Axial Cap={r_ax_kn:.0f}kN (util={axial_util:.2f}), Yoke Shear={tau_yoke_mpa:.1f}MPa (util={yoke_util:.2f}), "
            f"Packer Head={p_hydro_bar:.1f}bar (util={packer_util:.2f}) -> {'ADEQUATE' if is_adequate else 'REVIEW NEEDED'}"
        )

        return OffshoreJacketSkirtSleeveReport(
            annulus_radial_gap_mm=round(radial_gap_mm, 2),
            grout_bond_strength_fbk_mpa=round(fbk_mpa, 2),
            axial_grout_capacity_kn=round(r_ax_kn, 1),
            axial_grout_utilization=round(axial_util, 3),
            shear_key_ratio_hs=round(hs_ratio, 4),
            shear_key_stress_mpa=round(tau_key_mpa, 2),
            shear_key_utilization=round(key_util, 3),
            sleeve_hoop_burst_stress_mpa=round(sigma_hoop_mpa, 2),
            allowable_hoop_stress_mpa=round(allow_hoop_mpa, 2),
            sleeve_hoop_utilization=round(hoop_util, 3),
            yoke_shear_stress_mpa=round(tau_yoke_mpa, 2),
            allowable_yoke_shear_mpa=round(allow_yoke_shear, 2),
            yoke_shear_utilization=round(yoke_util, 3),
            grout_hydrostatic_head_bar=round(p_hydro_bar, 2),
            packer_seal_utilization=round(packer_util, 3),
            is_adequate=is_adequate,
            status_summary=status,
        )

    def generate_cad_elements(
        self,
        origin: Tuple[float, float, float] = (0.0, 0.0, 0.0),
        params: Optional[OffshoreJacketSkirtSleeveParameters] = None
    ) -> List[Dict[str, Any]]:
        """Generates 3D CAD parametric geometry elements for the offshore jacket skirt sleeve."""
        p = params or self.params
        ox, oy, oz = origin
        elements: List[Dict[str, Any]] = []

        # 1. Main Jacket Corner Leg Stub
        elements.append({
            "name": "Main Jacket Corner Leg Stub",
            "type": "TUBULAR_MEMBER",
            "start": [ox, oy, oz],
            "end": [ox, oy, oz + p.jacket_leg_height_mm],
            "outer_diameter": p.jacket_leg_od_mm,
            "wall_thickness": p.jacket_leg_wt_mm,
            "material": p.steel_grade,
            "color": "#eab308",  # Marine Yellow Jacket Leg
            "description": f"Main tubular jacket corner leg stub \u00d8{p.jacket_leg_od_mm:.0f}x{p.jacket_leg_wt_mm:.0f}mm",
        })

        # 2. Jacket Leg Bottom Closure Diaphragm Plate
        elements.append({
            "name": "Jacket Leg Bottom Diaphragm",
            "type": "CIRCULAR_PLATE",
            "origin": [ox, oy, oz + 100.0],
            "diameter": p.jacket_leg_od_mm,
            "thickness": 40.0,
            "material": p.steel_grade,
            "color": "#334155",
            "description": f"Internal bottom closure diaphragm plate \u00d8{p.jacket_leg_od_mm:.0f}mm t=40mm",
        })

        # Skirt Sleeve Center
        sx = ox + p.sleeve_offset_mm
        sy = oy
        sz = oz

        # 3. Skirt Pile Sleeve Outer Cylinder
        elements.append({
            "name": "Skirt Pile Sleeve Outer Cylinder",
            "type": "HOLLOW_CYLINDER",
            "origin": [sx, sy, sz],
            "outer_diameter": p.sleeve_od_mm,
            "wall_thickness": p.sleeve_wt_mm,
            "height": p.sleeve_length_mm,
            "material": p.steel_grade,
            "color": "#475569",  # Slate Gray Heavy Sleeve
            "description": f"Offshore skirt pile outer sleeve cylinder \u00d8{p.sleeve_od_mm:.0f}x{p.sleeve_wt_mm:.0f}mm L={p.sleeve_length_mm:.0f}mm",
        })

        # 4. Foundation Driven Pin Pile (Inner Cylinder)
        elements.append({
            "name": "Foundation Driven Pin Pile",
            "type": "HOLLOW_CYLINDER",
            "origin": [sx, sy, sz - 2000.0],
            "outer_diameter": p.pile_od_mm,
            "wall_thickness": p.pile_wt_mm,
            "height": p.sleeve_length_mm + 2000.0 + p.pile_stickup_mm,
            "material": "API 5L X65 Foundation Steel",
            "color": "#64748b",  # Steel Pin Pile
            "description": f"Driven foundation steel pin pile \u00d8{p.pile_od_mm:.0f}x{p.pile_wt_mm:.0f}mm",
        })

        # 5. High-Strength Grout Annulus Body
        sleeve_id_mm = p.sleeve_od_mm - 2.0 * p.sleeve_wt_mm
        elements.append({
            "name": "High-Strength Grout Annulus Body",
            "type": "GROUT_ANNULUS",
            "origin": [sx, sy, sz + 300.0],
            "outer_diameter": sleeve_id_mm,
            "inner_diameter": p.pile_od_mm,
            "height": p.sleeve_length_mm - 600.0,
            "material": f"UHPC Offshore Grout (fck={p.grout_fck_mpa:.0f}MPa)",
            "color": "#10b981",  # Emerald Green High-Performance Grout
            "description": f"Ultra-high-strength grouted connection annulus (fck={p.grout_fck_mpa:.0f}MPa)",
        })

        # 6. Connecting Yoke Shear Diaphragm Bracket Plates (Array)
        yoke_positions = []
        for i in range(p.yoke_plate_count):
            y_shift = -350.0 + (700.0 / max(p.yoke_plate_count - 1, 1)) * i
            yoke_positions.append([ox + p.sleeve_offset_mm * 0.5, oy + y_shift, sz + p.yoke_plate_height_mm * 0.5])

        elements.append({
            "name": "Connecting Yoke Shear Plates",
            "type": "YOKE_BRACKET_ARRAY",
            "positions": yoke_positions,
            "plate_count": len(yoke_positions),
            "thickness": p.yoke_plate_thk_mm,
            "dimensions": [p.sleeve_offset_mm, p.yoke_plate_thk_mm, p.yoke_plate_height_mm],
            "material": p.steel_grade,
            "color": "#f59e0b",  # Amber Shear Yoke Plates
            "description": f"{len(yoke_positions)}x Vertical load-transfer yoke shear brackets t={p.yoke_plate_thk_mm:.0f}mm",
        })

        # 7. Top Flared Pile Guide Funnel / Cone
        elements.append({
            "name": "Top Flared Pile Guide Cone",
            "type": "CONICAL_FUNNEL",
            "origin": [sx, sy, sz + p.sleeve_length_mm],
            "base_diameter": p.sleeve_od_mm,
            "top_diameter": p.guide_cone_flair_dia_mm,
            "height": p.guide_cone_height_mm,
            "thickness": 35.0,
            "material": p.steel_grade,
            "color": "#eab308",  # Yellow Chamfered Guide Cone
            "description": f"Chamfered lead-in pile guide cone \u00d8{p.guide_cone_flair_dia_mm:.0f}mm H={p.guide_cone_height_mm:.0f}mm",
        })

        # 8. Bottom Inflatable Rubber Grout Packer Seal Ring
        elements.append({
            "name": "Bottom Inflatable Grout Packer Seal",
            "type": "SEAL_PACKER_RING",
            "origin": [sx, sy, sz + 150.0],
            "outer_diameter": sleeve_id_mm,
            "inner_diameter": p.pile_od_mm,
            "height": 450.0,
            "material": "Reinforced Inflatable Elastomer Seal",
            "color": "#1e293b",  # Dark Charcoal Rubber Seal
            "description": f"Bottom inflatable grout seal packer ring ({p.packer_seal_rating_bar:.0f}bar rated)",
        })

        # 9. Grout Injection Manifold & ROV Valve Ports
        elements.append({
            "name": "Grout Injection Manifold & Ports",
            "type": "GROUT_PIPING_MANIFOLD",
            "positions": [
                [sx - (p.sleeve_od_mm * 0.5) - 150.0, sy - 200.0, sz + 400.0],
                [sx - (p.sleeve_od_mm * 0.5) - 150.0, sy + 200.0, sz + 400.0],
            ],
            "pipe_diameter": 114.3,
            "material": "Duplex Stainless Steel 2205",
            "color": "#0ea5e9",  # Blue High-Pressure Piping
            "description": "High-pressure grout delivery piping manifold with ROV dual-isolation hot stab valves",
        })

        # 10. Shear Key Mechanical Weld Bead Array (Highlight Marker)
        elements.append({
            "name": "Shear Key Weld Bead Group",
            "type": "SHEAR_KEY_GROUP",
            "origin": [sx, sy, sz + 500.0],
            "key_count": int(p.sleeve_length_mm / p.shear_key_spacing_mm),
            "spacing_mm": p.shear_key_spacing_mm,
            "key_height_mm": p.shear_key_height_mm,
            "key_width_mm": p.shear_key_width_mm,
            "material": "Submerged Arc Weld Deposit (fy=500 MPa)",
            "color": "#f97316",  # Orange Mechanical Beads
            "description": f"Interlocking annular shear key weld beads h={p.shear_key_height_mm:.0f}mm s={p.shear_key_spacing_mm:.0f}mm",
        })

        return elements
