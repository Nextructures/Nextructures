"""
OpenBIM - Subsea Pipeline Crossing Bridge Sleeper & Separation Mattress Engine (Tekla Component 1073)
Compliant with DNV-ST-F101 / ISO 13628-15 / API RP 2RD / DNVGL-RP-F105.
"""

from __future__ import annotations
import math
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Dict, Any, Tuple


class SleeperMaterialType(str, Enum):
    REINFORCED_CONCRETE = "REINFORCED_CONCRETE"       # High-density marine precast concrete sleeper
    FABRICATED_STEEL_BRIDGE = "FABRICATED_STEEL_BRIDGE" # Welded structural steel space frame bridge


class SeparationCushionType(str, Enum):
    POLYURETHANE_SADDLE = "POLYURETHANE_SADDLE"       # Cast molded polyurethane low-friction cradle
    NEOPRENE_ELASTOMERIC_PAD = "NEOPRENE_ELASTOMERIC_PAD" # Heavy-duty reinforced neoprene elastomer


@dataclass
class SubseaCrossingSleeperParameters:
    """Design parameters for Subsea Pipeline Crossing Bridge Sleeper (Component 1073)."""
    # Architecture & Material
    sleeper_material: SleeperMaterialType = SleeperMaterialType.REINFORCED_CONCRETE
    cushion_type: SeparationCushionType = SeparationCushionType.POLYURETHANE_SADDLE
    
    # Bridge Spanning & Main Dimensions
    clear_span_length_m: float = 4.5               # Clear opening span bridging existing lower pipeline (m)
    bridge_total_length_m: float = 12.0            # Overall sleeper length including mudmats (m)
    bridge_width_m: float = 4.0                    # Sleeper transverse bearing width (m)
    bridge_height_m: float = 2.4                   # Total sleeper height above seabed (m)
    
    # Pipeline Geometries & Clearance
    existing_pipe_od_mm: float = 610.0             # 24" lower existing line pipe OD (mm)
    crossing_pipe_od_mm: float = 406.4             # 16" upper crossing line pipe OD (mm)
    vertical_separation_clearance_mm: float = 500.0 # Clear vertical distance between pipes (mm, min 300mm)
    crossing_pipe_vertical_load_kn: float = 380.0  # Flooded operating downward reaction from crossing pipe (kN)
    
    # Foundation Mudmats & Geotechnical
    mudmat_skirt_depth_mm: float = 350.0           # Perimeter anti-scour penetration skirt depth (mm)
    seabed_undrained_shear_su_kpa: float = 18.0    # Deepwater soft clay undrained shear strength Su (kPa)
    seabed_allowable_bearing_kpa: float = 65.0     # Allowable vertical soil bearing capacity (kPa)
    cross_current_speed_m_s: float = 1.2           # Subsea bottom cross-current velocity (m/s)
    
    # Structural Properties
    dry_mass_tonnes: float = 75.0                  # Total dry mass of sleeper structure (tonnes)
    concrete_fck_mpa: float = 45.0                 # Precast concrete characteristic cylinder strength (MPa)
    steel_grade: str = "S355ML / Subsea Structural"
    yield_strength_mpa: float = 355.0              # Steel yield strength fy (MPa)


@dataclass
class SubseaCrossingSleeperDesignReport:
    """Engineering verification report for Subsea Pipeline Crossing Bridge Sleeper."""
    submerged_weight_kn: float
    total_vertical_load_kn: float
    mudmat_bearing_area_m2: float
    applied_soil_bearing_kpa: float
    soil_bearing_utilization: float
    
    actual_clearance_gap_mm: float
    min_required_clearance_mm: float
    clearance_status: str
    
    bridge_bending_moment_knm: float
    bridge_flexure_utilization: float
    
    hydrodynamic_drag_kn: float
    sliding_resistance_kn: float
    sliding_factor_of_safety: float
    
    adequacy: str
    summary_message: str


