"""
OpenBIM - Subsea Pipeline End Termination (PLET) & Manifold (PLEM) Engine (Tekla Macro S72)
Compliant with DNV-ST-F101 / ISO 13628-15 / API RP 2RD / NORSOK U-001.
"""

from __future__ import annotations
import math
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Dict, Any, Tuple


class PletPlemType(str, Enum):
    PLET_SINGLE_HUB = "PLET_SINGLE_HUB"       # Single-hub Pipeline End Termination
    PLEM_DUAL_HUB = "PLEM_DUAL_HUB"           # Dual-hub Pipeline End Manifold with branch header


class HubOrientation(str, Enum):
    HORIZONTAL = "HORIZONTAL"                 # Horizontal collet connector tie-in
    VERTICAL = "VERTICAL"                     # Vertical clamp/collet tie-in


@dataclass
class SubseaPletPlemParameters:
    """Design parameters for Subsea PLET / PLEM & Mudmat Foundation (Macro S72)."""
    # Architecture
    structure_type: PletPlemType = PletPlemType.PLET_SINGLE_HUB
    hub_orientation: HubOrientation = HubOrientation.HORIZONTAL
    structure_length_m: float = 10.0          # Overall mudmat structure length (m)
    structure_width_m: float = 6.0            # Overall mudmat structure width (m)
    structure_height_m: float = 4.2           # Overall protector canopy height (m)
    
    # Mudmat & Skirt Foundation
    mudmat_plate_thk_mm: float = 25.0         # Mudmat steel plate thickness (mm)
    skirt_depth_mm: float = 450.0             # Seabed penetration skirt blade depth (mm)
    skirt_thk_mm: float = 16.0                # Perimeter skirt plate thickness (mm)
    seabed_undrained_shear_su_kpa: float = 15.0 # Seabed clay undrained shear strength Su (kPa)
    seabed_soil_friction_angle_deg: float = 22.0 # Soil-steel interface friction angle (deg)
    seabed_allowable_bearing_kpa: float = 75.0  # Allowable vertical bearing capacity (kPa)
    
    # Piping & Tie-In Hub
    pipe_outer_dia_mm: float = 406.4          # 16" OD line pipe header (mm)
    pipe_wall_thk_mm: float = 25.4            # Line pipe heavy wall thickness (mm)
    design_internal_pressure_mpa: float = 27.6 # Design pressure (27.6 MPa = 4000 psi)
    corrosion_allowance_mm: float = 3.0       # Internal corrosion allowance (mm)
    design_factor: float = 0.72               # ASME B31.8 / DNV-ST-F101 location design factor
    pipeline_thermal_expansion_kn: float = 420.0 # Axial pipeline expansion thermal force (kN)
    
    # Weights & Installation
    dry_mass_tonnes: float = 62.0             # Total dry fabrication mass (tonnes)
    lift_daf: float = 1.30                    # DNV-ST-N001 Dynamic Amplification Factor
    lift_consequence_factor: float = 1.25     # Consequence factor (CoF)
    lift_sling_angle_deg: float = 60.0        # Rigging sling angle to horizontal (deg)
    
    # Material
    steel_grade: str = "S355ML / API 5L X65"
    yield_strength_mpa: float = 355.0         # Yield strength fy (MPa)
    pipe_yield_strength_mpa: float = 450.0    # Pipe yield strength SMYS (MPa)


@dataclass
class SubseaPletPlemDesignReport:
    """Engineering check report for Subsea PLET / PLEM structure."""
    submerged_weight_kn: float
    mudmat_area_m2: float
    skirt_perimeter_area_m2: float
    
    # Geotechnical Bearing
    applied_soil_bearing_kpa: float
    allowable_soil_bearing_kpa: float
    bearing_utilization: float
    
    # Geotechnical Lateral Sliding Resistance
    sliding_resistance_kn: float
    pipeline_expansion_demand_kn: float
    sliding_utilization: float
    
    # Pipe Header Wall Thickness (ASME B31.8 / API 17D)
    req_pipe_wall_thk_mm: float
    actual_pipe_wall_thk_mm: float
    pipe_hoop_stress_mpa: float
    allowable_pipe_hoop_mpa: float
    pipe_utilization: float
    
    # Rigging & Lift Pad-Eye Load
    rigging_sling_tension_kn: float
    pad_eye_shear_stress_mpa: float
    pad_eye_allowable_shear_mpa: float
    pad_eye_utilization: float
    
    adequacy: str
    summary_message: str


