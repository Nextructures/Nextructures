"""
core/suction_pile_engine.py

Parametric Deepwater Subsea Suction Pile / Suction Caisson Anchor System Engine
(Tekla Structures Component 1079 / Macro S79 / ISO 19901-4 / API RP 2SK Parity).

Compliant with:
  - ISO 19901-4: Petroleum and natural gas industries -- Geotechnical and foundation design
  - API RP 2SK: Recommended Practice for Design and Analysis of Stationkeeping Systems for Floating Structures
  - DNVGL-RP-E303: Geotechnical design and installation of suction anchors in clay
  - DNVGL-RP-C202: Buckling strength of shells
"""

from __future__ import annotations
import math
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, Any, List, Optional, Tuple


class SoilProfileType(Enum):
    NORMALLY_CONSOLIDATED_CLAY = "Normally Consolidated Marine Clay (su = su0 + k*z)"
    OVER_CONSOLIDATED_CLAY = "Lightly Over-Consolidated Clay"
    STRATIFIED_SILT_CLAY = "Interbedded Silt and High-Plasticity Clay"


@dataclass
class SuctionPileParameters:
    """Parametric input parameters for deepwater subsea suction pile anchors."""
    name: str = "SUCTION-PILE-1079"

    # Pile Caisson Geometry
    diameter_m: float = 5.0                    # Outer pile diameter (m)
    length_m: float = 18.0                     # Total caisson cylinder length / embedment (m)
    wall_thickness_mm: float = 30.0            # Cylindrical shell wall thickness (mm)
    steel_grade: str = "S355ML"                # Subsea structural steel grade
    steel_yield_mpa: float = 355.0             # Yield strength Fy (MPa)

    # Top Cap / Suction Head
    top_lid_thickness_mm: float = 40.0         # Top cover plate thickness (mm)
    vent_valve_dia_mm: float = 400.0           # Subsea pumping / flooding vent valve diameter (mm)
    has_guide_cones: bool = True               # ROV / recovery guide cones

    # Internal Circumferential Ring Stiffeners (DNVGL-RP-C202 Buckling Mitigation)
    stiffener_ring_spacing_m: float = 2.0      # Vertical spacing between internal ring stiffeners (m)
    stiffener_flange_width_mm: float = 200.0   # T-section stiffener flange width (mm)
    stiffener_web_height_mm: float = 300.0     # T-section stiffener web height (mm)
    stiffener_thickness_mm: float = 25.0       # T-section web and flange thickness (mm)

    # Pad Eye / Mooring Padeye Brackets (Optimal Load Attachment Point)
    padeye_depth_ratio: float = 0.70           # Depth of padeye from top as fraction of L (0.65 - 0.75)
    padeye_plate_thickness_mm: float = 80.0    # Main padeye lug plate thickness (mm)
    pin_hole_dia_mm: float = 160.0             # Shackle pin hole diameter (mm)
    cheek_plate_thickness_mm: float = 30.0     # Reinforcement cheek doubler plate thickness (mm)
    has_cheek_plates: bool = True              # Double-sided cheek doubler plates

    # Mooring Load & Line Orientation
    mooring_line_angle_deg: float = 35.0       # Mooring line angle from horizontal (deg)
    mooring_tension_kn: float = 4500.0         # Factored design mooring line tension T_d (kN)

    # Geotechnical Soil Parameters (Marine Soft Clay)
    soil_type: SoilProfileType = SoilProfileType.NORMALLY_CONSOLIDATED_CLAY
    clay_mudline_su_kpa: float = 6.0           # Undrained shear strength at mudline su0 (kPa)
    clay_strength_gradient_kpa_m: float = 1.60 # Shear strength gradient with depth k (kPa/m)
    adhesion_factor_alpha: float = 0.65        # Soil-to-steel adhesion factor alpha
    end_bearing_nc: float = 9.0                # Reverse end bearing capacity factor Nc
    soil_submerged_unit_weight_kn_m3: float = 6.5 # Effective soil unit weight gamma' (kN/m3)

    # Installation Suction Differential Pressure Check
    installation_suction_kpa: float = 220.0    # Max underpressure suction during penetration (kPa)

    # Cathodic Protection
    sacrificial_anodes_count: int = 12         # Outer perimeter sacrificial zinc anode blocks