class SubseaCrossingSleeperEngine:
    """
    Design and 3D modeling engine for Subsea Pipeline Crossing Bridge Sleeper (Tekla Component 1073).
    """

    @staticmethod
    def calculate_design(params: SubseaCrossingSleeperParameters) -> SubseaCrossingSleeperDesignReport:
        g = 9.80665
        # 1. Weights and Gravity Loads (Submerged)
        if params.sleeper_material == SleeperMaterialType.REINFORCED_CONCRETE:
            # Concrete density ~ 2400 kg/m3, seawater ~ 1025 kg/m3 -> buoyancy factor = (2400-1025)/2400 ~ 0.573
            buoyancy_factor = (2400.0 - 1025.0) / 2400.0
        else:
            buoyancy_factor = (7850.0 - 1025.0) / 7850.0 # ~ 0.869
            
        W_sub_kn = params.dry_mass_tonnes * g * buoyancy_factor
        total_vert_load_kn = W_sub_kn + params.crossing_pipe_vertical_load_kn
        
        # 2. Mudmat Footprint & Geotechnical Bearing
        # Bearing area is total length minus clear span, multiplied by width
        bearing_length_m = max(1.0, params.bridge_total_length_m - params.clear_span_length_m)
        mudmat_area_m2 = bearing_length_m * params.bridge_width_m
        applied_bearing_kpa = total_vert_load_kn / max(1.0, mudmat_area_m2)
        bearing_util = applied_bearing_kpa / max(1.0, params.seabed_allowable_bearing_kpa)
        
        # 3. Minimum Separation Clearance (DNV-ST-F101 requires >= 300mm clear gap)
        min_clear_req_mm = 300.0
        actual_gap_mm = params.vertical_separation_clearance_mm
        clearance_status = "ADEQUATE" if actual_gap_mm >= min_clear_req_mm else "VIOLATION"
        
        # 4. Center Arch Bridge Bending Flexure under Pipe Load
        L_span_m = params.clear_span_length_m
        P_pipe_kn = params.crossing_pipe_vertical_load_kn
        w_bridge_kn_m = W_sub_kn / max(1.0, params.bridge_total_length_m)
        M_flex_knm = (P_pipe_kn * L_span_m / 4.0) + (w_bridge_kn_m * (L_span_m ** 2) / 8.0)
        
        if params.sleeper_material == SleeperMaterialType.REINFORCED_CONCRETE:
            # Concrete rectangular arch rib (width = 1.8m, depth = 0.9m)
            b_arch_m = 1.8
            d_arch_m = 0.9
            # Moment capacity phi*Mn ~ 0.85 * fck * b * d^2 * 0.12 (typical reinforced cross-section)
            M_cap_knm = 0.85 * params.concrete_fck_mpa * 1000.0 * b_arch_m * (d_arch_m ** 2) * 0.08
        else:
            # Fabricated steel heavy box girder Z ~ 0.015 m3
            Z_m3 = 0.018
            M_cap_knm = 0.90 * params.yield_strength_mpa * 1000.0 * Z_m3
            
        flex_util = M_flex_knm / max(1.0, M_cap_knm)
        
        # 5. Hydrodynamic Bottom Current Drag & Lateral Stability
        rho_sw = 1025.0 # kg/m3
        Vc = params.cross_current_speed_m_s
        frontal_area_m2 = params.bridge_total_length_m * params.bridge_height_m
        Cd = 1.20
        F_drag_kn = 0.5 * rho_sw * Cd * frontal_area_m2 * (Vc ** 2) / 1000.0
        
        # Lateral sliding resistance (base friction + mud skirt undrained adhesion)
        tan_delta = 0.35
        base_friction_kn = total_vert_load_kn * tan_delta
        skirt_perimeter_m = 2.0 * (params.bridge_total_length_m + params.bridge_width_m)
        skirt_area_m2 = skirt_perimeter_m * (params.mudmat_skirt_depth_mm / 1000.0)
        skirt_adhesion_kn = skirt_area_m2 * 0.65 * params.seabed_undrained_shear_su_kpa
        R_slide_kn = base_friction_kn + skirt_adhesion_kn
        
        sliding_fos = R_slide_kn / max(1.0, F_drag_kn)
        
        adequacy = "ADEQUATE" if (bearing_util <= 1.0 and flex_util <= 1.0 and actual_gap_mm >= min_clear_req_mm and sliding_fos >= 1.50) else "REVISE"
        
        summary = (
            f"Crossing Sleeper (1073): Status = {adequacy}. Mudmat Bearing = {applied_bearing_kpa:.1f} kPa "
            f"(Util {bearing_util:.2f}), Clearance Gap = {actual_gap_mm:.0f} mm [{clearance_status}], "
            f"Bridge Flexure = {M_flex_knm:.1f} kNm (Util {flex_util:.2f}), Sliding FOS = {sliding_fos:.2f} (>=1.50)."
        )

        return SubseaCrossingSleeperDesignReport(
            submerged_weight_kn=round(W_sub_kn, 1),
            total_vertical_load_kn=round(total_vert_load_kn, 1),
            mudmat_bearing_area_m2=round(mudmat_area_m2, 1),
            applied_soil_bearing_kpa=round(applied_bearing_kpa, 1),
            soil_bearing_utilization=round(bearing_util, 3),
            actual_clearance_gap_mm=round(actual_gap_mm, 1),
            min_required_clearance_mm=round(min_clear_req_mm, 1),
            clearance_status=clearance_status,
            bridge_bending_moment_knm=round(M_flex_knm, 1),
            bridge_flexure_utilization=round(flex_util, 3),
            hydrodynamic_drag_kn=round(F_drag_kn, 1),
            sliding_resistance_kn=round(R_slide_kn, 1),
            sliding_factor_of_safety=round(sliding_fos, 2),
            adequacy=adequacy,
            summary_message=summary
        )

    @staticmethod
    def generate_crossing_sleeper_elements(
        origin: Tuple[float, float, float] = (0.0, 0.0, 0.0),
        params: SubseaCrossingSleeperParameters = None
    ) -> List[Dict[str, Any]]:
        """
        Generates 3D CAD elements for Subsea Pipeline Crossing Bridge Sleeper (Tekla Component 1073).
        """
        if isinstance(origin, SubseaCrossingSleeperParameters):
            params = origin
            origin = (0.0, 0.0, 0.0)
        elif params is None:
            params = SubseaCrossingSleeperParameters()

        ox, oy, oz = origin
        L_tot = params.bridge_total_length_m * 1000.0 # mm
        W_tot = params.bridge_width_m * 1000.0        # mm
        H_tot = params.bridge_height_m * 1000.0       # mm
        L_span = params.clear_span_length_m * 1000.0  # mm
        gap = params.vertical_separation_clearance_mm # mm
        d_lower = params.existing_pipe_od_mm          # mm
        d_upper = params.crossing_pipe_od_mm          # mm

        elements: List[Dict[str, Any]] = []
        elem_id = 73000

        # 1. Main Sleeper Bridge Body / Center Arch (Two side foundation abutments + center arch slab)
        abutment_len = (L_tot - L_span) / 2.0
        
        # Abutment Block Left
        elem_id += 1
        elements.append({
            "id": elem_id,
            "name": "SLEEPER_ABUTMENT_FOUNDATION_LEFT",
            "type": "CONCRETE_BEAM" if params.sleeper_material == SleeperMaterialType.REINFORCED_CONCRETE else "PLATE",
            "profile": f"BLOCK_{int(abutment_len)}x{int(W_tot)}x{int(H_tot)}",
            "material": "C45/55 Concrete" if params.sleeper_material == SleeperMaterialType.REINFORCED_CONCRETE else params.steel_grade,
            "class": "8" if params.sleeper_material == SleeperMaterialType.REINFORCED_CONCRETE else "1",
            "cx": ox - (L_span / 2.0 + abutment_len / 2.0),
            "cy": oy,
            "cz": oz + H_tot / 2.0,
            "dx": abutment_len,
            "dy": W_tot,
            "dz": H_tot,
            "color": "#94a3b8" if params.sleeper_material == SleeperMaterialType.REINFORCED_CONCRETE else "#475569"
        })

        # Abutment Block Right
        elem_id += 1
        elements.append({
            "id": elem_id,
            "name": "SLEEPER_ABUTMENT_FOUNDATION_RIGHT",
            "type": "CONCRETE_BEAM" if params.sleeper_material == SleeperMaterialType.REINFORCED_CONCRETE else "PLATE",
            "profile": f"BLOCK_{int(abutment_len)}x{int(W_tot)}x{int(H_tot)}",
            "material": "C45/55 Concrete" if params.sleeper_material == SleeperMaterialType.REINFORCED_CONCRETE else params.steel_grade,
            "class": "8" if params.sleeper_material == SleeperMaterialType.REINFORCED_CONCRETE else "1",
            "cx": ox + (L_span / 2.0 + abutment_len / 2.0),
            "cy": oy,
            "cz": oz + H_tot / 2.0,
            "dx": abutment_len,
            "dy": W_tot,
            "dz": H_tot,
            "color": "#94a3b8" if params.sleeper_material == SleeperMaterialType.REINFORCED_CONCRETE else "#475569"
        })

        # Center Arch Bridge Deck (Spanning across opening)
        elem_id += 1
        deck_thk = 500.0
        elements.append({
            "id": elem_id,
            "name": "SLEEPER_CENTER_ARCH_BRIDGE_DECK",
            "type": "SLAB" if params.sleeper_material == SleeperMaterialType.REINFORCED_CONCRETE else "BEAM",
            "profile": f"SLAB_{int(deck_thk)}x{int(L_span)}x{int(W_tot)}",
            "material": "C45/55 Concrete" if params.sleeper_material == SleeperMaterialType.REINFORCED_CONCRETE else params.steel_grade,
            "class": "8",
            "cx": ox,
            "cy": oy,
            "cz": oz + H_tot - deck_thk / 2.0,
            "dx": L_span,
            "dy": W_tot,
            "dz": deck_thk,
            "color": "#cbd5e1"
        })

        # 2. Existing Lower Active Pipeline (Passing underneath through clear opening along Y axis)
        elem_id += 1
        elements.append({
            "id": elem_id,
            "name": f"EXISTING_LOWER_PIPELINE_CHS{int(d_lower)}",
            "type": "BEAM",
            "profile": f"CHS{int(d_lower)}x25",
            "material": "API 5L X60 Existing Line",
            "class": "13", # Yellow existing flowline
            "cx": ox,
            "cy": oy,
            "cz": oz + d_lower / 2.0 + 50.0,
            "dx": d_lower,
            "dy": W_tot * 1.6,
            "dz": d_lower,
            "color": "#eab308"
        })

        # 3. Crossing Upper Pipeline (Crossing overhead along X axis)
        elem_id += 1
        crossing_z = oz + H_tot + 150.0 + d_upper / 2.0
        elements.append({
            "id": elem_id,
            "name": f"CROSSING_UPPER_PIPELINE_CHS{int(d_upper)}",
            "type": "BEAM",
            "profile": f"CHS{int(d_upper)}x20",
            "material": params.steel_grade,
            "class": "7", # Orange new crossing line
            "cx": ox,
            "cy": oy,
            "cz": crossing_z,
            "dx": L_tot * 1.4,
            "dy": d_upper,
            "dz": d_upper,
            "color": "#f97316"
        })

        # 4. Polyurethane / Elastomeric Support Saddle Cradle
        elem_id += 1
        saddle_h = 150.0
        saddle_w = d_upper * 1.8
        elements.append({
            "id": elem_id,
            "name": f"SEPARATION_CUSHION_SADDLE_{params.cushion_type.name}",
            "type": "PLATE",
            "profile": f"PU_SADDLE_{int(saddle_h)}x{int(saddle_w)}x800",
            "material": params.cushion_type.value,
            "class": "6", # Teal polyurethane
            "cx": ox,
            "cy": oy,
            "cz": oz + H_tot + saddle_h / 2.0,
            "dx": 800.0,
            "dy": saddle_w,
            "dz": saddle_h,
            "color": "#06b6d4"
        })

        # 5. Lateral Guide Horn Posts (Prevent pipe lateral walkoff)
        horn_h = d_upper * 1.3
        for side, sign in [("Port", -1), ("Starboard", 1)]:
            elem_id += 1
            horn_y = oy + sign * (saddle_w / 2.0 + 75.0)
            elements.append({
                "id": elem_id,
                "name": f"LATERAL_GUIDE_HORN_POST_{side.upper()}",
                "type": "COLUMN",
                "profile": "CHS219.1x12.7",
                "material": params.steel_grade,
                "class": "2",
                "cx": ox,
                "cy": horn_y,
                "cz": oz + H_tot + horn_h / 2.0,
                "dx": 219.1,
                "dy": 219.1,
                "dz": horn_h,
                "color": "#ef4444" # Red guide post
            })

        # 6. Anti-Scour Perimeter Mudmat Skirts (Downward steel blade plates)
        skirt_d = params.mudmat_skirt_depth_mm
        elem_id += 1
        elements.append({
            "id": elem_id,
            "name": "ANTI_SCOUR_PERIMETER_SKIRT",
            "type": "PLATE",
            "profile": f"PL16*{int(L_tot)}*{int(skirt_d)}",
            "material": params.steel_grade,
            "class": "1",
            "cx": ox,
            "cy": oy,
            "cz": oz - skirt_d / 2.0,
            "dx": L_tot,
            "dy": W_tot,
            "dz": skirt_d,
            "color": "#334155"
        })

        # 7. Articulating Concrete Mattress Transition Apron (Approach panels on ends)
        for side, sign in [("Approach_West", -1), ("Approach_East", 1)]:
            elem_id += 1
            mat_x = ox + sign * (L_tot / 2.0 + 1500.0)
            elements.append({
                "id": elem_id,
                "name": f"CONCRETE_MATTRESS_APRON_{side.upper()}",
                "type": "SLAB",
                "profile": "MATTRESS_300x3000x4000",
                "material": "C35/45 Articulated Concrete Blocks",
                "class": "12",
                "cx": mat_x,
                "cy": oy,
                "cz": oz + 150.0,
                "dx": 3000.0,
                "dy": W_tot,
                "dz": 300.0,
                "color": "#64748b"
            })

        # 8. Corner Rigging Lift Pad-Eye Lugs (4x)
        for cx in [ox - L_tot * 0.42, ox + L_tot * 0.42]:
            for cy in [oy - W_tot * 0.40, oy + W_tot * 0.40]:
                elem_id += 1
                elements.append({
                    "id": elem_id,
                    "name": "SLEEPER_LIFT_PAD_EYE",
                    "type": "PLATE",
                    "profile": "PL40*300*450",
                    "material": params.steel_grade,
                    "class": "5",
                    "cx": cx,
                    "cy": cy,
                    "cz": oz + H_tot + 200.0,
                    "dx": 250.0,
                    "dy": 40.0,
                    "dz": 400.0,
                    "color": "#a855f7"
                })

        return elements
