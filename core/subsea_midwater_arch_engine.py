"""
OpenBIM - Subsea Flexible Riser Mid-Water Arch (MWA) & Tether Gravity Base Engine (Tekla Component 1082)
Compliant with API RP 17B / API Spec 17L1 / DNV-ST-F201 / ISO 13628-11.
"""

from __future__ import annotations
import math
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Dict, Any, Tuple


class MwaArchLayout(str, Enum):
    TWIN_BUOYANCY_CYLINDER = "TWIN_BUOYANCY_CYLINDER" # Dual longitudinal buoyancy tanks
    SINGLE_INTEGRATED_BODY = "SINGLE_INTEGRATED_BODY" # Single heavy elliptical buoyancy pod


@dataclass
class SubseaMidwaterArchParameters:
    """Design parameters for Subsea Mid-Water Arch (MWA) System (Component 1082)."""
    # Arch Buoyancy Geometry
    layout_type: MwaArchLayout = MwaArchLayout.TWIN_BUOYANCY_CYLINDER
    tank_outer_dia_mm: float = 2000.0          # Outer diameter of buoyancy tanks (mm)
    tank_length_m: float = 9.0                 # Length of cylindrical buoyancy body (m)
    tank_spacing_m: float = 5.0                # Transverse spacing between twin cylinders (m)
    tank_shell_thk_mm: float = 22.0            # Structural steel shell thickness (mm)
    
    # Riser Gutter & Cradle Geometry (API RP 17B MBR)
    cradle_radius_m: float = 5.5               # Gutter curved radius of curvature (m)
    cradle_width_m: float = 6.0                # Transverse width of riser gutter tray (m)
    num_risers_supported: int = 4              # Number of flexible pipes / umbilicals
    riser_nominal_od_mm: float = 300.0         # 12" nominal flexible riser outer diameter (mm)
    riser_min_bend_radius_mbr_m: float = 4.8   # Minimum allowable bend radius (MBR) in operation (m)
    riser_submerged_weight_kn_m: float = 1.25  # Submerged weight per meter of risers (kN/m)
    
    # Tether System
    tether_height_above_seabed_m: float = 45.0 # Tether cable elevation above seabed (m)
    tether_synthetic_dia_mm: float = 110.0     # High-modulus synthetic / steel wire tether diameter (mm)
    num_tether_legs: int = 2                   # Dual vertical tether legs
    max_subsea_current_speed_m_s: float = 1.1  # Bottom current velocity (m/s)
    
    # Seabed Clump Weight Gravity Base
    gravity_base_dry_mass_tonnes: float = 140.0 # Clump weight dry mass (tonnes, concrete/hematite)
    gravity_base_length_m: float = 10.0        # Clump weight foundation length (m)
    gravity_base_width_m: float = 7.5          # Clump weight foundation width (m)
    gravity_base_height_m: float = 2.2         # Clump weight foundation depth (m)
    mud_skirt_depth_mm: float = 500.0          # Foundation perimeter mud skirt depth (mm)
    seabed_friction_coeff: float = 0.35        # Submerged soil-concrete interface friction
    
    # Material Specification
    steel_grade: str = "S355ML / Offshore Subsea"
    yield_strength_mpa: float = 355.0          # Yield strength fy (MPa)


@dataclass
class SubseaMidwaterArchDesignReport:
    """Engineering check report for Subsea Mid-Water Arch (MWA) System."""
    arch_displaced_volume_m3: float
    gross_buoyancy_force_kn: float
    arch_dry_weight_kn: float
    riser_load_on_arch_kn: float
    net_uplift_force_kn: float
    
    # Tether Tension
    current_drag_force_kn: float
    tether_leg_tension_kn: float
    tether_cable_mbl_kn: float
    tether_safety_factor: float
    
    # Flexible Riser Minimum Bend Radius (MBR) Check
    cradle_radius_m: float
    riser_allowable_mbr_m: float
    mbr_utilization: float
    
    # Clump Weight Gravity Base Stability
    clump_weight_submerged_kn: float
    uplift_stability_ratio: float
    sliding_stability_ratio: float
    
    # Structural Transom Beam Flexure
    transom_bending_stress_mpa: float
    transom_allowable_stress_mpa: float
    transom_utilization: float
    
    adequacy: str
    summary_message: str