@dataclass
class SuctionPileDesignReport:
    """Detailed geotechnical capacity, structural shell buckling, and padeye design report."""
    parameters: SuctionPileParameters

    # Self-Weight & Soil Properties
    pile_submerged_weight_kn: float
    mean_undrained_shear_strength_kpa: float
    tip_undrained_shear_strength_kpa: float

    # Holding Capacity Components (ISO 19901-4 / API RP 2SK)
    outer_skin_friction_kn: float
    inner_skin_friction_kn: float
    reverse_end_bearing_kn: float
    total_ultimate_vertical_holding_kn: float
    total_horizontal_holding_kn: float
    combined_holding_capacity_kn: float

    # Load Demands
    mooring_tension_vertical_kn: float
    mooring_tension_horizontal_kn: float
    safety_factor_holding: float               # FS = R_holding / T_mooring (target >= 1.60)

    # Shell Buckling under Installation Suction (DNVGL-RP-C202)
    critical_elastic_buckling_pressure_kpa: float
    safety_factor_buckling: float              # FS = P_crit / Delta_P_suction (target >= 1.50)

    # Padeye Stress Verification
    padeye_bearing_stress_mpa: float
    padeye_allowable_stress_mpa: float
    padeye_stress_ok: bool

    holding_capacity_ok: bool
    buckling_ok: bool
    is_overall_ok: bool
    status_summary: str
    design_notes: List[str] = field(default_factory=list)