class SubseaPletPlemEngine:
    """
    Design and 3D modeling engine for Subsea PLET / PLEM & Mudmat Foundation (Tekla Macro S72).
    """

    @staticmethod
    def calculate_design(params: SubseaPletPlemParameters) -> SubseaPletPlemDesignReport:
        # 1. Weights and Gravity Loads
        buoyancy_factor = 1.0 - (1.025 / 7.850) # ~ 0.869
        W_sub_kn = params.dry_mass_tonnes * 9.80665 * buoyancy_factor
        
        # 2. Mudmat Footprint & Geotechnical Bearing
        mudmat_area = params.structure_length_m * params.structure_width_m
        applied_bearing_kpa = W_sub_kn / max(1.0, mudmat_area)
        bearing_util = applied_bearing_kpa / max(1.0, params.seabed_allowable_bearing_kpa)
        
        # 3. Lateral Sliding Resistance against Pipeline Thermal Expansion
        # Friction base + undrained skirt adhesion: H = W_sub * tan(delta) + A_skirt * alpha * Su
        phi_rad = math.radians(params.seabed_soil_friction_angle_deg)
        base_friction_kn = W_sub_kn * math.tan(phi_rad)
        
        # Skirt perimeter contact area (outer boundary)
        skirt_perimeter_m = 2.0 * (params.structure_length_m + params.structure_width_m)
        skirt_area_m2 = skirt_perimeter_m * (params.skirt_depth_mm / 1000.0)
        skirt_adhesion_kn = skirt_area_m2 * params.seabed_undrained_shear_su_kpa
        
        total_sliding_capacity_kn = base_friction_kn + skirt_adhesion_kn
        sliding_demand_kn = params.pipeline_thermal_expansion_kn
        sliding_util = sliding_demand_kn / max(1.0, total_sliding_capacity_kn)
        
        # 4. Pipe Header Wall Thickness & Hoop Stress Check per ASME B31.8 / API 17D
        # t_req = (P * D) / (2 * S * E * F + P) + CA
        # S = SMYS, E = 1.0, F = design_factor
        S = params.pipe_yield_strength_mpa
        F = params.design_factor
        E = 1.0
        P = params.design_internal_pressure_mpa
        D = params.pipe_outer_dia_mm
        
        t_req_net = (P * D) / (2.0 * S * E * F + P)
        t_req_gross = t_req_net + params.corrosion_allowance_mm
        
        # Actual hoop stress
        t_corroded = max(1.0, params.pipe_wall_thk_mm - params.corrosion_allowance_mm)
        mean_dia = D - t_corroded
        actual_hoop_mpa = (P * mean_dia) / (2.0 * t_corroded)
        allowable_hoop_mpa = S * F
        pipe_util = max(t_req_gross / max(0.1, params.pipe_wall_thk_mm),
                        actual_hoop_mpa / max(1.0, allowable_hoop_mpa))
        
        # 5. Lift Rigging & Pad-Eye Stress (4-point sling arrangement)
        gross_lift_kn = params.dry_mass_tonnes * 9.80665 * params.lift_daf * params.lift_consequence_factor
        theta_rad = math.radians(params.lift_sling_angle_deg)
        # Skew load factor SKF = 1.10 per DNV-ST-N001
        sling_tension_kn = (gross_lift_kn * 1.10) / (4.0 * math.sin(theta_rad))
        
        # Pad-eye cheek/main plate shear (\u00d890mm pin, 50mm plate)
        pad_eye_thk = 50.0 # mm
        pin_dia = 90.0 # mm
        shear_area_mm2 = 2.0 * (150.0 - pin_dia / 2.0) * pad_eye_thk # double shear tear out plane
        pad_eye_shear_mpa = (sling_tension_kn * 1000.0) / max(100.0, shear_area_mm2)
        allowable_shear_mpa = 0.40 * params.yield_strength_mpa
        pad_eye_util = pad_eye_shear_mpa / max(1.0, allowable_shear_mpa)
        
        # Overall Adequacy
        max_util = max(bearing_util, sliding_util, pipe_util, pad_eye_util)
        adequacy = "ADEQUATE" if max_util <= 1.0 else "OVERSTRESSED"
        
        summary = (
            f"PLET/PLEM (Macro S72): Max Utilization = {max_util:.2f} [{adequacy}]. "
            f"Bearing = {bearing_util:.2f}, Sliding = {sliding_util:.2f}, "
            f"Pipe Hoop = {pipe_util:.2f}, Pad-Eye = {pad_eye_util:.2f}."
        )
        
        return SubseaPletPlemDesignReport(
            submerged_weight_kn=round(W_sub_kn, 1),
            mudmat_area_m2=round(mudmat_area, 2),
            skirt_perimeter_area_m2=round(skirt_area_m2, 2),
            applied_soil_bearing_kpa=round(applied_bearing_kpa, 2),
            allowable_soil_bearing_kpa=round(params.seabed_allowable_bearing_kpa, 2),
            bearing_utilization=round(bearing_util, 3),
            sliding_resistance_kn=round(total_sliding_capacity_kn, 1),
            pipeline_expansion_demand_kn=round(sliding_demand_kn, 1),
            sliding_utilization=round(sliding_util, 3),
            req_pipe_wall_thk_mm=round(t_req_gross, 1),
            actual_pipe_wall_thk_mm=round(params.pipe_wall_thk_mm, 1),
            pipe_hoop_stress_mpa=round(actual_hoop_mpa, 1),
            allowable_pipe_hoop_mpa=round(allowable_hoop_mpa, 1),
            pipe_utilization=round(pipe_util, 3),
            rigging_sling_tension_kn=round(sling_tension_kn, 1),
            pad_eye_shear_stress_mpa=round(pad_eye_shear_mpa, 1),
            pad_eye_allowable_shear_mpa=round(allowable_shear_mpa, 1),
            pad_eye_utilization=round(pad_eye_util, 3),
            adequacy=adequacy,
            summary_message=summary
        )

    @staticmethod
    def generate_plet_plem_elements(
        origin: Tuple[float, float, float] = (0.0, 0.0, 0.0),
        params: SubseaPletPlemParameters = None
    ) -> List[Dict[str, Any]]:
        """
        Generates 3D CAD elements for Subsea PLET / PLEM & Mudmat Foundation (Tekla Macro S72).
        """
        if isinstance(origin, SubseaPletPlemParameters):
            params = origin
            origin = (0.0, 0.0, 0.0)
        elif params is None:
            params = SubseaPletPlemParameters()
            
        ox, oy, oz = origin
        L = params.structure_length_m * 1000.0 # mm
        W = params.structure_width_m * 1000.0  # mm
        H = params.structure_height_m * 1000.0 # mm
        
        elements: List[Dict[str, Any]] = []
        elem_id = 72000
        
        # 1. Mudmat Foundation Plates (Left and Right halves with center ventilation gap)
        plate_w = (W - 300.0) / 2.0
        plate_l = L
        plate_thk = params.mudmat_plate_thk_mm
        
        for side, y_sign in [("Port", -1), ("Starboard", 1)]:
            elem_id += 1
            y_center = oy + y_sign * (plate_w / 2.0 + 150.0)
            elements.append({
                "id": elem_id,
                "name": f"MUDMAT_BASE_PLATE_{side.upper()}",
                "type": "PLATE",
                "profile": f"PL{int(plate_thk)}*{int(plate_l)}*{int(plate_w)}",
                "material": params.steel_grade,
                "class": "1",
                "cx": ox,
                "cy": y_center,
                "cz": oz + plate_thk / 2.0,
                "dx": plate_l,
                "dy": plate_w,
                "dz": plate_thk,
                "color": "#475569" # Slate steel
            })
            
        # 2. Perimeter Penetration Skirts (Downward blades below mudmat)
        skirt_h = params.skirt_depth_mm
        skirt_thk = params.skirt_thk_mm
        
        # Longitudinal skirts (2x)
        for side, y_pos in [("North", oy + W / 2.0), ("South", oy - W / 2.0)]:
            elem_id += 1
            elements.append({
                "id": elem_id,
                "name": f"PENETRATION_SKIRT_LONG_{side.upper()}",
                "type": "PLATE",
                "profile": f"PL{int(skirt_thk)}*{int(L)}*{int(skirt_h)}",
                "material": params.steel_grade,
                "class": "1",
                "cx": ox,
                "cy": y_pos,
                "cz": oz - skirt_h / 2.0,
                "dx": L,
                "dy": skirt_thk,
                "dz": skirt_h,
                "color": "#334155"
            })
            
        # Transverse end skirts (2x)
        for end, x_pos in [("Fore", ox + L / 2.0), ("Aft", ox - L / 2.0)]:
            elem_id += 1
            elements.append({
                "id": elem_id,
                "name": f"PENETRATION_SKIRT_TRANS_{end.upper()}",
                "type": "PLATE",
                "profile": f"PL{int(skirt_thk)}*{int(W)}*{int(skirt_h)}",
                "material": params.steel_grade,
                "class": "1",
                "cx": x_pos,
                "cy": oy,
                "cz": oz - skirt_h / 2.0,
                "dx": skirt_thk,
                "dy": W,
                "dz": skirt_h,
                "color": "#334155"
            })

        # 3. Base Skid Structural Girders (Heavy longitudinal W-beams / fabricated box girders)
        girder_w = 400.0
        girder_h = 700.0
        for y_pos in [oy - W / 3.0, oy, oy + W / 3.0]:
            elem_id += 1
            elements.append({
                "id": elem_id,
                "name": "PLET_MAIN_RUNNER_GIRDER",
                "type": "BEAM",
                "profile": "HEB700",
                "material": params.steel_grade,
                "class": "6",
                "cx": ox,
                "cy": y_pos,
                "cz": oz + plate_thk + girder_h / 2.0,
                "dx": L * 0.95,
                "dy": girder_w,
                "dz": girder_h,
                "color": "#0284c7" # Tekla vivid blue
            })

        # 4. Pipeline Header & Tie-In Hub Porch
        pipe_d = params.pipe_outer_dia_mm
        pipe_z = oz + plate_thk + girder_h + pipe_d / 2.0 + 300.0
        
        # Main Header Pipe
        elem_id += 1
        elements.append({
            "id": elem_id,
            "name": "PLET_LINE_PIPE_HEADER",
            "type": "BEAM",
            "profile": f"CHS{int(pipe_d)}x{params.pipe_wall_thk_mm}",
            "material": "API 5L X65",
            "class": "11", # Yellow/amber piping
            "cx": ox - 500.0,
            "cy": oy,
            "cz": pipe_z,
            "dx": L * 0.7,
            "dy": pipe_d,
            "dz": pipe_d,
            "color": "#eab308"
        })
        
        # Tie-in Hub Porch Assembly at Aft / Lead End
        hub_x = ox + L / 2.0 - 1000.0
        elem_id += 1
        elements.append({
            "id": elem_id,
            "name": "SUBSEA_COLLET_CONNECTOR_HUB_PORCH",
            "type": "BEAM",
            "profile": "CHS750x40",
            "material": "Forged F22 / Inconel 625",
            "class": "7",
            "cx": hub_x,
            "cy": oy,
            "cz": pipe_z,
            "dx": 1200.0,
            "dy": 750.0,
            "dz": 750.0,
            "color": "#f97316" # Orange hub porch
        })
        
        # Alignment Guide Funnel Cone
        elem_id += 1
        elements.append({
            "id": elem_id,
            "name": "ROV_ALIGNMENT_GUIDE_CONE",
            "type": "PLATE",
            "profile": "CONE_1200x800x600",
            "material": params.steel_grade,
            "class": "7",
            "cx": hub_x + 800.0,
            "cy": oy,
            "cz": pipe_z,
            "dx": 800.0,
            "dy": 1200.0,
            "dz": 1200.0,
            "color": "#fb923c"
        })

        # 5. Pigging Loop & Dual Isolation Ball Valves
        if params.structure_type == PletPlemType.PLEM_DUAL_HUB:
            # Branch Loop Piping
            for offset_y in [-1200.0, 1200.0]:
                elem_id += 1
                elements.append({
                    "id": elem_id,
                    "name": "PLEM_BRANCH_HEADER",
                    "type": "BEAM",
                    "profile": f"CHS{int(pipe_d * 0.75)}x20",
                    "material": "API 5L X65",
                    "class": "11",
                    "cx": ox,
                    "cy": oy + offset_y,
                    "cz": pipe_z,
                    "dx": L * 0.5,
                    "dy": pipe_d * 0.75,
                    "dz": pipe_d * 0.75,
                    "color": "#facc15"
                })
                # Subsea Isolation Valve Actuator
                elem_id += 1
                elements.append({
                    "id": elem_id,
                    "name": "SUBSEA_BALL_VALVE_ROV_RECEPTACLE",
                    "type": "COLUMN",
                    "profile": "BOX600x600x1200",
                    "material": "Duplex 2205",
                    "class": "4",
                    "cx": ox,
                    "cy": oy + offset_y,
                    "cz": pipe_z + 800.0,
                    "dx": 600.0,
                    "dy": 600.0,
                    "dz": 1000.0,
                    "color": "#22c55e" # Green ROV valve block
                })

        # 6. Overtrawlable Tubular Protector Canopy Frame
        col_dia = 406.4
        col_h = H - girder_h - plate_thk
        for cx in [ox - L * 0.42, ox + L * 0.42]:
            for cy in [oy - W * 0.42, oy + W * 0.42]:
                elem_id += 1
                elements.append({
                    "id": elem_id,
                    "name": "PROTECTOR_FRAME_CORNER_COLUMN",
                    "type": "COLUMN",
                    "profile": "CHS406.4x16",
                    "material": params.steel_grade,
                    "class": "2", # Red/brown offshore steel
                    "cx": cx,
                    "cy": cy,
                    "cz": oz + plate_thk + girder_h + col_h / 2.0,
                    "dx": col_dia,
                    "dy": col_dia,
                    "dz": col_h,
                    "color": "#ef4444"
                })
                
        # Sloped Roof Canopy Deflector Beams
        roof_z = oz + H
        elem_id += 1
        elements.append({
            "id": elem_id,
            "name": "OVERTRAWLABLE_ROOF_LONG_BEAM",
            "type": "BEAM",
            "profile": "CHS355.6x16",
            "material": params.steel_grade,
            "class": "2",
            "cx": ox,
            "cy": oy,
            "cz": roof_z,
            "dx": L * 0.85,
            "dy": 355.6,
            "dz": 355.6,
            "color": "#dc2626"
        })

        # 7. Corner Lift Rigging Pad-Eyes (4x)
        for cx in [ox - L * 0.44, ox + L * 0.44]:
            for cy in [oy - W * 0.44, oy + W * 0.44]:
                elem_id += 1
                elements.append({
                    "id": elem_id,
                    "name": "PLET_LIFT_PAD_EYE",
                    "type": "PLATE",
                    "profile": "PL50*400*600",
                    "material": params.steel_grade,
                    "class": "5",
                    "cx": cx,
                    "cy": cy,
                    "cz": roof_z + 250.0,
                    "dx": 300.0,
                    "dy": 50.0,
                    "dz": 500.0,
                    "color": "#a855f7" # Purple lift lug
                })

        return elements
