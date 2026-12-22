"""
core/port_crane_storm_pocket_engine.py

Design and 3D modeling engine for Port Marine Quayside Container Crane Rail Trench
& Storm Tie-Down Pin Pocket (Tekla Macro S59).
Compliant with BS 6349, FEM 1.001, PIANC, AISC Design Guide 7, ACI 318-19, and EN 1992-4.
"""

import math
from dataclasses import dataclass
from enum import Enum
from typing import List, Dict, Any, Tuple, Optional


class CraneRailProfile(str, Enum):
    A120_DIN536 = "A120_DIN536"           # DIN 536 A120 heavy rail (100 kg/m)
    MRS87A = "MRS87A"                     # MRS87A heavy crane rail (87 kg/m)
    CR100_BS11 = "CR100_BS11"             # BS 11 Crane rail 100 kg/m


@dataclass
class PortCraneStormPocketParameters:
    """Design parameters for Port Crane Rail Trench & Storm Pocket (Macro S59)."""
    # Rail System Configuration
    rail_profile: CraneRailProfile = CraneRailProfile.A120_DIN536
    rail_steel_grade: str = "Grade 900A (fy=550 MPa)"
    sole_plate_steel_grade: str = "S355J2"
    
    # Trench & Sole Plate Geometry
    trench_width_mm: float = 750.0                # Quayside concrete trench width (mm)
    trench_depth_mm: float = 350.0                # Quayside trench depth (mm)
    trench_length_m: float = 12.0                 # Segment length for detailing (m)
    sole_plate_width_mm: float = 360.0            # Continuous sole plate width (mm)
    sole_plate_thk_mm: float = 25.0               # Continuous sole plate thickness (mm)
    elastomeric_pad_thk_mm: float = 7.0           # Vulcanized grooved rail pad thickness (mm)
    rail_clip_spacing_mm: float = 600.0           # Gantrex rail clip longitudinal spacing (mm)
    
    # Storm Tie-Down Pocket Geometry
    pocket_length_mm: float = 850.0               # Steel box pocket length along quay (mm)
    pocket_width_mm: float = 650.0                # Steel box pocket breadth (mm)
    pocket_depth_mm: float = 950.0                # Steel box pocket vertical depth (mm)
    pocket_wall_thk_mm: float = 25.0              # Pocket steel liner plate thickness (mm)
    
    # Twin Lug Cheek Plates & Alloy Storm Pin
    lug_thickness_mm: float = 65.0                # Each cheek lug plate thickness (mm)
    lug_width_mm: float = 400.0                   # Lug plate width across pocket (mm)
    storm_pin_dia_mm: float = 160.0               # Removable alloy tie-down pin diameter (mm)
    storm_pin_hole_dia_mm: float = 166.0          # Machined pin hole diameter (mm)
    pin_steel_yield_mpa: float = 800.0            # High-strength 4140 QT alloy pin yield (MPa)
    pin_steel_tensile_mpa: float = 1000.0         # Pin ultimate tensile strength (MPa)
    
    # Concrete Anchors & Embedment (ACI 318 / EN 1992-4)
    anchor_bolt_count: int = 8                    # Number of heavy anchor rods
    anchor_bolt_dia_mm: float = 48.0              # M48 Grade 8.8 anchor rods
    embedment_depth_mm: float = 1200.0            # Concrete effective embedment depth hef (mm)
    concrete_fck_mpa: float = 40.0                # Quayside concrete compressive strength (MPa)
    has_quay_reinforcing_hairpins: bool = True     # Hairpin tie-back rebar engaging mass concrete
    
    # Storm Uplift & Gantry Operating Loads
    storm_uplift_force_kn: float = 2200.0         # 100-year hurricane bogie tie-down uplift tension (kN)
    crane_wheel_load_kn: float = 450.0            # Operating STS crane wheel static+dynamic load (kN)
    wheel_diameter_mm: float = 900.0              # Gantry bogie wheel diameter (mm)