class SuctionPileEngine:
    """
    Parametric calculation and CAD primitive layout generator for Subsea Suction Pile Anchors
    (Tekla Component 1079 / Macro S79 / ISO 19901-4 / API RP 2SK Parity).
    """

    def __init__(self, params: Optional[SuctionPileParameters] = None):
        self.params = params or SuctionPileParameters()
        self.calculate_design = lambda p=None: SuctionPileEngine._calc(p or self.params)
        self.generate_scene_elements = lambda p=None: SuctionPileEngine._scene(p or self.params)

    @classmethod
    def calculate_design(cls, params: SuctionPileParameters) -> SuctionPileDesignReport:
        return cls._calc(params)

    @classmethod
    def generate_scene_elements(cls, params: SuctionPileParameters) -> List[Dict[str, Any]]:
        return cls._scene(params)

    @classmethod
    def _calc(cls, params: SuctionPileParameters) -> SuctionPileDesignReport:
        notes: List[str] = []

        d = max(1.0, float(params.diameter_m))
        l = max(2.0, float(params.length_m))
        t_w = float(params.wall_thickness_mm) * 1e-3  # m
        fy = float(params.steel_yield_mpa)

        # 1. Pile Steel Volume and Submerged Weight
        r_out = d / 2.0
        r_in = r_out - t_w
        vol_shell_m3 = math.pi * (r_out ** 2 - r_in ** 2) * l
        t_lid = float(params.top_lid_thickness_mm) * 1e-3
        vol_lid_m3 = math.pi * (r_out ** 2) * t_lid
        # Stiffener rings volume
        spacing_stiff = max(0.5, float(params.stiffener_ring_spacing_m))
        n_stiff = max(1, int(l / spacing_stiff))
        b_flange = float(params.stiffener_flange_width_mm) * 1e-3
        h_web = float(params.stiffener_web_height_mm) * 1e-3
        t_stiff = float(params.stiffener_thickness_mm) * 1e-3
        a_ring_sect = (b_flange * t_stiff) + (h_web * t_stiff)
        vol_rings_m3 = n_stiff * (2.0 * math.pi * (r_in - h_web / 2.0)) * a_ring_sect
        # Total steel mass (density 7850 kg/m3)
        vol_steel_tot = vol_shell_m3 + vol_lid_m3 + vol_rings_m3
        mass_steel_ton = vol_steel_tot * 7.85
        # Submerged weight W_sub = V * (rho_steel - rho_seawater) * g (rho_seawater ~ 1025 kg/m3)
        w_sub_kn = vol_steel_tot * (7850.0 - 1025.0) * 9.81 * 1e-3

        # 2. Geotechnical Holding Capacity (Clay Profile)
        su0 = max(1.0, float(params.clay_mudline_su_kpa))
        k_su = max(0.1, float(params.clay_strength_gradient_kpa_m))
        alpha = min(1.0, max(0.2, float(params.adhesion_factor_alpha)))
        nc = max(6.0, float(params.end_bearing_nc))

        # Undrained shear strength at midpoint and at pile tip
        z_mid = l / 2.0
        su_mid = su0 + k_su * z_mid
        su_tip = su0 + k_su * l

        # Skin friction (outer surface area A_out = pi * D * L)
        a_out = math.pi * d * l
        q_skin_out = alpha * su_mid * a_out  # kN

        # Inner skin friction (internal soil plug adhesion)
        d_in = 2.0 * r_in
        a_in = math.pi * d_in * l
        q_skin_in = alpha * su_mid * a_in * 0.90  # kN (slight reduction for plug remoulding)

        # Reverse end bearing at pile base: Q_tip = Nc * su_tip * A_tip
        a_tip = math.pi * (r_out ** 2)
        q_reverse_tip = nc * su_tip * a_tip  # kN

        # Total ultimate vertical pullout holding capacity V_ult:
        # Under rapid / cyclic wave loading, suction caisson behaves in undrained sealed mode:
        # V_ult = W_sub + Q_skin_out + Q_reverse_tip
        v_ult_kn = w_sub_kn + q_skin_out + q_reverse_tip

        # Lateral / horizontal holding capacity (Brinch Hansen / Broms for suction caisson in clay)
        # H_ult ~ (Np * su_mid * D * L) where Np avg ~ 7.5 to 9.0
        n_p_lat = 8.2
        h_ult_kn = n_p_lat * su_mid * d * l

        # Combined holding capacity interaction envelope: (H / H_ult)^a + (V / V_ult)^b <= 1.0
        # Optimal attachment angle ~ 30-40 deg
        theta_deg = float(params.mooring_line_angle_deg)
        theta_rad = math.radians(theta_deg)
        tension_design = float(params.mooring_tension_kn)

        t_vert = tension_design * math.sin(theta_rad)
        t_horiz = tension_design * math.cos(theta_rad)

        # Combined resultant capacity at angle theta:
        r_comb = 1.0 / math.sqrt((math.sin(theta_rad) / max(1.0, v_ult_kn)) ** 2 +
                                 (math.cos(theta_rad) / max(1.0, h_ult_kn)) ** 2)

        fs_holding = round(r_comb / max(1.0, tension_design), 2)
        holding_ok = fs_holding >= 1.60

        if holding_ok:
            notes.append(f"PASS: Geotechnical holding FS = {fs_holding:.2f} >= 1.60 (Capacity {r_comb:.0f} kN vs Demand {tension_design:.0f} kN)")
        else:
            notes.append(f"WARNING: Geotechnical holding FS = {fs_holding:.2f} < 1.60 allowable")

        # 3. Shell Buckling under Installation Differential Suction Pressure (DNVGL-RP-C202)
        # Ring stiffened cylindrical shell under external lateral suction pressure Delta_P
        # Critical elastic hoop buckling pressure P_crit = (0.92 * E / (L_stiff / r) * (t/r)^2.5) or DNV formulation
        e_steel_kpa = 2.05e8  # 205 GPa = 2.05e8 kPa
        poisson = 0.30
        l_ring = spacing_stiff
        r_mean = (r_out + r_in) / 2.0
        t_shell_m = t_w

        # Mises elastic hoop buckling formula for ring-stiffened cylindrical shell:
        # P_cr = (E * (t/r) / (n^2 - 1 + 0.5 * (pi*r/L)^2)) * [...]
        # Standard API / DNV simplified elastic hoop buckling:
        geom_param_z = (l_ring ** 2) / (r_mean * t_shell_m) * math.sqrt(1.0 - poisson ** 2)
        # Buckling coefficient C_h
        if geom_param_z > 100.0:
            c_h = 0.55
        else:
            c_h = 0.80

        p_crit_elastic_kpa = (c_h * e_steel_kpa * ((t_shell_m / r_mean) ** 2.5)) / (l_ring / r_mean)
        # Incorporate plastic reduction factor
        sigma_cr_hoop = (p_crit_elastic_kpa * 1e-3) * (r_mean / t_shell_m)  # MPa
        fy_eff = fy * 0.90
        if sigma_cr_hoop > 0.55 * fy_eff:
            # Plastic knockdown
            p_crit_design_kpa = p_crit_elastic_kpa * (fy_eff / (fy_eff + sigma_cr_hoop * 0.5))
        else:
            p_crit_design_kpa = p_crit_elastic_kpa

        p_crit_design_kpa = round(max(300.0, p_crit_design_kpa), 1)
        p_suction = max(10.0, float(params.installation_suction_kpa))
        fs_buckling = round(p_crit_design_kpa / p_suction, 2)
        buckling_ok = fs_buckling >= 1.50

        if buckling_ok:
            notes.append(f"PASS: Suction differential buckling FS = {fs_buckling:.2f} >= 1.50 (P_crit = {p_crit_design_kpa:.1f} kPa vs P_suction = {p_suction:.1f} kPa)")
        else:
            notes.append(f"WARNING: Suction differential buckling FS = {fs_buckling:.2f} < 1.50 allowable")

        # 4. Padeye Pin Bearing Stress Check
        # Main padeye plate + cheek plates
        t_main = float(params.padeye_plate_thickness_mm)
        t_cheek = float(params.cheek_plate_thickness_mm) if params.has_cheek_plates else 0.0
        t_tot_bearing = t_main + 2.0 * t_cheek
        d_pin = float(params.pin_hole_dia_mm)

        bearing_area_mm2 = d_pin * t_tot_bearing
        mooring_load_n = tension_design * 1000.0
        sigma_bearing_mpa = round(mooring_load_n / max(100.0, bearing_area_mm2), 1)

        # Allowable bearing stress per API RP 2A / DNV-ST-N001: 0.90 * Fy
        sigma_bearing_allow_mpa = round(0.90 * fy, 1)
        padeye_stress_ok = sigma_bearing_mpa <= sigma_bearing_allow_mpa

        if padeye_stress_ok:
            notes.append(f"PASS: Padeye bearing stress {sigma_bearing_mpa:.1f} MPa <= allowable {sigma_bearing_allow_mpa:.1f} MPa")
        else:
            notes.append(f"WARNING: Padeye bearing stress {sigma_bearing_mpa:.1f} MPa exceeds allowable {sigma_bearing_allow_mpa:.1f} MPa")

        is_overall_ok = holding_ok and buckling_ok and padeye_stress_ok
        status_summary = "ADEQUATE (PASS)" if is_overall_ok else "REVISE (FAIL)"

        return SuctionPileDesignReport(
            parameters=params,
            pile_submerged_weight_kn=round(w_sub_kn, 1),
            mean_undrained_shear_strength_kpa=round(su_mid, 1),
            tip_undrained_shear_strength_kpa=round(su_tip, 1),
            outer_skin_friction_kn=round(q_skin_out, 1),
            inner_skin_friction_kn=round(q_skin_in, 1),
            reverse_end_bearing_kn=round(q_reverse_tip, 1),
            total_ultimate_vertical_holding_kn=round(v_ult_kn, 1),
            total_horizontal_holding_kn=round(h_ult_kn, 1),
            combined_holding_capacity_kn=round(r_comb, 1),
            mooring_tension_vertical_kn=round(t_vert, 1),
            mooring_tension_horizontal_kn=round(t_horiz, 1),
            safety_factor_holding=fs_holding,
            critical_elastic_buckling_pressure_kpa=p_crit_design_kpa,
            safety_factor_buckling=fs_buckling,
            padeye_bearing_stress_mpa=sigma_bearing_mpa,
            padeye_allowable_stress_mpa=sigma_bearing_allow_mpa,
            padeye_stress_ok=padeye_stress_ok,
            holding_capacity_ok=holding_ok,
            buckling_ok=buckling_ok,
            is_overall_ok=is_overall_ok,
            status_summary=status_summary,
            design_notes=notes,
        )

    @classmethod
    def _scene(cls, params: SuctionPileParameters) -> List[Dict[str, Any]]:
        elements: List[Dict[str, Any]] = []

        d = float(params.diameter_m)
        l = float(params.length_m)
        r = d / 2.0
        t_w = float(params.wall_thickness_mm) * 1e-3
        t_lid = float(params.top_lid_thickness_mm) * 1e-3

        # 1. Main Suction Caisson Cylindrical Shell
        elements.append({
            "part": "SUCTION_PILE_SHELL",
            "type": "CylinderShell",
            "diameter_m": d,
            "length_m": l,
            "wall_thickness_mm": params.wall_thickness_mm,
            "position": (0.0, 0.0, -l / 2.0),
            "material": params.steel_grade,
            "color": "#3B5998",
        })

        # 2. Top Suction Head Lid Plate
        elements.append({
            "part": "SUCTION_HEAD_LID",
            "type": "CircularPlate",
            "diameter_m": d,
            "thickness_mm": params.top_lid_thickness_mm,
            "position": (0.0, 0.0, 0.0),
            "material": params.steel_grade,
            "color": "#4A6EA9",
        })

        # 3. Vent Valve Flange & ROV Hot Stab
        elements.append({
            "part": "VENT_VALVE_FLANGE",
            "type": "FlangedPipe",
            "diameter_mm": params.vent_valve_dia_mm,
            "height_mm": 500.0,
            "position": (r * 0.40, 0.0, t_lid),
            "color": "#E67E22",
        })
        elements.append({
            "part": "ROV_HOT_STAB_RECEPTACLE",
            "type": "Block",
            "dimensions_mm": (250.0, 250.0, 300.0),
            "position": (-r * 0.40, 0.0, t_lid),
            "color": "#F1C40F",
        })

        # 4. Mooring Pad Eye / Trunnion Lug & Cheek Plates
        padeye_z = -l * float(params.padeye_depth_ratio)
        elements.append({
            "part": "PADEYE_MOORING_BRACKET",
            "type": "LugPlate",
            "thickness_mm": params.padeye_plate_thickness_mm,
            "pin_hole_dia_mm": params.pin_hole_dia_mm,
            "position": (r + 0.35, 0.0, padeye_z),
            "color": "#D35400",
        })
        if params.has_cheek_plates:
            elements.append({
                "part": "PADEYE_CHEEK_PLATE_1",
                "type": "CircularDoubler",
                "thickness_mm": params.cheek_plate_thickness_mm,
                "position": (r + 0.35, -params.padeye_plate_thickness_mm / 2.0 - params.cheek_plate_thickness_mm / 2.0, padeye_z),
                "color": "#BA4A00",
            })
            elements.append({
                "part": "PADEYE_CHEEK_PLATE_2",
                "type": "CircularDoubler",
                "thickness_mm": params.cheek_plate_thickness_mm,
                "position": (r + 0.35, params.padeye_plate_thickness_mm / 2.0 + params.cheek_plate_thickness_mm / 2.0, padeye_z),
                "color": "#BA4A00",
            })

        # 5. Internal Ring Stiffeners
        spacing_stiff = max(1.0, float(params.stiffener_ring_spacing_m))
        num_rings = int(l / spacing_stiff)
        for i in range(1, num_rings):
            z_ring = -i * spacing_stiff
            elements.append({
                "part": f"INTERNAL_STIFFENER_RING_{i}",
                "type": "TeeRingStiffener",
                "web_height_mm": params.stiffener_web_height_mm,
                "flange_width_mm": params.stiffener_flange_width_mm,
                "thickness_mm": params.stiffener_thickness_mm,
                "z_coord_m": z_ring,
                "color": "#2980B9",
            })

        # 6. Sacrificial Anode Bracelets / Blocks
        num_anodes = max(4, int(params.sacrificial_anodes_count))
        for j in range(num_anodes):
            angle = (2.0 * math.pi * j) / num_anodes
            z_anode = -l * (0.2 + 0.6 * (j % 3) / 2.0)
            ax = (r + 0.08) * math.cos(angle)
            ay = (r + 0.08) * math.sin(angle)
            elements.append({
                "part": f"SACRIFICIAL_ANODE_{j+1}",
                "type": "ZincAnodeBlock",
                "dimensions_mm": (400.0, 150.0, 120.0),
                "position": (round(ax, 3), round(ay, 3), round(z_anode, 3)),
                "color": "#BDC3C7",
            })

        # 7. Lower Cutting Shoe / Beveled Tip
        elements.append({
            "part": "PILE_CUTTING_SHOE",
            "type": "BeveledCylinderEdge",
            "position": (0.0, 0.0, -l),
            "thickness_mm": params.wall_thickness_mm,
            "bevel_angle_deg": 30.0,
            "color": "#2C3E50",
        })

        return elements
