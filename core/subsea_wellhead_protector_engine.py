"""
core/subsea_wellhead_protector_engine.py

Design and 3D modeling engine for Subsea Wellhead Protective Structure (WHPS / SPS)
& Fishing-Friendly Gravity Base Trapeze (Tekla Macro S67).
Compliant with NORSOK U-001, ISO 13628-1, API RP 17A, DNV-RP-F111, and DNV-RP-B401.
"""

import math
from dataclasses import dataclass
from enum import Enum
from typing import List, Dict, Any, Tuple, Optional


class ProtectorFrameStyle(str, Enum):
    PYRAMIDAL_TRAPEZE_4LEGS = "PYRAMIDAL_TRAPEZE_4LEGS"  # Standard 4-leg overtrawlable trapeze
    HINGED_ROOF_HATCH = "HINGED_ROOF_HATCH"              # Trapeze with dual-leaf ROV hinged roof
    GRAVITY_BASE_SKIRTED = "GRAVITY_BASE_SKIRTED"        # Heavy mudmat gravity base with deep suction skirts


@dataclass
class SubseaWellheadProtectorParameters:
    """Design parameters for Subsea Wellhead Protection Structure (Macro S67)."""
    frame_style: ProtectorFrameStyle = ProtectorFrameStyle.PYRAMIDAL_TRAPEZE_4LEGS
    steel_grade: str = "S355ML (fy=355 MPa)"
    yield_strength_mpa: float = 355.0

    # Overall Geometry
    base_length_mm: float = 8500.0                       # Base footprint length (mm)
    base_width_mm: float = 8500.0                        # Base footprint width (mm)
    top_length_mm: float = 3500.0                        # Top roof hatch length (mm)
    top_width_mm: float = 3500.0                         # Top roof hatch width (mm)
    total_height_mm: float = 3500.0                      # Total vertical height (mm)

    # Mudmat & Skirt Foundation
    mudmat_plate_width_mm: float = 900.0                 # Perimeter mudmat flange width (mm)
    mudmat_plate_thk_mm: float = 16.0                    # Mudmat bottom plate thickness (mm)
    skirt_depth_mm: float = 400.0                        # Seabed clay penetration skirt depth (mm)
    skirt_thk_mm: float = 12.0                           # Penetration skirt plate thickness (mm)
    seabed_shear_strength_kpa: float = 18.0              # Undrained shear strength su of seabed clay (kPa)

    # Corner Legs & Framing Tubulars
    corner_leg_od_mm: float = 457.2                      # Main inclined corner tubular leg OD (mm)
    corner_leg_wt_mm: float = 22.2                       # Leg wall thickness (mm)
    top_collar_od_mm: float = 355.6                      # Top horizontal collar tubular OD (mm)
    top_collar_wt_mm: float = 16.0                       # Top collar wall thickness (mm)

    # Overtrawlable Deflector Ribs (NORSOK U-001)
    deflector_bar_od_mm: float = 219.1                   # Inclined trawl deflector bar OD (mm)
    deflector_bar_wt_mm: float = 12.7                    # Deflector wall thickness (mm)
    deflector_bars_per_face: int = 3                     # Number of intermediate deflector rails per sloping face

    # Retrievable Roof Hatch & Dropped Object Grating
    hatch_beam_profile: str = "HEB200"                   # Hatch perimeter profile
    grating_impact_energy_kj: float = 25.0               # Dropped drill string design impact kinetic energy (kJ)
    rov_handle_count: int = 4                            # Number of API 17H ROV grab/latch handles

    # Cathodic Protection (DNV-RP-B401)
    anode_count: int = 12                                # Sacrificial stand-off anode bars
    anode_weight_kg: float = 180.0                       # Single zinc/aluminum alloy anode mass (kg)
    design_life_years: float = 30.0                      # Subsea field operational design life (years)

    # Design Environmental & Trawl Loads (DNV-RP-F111)
    trawl_pull_force_kn: float = 450.0                   # Horizontal trawl net snag pull load (kN)
    trawl_impact_force_kn: float = 280.0                 # Otter board dynamic impact point load (kN)
    submerged_weight_kn: float = 320.0                   # In-situ submerged deadweight of structure (kN)