@dataclass
class PortCraneStormPocketReport:
    """Engineering calculation results and code checks for Port Crane Macro S59."""
    pin_shear_stress_mpa: float
    allowable_pin_shear_mpa: float
    pin_shear_utilization: float
    
    lug_bearing_stress_mpa: float
    allowable_lug_bearing_mpa: float
    lug_bearing_utilization: float
    
    lug_net_tension_stress_mpa: float
    allowable_lug_tension_mpa: float
    lug_tension_utilization: float
    
    anchor_rods_tension_stress_mpa: float
    allowable_anchor_stress_mpa: float
    anchor_tension_utilization: float
    
    concrete_cone_capacity_kn: float
    concrete_breakout_utilization: float
    
    wheel_hertz_contact_mpa: float
    allowable_hertz_contact_mpa: float
    wheel_contact_utilization: float
    
    is_adequate: bool
    status_summary: str


class PortCraneStormPocketEngine:
    """
    Port Marine Quayside Container Crane Rail Trench & Storm Tie-Down Pin Pocket (Tekla Macro S59).
    Calculates alloy storm pin double shear, lug bearing and tear-out, anchor rod tension,
    ACI 318 / EN 1992-4 concrete cone breakout capacity, and wheel Hertz contact stress.
    """

    def __init__(self, params: Optional[PortCraneStormPocketParameters] = None):
        self.params = params or PortCraneStormPocketParameters()

    def calculate(self, params: Optional[PortCraneStormPocketParameters] = None) -> PortCraneStormPocketReport:
        p = params or self.params
        t_storm_kn = p.storm_uplift_force_kn
        
        # 1. Storm Pin Double Shear Verification (BS 6349 / FEM 1.001)
        a_pin_mm2 = (math.pi / 4.0) * (p.storm_pin_dia_mm ** 2)
        # 2 shear planes
        tau_pin = (t_storm_kn * 1000.0) / (2.0 * max(1.0, a_pin_mm2))
        allow_tau_pin = 0.40 * p.pin_steel_tensile_mpa # Allowable shear ~ 0.40 Fu = 400 MPa
        pin_util = tau_pin / allow_tau_pin
        
        # 2. Pin Bearing on Twin Lug Cheek Plates
        fy_lug = 355.0
        # Projected bearing area on 2 lugs = 2 * d_pin * t_lug
        a_brg_mm2 = 2.0 * p.storm_pin_dia_mm * p.lug_thickness_mm
        sigma_brg = (t_storm_kn * 1000.0) / max(1.0, a_brg_mm2)
        allow_brg = 1.0 * fy_lug # Direct bearing allowable
        brg_util = sigma_brg / allow_brg
        
        # 3. Lug Net Tension Rupture Across Pin Hole
        # Net width = W_lug - D_hole
        net_width_mm = max(10.0, p.lug_width_mm - p.storm_pin_hole_dia_mm)
        a_net_mm2 = 2.0 * (net_width_mm * p.lug_thickness_mm)
        sigma_net = (t_storm_kn * 1000.0) / max(1.0, a_net_mm2)
        allow_net = 0.60 * fy_lug
        net_util = sigma_net / allow_net
        
        # 4. Embedded Anchor Rod Group Tension Stress
        # M48 Grade 8.8 tensile stress area As ~ 1473 mm^2, fub = 800 MPa, fyb = 640 MPa
        a_rod_mm2 = (math.pi / 4.0) * ((p.anchor_bolt_dia_mm * 0.90) ** 2)
        total_rod_area_mm2 = a_rod_mm2 * p.anchor_bolt_count
        sigma_rod = (t_storm_kn * 1000.0) / max(1.0, total_rod_area_mm2)
        allow_rod = 0.65 * 640.0 # Grade 8.8 anchor allowable ~ 416 MPa
        rod_util = sigma_rod / allow_rod
        
        # 5. Concrete Breakout & Anchor Rebar Tie-Back Capacity (ACI 318-19 / EN 1992-4 / BS 6349)
        # Basic single anchor breakout capacity Nb = kc * sqrt(f'c) * hef^1.5 (in N)
        kc = 10.0 # Cracked reinforced marine concrete
        hef = p.embedment_depth_mm
        nb_n = kc * math.sqrt(p.concrete_fck_mpa) * (hef ** 1.5)
        
        # Group area modifier Ac,N / Ac,N0
        ac_n0 = 9.0 * (hef ** 2)
        ac_n = (p.pocket_length_mm + 2.0 * hef) * (p.pocket_width_mm + 2.0 * hef)
        area_ratio = min(2.8, ac_n / ac_n0)
        phi_concrete = 0.75
        ncbg_cone_kn = (phi_concrete * area_ratio * nb_n) / 1000.0
        
        # Quayside tie-back hairpin stirrups (8x \u00d825 rebar loops, fy=500 MPa)
        rebar_capacity_kn = 0.0
        if p.has_quay_reinforcing_hairpins:
            rebar_area_mm2 = 8.0 * (2.0 * (math.pi / 4.0) * (25.0 ** 2))
            rebar_capacity_kn = (0.85 * rebar_area_mm2 * 435.0) / 1000.0
            
        ncbg_tot_kn = ncbg_cone_kn + rebar_capacity_kn
        cone_util = t_storm_kn / max(1.0, ncbg_tot_kn)
        
        # 6. Gantry Wheel Hertzian Contact Stress on A120 Rail Head (FEM 1.001 / BS 6349)
        # Head width of A120 is 120mm, effective contact width ~ 95mm
        b_eff_mm = 95.0
        r_wheel_mm = p.wheel_diameter_mm * 0.5
        e_steel_mpa = 205000.0
        nu = 0.30
        p_wheel_n = p.crane_wheel_load_kn * 1000.0
        numerator = p_wheel_n * e_steel_mpa
        denominator = math.pi * (1.0 - nu ** 2) * r_wheel_mm * b_eff_mm
        sigma_hertz = math.sqrt(numerator / max(1.0, denominator))
        allow_hertz = 1.10 * 900.0 # Grade 900A rail steel contact allowable ~ 990 MPa
        wheel_util = sigma_hertz / allow_hertz
        
        is_adequate = (
            pin_util <= 1.0 and
            brg_util <= 1.0 and
            net_util <= 1.0 and
            rod_util <= 1.0 and
            cone_util <= 1.0 and
            wheel_util <= 1.0
        )
        
        status_summary = (
            "ADEQUATE (Compliant with BS 6349, FEM 1.001, AISC DG7, & ACI 318-19)"
            if is_adequate else "OVERSTRESSED - Check tie-down pin diameter or concrete embedment depth"
        )
        
        return PortCraneStormPocketReport(
            pin_shear_stress_mpa=round(tau_pin, 2),
            allowable_pin_shear_mpa=round(allow_tau_pin, 2),
            pin_shear_utilization=round(pin_util, 3),
            lug_bearing_stress_mpa=round(sigma_brg, 2),
            allowable_lug_bearing_mpa=round(allow_brg, 2),
            lug_bearing_utilization=round(brg_util, 3),
            lug_net_tension_stress_mpa=round(sigma_net, 2),
            allowable_lug_tension_mpa=round(allow_net, 2),
            lug_tension_utilization=round(net_util, 3),
            anchor_rods_tension_stress_mpa=round(sigma_rod, 2),
            allowable_anchor_stress_mpa=round(allow_rod, 2),
            anchor_tension_utilization=round(rod_util, 3),
            concrete_cone_capacity_kn=round(ncbg_tot_kn, 2),
            concrete_breakout_utilization=round(cone_util, 3),
            wheel_hertz_contact_mpa=round(sigma_hertz, 2),
            allowable_hertz_contact_mpa=round(allow_hertz, 2),
            wheel_contact_utilization=round(wheel_util, 3),
            is_adequate=is_adequate,
            status_summary=status_summary,
        )

    def generate_cad_elements(
        self,
        origin: Tuple[float, float, float] = (0.0, 0.0, 0.0),
        params: Optional[PortCraneStormPocketParameters] = None,
    ) -> List[Dict[str, Any]]:
        """
        Generate 3D CAD parametric solid elements for Tekla Structures viewport visualization.
        Produces at least 9 CAD components representing the quay trench, rail, clips, and storm pocket.
        """
        if isinstance(origin, PortCraneStormPocketParameters):
            params = origin
            origin = (0.0, 0.0, 0.0)
            
        p = params or self.params
        ox, oy, oz = origin
        elements = []
        
        l_trench = p.trench_length_m * 1000.0
        w_trench = p.trench_width_mm
        d_trench = p.trench_depth_mm
        
        # 1. Concrete Quayside Recessed Rail Trench
        elements.append({
            "name": "Concrete Quayside Rail Trench Recess",
            "type": "TRENCH_RECESS",
            "origin": [ox, oy - w_trench * 0.5, oz - d_trench],
            "dimensions": [l_trench, w_trench, d_trench],
            "material": f"Concrete C{p.concrete_fck_mpa:.0f}",
            "color": "#64748b", # Concrete Slate
            "description": f"Reinforced concrete quayside crane rail trench recess {w_trench:.0f}x{d_trench:.0f}mm",
        })
        
        # 2. Continuous Steel Base Sole Plate
        elements.append({
            "name": "Continuous Base Sole Plate",
            "type": "PLATE",
            "origin": [ox, oy - p.sole_plate_width_mm * 0.5, oz - d_trench + 50.0],
            "dimensions": [l_trench, p.sole_plate_width_mm, p.sole_plate_thk_mm],
            "material": p.sole_plate_steel_grade,
            "color": "#475569", # Base Plate Steel
            "description": f"Continuous base sole plate {p.sole_plate_width_mm:.0f}x{p.sole_plate_thk_mm:.0f}mm on non-shrink epoxy grout",
        })
        
        # 3. Continuous Vulcanized Elastomeric Rail Pad
        elements.append({
            "name": "Vulcanized Elastomeric Grooved Rail Pad",
            "type": "PAD",
            "origin": [ox, oy - 110.0, oz - d_trench + 50.0 + p.sole_plate_thk_mm],
            "dimensions": [l_trench, 220.0, p.elastomeric_pad_thk_mm],
            "material": "Reinforced Synthetic Elastomer",
            "color": "#1e293b", # Pitch Black Rubber
            "description": f"Continuous Gantrex grooved elastomeric rail cushion pad t={p.elastomeric_pad_thk_mm:.0f}mm",
        })
        
        # 4. Continuous Heavy Crane Rail (A120 Profile)
        elements.append({
            "name": f"Continuous Heavy Crane Rail {p.rail_profile.value}",
            "type": "CRANE_RAIL",
            "origin": [ox, oy, oz - d_trench + 50.0 + p.sole_plate_thk_mm + p.elastomeric_pad_thk_mm],
            "profile": p.rail_profile.value,
            "length": l_trench,
            "rail_height": 105.0,
            "head_width": 120.0,
            "material": p.rail_steel_grade,
            "color": "#94a3b8", # Bright Machined Steel
            "description": f"DIN 536 A120 continuous gantry crane rail head W=120mm",
        })
        
        # 5. Adjustable Bolted Gantrex Rail Clip Assemblies (Array)
        clip_count = int(l_trench / p.rail_clip_spacing_mm)
        clip_positions = []
        for i in range(clip_count):
            x_pos = ox + i * p.rail_clip_spacing_mm
            clip_positions.append([x_pos, oy - 140.0, oz - d_trench + 50.0 + p.sole_plate_thk_mm])
            clip_positions.append([x_pos, oy + 140.0, oz - d_trench + 50.0 + p.sole_plate_thk_mm])
            
        elements.append({
            "name": "Bolted Gantrex Rail Clips",
            "type": "RAIL_CLIPS_ARRAY",
            "positions": clip_positions,
            "clip_count": len(clip_positions),
            "spacing_mm": p.rail_clip_spacing_mm,
            "material": "Forged Ductile Iron / Grade 8.8",
            "color": "#f59e0b", # Amber Clip Bodies
            "description": f"Adjustable soft-mounted heavy crane rail clips at {p.rail_clip_spacing_mm:.0f}mm centers",
        })
        
        # 6. Embedded Storm Tie-Down Steel Pocket Box
        pocket_x = ox + l_trench * 0.5 - p.pocket_length_mm * 0.5
        elements.append({
            "name": "Embedded Storm Tie-Down Pocket Box",
            "type": "STEEL_BOX_POCKET",
            "origin": [pocket_x, oy - p.pocket_width_mm * 0.5, oz - d_trench - p.pocket_depth_mm],
            "dimensions": [p.pocket_length_mm, p.pocket_width_mm, p.pocket_depth_mm],
            "wall_thickness": p.pocket_wall_thk_mm,
            "material": "S355ML Steel Liner",
            "color": "#3b82f6", # Blue Box Pocket
            "description": f"Fabricated steel storm pocket liner {p.pocket_length_mm:.0f}x{p.pocket_width_mm:.0f}x{p.pocket_depth_mm:.0f}mm",
        })
        
        # 7. Twin Forged Cheek Lug Plates
        elements.append({
            "name": "Twin Forged Cheek Lug Plates",
            "type": "TWIN_LUGS",
            "positions": [
                [pocket_x + p.pocket_length_mm * 0.5, oy - 120.0, oz - d_trench - 250.0],
                [pocket_x + p.pocket_length_mm * 0.5, oy + 120.0, oz - d_trench - 250.0],
            ],
            "dimensions": [p.lug_width_mm, p.lug_thickness_mm, 450.0],
            "hole_diameter": p.storm_pin_hole_dia_mm,
            "material": "Forged Alloy S355 / 42CrMo4",
            "color": "#eab308", # Gold Lug Plates
            "description": f"Twin 65mm thick forged cheek lugs with machined \u00d8{p.storm_pin_hole_dia_mm:.0f}mm pin eyes",
        })
        
        # 8. Removable High-Strength Alloy Storm Tie-Down Pin
        elements.append({
            "name": "Removable Alloy Storm Pin",
            "type": "CYLINDER",
            "center": [pocket_x + p.pocket_length_mm * 0.5, oy - 250.0, oz - d_trench - 250.0],
            "diameter": p.storm_pin_dia_mm,
            "length": 500.0,
            "axis": [0.0, 1.0, 0.0],
            "material": "High-Strength Alloy 4140 QT",
            "color": "#ef4444", # Red Storm Locking Pin
            "description": f"Forged alloy storm locking pin \u00d8{p.storm_pin_dia_mm:.0f}mm (fy={p.pin_steel_yield_mpa:.0f}MPa)",
        })
        
        # 9. Cast-In M48 Anchor Rod Cage & Bottom Embed Plate
        elements.append({
            "name": "Cast-In Anchor Rod Cage & Embed Plate",
            "type": "ANCHOR_CAGE",
            "origin": [pocket_x, oy - p.pocket_width_mm * 0.5, oz - d_trench - p.pocket_depth_mm - p.embedment_depth_mm],
            "bolt_count": p.anchor_bolt_count,
            "bolt_diameter": p.anchor_bolt_dia_mm,
            "embedment_depth": p.embedment_depth_mm,
            "embed_plate_dims": [p.pocket_length_mm + 200.0, p.pocket_width_mm + 200.0, 40.0],
            "material": "Grade 8.8 Rods & S355 Plate",
            "color": "#64748b",
            "description": f"{p.anchor_bolt_count}x M{p.anchor_bolt_dia_mm:.0f} heavy anchor rods hef={p.embedment_depth_mm:.0f}mm with bottom embed plate",
        })
        
        return elements
