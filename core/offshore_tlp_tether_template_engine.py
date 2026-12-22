"""
core/offshore_tlp_tether_template_engine.py

Design and 3D parametric modeling engine for Offshore Tension Leg Platform (TLP)
Tether Foundation Template & Flex-Joint Anchor Receptacle (Tekla Component S66).
Compliant with API RP 2T, DNV-ST-0119, DNV-RP-C205, ISO 19904-1, and DNV-RP-B401.
"""

import math
from dataclasses import dataclass
from enum import Enum
from typing import List, Dict, Any, Tuple, Optional


class TlpTemplatePattern(str, Enum):
    FOUR_TETHER_SQUARE = "FOUR_TETHER_SQUARE"       # Standard 4-tether square template with central suction pile
    SIX_TETHER_HEXAGONAL = "SIX_TETHER_HEXAGONAL"   # 6-tether hexagonal seabed template for ultra-deepwater
    DUAL_TETHER_PIN_PILE = "DUAL_TETHER_PIN_PILE"   # 2-tether compact corner pod with twin pin-piles


@dataclass
class OffshoreTlpTetherTemplateParameters:
    """Design parameters for Offshore TLP Tether Anchor Template (Component S66)."""
    pattern: TlpTemplatePattern = TlpTemplatePattern.FOUR_TETHER_SQUARE
    steel_grade: str = "S420ML (fy=420 MPa)"
    steel_yield_mpa: float = 420.0
    forging_grade: str = "Forged Alloy 4340 QT (fy=690 MPa)"
    forging_yield_mpa: float = 690.0

    # Foundation Box Frame Dimensions
    template_size_mm: float = 12000.0                   # Frame outer width/length (mm)
    frame_width_mm: float = 1200.0                      # Box girder width (mm)
    frame_depth_mm: float = 1800.0                      # Box girder height (mm)
    frame_wall_thk_mm: float = 40.0                     # Box girder plate thickness (mm)
    frame_diaphragm_spacing_mm: float = 1500.0          # Internal transverse stiffener spacing (mm)

    # Central Suction Pile / Guide Collar
    pile_collar_od_mm: float = 3800.0                   # Suction pile guide collar outer diameter (mm)
    pile_collar_wt_mm: float = 50.0                     # Pile collar wall thickness (mm)
    pile_collar_height_mm: float = 3500.0               # Height of central pile sleeve (mm)
    shear_key_count: int = 12                           # Number of internal grout/shear keys

    # Articulated Tether Latch Receptacles (BTC Porches)
    tether_count: int = 4                               # Number of tether latch receptacles
    tether_radius_mm: float = 4200.0                    # Distance from center to tether porch (mm)
    receptacle_od_mm: float = 1100.0                    # Receptacle forged cylinder outer diameter (mm)
    receptacle_id_mm: float = 650.0                     # Receptacle bore diameter (mm)
    receptacle_height_mm: float = 2200.0                # Total height of latch receptacle barrel (mm)
    receptacle_seat_thk_mm: float = 120.0               # Spherical flex-joint bearing seat thickness (mm)
    flex_joint_spherical_rad_mm: float = 750.0          # Elastomeric flex-joint spherical radius (mm)

    # Entry Guide Cones (Wireline / ROV Assistance)
    guide_cone_flare_angle_deg: float = 60.0            # Guide funnel cone opening angle (deg)
    guide_cone_top_dia_mm: float = 1800.0               # Top flared cone diameter (mm)
    guide_cone_thk_mm: float = 25.0                     # Cone plate thickness (mm)

    # Mud Skirts & Geotechnical Seabed Contact
    skirt_depth_mm: float = 1000.0                      # Seabed clay penetration skirt depth (mm)
    skirt_thk_mm: float = 20.0                          # Mud skirt plate thickness (mm)
    soil_undrained_shear_kpa: float = 35.0              # Seabed soil shear strength su (kPa)

    # Cathodic Protection (DNV-RP-B401)
    anode_count: int = 24                               # Sacrificial stand-off anode bars
    anode_mass_kg: float = 250.0                        # Individual anode alloy mass (kg)
    design_life_years: float = 30.0                     # Field design operational life (years)

    # Factored Design Storm Metocean & Tendon Loads
    tether_storm_tension_kn: float = 12000.0            # Factored peak uplift tension per tendon (kN)
    tether_misalignment_deg: float = 6.0                # Maximum surge/sway pitch flex angle (deg)
    lateral_wave_force_kn: float = 3600.0               # Factored lateral wave & current base shear (kN)