@dataclass
class SubseaWellheadProtectorReport:
    """Calculated engineering checks and capacity ratios for Macro S67."""
    slope_angle_deg: float
    max_allowable_slope_deg: float
    slope_angle_utilization: float

    trawl_leg_bending_stress_mpa: float
    allowable_leg_stress_mpa: float
    leg_bending_utilization: float

    trawl_impact_energy_ratio: float
    impact_energy_capacity_kj: float

    dropped_object_utilization: float
    dropped_object_capacity_kj: float

    mudmat_sliding_capacity_kn: float
    sliding_utilization: float

    mudmat_overturning_ratio: float

    cathodic_anode_mass_provided_kg: float
    cathodic_anode_mass_required_kg: float
    cathodic_protection_utilization: float

    is_adequate: bool
    status_summary: str


class SubseaWellheadProtectorEngine:
    """
    Subsea Wellhead Protective Structure & Fishing-Friendly Gravity Base Trapeze (Tekla Macro S67).
    Performs overtrawlability angle check, trawl snag pullover flexure, trawl impact capacity,
    dropped-object roof energy absorption, mudmat geotechnical stability, and cathodic protection sizing.
    """

    def __init__(self, params: Optional[SubseaWellheadProtectorParameters] = None):
        self.params = params or SubseaWellheadProtectorParameters()

    def calculate(self, params: Optional[SubseaWellheadProtectorParameters] = None) -> SubseaWellheadProtectorReport:
        p = params or self.params

        # 1. Overtrawlability Slope Angle Verification (NORSOK U-001 Section 5.8: max 58 deg)
        dx = (p.base_length_mm - p.top_length_mm) * 0.5
        slope_angle_rad = math.atan(p.total_height_mm / max(dx, 100.0))
        slope_angle_deg = math.degrees(slope_angle_rad)
        max_slope_deg = 58.0
        slope_util = slope_angle_deg / max_slope_deg

        # 2. Trawl Net Pullover Corner Leg Bending (NORSOK U-001 / DNV-RP-F111)
        leg_length_mm = math.sqrt(dx ** 2 + ((p.base_width_mm - p.top_width_mm) * 0.5) ** 2 + p.total_height_mm ** 2)
        f_pull_n = p.trawl_pull_force_kn * 1000.0
        # Horizontal pull shared across 2 windward/snagged legs with fixed-pinned framing assumption
        m_leg_nmm = (f_pull_n * 0.5) * (leg_length_mm * 0.5)
        d_leg = p.corner_leg_od_mm
        t_leg = p.corner_leg_wt_mm
        di_leg = d_leg - 2.0 * t_leg
        i_leg = (math.pi / 64.0) * (d_leg ** 4 - di_leg ** 4)
        z_leg_el = i_leg / (d_leg * 0.5)
        sigma_leg_mpa = m_leg_nmm / max(z_leg_el, 1.0)
        allow_leg_stress = p.yield_strength_mpa / 1.10
        leg_util = sigma_leg_mpa / max(allow_leg_stress, 1.0)

        # 3. Trawl Otter Board Impact Energy Capacity (DNV-RP-F111)
        # Plastic section modulus of corner tubular: Zpl = (D^3 - Di^3) / 6
        z_leg_pl = (d_leg ** 3 - di_leg ** 3) / 6.0
        m_p_nmm = p.yield_strength_mpa * z_leg_pl
        # Allowed plastic hinge rotation theta_p ~ 0.08 rad
        plastic_rotation_rad = 0.08
        energy_cap_kj = (2.0 * m_p_nmm * plastic_rotation_rad) / 1e6
        design_impact_kj = 13.0  # NORSOK standard 13 kJ otter board impact
        impact_util = design_impact_kj / max(energy_cap_kj, 1.0)

        # 4. Dropped Object Kinetic Energy Capacity of Roof Hatch
        # Hatch HEB200 beams + protective steel grating
        z_hatch_pl = 430e3  # ~430 cm3 for HEB200 in mm3
        m_p_hatch_nmm = p.yield_strength_mpa * z_hatch_pl
        hatch_cap_kj = (4.0 * m_p_hatch_nmm * 0.05) / 1e6 + 15.0  # frame + grating yield membrane
        dropped_util = p.grating_impact_energy_kj / max(hatch_cap_kj, 1.0)

        # 5. Geotechnical Seabed Mudmat Sliding Stability
        perimeter_m = 2.0 * (p.base_length_mm + p.base_width_mm) / 1000.0
        mudmat_flange_w_m = p.mudmat_plate_width_mm / 1000.0
        area_mudmat_m2 = perimeter_m * mudmat_flange_w_m
        # Skirt penetration shear area
        skirt_d_m = p.skirt_depth_mm / 1000.0
        area_skirt_sides_m2 = perimeter_m * skirt_d_m * 2.0  # inner + outer
        su_kpa = p.seabed_shear_strength_kpa
        # Total clay shear resistance
        h_skirt_kn = area_skirt_sides_m2 * su_kpa
        h_mudmat_base_kn = area_mudmat_m2 * su_kpa
        f_friction_kn = p.submerged_weight_kn * 0.35  # friction on seabed
        h_total_cap_kn = max(h_skirt_kn + h_mudmat_base_kn, f_friction_kn + h_skirt_kn)
        sliding_util = p.trawl_pull_force_kn / max(h_total_cap_kn, 1.0)

        # Overturning Stability Check
        lever_arm_h_m = p.total_height_mm / 1000.0
        overturn_m_knm = p.trawl_pull_force_kn * lever_arm_h_m
        restoring_m_knm = p.submerged_weight_kn * (p.base_width_mm * 0.5 / 1000.0)
        overturn_ratio = overturn_m_knm / max(restoring_m_knm, 1.0)

        # 6. Cathodic Protection Sizing (DNV-RP-B401)
        # Wet steel surface area estimation (approximate outer + inner surface of tubes + plates)
        surf_area_m2 = (
            (4.0 * math.pi * (d_leg / 1000.0) * (leg_length_mm / 1000.0)) +
            (4.0 * math.pi * (p.top_collar_od_mm / 1000.0) * (p.top_length_mm / 1000.0)) +
            (area_mudmat_m2 * 2.0) +
            (4.0 * p.deflector_bars_per_face * math.pi * (p.deflector_bar_od_mm / 1000.0) * (leg_length_mm / 1000.0))
        )
        current_density_a_m2 = 0.080  # 80 mA/m2 for deepwater temperate
        i_mean_amps = surf_area_m2 * current_density_a_m2
        anode_capacity_ah_kg = 2000.0  # Al-Zn-In alloy electrochemical efficiency
        util_factor = 0.85
        hours = p.design_life_years * 8760.0
        req_anode_mass_kg = (i_mean_amps * hours) / (anode_capacity_ah_kg * util_factor)
        prov_anode_mass_kg = p.anode_count * p.anode_weight_kg
        cp_util = req_anode_mass_kg / max(prov_anode_mass_kg, 1.0)

        is_adequate = (
            slope_util <= 1.0 and
            leg_util <= 1.0 and
            impact_util <= 1.0 and
            dropped_util <= 1.0 and
            sliding_util <= 1.0 and
            cp_util <= 1.0
        )

        status = (
            f"WHPS S67 Status: Slope {slope_angle_deg:.1f}\u00b0 (util={slope_util:.2f}), "
            f"Leg Stress={sigma_leg_mpa:.1f}MPa (util={leg_util:.2f}), "
            f"Sliding Cap={h_total_cap_kn:.0f}kN (util={sliding_util:.2f}), "
            f"CP Anode={prov_anode_mass_kg:.0f}kg (util={cp_util:.2f}) -> {'ADEQUATE' if is_adequate else 'REVIEW NEEDED'}"
        )

        return SubseaWellheadProtectorReport(
            slope_angle_deg=round(slope_angle_deg, 2),
            max_allowable_slope_deg=max_slope_deg,
            slope_angle_utilization=round(slope_util, 3),
            trawl_leg_bending_stress_mpa=round(sigma_leg_mpa, 2),
            allowable_leg_stress_mpa=round(allow_leg_stress, 2),
            leg_bending_utilization=round(leg_util, 3),
            trawl_impact_energy_ratio=round(impact_util, 3),
            impact_energy_capacity_kj=round(energy_cap_kj, 2),
            dropped_object_utilization=round(dropped_util, 3),
            dropped_object_capacity_kj=round(hatch_cap_kj, 2),
            mudmat_sliding_capacity_kn=round(h_total_cap_kn, 1),
            sliding_utilization=round(sliding_util, 3),
            mudmat_overturning_ratio=round(overturn_ratio, 3),
            cathodic_anode_mass_provided_kg=round(prov_anode_mass_kg, 1),
            cathodic_anode_mass_required_kg=round(req_anode_mass_kg, 1),
            cathodic_protection_utilization=round(cp_util, 3),
            is_adequate=is_adequate,
            status_summary=status,
        )

    def generate_cad_elements(
        self,
        origin: Tuple[float, float, float] = (0.0, 0.0, 0.0),
        params: Optional[SubseaWellheadProtectorParameters] = None
    ) -> List[Dict[str, Any]]:
        """Generates 3D CAD parametric geometry elements for the subsea wellhead protector."""
        p = params or self.params
        ox, oy, oz = origin
        elements: List[Dict[str, Any]] = []

        half_bl = p.base_length_mm * 0.5
        half_bw = p.base_width_mm * 0.5
        half_tl = p.top_length_mm * 0.5
        half_tw = p.top_width_mm * 0.5
        h = p.total_height_mm

        # 1. Perimeter Mudmat Foundation Flange Plates (4 Plates)
        elements.append({
            "name": "Mudmat Base Flange Plates",
            "type": "MUDMAT_PERIMETER",
            "origin": [ox - half_bl, oy - half_bw, oz],
            "dimensions": [p.base_length_mm, p.base_width_mm, p.mudmat_plate_thk_mm],
            "plate_width": p.mudmat_plate_width_mm,
            "material": "S355ML Base Plate",
            "color": "#334155",  # Slate Dark Gray Steel
            "description": f"Perimeter mudmat bearing plates {p.base_length_mm:.0f}x{p.base_width_mm:.0f}mm w={p.mudmat_plate_width_mm:.0f}mm",
        })

        # 2. Seabed Penetration Suction Skirts (4 Under-plates)
        elements.append({
            "name": "Seabed Penetration Skirts",
            "type": "PENETRATION_SKIRTS",
            "origin": [ox - half_bl, oy - half_bw, oz - p.skirt_depth_mm],
            "dimensions": [p.base_length_mm, p.base_width_mm, p.skirt_depth_mm],
            "thickness": p.skirt_thk_mm,
            "material": "S355ML Penetration Skirt",
            "color": "#1e293b",  # Deep Charcoal Skirt
            "description": f"Seabed clay penetration skirts d={p.skirt_depth_mm:.0f}mm t={p.skirt_thk_mm:.0f}mm",
        })

        # 3. Four Main Inclined Corner Tubular Legs (Trapeze Rafters)
        corner_bases = [
            (-half_bl + p.mudmat_plate_width_mm * 0.5, -half_bw + p.mudmat_plate_width_mm * 0.5),
            (half_bl - p.mudmat_plate_width_mm * 0.5, -half_bw + p.mudmat_plate_width_mm * 0.5),
            (half_bl - p.mudmat_plate_width_mm * 0.5, half_bw - p.mudmat_plate_width_mm * 0.5),
            (-half_bl + p.mudmat_plate_width_mm * 0.5, half_bw - p.mudmat_plate_width_mm * 0.5),
        ]
        corner_tops = [
            (-half_tl, -half_tw),
            (half_tl, -half_tw),
            (half_tl, half_tw),
            (-half_tl, half_tw),
        ]

        leg_coords = []
        for i in range(4):
            bx, by = corner_bases[i]
            tx, ty = corner_tops[i]
            leg_coords.append({
                "start": [ox + bx, oy + by, oz],
                "end": [ox + tx, oy + ty, oz + h],
            })

        elements.append({
            "name": "Inclined Corner Tubular Legs",
            "type": "TUBULAR_LEGS_ARRAY",
            "legs": leg_coords,
            "outer_diameter": p.corner_leg_od_mm,
            "wall_thickness": p.corner_leg_wt_mm,
            "material": p.steel_grade,
            "color": "#eab308",  # High-Visibility Subsea Marine Yellow
            "description": f"4x Main inclined tubular legs \u00d8{p.corner_leg_od_mm:.1f}x{p.corner_leg_wt_mm:.1f}mm",
        })

        # 4. Top Collar Horizontal Ring Frame (4 Tubulars)
        elements.append({
            "name": "Top Collar Perimeter Ring Frame",
            "type": "TUBULAR_CROWN_RING",
            "origin": [ox, oy, oz + h],
            "dimensions": [p.top_length_mm, p.top_width_mm],
            "outer_diameter": p.top_collar_od_mm,
            "wall_thickness": p.top_collar_wt_mm,
            "material": p.steel_grade,
            "color": "#f59e0b",  # Amber Yellow Collar
            "description": f"Horizontal top crown collar \u00d8{p.top_collar_od_mm:.1f}x{p.top_collar_wt_mm:.1f}mm",
        })

        # 5. Overtrawlable Intermediate Deflector Ribs (NORSOK U-001)
        deflector_lines = []
        for face in range(4):
            i1 = face
            i2 = (face + 1) % 4
            bx1, by1 = corner_bases[i1]
            bx2, by2 = corner_bases[i2]
            tx1, ty1 = corner_tops[i1]
            tx2, ty2 = corner_tops[i2]

            for rib_idx in range(1, p.deflector_bars_per_face + 1):
                frac = rib_idx / (p.deflector_bars_per_face + 1)
                rx1 = bx1 + frac * (tx1 - bx1)
                ry1 = by1 + frac * (ty1 - by1)
                rx2 = bx2 + frac * (tx2 - bx2)
                ry2 = by2 + frac * (ty2 - by2)
                rz = frac * h
                deflector_lines.append({
                    "start": [ox + rx1, oy + ry1, oz + rz],
                    "end": [ox + rx2, oy + ry2, oz + rz],
                })

        elements.append({
            "name": "Overtrawlable Deflector Rails",
            "type": "DEFLECTOR_RAILS_ARRAY",
            "rails": deflector_lines,
            "outer_diameter": p.deflector_bar_od_mm,
            "wall_thickness": p.deflector_bar_wt_mm,
            "rail_count": len(deflector_lines),
            "material": p.steel_grade,
            "color": "#fbbf24",  # Lighter Marine Yellow
            "description": f"{len(deflector_lines)}x Overtrawlable tubular deflector ribs \u00d8{p.deflector_bar_od_mm:.1f}mm",
        })

        # 6. Retrievable Top Roof Hatch Frame
        elements.append({
            "name": "Retrievable Top Roof Hatch Frame",
            "type": "HATCH_FRAME",
            "origin": [ox - half_tl, oy - half_tw, oz + h],
            "dimensions": [p.top_length_mm, p.top_width_mm, 200.0],
            "profile": p.hatch_beam_profile,
            "material": "S355ML Beam Frame",
            "color": "#0ea5e9",  # Ocean Blue Hatch
            "description": f"ROV-retrievable top roof access hatch {p.top_length_mm:.0f}x{p.top_width_mm:.0f}mm ({p.hatch_beam_profile})",
        })

        # 7. Dropped Object Heavy Protection Grating
        elements.append({
            "name": "Dropped Object Protective Grating",
            "type": "GRATING_PANEL",
            "origin": [ox - half_tl + 50.0, oy - half_tw + 50.0, oz + h + 180.0],
            "dimensions": [p.top_length_mm - 100.0, p.top_width_mm - 100.0, 50.0],
            "mesh_spacing_mm": 100.0,
            "material": "Heavy High-Strength Serrated Grating",
            "color": "#38bdf8",  # Cyan Sky Mesh
            "description": f"Energy-absorbing dropped object roof mesh ({p.grating_impact_energy_kj:.0f}kJ capacity)",
        })

        # 8. API 17H ROV Grab and Latch Handles
        rov_positions = [
            [ox - half_tl * 0.7, oy - half_tw, oz + h + 250.0],
            [ox + half_tl * 0.7, oy - half_tw, oz + h + 250.0],
            [ox - half_tl * 0.7, oy + half_tw, oz + h + 250.0],
            [ox + half_tl * 0.7, oy + half_tw, oz + h + 250.0],
        ]
        elements.append({
            "name": "API 17H ROV Latch Handles",
            "type": "ROV_HANDLES",
            "positions": rov_positions,
            "handle_count": len(rov_positions),
            "material": "Passivated 316L Stainless Steel",
            "color": "#ec4899",  # Neon Pink / High-Visibility ROV Targets
            "description": "Standard API 17H manipulator grab & latch handles with release latches",
        })

        # 9. Cathodic Protection Sacrificial Anode Bars (DNV-RP-B401)
        anode_positions = []
        for i in range(p.anode_count):
            angle = (2.0 * math.pi * i) / p.anode_count
            radius = half_bl * 0.85
            ax = ox + radius * math.cos(angle)
            ay = oy + radius * math.sin(angle)
            anode_positions.append([ax, ay, oz + 250.0])

        elements.append({
            "name": "Sacrificial Stand-off Anodes",
            "type": "ANODE_CLUSTER",
            "positions": anode_positions,
            "anode_count": len(anode_positions),
            "single_weight_kg": p.anode_weight_kg,
            "material": "Al-Zn-In High-Potential Alloy",
            "color": "#94a3b8",  # Silver Gray Zinc Anodes
            "description": f"{p.anode_count}x DNV-RP-B401 stand-off sacrificial anode bars ({p.anode_weight_kg:.0f}kg each)",
        })

        # 10. Subsea Christmas Tree (XT) Clearance Envelope (Guide Volume)
        elements.append({
            "name": "Subsea Wellhead Clearance Envelope",
            "type": "CLEARANCE_ZONE",
            "origin": [ox - 1200.0, oy - 1200.0, oz],
            "dimensions": [2400.0, 2400.0, 3600.0],
            "material": "Protected XT Equipment Zone",
            "color": "#22c55e",  # Transparent Green Safety Envelope
            "description": "Protected Christmas Tree (XT) and flowline jumper envelope clearance volume",
        })

        return elements
