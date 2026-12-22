"""
core/dynamic_cable_bend_restrictor_engine.py

Design and 3D modeling engine for Dynamic Subsea Power Cable Touchdown Protection
& Bending Restrictor Arch (Tekla Component 1068).
Compliant with API RP 17B, ISO 13628-16, DNV-ST-0359, and DNV-RP-F401.
"""

import math
from dataclasses import dataclass
from enum import Enum
from typing import List, Dict, Any, Tuple, Optional


class RestrictorVertebraeMaterial(str, Enum):
    POLYURETHANE_ELASTOMER = "POLYURETHANE_ELASTOMER"   # Heavy marine structural polyurethane (Shore 90A)
    DUCTILE_CAST_IRON_GGG40 = "DUCTILE_CAST_IRON_GGG40" # Ductile cast iron vertebrae for severe deepwater
    HYBRID_COMPOSITE = "HYBRID_COMPOSITE"               # Polymer-lined alloy vertebrae collars


@dataclass
class DynamicCableBendRestrictorParameters:
    """Design parameters for Dynamic Cable Touchdown Protection (Component 1068)."""
    material_type: RestrictorVertebraeMaterial = RestrictorVertebraeMaterial.POLYURETHANE_ELASTOMER
    steel_grade: str = "S355ML (fy=355 MPa)"
    steel_yield_mpa: float = 355.0
    
    # Subsea Dynamic Cable Geometry
    cable_outer_dia_mm: float = 180.0                   # High-voltage export/inter-array dynamic cable OD (mm)
    cable_mass_kg_m: float = 55.0                       # Cable mass in air (kg/m)
    cable_min_bend_radius_m: float = 3.5                # Minimum allowable bend radius MBR (m)

    # Bend Restrictor Vertebrae String
    restrictor_length_m: float = 9.0                    # Total longitudinal length of vertebrae string (m)
    vertebrae_outer_dia_mm: float = 420.0               # Outer diameter of interlocking vertebrae collar (mm)
    vertebrae_pitch_length_mm: float = 250.0            # Unit length of single vertebrae module (mm)
    lock_angle_deg: float = 4.0                         # Interlocking angular stop limit per segment (deg)
    vertebrae_compressive_cap_mpa: float = 65.0         # Ultimate compressive contact capacity (MPa)

    # Seabed Touchdown Arch Support Frame
    arch_span_length_mm: float = 7500.0                 # Seabed arch mudmat length (mm)
    arch_width_mm: float = 5500.0                       # Seabed arch mudmat width (mm)
    arch_apex_height_mm: float = 1600.0                 # Arch apex height above mudline (mm)
    arch_tubular_leg_od_mm: float = 323.9               # Arch frame main tubular OD (mm)
    arch_tubular_leg_wt_mm: float = 16.0                # Arch frame leg wall thickness (mm)
    skirt_depth_mm: float = 350.0                       # Anti-scour penetration skirt depth (mm)

    # Bellmouth Funnel & Split Clamp
    bellmouth_flair_dia_mm: float = 600.0               # Flared entrance trumpet funnel diameter (mm)
    clamp_length_mm: float = 1200.0                     # Saddle hold-down clamp length (mm)
    clamp_bolt_count: int = 8                           # Hold-down stud bolts
    clamp_bolt_dia_mm: float = 36.0                     # Stud bolt diameter (mm)

    # Dynamic Loads & Fatigue (API RP 17B / DNV-ST-0359)
    dynamic_cable_tension_kn: float = 380.0             # Ultimate factored dynamic cable tension (kN)
    extreme_bending_moment_knm: float = 45.0            # Wave-induced extreme peak bending moment (kNm)
    seabed_cross_current_speed_ms: float = 1.2          # Bottom hydrodynamic current velocity (m/s)
    submerged_arch_weight_kn: float = 260.0             # In-situ submerged deadweight of arch frame (kN)

    # Cathodic Protection (DNV-RP-B401)
    anode_count: int = 6                                # Stand-off sacrificial anode bars
    anode_weight_kg: float = 90.0                       # Anode unit mass (kg)
    design_life_years: float = 25.0                     # Design life (years)