class SubseaMidwaterArchEngine:
    """
    Design and 3D modeling engine for Subsea Mid-Water Arch System (Tekla Component 1082).
    """

    @staticmethod
    def calculate_design(params: SubseaMidwaterArchParameters) -> SubseaMidwaterArchDesignReport:
        # 1. Arch Buoyancy & Displaced Volume
        # Cylindrical tanks volume
        tank_rad_m = (params.tank_outer_dia_mm / 1000.0) / 2.0
        tank_vol_single = math.pi * (tank_rad_m**2) * params.tank_length_m
        num_tanks = 2 if params.layout_type == MwaArchLayout.TWIN_BUOYANCY_CYLINDER else 1.6
        total_disp_vol_m3 = tank_vol_single * num_tanks
        
        rho_seawater = 1.025 # t/m3
        g = 9.80665
        F_buoy_kn = total_disp_vol_m3 * rho_seawater * g
        
        # Steelwork dry mass estimation: Cylinders + bulkheads + structural frame + gutter
        # Cylinders surface area
        cyl_area_m2 = num_tanks * (2.0 * math.pi * tank_rad_m * params.tank_length_m + 2.0 * math.pi * (tank_rad_m**2))
        cyl_mass_t = (cyl_area_m2 * (params.tank_shell_thk_mm / 1000.0)) * 7.85
        frame_mass_t = cyl_mass_t * 0.45 # Transoms, gutter trays, tether lugs
        total_arch_dry_mass_t = cyl_mass_t + frame_mass_t
        W_arch_dry_kn = total_arch_dry_mass_t * g
        
        # Riser loads on arch: Arc contact length L_contact = R_cradle * theta_contact (~ 70 deg = 1.22 rad)
        arc_contact_len_m = params.cradle_radius_m * 1.22
        riser_total_load_kn = params.num_risers_supported * arc_contact_len_m * params.riser_submerged_weight_kn_m
        
        # Net uplift force transferred into tethers
        net_uplift_kn = F_buoy_kn - W_arch_dry_kn - riser_total_load_kn
        
        # 2. Hydrodynamic Current Drag on Arch Structure
        # F_drag = 0.5 * rho * Cd * A_proj * V^2
        Cd = 1.05
        A_proj_m2 = (params.tank_outer_dia_mm / 1000.0) * params.tank_length_m * num_tanks * 0.7
        F_drag_kn = 0.5 * (rho_seawater * 1000.0) * Cd * A_proj_m2 * (params.max_subsea_current_speed_m_s**2) / 1000.0
        
        # 3. Tether Cable Tension & Safety Factor
        # Vector sum of vertical uplift and horizontal current drag
        total_tether_resultant_kn = math.hypot(net_uplift_kn, F_drag_kn)
        tether_leg_tension_kn = total_tether_resultant_kn / max(1, params.num_tether_legs)
        
        # High modulus synthetic / wire rope MBL approximation (d in mm): MBL ~ 0.65 * d^2 in kN
        d_tether = params.tether_synthetic_dia_mm
        tether_mbl_kn = 0.65 * (d_tether**2)
        tether_sf = tether_mbl_kn / max(1.0, tether_leg_tension_kn)
        
        # 4. Riser Minimum Bend Radius (MBR) Check per API RP 17B
        # Cradle curvature radius must be >= allowable MBR
        mbr_util = params.riser_min_bend_radius_mbr_m / max(0.1, params.cradle_radius_m)
        
        # 5. Seabed Clump Weight Gravity Base Stability
        # Submerged weight: Concrete density ~ 2.40 t/m3, submerged factor = (2.40 - 1.025)/2.40 ~ 0.573
        clump_submerged_factor = (2.40 - 1.025) / 2.40
        W_clump_sub_kn = params.gravity_base_dry_mass_tonnes * g * clump_submerged_factor
        
        # Vertical uplift stability factor of safety (resisting net uplift):
        uplift_sf = W_clump_sub_kn / max(1.0, net_uplift_kn)
        
        # Sliding stability factor of safety (resisting drag):
        # Resistance = W_sub * mu + Skirt passive adhesion
        skirt_adhesion_kn = 2.0 * (params.gravity_base_length_m + params.gravity_base_width_m) * (params.mud_skirt_depth_mm / 1000.0) * 15.0
        sliding_capacity_kn = (W_clump_sub_kn - net_uplift_kn * 0.5) * params.seabed_friction_coeff + skirt_adhesion_kn
        sliding_sf = sliding_capacity_kn / max(1.0, F_drag_kn)
        
        # 6. Structural Transom Beam Flexure
        # Transverse beam carrying tether reaction couple across twin tanks
        L_transom_m = params.tank_spacing_m
        M_transom_knm = (net_uplift_kn / 2.0) * (L_transom_m / 4.0)
        # CHS 610x25 mm tubular beam
        Z_transom_cm3 = 6800.0
        sigma_transom_mpa = (M_transom_knm * 1e6) / (Z_transom_cm3 * 1e3)
        allowable_transom_mpa = 0.67 * params.yield_strength_mpa
        transom_util = sigma_transom_mpa / max(1.0, allowable_transom_mpa)
        
        # Overall Adequacy
        adequacy = "ADEQUATE" if (tether_sf >= 3.0 and mbr_util <= 1.0 and uplift_sf >= 1.50 and transom_util <= 1.0) else "OVERSTRESSED"
        
        summary = (
            f"Subsea Mid-Water Arch (Component 1082): Net Buoyancy = {net_uplift_kn:.1f} kN [{adequacy}]. "
            f"Tether SF = {tether_sf:.2f} (>=3.0), Uplift SF = {uplift_sf:.2f} (>=1.50), "
            f"Riser MBR Util = {mbr_util:.2f}, Transom Flexure = {transom_util:.2f}."
        )
        
        return SubseaMidwaterArchDesignReport(
            arch_displaced_volume_m3=round(total_disp_vol_m3, 2),
            gross_buoyancy_force_kn=round(F_buoy_kn, 1),
            arch_dry_weight_kn=round(W_arch_dry_kn, 1),
            riser_load_on_arch_kn=round(riser_total_load_kn, 1),
            net_uplift_force_kn=round(net_uplift_kn, 1),
            current_drag_force_kn=round(F_drag_kn, 1),
            tether_leg_tension_kn=round(tether_leg_tension_kn, 1),
            tether_cable_mbl_kn=round(tether_mbl_kn, 1),
            tether_safety_factor=round(tether_sf, 2),
            cradle_radius_m=round(params.cradle_radius_m, 2),
            riser_allowable_mbr_m=round(params.riser_min_bend_radius_mbr_m, 2),
            mbr_utilization=round(mbr_util, 3),
            clump_weight_submerged_kn=round(W_clump_sub_kn, 1),
            uplift_stability_ratio=round(uplift_sf, 2),
            sliding_stability_ratio=round(sliding_sf, 2),
            transom_bending_stress_mpa=round(sigma_transom_mpa, 1),
            transom_allowable_stress_mpa=round(allowable_transom_mpa, 1),
            transom_utilization=round(transom_util, 3),
            adequacy=adequacy,
            summary_message=summary
        )

    @staticmethod
    def generate_midwater_arch_elements(
        origin: Tuple[float, float, float] = (0.0, 0.0, 0.0),
        params: SubseaMidwaterArchParameters = None
    ) -> List[Dict[str, Any]]:
        """
        Generates 3D CAD elements for Subsea Mid-Water Arch & Gravity Base (Tekla Component 1082).
        """
        if isinstance(origin, SubseaMidwaterArchParameters):
            params = origin
            origin = (0.0, 0.0, 0.0)
        elif params is None:
            params = SubseaMidwaterArchParameters()
            
        ox, oy, oz = origin
        tank_dia = params.tank_outer_dia_mm
        tank_len = params.tank_length_m * 1000.0 # mm
        spacing = params.tank_spacing_m * 1000.0 # mm
        tether_h = params.tether_height_above_seabed_m * 1000.0 # mm
        
        # Arch elevation center
        arch_z = oz + tether_h
        
        elements: List[Dict[str, Any]] = []
        elem_id = 82000
        
        # 1. Twin Cylindrical Buoyancy Tanks (Longitudinal along X axis)
        for side, y_offset in [("Port", -spacing / 2.0), ("Starboard", spacing / 2.0)]:
            elem_id += 1
            elements.append({
                "id": elem_id,
                "name": f"BUOYANCY_TANK_CYLINDER_{side.upper()}",
                "type": "BEAM",
                "profile": f"CHS{int(tank_dia)}x{params.tank_shell_thk_mm}",
                "material": params.steel_grade,
                "class": "11", # Vivid yellow subsea buoyancy body
                "cx": ox,
                "cy": oy + y_offset,
                "cz": arch_z,
                "dx": tank_len,
                "dy": tank_dia,
                "dz": tank_dia,
                "color": "#facc15"
            })
            
            # Hemispherical End Caps (Fore and Aft)
            for end, x_sign in [("Fore", 1), ("Aft", -1)]:
                elem_id += 1
                elements.append({
                    "id": elem_id,
                    "name": f"BUOYANCY_END_CAP_{side.upper()}_{end.upper()}",
                    "type": "PLATE",
                    "profile": f"HEMI_D{int(tank_dia)}",
                    "material": params.steel_grade,
                    "class": "11",
                    "cx": ox + x_sign * (tank_len / 2.0 + 300.0),
                    "cy": oy + y_offset,
                    "cz": arch_z,
                    "dx": 600.0,
                    "dy": tank_dia,
                    "dz": tank_dia,
                    "color": "#eab308"
                })

        # 2. Structural Cross Transom Beams Connecting Tanks
        for x_offset in [-tank_len * 0.35, 0.0, tank_len * 0.35]:
            elem_id += 1
            elements.append({
                "id": elem_id,
                "name": "ARCH_CROSS_TRANSOM_BEAM",
                "type": "BEAM",
                "profile": "CHS610x25",
                "material": params.steel_grade,
                "class": "6", # Blue structural offshore frame
                "cx": ox + x_offset,
                "cy": oy,
                "cz": arch_z,
                "dx": 610.0,
                "dy": spacing,
                "dz": 610.0,
                "color": "#0284c7"
            })

        # 3. Curved Riser Gutter Cradles (Curved arch saddle above transoms)
        cradle_r = params.cradle_radius_m * 1000.0
        cradle_w = params.cradle_width_m * 1000.0
        elem_id += 1
        elements.append({
            "id": elem_id,
            "name": "RISER_GUTTER_CURVED_CRADLE",
            "type": "PLATE",
            "profile": f"CURVED_SADDLE_R{int(cradle_r)}",
            "material": "S355ML / Polyurethane Lined",
            "class": "7", # Orange bend restrictor saddle
            "cx": ox,
            "cy": oy,
            "cz": arch_z + tank_dia / 2.0 + 400.0,
            "dx": tank_len * 0.8,
            "dy": cradle_w,
            "dz": 800.0,
            "color": "#f97316"
        })

        # 4. Supported Flexible Risers Rested on Cradle (Rendered as curved pipes)
        r_dia = params.riser_nominal_od_mm
        riser_lanes = params.num_risers_supported
        lane_spacing = cradle_w / (riser_lanes + 1)
        
        for i in range(riser_lanes):
            elem_id += 1
            lane_y = oy - (cradle_w / 2.0) + (i + 1) * lane_spacing
            elements.append({
                "id": elem_id,
                "name": f"FLEXIBLE_RISER_LINE_{i+1}",
                "type": "BEAM",
                "profile": f"FLEX_PIPE_OD{int(r_dia)}",
                "material": "Carcass / PVDF / Aramid Sheath",
                "class": "4", # Green flexible riser jacket
                "cx": ox,
                "cy": lane_y,
                "cz": arch_z + tank_dia / 2.0 + 850.0,
                "dx": tank_len * 1.3,
                "dy": r_dia,
                "dz": r_dia,
                "color": "#16a34a"
            })

        # 5. Dual Vertical Tether Cable Legs (Connecting Arch to Seabed Base)
        tether_dia = params.tether_synthetic_dia_mm
        for side, y_offset in [("Port", -spacing / 3.0), ("Starboard", spacing / 3.0)]:
            elem_id += 1
            elements.append({
                "id": elem_id,
                "name": f"TETHER_TENSION_LEG_{side.upper()}",
                "type": "COLUMN",
                "profile": f"SYNTH_ROPE_D{int(tether_dia)}",
                "material": "Polyester / Aramid HMPE Tether",
                "class": "2", # Red tension tether
                "cx": ox,
                "cy": oy + y_offset,
                "cz": oz + tether_h / 2.0,
                "dx": tether_dia,
                "dy": tether_dia,
                "dz": tether_h,
                "color": "#ef4444"
            })
            
            # Universal Flex Joint / Tether Termination Shackle
            elem_id += 1
            elements.append({
                "id": elem_id,
                "name": f"TETHER_FLEX_JOINT_{side.upper()}",
                "type": "PLATE",
                "profile": "FLEX_JOINT_BOX_600x600",
                "material": "Forged Alloy 4340",
                "class": "7",
                "cx": ox,
                "cy": oy + y_offset,
                "cz": arch_z - tank_dia / 2.0 - 200.0,
                "dx": 600.0,
                "dy": 600.0,
                "dz": 600.0,
                "color": "#f97316"
            })

        # 6. Seabed Clump Weight Gravity Base Foundation (At seabed Z = oz)
        base_l = params.gravity_base_length_m * 1000.0
        base_w = params.gravity_base_width_m * 1000.0
        base_h = params.gravity_base_height_m * 1000.0
        
        elem_id += 1
        elements.append({
            "id": elem_id,
            "name": "SEABED_GRAVITY_CLUMP_WEIGHT_BASE",
            "type": "PLATE",
            "profile": f"CONCRETE_BLOCK_{int(base_l)}x{int(base_w)}x{int(base_h)}",
            "material": "Reinforced High-Density Concrete / Hematite",
            "class": "1", # Slate foundation block
            "cx": ox,
            "cy": oy,
            "cz": oz + base_h / 2.0,
            "dx": base_l,
            "dy": base_w,
            "dz": base_h,
            "color": "#64748b"
        })
        
        # Perimeter Seabed Penetration Skirt
        skirt_d = params.mud_skirt_depth_mm
        elem_id += 1
        elements.append({
            "id": elem_id,
            "name": "GRAVITY_BASE_MUD_SKIRT",
            "type": "PLATE",
            "profile": f"SKIRT_PL20x{int(base_l)}x{int(skirt_d)}",
            "material": params.steel_grade,
            "class": "1",
            "cx": ox,
            "cy": oy,
            "cz": oz - skirt_d / 2.0,
            "dx": base_l,
            "dy": base_w,
            "dz": skirt_d,
            "color": "#334155"
        })

        return elements