@dataclass
class OffshoreTlpTetherTemplateReport:
    """Calculated engineering checks and capacity ratios for Component S66."""
    bearing_stress_mpa: float
    allowable_bearing_mpa: float
    bearing_utilization: float

    bursting_stress_mpa: float
    allowable_bursting_mpa: float
    bursting_utilization: float

    box_girder_moment_kNm: float
    box_girder_capacity_kNm: float
    box_girder_utilization: float

    collar_shear_force_kn: float
    collar_shear_capacity_kn: float
    collar_shear_utilization: float

    skirt_lateral_shear_kn: float
    skirt_lateral_capacity_kn: float
    skirt_lateral_utilization: float

    required_anode_mass_kg: float
    installed_anode_mass_kg: float
    anode_utilization: float

    overall_utilization: float
    status: str
    governing_mode: str


class OffshoreTlpTetherTemplateEngine:
    """Engineering calculation and 3D solid element generator for TLP Tether Template (S66)."""

    def __init__(self, params: Optional[OffshoreTlpTetherTemplateParameters] = None):
        self.params = params or OffshoreTlpTetherTemplateParameters()

    def calculate(self, params: Optional[OffshoreTlpTetherTemplateParameters] = None) -> OffshoreTlpTetherTemplateReport:
        """Evaluates structural integrity, bearing, bursting, flexure, and geotechnical capacities."""
        p = params or self.params

        # 1. Tether Receptacle Latch Bearing Resistance (API RP 2T / ISO 19904-1)
        # Bearing contact area on spherical/conical latch shoulder
        area_bearing_mm2 = (math.pi / 4.0) * (p.receptacle_od_mm ** 2 - p.receptacle_id_mm ** 2)
        bearing_force_n = p.tether_storm_tension_kn * 1000.0
        bearing_stress_mpa = bearing_force_n / max(1.0, area_bearing_mm2)
        # High strength forged alloy allowable bearing with safety factor
        allowable_bearing_mpa = (1.25 * p.forging_yield_mpa) / 1.10
        u_bearing = bearing_stress_mpa / allowable_bearing_mpa

        # 2. Receptacle Thick-Cylinder Bursting Hoop Stress (Lam\u00e9 Formulation)
        misalign_rad = math.radians(p.tether_misalignment_deg)
        lateral_kick_n = bearing_force_n * math.sin(misalign_rad)
        contact_length_mm = p.receptacle_seat_thk_mm * 1.5
        internal_pressure_mpa = lateral_kick_n / (p.receptacle_id_mm * contact_length_mm)
        ro = p.receptacle_od_mm * 0.5
        ri = p.receptacle_id_mm * 0.5
        # Lam\u00e9 peak hoop tensile stress at inner bore
        bursting_stress_mpa = internal_pressure_mpa * ((ro**2 + ri**2) / max(1.0, (ro**2 - ri**2)))
        allowable_bursting_mpa = p.forging_yield_mpa / 1.10
        u_bursting = bursting_stress_mpa / allowable_bursting_mpa

        # 3. Template Outrigger Box Girder Flexure (EN 1993-1-1 / API RP 2A)
        cantilever_arm_m = max(0.5, (p.tether_radius_mm - (p.pile_collar_od_mm * 0.5)) / 1000.0)
        box_moment_knm = p.tether_storm_tension_kn * cantilever_arm_m
        b = p.frame_width_mm
        h = p.frame_depth_mm
        t = p.frame_wall_thk_mm
        # Plastic section modulus for hollow box girder
        b_in = max(10.0, b - 2.0 * t)
        h_in = max(10.0, h - 2.0 * t)
        w_pl_mm3 = (b * (h ** 2) / 4.0) - (b_in * (h_in ** 2) / 4.0)
        box_capacity_knm = (w_pl_mm3 * p.steel_yield_mpa / 1.05) / 1.0e6
        u_box_girder = box_moment_knm / max(1.0, box_capacity_knm)

        # 4. Suction Pile Collar Shear Key Transfer Capacity
        total_uplift_kn = p.tether_count * p.tether_storm_tension_kn
        # Ring shear area through sleeve and weld collars
        collar_shear_area_mm2 = math.pi * p.pile_collar_od_mm * p.pile_collar_wt_mm * p.shear_key_count * 0.4
        collar_capacity_kn = (collar_shear_area_mm2 * (p.steel_yield_mpa / math.sqrt(3.0)) / 1.10) / 1000.0
        u_collar_shear = total_uplift_kn / max(1.0, collar_capacity_kn)

        # 5. Geotechnical Skirt Sliding & Lateral Seabed Resistance (API RP 2GEO)
        base_area_m2 = (p.template_size_mm / 1000.0) ** 2
        skirt_perimeter_m = 4.0 * (p.template_size_mm / 1000.0)
        skirt_area_m2 = skirt_perimeter_m * (p.skirt_depth_mm / 1000.0)
        # Lateral undrained soil capacity
        skirt_lateral_capacity_kn = (base_area_m2 * p.soil_undrained_shear_kpa) + (skirt_area_m2 * p.soil_undrained_shear_kpa * 2.0)
        u_skirt = p.lateral_wave_force_kn / max(1.0, skirt_lateral_capacity_kn)

        # 6. Cathodic Protection Anode Sizing (DNV-RP-B401)
        wetted_steel_area_m2 = base_area_m2 * 2.5 + skirt_area_m2 + 50.0
        design_current_a = wetted_steel_area_m2 * 0.080  # 80 mA/m2 mean current density in deepwater
        anode_capacity_ah_per_kg = 2000.0  # Al-Zn-In alloy electrochemical capacity
        util_factor = 0.85
        req_anode_kg = (design_current_a * p.design_life_years * 8760.0) / (anode_capacity_ah_per_kg * util_factor)
        installed_anode_kg = p.anode_count * p.anode_mass_kg
        u_anode = req_anode_kg / max(1.0, installed_anode_kg)

        utils = {
            "Tether Receptacle Latch Bearing": u_bearing,
            "Receptacle Thick-Cylinder Bursting": u_bursting,
            "Outrigger Box Girder Flexure": u_box_girder,
            "Collar Shear Transfer": u_collar_shear,
            "Seabed Skirt Lateral Resistance": u_skirt,
            "Cathodic Anode Mass": u_anode,
        }
        gov_mode = max(utils, key=utils.get)
        ov_util = utils[gov_mode]
        status = "PASS" if ov_util <= 1.00 else "FAIL"

        return OffshoreTlpTetherTemplateReport(
            bearing_stress_mpa=bearing_stress_mpa,
            allowable_bearing_mpa=allowable_bearing_mpa,
            bearing_utilization=u_bearing,
            bursting_stress_mpa=bursting_stress_mpa,
            allowable_bursting_mpa=allowable_bursting_mpa,
            bursting_utilization=u_bursting,
            box_girder_moment_kNm=box_moment_knm,
            box_girder_capacity_kNm=box_capacity_knm,
            box_girder_utilization=u_box_girder,
            collar_shear_force_kn=total_uplift_kn,
            collar_shear_capacity_kn=collar_capacity_kn,
            collar_shear_utilization=u_collar_shear,
            skirt_lateral_shear_kn=p.lateral_wave_force_kn,
            skirt_lateral_capacity_kn=skirt_lateral_capacity_kn,
            skirt_lateral_utilization=u_skirt,
            required_anode_mass_kg=req_anode_kg,
            installed_anode_mass_kg=installed_anode_kg,
            anode_utilization=u_anode,
            overall_utilization=ov_util,
            status=status,
            governing_mode=gov_mode,
        )

    def generate_cad_elements(
        self,
        origin: Any = (0.0, 0.0, 0.0),
        params: Optional[OffshoreTlpTetherTemplateParameters] = None
    ) -> List[Dict[str, Any]]:
        """Generates 3D CAD parametric geometry elements for the TLP tether template (Component S66)."""
        if isinstance(origin, OffshoreTlpTetherTemplateParameters):
            params = origin
            origin = (0.0, 0.0, 0.0)
        p = params or self.params
        ox, oy, oz = origin
        elements: List[Dict[str, Any]] = []

        half_sz = p.template_size_mm * 0.5
        box_w = p.frame_width_mm
        box_h = p.frame_depth_mm

        # 1. Box Girder Primary Perimeter Frame X
        elements.append({
            "name": "Box Girder Perimeter Frame X",
            "type": "BOX_GIRDER_PRIMARY_GRID_FRAME",
            "origin": [ox - half_sz, oy - half_sz, oz],
            "dimensions": [p.template_size_mm, box_w, box_h],
            "wall_thickness": p.frame_wall_thk_mm,
            "material": p.steel_grade,
            "color": "#1e3a8a",  # Deep Marine Blue
            "description": f"Primary tubular box girder frame X {p.template_size_mm:.0f}x{box_w:.0f}x{box_h:.0f}mm",
        })

        # 2. Box Girder Primary Perimeter Frame Y
        elements.append({
            "name": "Box Girder Perimeter Frame Y",
            "type": "BOX_GIRDER_PERIMETER_Y",
            "origin": [ox - half_sz, oy + half_sz - box_w, oz],
            "dimensions": [p.template_size_mm, box_w, box_h],
            "wall_thickness": p.frame_wall_thk_mm,
            "material": p.steel_grade,
            "color": "#1e40af",  # Deep Cobalt Blue
            "description": f"Primary tubular box girder frame Y {p.template_size_mm:.0f}x{box_w:.0f}x{box_h:.0f}mm",
        })

        # 3. Central Suction Pile Collar Sleeve
        elements.append({
            "name": "Central Suction Pile Guide Sleeve",
            "type": "CENTRAL_PILE_COLLAR_SLEEVE",
            "origin": [ox, oy, oz],
            "diameter": p.pile_collar_od_mm,
            "wall_thickness": p.pile_collar_wt_mm,
            "height": p.pile_collar_height_mm,
            "shear_keys": p.shear_key_count,
            "material": "S420ML Guide Collar",
            "color": "#0284c7",  # Structural Cyan
            "description": f"Central suction pile guide sleeve OD={p.pile_collar_od_mm:.0f}mm H={p.pile_collar_height_mm:.0f}mm",
        })

        # 4, 5, 6, 7. Four Articulated Tether Latch Receptacles (Corner Porches)
        rad = p.tether_radius_mm
        angles = [45.0, 135.0, 225.0, 315.0]
        quad_names = ["NE", "NW", "SW", "SE"]
        for idx, (ang, qname) in enumerate(zip(angles, quad_names)):
            rad_ang = math.radians(ang)
            rx = ox + rad * math.cos(rad_ang)
            ry = oy + rad * math.sin(rad_ang)
            rz = oz + (box_h * 0.5)
            elements.append({
                "name": f"Tether Latch Receptacle {qname}",
                "type": f"TETHER_LATCH_RECEPTACLE_{qname}",
                "origin": [rx, ry, rz],
                "diameter": p.receptacle_od_mm,
                "bore_diameter": p.receptacle_id_mm,
                "height": p.receptacle_height_mm,
                "seat_thickness": p.receptacle_seat_thk_mm,
                "material": p.forging_grade,
                "color": "#b45309",  # Forged Amber Alloy
                "description": f"Forged tether latch barrel {qname} OD={p.receptacle_od_mm:.0f} ID={p.receptacle_id_mm:.0f}mm",
            })

        # 8. Entry Guide Cones Group (Flared Top Funnels)
        elements.append({
            "name": "Wireline Entry Guide Funnels",
            "type": "ROV_ENTRY_GUIDE_FUNNELS_GROUP",
            "origin": [ox, oy, oz + p.receptacle_height_mm],
            "flare_angle": p.guide_cone_flare_angle_deg,
            "top_diameter": p.guide_cone_top_dia_mm,
            "thickness": p.guide_cone_thk_mm,
            "material": p.steel_grade,
            "color": "#d97706",  # High-Visibility ROV Safety Yellow-Orange
            "description": f"4x Tether insertion guide cones flared to dia={p.guide_cone_top_dia_mm:.0f}mm",
        })

        # 9. Radial Gusset Stiffener Brackets & Outrigger Braces
        elements.append({
            "name": "Radial Box Stiffeners & Gussets",
            "type": "RADIAL_GUSSET_STIFFENER_BRACKETS",
            "origin": [ox, oy, oz],
            "bracket_count": 8,
            "plate_thickness": p.frame_wall_thk_mm,
            "material": p.steel_grade,
            "color": "#3b82f6",  # Blue Bracket Gussets
            "description": "Heavy welded outrigger gusset brackets transmitting tension to suction collar",
        })

        # 10. Seabed Mud Penetration Skirts
        elements.append({
            "name": "Seabed Mud Penetration Skirts",
            "type": "SEABED_MUD_PENETRATION_SKIRTS",
            "origin": [ox - half_sz, oy - half_sz, oz - p.skirt_depth_mm],
            "dimensions": [p.template_size_mm, p.template_size_mm, p.skirt_depth_mm],
            "thickness": p.skirt_thk_mm,
            "material": "S355ML Penetration Skirts",
            "color": "#0f172a",  # Deep Charcoal Skirts
            "description": f"Perimeter clay penetration skirts d={p.skirt_depth_mm:.0f}mm t={p.skirt_thk_mm:.0f}mm",
        })

        # 11. Cathodic Protection Sacrificial Anodes Cluster (DNV-RP-B401)
        elements.append({
            "name": "Cathodic Sacrificial Anode Cluster",
            "type": "DNV_RP_B401_ANODE_CLUSTER",
            "origin": [ox, oy, oz],
            "anode_count": p.anode_count,
            "single_mass_kg": p.anode_mass_kg,
            "material": "Al-Zn-In Galvanic Alloy",
            "color": "#cbd5e1",  # Metallic Zinc Silver
            "description": f"{p.anode_count}x sacrificial anode bars ({p.anode_count * p.anode_mass_kg:.0f}kg total)",
        })

        return elements