@dataclass
class DynamicCableBendRestrictorReport:
    """Calculated engineering checks and capacity ratios for Component 1068."""
    locking_bend_radius_m: float
    mbr_limit_m: float
    mbr_utilization: float

    locking_moment_capacity_knm: float
    bending_moment_utilization: float

    vertebrae_contact_stress_mpa: float
    allowable_contact_stress_mpa: float
    vertebrae_stress_utilization: float

    touchdown_clamp_grip_kn: float
    clamp_slip_utilization: float

    arch_sliding_capacity_kn: float
    arch_sliding_utilization: float

    arch_overturning_ratio: float

    cathodic_protection_utilization: float

    is_adequate: bool
    status_summary: str


class DynamicCableBendRestrictorEngine:
    """
    Dynamic Subsea Power Cable Touchdown Protection & Bending Restrictor Arch (1068).
    Calculates interlocking vertebrae locking bend radius, locking moment capacity,
    contact compressive stress, touchdown clamp grip, and mudmat on-bottom hydrodynamic stability.
    """

    def __init__(self, params: Optional[DynamicCableBendRestrictorParameters] = None):
        self.params = params or DynamicCableBendRestrictorParameters()

    def calculate(self, params: Optional[DynamicCableBendRestrictorParameters] = None) -> DynamicCableBendRestrictorReport:
        p = params or self.params

        # 1. Minimum Bend Radius (MBR) Enforced by Interlocking Vertebrae (API RP 17B)
        # R_lock = L_pitch / (2 * sin(theta_lock / 2))
        theta_rad = math.radians(p.lock_angle_deg)
        r_lock_m = (p.vertebrae_pitch_length_mm / 1000.0) / (2.0 * math.sin(theta_rad * 0.5))
        # Utilization: MBR_allow / R_lock (R_lock must be >= MBR_allow)
        mbr_util = p.cable_min_bend_radius_m / max(r_lock_m, 0.1)

        # 2. Interlocking Vertebrae Locking Moment Capacity
        # Arm between interlocking contact lugs: d_lug ~ 0.75 * D_vertebrae
        d_lug_m = (p.vertebrae_outer_dia_mm * 0.75) / 1000.0
        # Lug contact area ~ 150 cm2 = 0.015 m2
        a_contact_m2 = 0.015
        f_contact_kn = a_contact_m2 * (p.vertebrae_compressive_cap_mpa * 1000.0) * 0.65
        m_lock_cap_knm = f_contact_kn * d_lug_m
        moment_util = p.extreme_bending_moment_knm / max(m_lock_cap_knm, 1.0)

        # 3. Vertebrae Contact Compressive Stress Check
        contact_force_kn = p.extreme_bending_moment_knm / max(d_lug_m, 0.1)
        sigma_contact_mpa = (contact_force_kn * 1000.0) / (a_contact_m2 * 1e6)
        allow_contact_mpa = p.vertebrae_compressive_cap_mpa / 1.50
        contact_util = sigma_contact_mpa / max(allow_contact_mpa, 1.0)

        # 4. Touchdown Arch Clamp Anti-Slip Resistance
        a_bolt_mm2 = (math.pi / 4.0) * (p.clamp_bolt_dia_mm ** 2)
        bolt_preload_n = 0.65 * 640.0 * a_bolt_mm2  # Grade 8.8
        total_clamping_n = (p.clamp_bolt_count * 0.5) * bolt_preload_n * 2.0
        mu_lining = 0.40
        clamp_grip_kn = (total_clamping_n * mu_lining) / 1000.0
        clamp_util = p.dynamic_cable_tension_kn / max(clamp_grip_kn, 1.0)

        # 5. Mudmat Arch On-Bottom Stability (Sliding & Overturning)
        # Hydrodynamic current drag on arch + dynamic cable pull component
        base_area_m2 = (p.arch_span_length_mm / 1000.0) * (p.arch_width_mm / 1000.0)
        perimeter_m = 2.0 * (p.arch_span_length_mm + p.arch_width_mm) / 1000.0
        skirt_area_m2 = perimeter_m * (p.skirt_depth_mm / 1000.0)
        su_kpa = 18.0  # soft seabed clay
        h_sliding_cap_kn = (base_area_m2 * su_kpa) + (skirt_area_m2 * su_kpa) + (p.submerged_arch_weight_kn * 0.35)
        # Horizontal resultant force: 40% of dynamic tension + hydrodynamic drag
        h_load_kn = p.dynamic_cable_tension_kn * 0.45 + 25.0
        sliding_util = h_load_kn / max(h_sliding_cap_kn, 1.0)

        # Overturning Stability
        lever_arm_m = p.arch_apex_height_mm / 1000.0
        m_overturn_knm = h_load_kn * lever_arm_m
        m_restore_knm = p.submerged_arch_weight_kn * (p.arch_width_mm * 0.5 / 1000.0)
        overturn_ratio = m_overturn_knm / max(m_restore_knm, 1.0)

        # 6. Cathodic Protection Sizing (DNV-RP-B401)
        surf_area_m2 = 35.0
        i_mean_amps = surf_area_m2 * 0.080
        hours = p.design_life_years * 8760.0
        req_anode_mass_kg = (i_mean_amps * hours) / (2000.0 * 0.85)
        prov_anode_mass_kg = p.anode_count * p.anode_weight_kg
        cp_util = req_anode_mass_kg / max(prov_anode_mass_kg, 1.0)

        is_adequate = (
            mbr_util <= 1.0 and
            moment_util <= 1.0 and
            contact_util <= 1.0 and
            clamp_util <= 1.0 and
            sliding_util <= 1.0 and
            overturn_ratio <= 1.0 and
            cp_util <= 1.0
        )

        status = (
            f"Cable Restrictor 1068 Status: MBR Lock={r_lock_m:.2f}m (limit {p.cable_min_bend_radius_m:.1f}m, util={mbr_util:.2f}), "
            f"Moment Cap={m_lock_cap_knm:.0f}kNm (util={moment_util:.2f}), Clamp Grip={clamp_grip_kn:.0f}kN (util={clamp_util:.2f}), "
            f"Arch Sliding Cap={h_sliding_cap_kn:.0f}kN (util={sliding_util:.2f}) -> {'ADEQUATE' if is_adequate else 'REVIEW NEEDED'}"
        )

        return DynamicCableBendRestrictorReport(
            locking_bend_radius_m=round(r_lock_m, 2),
            mbr_limit_m=p.cable_min_bend_radius_m,
            mbr_utilization=round(mbr_util, 3),
            locking_moment_capacity_knm=round(m_lock_cap_knm, 1),
            bending_moment_utilization=round(moment_util, 3),
            vertebrae_contact_stress_mpa=round(sigma_contact_mpa, 2),
            allowable_contact_stress_mpa=round(allow_contact_mpa, 2),
            vertebrae_stress_utilization=round(contact_util, 3),
            touchdown_clamp_grip_kn=round(clamp_grip_kn, 1),
            clamp_slip_utilization=round(clamp_util, 3),
            arch_sliding_capacity_kn=round(h_sliding_cap_kn, 1),
            arch_sliding_utilization=round(sliding_util, 3),
            arch_overturning_ratio=round(overturn_ratio, 3),
            cathodic_protection_utilization=round(cp_util, 3),
            is_adequate=is_adequate,
            status_summary=status,
        )

    def generate_cad_elements(
        self,
        origin: Any = (0.0, 0.0, 0.0),
        params: Optional[DynamicCableBendRestrictorParameters] = None
    ) -> List[Dict[str, Any]]:
        """Generates 3D CAD parametric geometry elements for the subsea dynamic cable touchdown arch."""
        if isinstance(origin, DynamicCableBendRestrictorParameters):
            params = origin
            origin = (0.0, 0.0, 0.0)
        p = params or self.params
        ox, oy, oz = origin
        elements: List[Dict[str, Any]] = []

        half_span = p.arch_span_length_mm * 0.5
        half_w = p.arch_width_mm * 0.5

        # 1. Seabed Mudmat Foundation Base Frame & Corner Pads
        elements.append({
            "name": "Seabed Mudmat Arch Base Frame",
            "type": "MUDMAT_FRAME",
            "origin": [ox - half_span, oy - half_w, oz],
            "dimensions": [p.arch_span_length_mm, p.arch_width_mm, 25.0],
            "material": "S355ML Base Mudmat Plates",
            "color": "#334155",  # Slate Dark Gray Steel
            "description": f"Seabed touchdown mudmat base frame {p.arch_span_length_mm:.0f}x{p.arch_width_mm:.0f}mm",
        })

        # 2. Seabed Anti-Scour Penetration Skirts
        elements.append({
            "name": "Seabed Penetration Skirts",
            "type": "PENETRATION_SKIRTS",
            "origin": [ox - half_span, oy - half_w, oz - p.skirt_depth_mm],
            "dimensions": [p.arch_span_length_mm, p.arch_width_mm, p.skirt_depth_mm],
            "material": "S355ML Penetration Skirts",
            "color": "#1e293b",
            "description": f"Seabed clay penetration skirts d={p.skirt_depth_mm:.0f}mm",
        })

        # 3. Tubular Touchdown Arch Support Legs (A-frame pair)
        apex_z = oz + p.arch_apex_height_mm
        elements.append({
            "name": "Tubular Arch Support Legs",
            "type": "TUBULAR_ARCH_LEGS",
            "legs": [
                {"start": [ox - half_span * 0.7, oy - half_w * 0.7, oz], "end": [ox, oy, apex_z]},
                {"start": [ox + half_span * 0.7, oy - half_w * 0.7, oz], "end": [ox, oy, apex_z]},
                {"start": [ox - half_span * 0.7, oy + half_w * 0.7, oz], "end": [ox, oy, apex_z]},
                {"start": [ox + half_span * 0.7, oy + half_w * 0.7, oz], "end": [ox, oy, apex_z]},
            ],
            "outer_diameter": p.arch_tubular_leg_od_mm,
            "wall_thickness": p.arch_tubular_leg_wt_mm,
            "material": p.steel_grade,
            "color": "#eab308",  # Marine Yellow Arch Tubulars
            "description": f"4x Main tubular arch legs \u00d8{p.arch_tubular_leg_od_mm:.1f}x{p.arch_tubular_leg_wt_mm:.1f}mm",
        })

        # 4. Touchdown Cable Support Saddle Bed
        elements.append({
            "name": "Curved Cable Support Saddle Bed",
            "type": "CABLE_SADDLE",
            "origin": [ox - p.clamp_length_mm * 0.5, oy - 200.0, apex_z],
            "dimensions": [p.clamp_length_mm, 400.0, 250.0],
            "material": "S355ML Saddle with Polyurethane Cradle",
            "color": "#0284c7",  # Structural Blue Saddle
            "description": f"Radiused cable touchdown cradle saddle L={p.clamp_length_mm:.0f}mm",
        })

        # 5. Articulated Bend Restrictor Vertebrae Collars (Array)
        num_vertebrae = int((p.restrictor_length_m * 1000.0) / p.vertebrae_pitch_length_mm)
        vertebrae_points = []
        vert_len = p.restrictor_length_m * 1000.0
        for i in range(num_vertebrae):
            frac = i / max(num_vertebrae - 1, 1)
            vx = ox - vert_len * 0.5 + frac * vert_len
            # Parabolic lazy-wave arc sag
            vz = apex_z - 600.0 * (1.0 - 4.0 * (frac - 0.5) ** 2)
            vertebrae_points.append([vx, oy, vz])

        elements.append({
            "name": "Interlocking Bend Restrictor Vertebrae",
            "type": "VERTEBRAE_COLLARS_ARRAY",
            "positions": vertebrae_points,
            "collar_count": len(vertebrae_points),
            "outer_diameter": p.vertebrae_outer_dia_mm,
            "pitch_mm": p.vertebrae_pitch_length_mm,
            "lock_angle_deg": p.lock_angle_deg,
            "material": p.material_type.value,
            "color": "#f97316",  # Vibrant Orange Restrictor Vertebrae
            "description": f"{len(vertebrae_points)}x Articulated bend restrictor vertebrae \u00d8{p.vertebrae_outer_dia_mm:.0f}mm (MBR={p.locking_bend_radius_m if hasattr(p, 'locking_bend_radius_m') else 3.5:.1f}m)",
        })

        # 6. Dynamic High-Voltage Subsea Power Cable Core
        elements.append({
            "name": "Dynamic Subsea Power Cable Core",
            "type": "DYNAMIC_CABLE",
            "start": [ox - vert_len * 0.55, oy, apex_z - 600.0],
            "end": [ox + vert_len * 0.55, oy, apex_z - 600.0],
            "diameter": p.cable_outer_dia_mm,
            "material": "Armored High-Voltage Dynamic Export Cable",
            "color": "#1e293b",  # Jet Black Power Cable
            "description": f"Dynamic subsea 3-core electrical cable \u00d8{p.cable_outer_dia_mm:.0f}mm (MBR={p.cable_min_bend_radius_m:.1f}m)",
        })

        # 7. Flared Entrance Bellmouth Trumpet Funnel
        elements.append({
            "name": "Flared Bellmouth Entry Funnel",
            "type": "BELLMOUTH_FUNNEL",
            "origin": [ox - vert_len * 0.5, oy, apex_z - 600.0],
            "flair_diameter": p.bellmouth_flair_dia_mm,
            "cable_diameter": p.cable_outer_dia_mm,
            "material": "Smooth Polyurethane / Cast Bronze",
            "color": "#fbbf24",  # Yellow Bellmouth
            "description": f"Smooth flared cable entry trumpet \u00d8{p.bellmouth_flair_dia_mm:.0f}mm",
        })

        # 8. Touchdown Hold-Down Clamp Keeper Plate
        elements.append({
            "name": "Touchdown Clamp Keeper Plate",
            "type": "CLAMP_KEEPER",
            "origin": [ox - p.clamp_length_mm * 0.5, oy - 200.0, apex_z + 200.0],
            "dimensions": [p.clamp_length_mm, 400.0, 45.0],
            "material": "S355ML Clamp Plate",
            "color": "#f59e0b",
            "description": f"Heavy bolted cable keeper clamp plate with neoprene cushion liner",
        })

        # 9. High-Tensile Clamping Stud Bolts
        elements.append({
            "name": "Clamp Stud Bolts Array",
            "type": "STUD_BOLTS_ARRAY",
            "origin": [ox - p.clamp_length_mm * 0.5, oy - 200.0, apex_z + 200.0],
            "bolt_count": p.clamp_bolt_count,
            "diameter": p.clamp_bolt_dia_mm,
            "material": "Super Duplex Fasteners 2507",
            "color": "#ef4444",
            "description": f"{p.clamp_bolt_count}x M{p.clamp_bolt_dia_mm:.0f} Super Duplex hold-down clamping bolts",
        })

        # 10. Sacrificial Stand-off Anode Bars (Cathodic Protection)
        anode_positions = []
        for i in range(p.anode_count):
            ang = (2.0 * math.pi * i) / p.anode_count
            ax = ox + (half_span * 0.8) * math.cos(ang)
            ay = oy + (half_w * 0.8) * math.sin(ang)
            anode_positions.append([ax, ay, oz + 200.0])

        elements.append({
            "name": "Cathodic Protection Sacrificial Anodes",
            "type": "ANODE_CLUSTER",
            "positions": anode_positions,
            "anode_count": len(anode_positions),
            "single_weight_kg": p.anode_weight_kg,
            "material": "Al-Zn-In Sacrificial Alloy",
            "color": "#94a3b8",
            "description": f"{p.anode_count}x Stand-off sacrificial anode bars ({p.anode_weight_kg:.0f}kg each)",
        })

        return elements
