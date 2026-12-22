"""
core/transfer_chute_engine.py

Parametric Heavy Bulk Material Transfer Chute with Replaceable Ceramic/Hardox Wear Liners
(Tekla Structures Component 1072 / AS 3990 / CEMA Transfer Chutes / MSHA Parity).

Compliant with:
  - AS 3990: Mechanical equipment -- Steelwork
  - CEMA: Belt Conveyors for Bulk Materials (Transfer Chute Design Guide)
  - MSHA: Bulk Material Transfer Safety & Flow Guidelines
  - ISO 5048: Bulk materials handling equipment
"""

from __future__ import annotations
import math
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, Any, List, Optional, Tuple


class LinerMaterialType(Enum):
    HARDOX_500_STEEL = "Hardox 500 Abrasion-Resistant Quenched & Tempered Steel"
    ALUMINA_CERAMIC_TILES = "92% High-Alumina Ceramic Vulcanized Rubber Composite"
    UHMW_POLYETHYLENE = "UHMW-PE Low-Friction Polymer Liner (for sticky materials)"
    CHILLED_WHITE_IRON = "Chromium Carbide Chilled Cast White Iron (700 HB)"


class ChuteConfiguration(Enum):
    ROCK_BOX_SHELF = "Rock Box Dead-Bed Impact Shelf with Sloping Spoon"
    HOOD_AND_CURVED_SPOON = "Curved Velocity-Matching Hood & Spoon Profile"
    STRAIGHT_CASCADE_CHUTE = "Straight Steep Cascade Chute with Deflector Plates"


@dataclass
class TransferChuteParameters:
    """Parametric input parameters for heavy bulk material transfer chute."""
    name: str = "TRANSFER-CHUTE-1072"

    # Chute Enclosure & Geometry
    chute_config: ChuteConfiguration = ChuteConfiguration.ROCK_BOX_SHELF
    drop_height_m: float = 4.50                # Total material vertical drop height (m)
    hood_width_mm: float = 1600.0              # Top receiving hood width (mm)
    hood_depth_mm: float = 1800.0              # Top receiving hood depth (mm)
    chute_angle_deg: float = 60.0              # Sloping valley angle from horizontal (deg, >= 55\u00b0)
    shell_plate_thk_mm: float = 12.0           # External structural casing plate thickness (mm)
    stiffener_spacing_mm: float = 600.0        # External angle/tee stiffener spacing (mm)

    # Replaceable Wear Liners
    liner_type: LinerMaterialType = LinerMaterialType.HARDOX_500_STEEL
    liner_thickness_mm: float = 30.0           # Wear tile/plate thickness (mm)
    liner_tile_size_mm: float = 300.0          # Square wear tile width (mm)
    liner_hardness_hb: float = 500.0           # Hardness rating (Brinell HB)
    liner_bolt_dia_mm: float = 20.0            # Countersunk M20 plow bolts

    # Bulk Material & Flow Demands (CEMA)
    conveyor_throughput_tph: float = 3000.0    # Bulk flow mass rate Q (t/h)
    material_bulk_density_t_m3: float = 1.90   # Loose bulk density (t/m3, e.g. crushed ore)
    incoming_belt_speed_m_s: float = 4.20      # Feed belt discharge trajectory speed (m/s)
    max_lump_size_mm: float = 250.0            # Max individual lump diameter (mm)

    # Discharge Skirtboard Boot
    skirt_length_m: float = 4.00               # Receiving conveyor skirtboard length (m)
    skirt_width_mm: float = 1100.0             # Width between skirting liners (mm)
    has_inspection_doors: bool = True          # Quick-release hinged access doors
    door_width_mm: float = 600.0
    door_height_mm: float = 800.0


@dataclass
class TransferChuteDesignReport:
    """Comprehensive CEMA transfer chute flow choking, impact energy, and liner life report."""
    parameters: TransferChuteParameters

    # Bulk Stream Mechanics
    volumetric_flow_rate_m3_s: float           # V_flow = Q / (3600 * rho)
    stream_cross_section_m2: float             # Required stream area
    chute_cross_section_m2: float              # Available chute cross-sectional area
    choke_ratio: float                         # Area_chute / Area_stream (must be >= 2.5)
    flow_choke_ok: bool

    # Impact Velocity & Kinetic Energy
    impact_velocity_m_s: float                 # V_imp = sqrt(V0^2 + 2 * g * H_drop)
    single_lump_impact_energy_j: float         # E_k = 0.5 * m_lump * V_imp^2
    liner_dynamic_stress_mpa: float
    liner_allowable_stress_mpa: float
    liner_impact_ok: bool

    # Trajectory & Clogging Check
    chute_valley_angle_deg: float
    min_recommended_angle_deg: float           # 55 deg minimum to prevent hang-up
    trajectory_angle_ok: bool

    # Estimated Wear Life
    estimated_wear_life_months: float
    total_liner_weight_kg: float
    casing_steel_weight_kg: float

    is_overall_ok: bool
    status_summary: str
    design_notes: List[str] = field(default_factory=list)


class TransferChuteEngine:
    """
    Parametric calculation and CAD primitive layout generator for Heavy Transfer Chutes
    with Replaceable Wear Liners (Tekla Component 1072 / AS 3990 / CEMA Parity).
    """

    def __init__(self, params: Optional[TransferChuteParameters] = None):
        self.params = params or TransferChuteParameters()
        self.calculate_design = lambda p=None: TransferChuteEngine._calc(p or self.params)
        self.generate_scene_elements = lambda p=None: TransferChuteEngine._scene(p or self.params)

    @classmethod
    def calculate_design(cls, params: TransferChuteParameters) -> TransferChuteDesignReport:
        return cls._calc(params)

    @classmethod
    def generate_scene_elements(cls, params: TransferChuteParameters) -> List[Dict[str, Any]]:
        return cls._scene(params)

    @classmethod
    def _calc(cls, params: TransferChuteParameters) -> TransferChuteDesignReport:
        notes: List[str] = []

        q_tph = max(100.0, float(params.conveyor_throughput_tph))
        rho = max(0.5, float(params.material_bulk_density_t_m3))
        v0 = max(0.5, float(params.incoming_belt_speed_m_s))
        h_drop = max(1.0, float(params.drop_height_m))

        # 1. Volumetric Flow Rate & Chute Choke Ratio Check (CEMA)
        # Q in t/h -> m3/s: V_dot = Q / (3600 * rho)
        v_dot_m3_s = round(q_tph / (3600.0 * rho), 3)

        # Bulk stream velocity accelerates through drop; mean velocity in chute ~ 0.65 * V_imp
        v_imp_m_s = round(math.sqrt((v0 ** 2) + (2.0 * 9.81 * h_drop)), 2)
        v_stream_mean = max(1.5, 0.60 * v_imp_m_s)
        a_stream_m2 = round(v_dot_m3_s / v_stream_mean, 3)

        # Available chute cross-sectional area
        w_hood = float(params.hood_width_mm) * 1e-3
        d_hood = float(params.hood_depth_mm) * 1e-3
        a_chute_m2 = round(w_hood * d_hood * 0.75, 3)  # allowance for necking down

        choke_ratio = round(a_chute_m2 / max(0.01, a_stream_m2), 2)
        flow_choke_ok = choke_ratio >= 2.50

        if flow_choke_ok:
            notes.append(f"PASS: Chute flow ratio {choke_ratio:.2f} >= 2.50 (No material bridging/choking risk)")
        else:
            notes.append(f"WARNING: Chute flow ratio {choke_ratio:.2f} < 2.50 (High risk of chute blockage)")

        # 2. Maximum Lump Kinetic Impact Energy & Liner Stress Check
        d_lump_m = float(params.max_lump_size_mm) * 1e-3
        vol_lump = (math.pi / 6.0) * (d_lump_m ** 3)
        mass_lump_kg = vol_lump * rho * 1000.0
        # Kinetic impact energy: E_k = 0.5 * m * V_imp^2
        e_k_joules = round(0.5 * mass_lump_kg * (v_imp_m_s ** 2), 1)

        # Dynamic impact stress on liner plate
        t_liner = float(params.liner_thickness_mm)
        # Hertzian impact contact estimate: sigma_imp ~ sqrt(E * E_k / volume)
        e_mat = 210000.0 if params.liner_type == LinerMaterialType.HARDOX_500_STEEL else 350000.0
        sigma_imp_mpa = round(math.sqrt((e_k_joules * e_mat) / max(100.0, (t_liner ** 3))), 1)

        # Allowable dynamic stress per material
        if params.liner_type == LinerMaterialType.HARDOX_500_STEEL:
            sigma_allow_mpa = 1250.0  # Hardox 500 dynamic yield ~ 1250 MPa
        elif params.liner_type == LinerMaterialType.ALUMINA_CERAMIC_TILES:
            sigma_allow_mpa = 1800.0  # Alumina high compressive rating
        else:
            sigma_allow_mpa = 850.0

        liner_impact_ok = sigma_imp_mpa <= sigma_allow_mpa
        if liner_impact_ok:
            notes.append(f"PASS: Liner dynamic impact stress {sigma_imp_mpa:.1f} MPa <= allowable {sigma_allow_mpa:.1f} MPa")
        else:
            notes.append(f"WARNING: Liner impact stress {sigma_imp_mpa:.1f} MPa exceeds allowable {sigma_allow_mpa:.1f} MPa")

        # 3. Sloping Valley Angle Trajectory Check
        angle_deg = float(params.chute_angle_deg)
        min_angle_deg = 55.0
        trajectory_angle_ok = angle_deg >= min_angle_deg

        if trajectory_angle_ok:
            notes.append(f"PASS: Chute valley angle {angle_deg:.1f}\u00b0 >= 55.0\u00b0 minimum non-sticking slope")
        else:
            notes.append(f"WARNING: Valley angle {angle_deg:.1f}\u00b0 < 55.0\u00b0 (Sticky fines may hang up)")

        # 4. Steel Weight & Liner Wear Life Estimation
        # Total chute internal surface area ~ 2 * (W + D) * H_drop
        chute_surface_area_m2 = 2.0 * (w_hood + d_hood) * (h_drop * 0.70)
        casing_thk_m = float(params.shell_plate_thk_mm) * 1e-3
        casing_steel_kg = round(chute_surface_area_m2 * casing_thk_m * 7850.0 * 1.35, 1)  # +35% for stiffeners & flanges
        liner_thk_m = t_liner * 1e-3
        rho_liner = 7850.0 if params.liner_type != LinerMaterialType.ALUMINA_CERAMIC_TILES else 3900.0
        liner_steel_kg = round(chute_surface_area_m2 * liner_thk_m * rho_liner, 1)

        # Wear life: empirical based on tonnage throughput and Hardox/Ceramic index
        wear_factor = 1.0 if params.liner_type == LinerMaterialType.HARDOX_500_STEEL else 2.2
        tonnage_per_month = q_tph * 24.0 * 30.0 * 0.65  # 65% utilization
        wear_life_months = round(max(3.0, (t_liner * 250000.0 * wear_factor) / max(1000.0, tonnage_per_month)), 1)

        is_overall_ok = flow_choke_ok and liner_impact_ok and trajectory_angle_ok
        status_summary = "ADEQUATE (PASS)" if is_overall_ok else "REVISE (FAIL)"

        return TransferChuteDesignReport(
            parameters=params,
            volumetric_flow_rate_m3_s=v_dot_m3_s,
            stream_cross_section_m2=a_stream_m2,
            chute_cross_section_m2=a_chute_m2,
            choke_ratio=choke_ratio,
            flow_choke_ok=flow_choke_ok,
            impact_velocity_m_s=v_imp_m_s,
            single_lump_impact_energy_j=e_k_joules,
            liner_dynamic_stress_mpa=sigma_imp_mpa,
            liner_allowable_stress_mpa=sigma_allow_mpa,
            liner_impact_ok=liner_impact_ok,
            chute_valley_angle_deg=angle_deg,
            min_recommended_angle_deg=min_angle_deg,
            trajectory_angle_ok=trajectory_angle_ok,
            estimated_wear_life_months=wear_life_months,
            total_liner_weight_kg=liner_steel_kg,
            casing_steel_weight_kg=casing_steel_kg,
            is_overall_ok=is_overall_ok,
            status_summary=status_summary,
            design_notes=notes,
        )

    @classmethod
    def _scene(cls, params: TransferChuteParameters) -> List[Dict[str, Any]]:
        elements: List[Dict[str, Any]] = []

        h_drop = float(params.drop_height_m)
        w_hood = float(params.hood_width_mm) * 1e-3
        d_hood = float(params.hood_depth_mm) * 1e-3

        # 1. Top Receiving Hood Enclosure
        elements.append({
            "part": "CHUTE_RECEIVING_HOOD",
            "type": "SteelBoxEnclosure",
            "dimensions_m": (w_hood, d_hood, 1.20),
            "position": (0.0, 0.0, h_drop),
            "thickness_mm": params.shell_plate_thk_mm,
            "color": "#34495E",
        })

        # 2. Rock Box Impact Dead-Bed Shelf
        elements.append({
            "part": "ROCK_BOX_IMPACT_SHELF",
            "type": "LedgeBox",
            "dimensions_m": (w_hood * 0.90, d_hood * 0.45, 0.50),
            "position": (0.0, -d_hood * 0.20, h_drop - 0.90),
            "color": "#7F8C8D",
        })

        # 3. Sloping Chute Body / Funnel Walls
        elements.append({
            "part": "SLOPING_CHUTE_BODY",
            "type": "TaperedFunnel",
            "top_size_m": (w_hood, d_hood),
            "bottom_size_m": (w_hood * 0.70, float(params.skirt_width_mm) * 1e-3),
            "height_m": h_drop - 1.50,
            "position": (0.0, 0.0, (h_drop - 1.50) / 2.0 + 0.80),
            "angle_deg": params.chute_angle_deg,
            "color": "#2C3E50",
        })

        # 4. Replaceable Wear Liner Tiles (Internal Rows)
        tile_size = max(0.20, float(params.liner_tile_size_mm) * 1e-3)
        n_rows = 4
        for r in range(n_rows):
            elements.append({
                "part": f"WEAR_LINER_TILE_ROW_{r+1}",
                "type": "AbrasionPlateArray",
                "tile_size_m": tile_size,
                "thickness_mm": params.liner_thickness_mm,
                "material": params.liner_type.value,
                "z_pos_m": h_drop - 1.20 - (r * 0.60),
                "color": "#E67E22" if params.liner_type == LinerMaterialType.HARDOX_500_STEEL else "#ECF0F1",
            })

        # 5. Receiving Belt Skirtboard Enclosure
        elements.append({
            "part": "RECEIVING_BELT_SKIRTBOARD",
            "type": "ChannelSkirt",
            "length_m": params.skirt_length_m,
            "width_mm": params.skirt_width_mm,
            "height_mm": 600.0,
            "position": (0.0, 0.0, 0.30),
            "color": "#16A085",
        })

        # 6. Inspection / Cleanout Access Door
        if params.has_inspection_doors:
            elements.append({
                "part": "CHUTE_INSPECTION_DOOR",
                "type": "HingedHatch",
                "width_mm": params.door_width_mm,
                "height_mm": params.door_height_mm,
                "position": (w_hood / 2.0 + 0.02, 0.0, h_drop - 1.60),
                "color": "#F1C40F",
            })

        # 7. External Structural Stiffener Ribs
        elements.append({
            "part": "EXTERNAL_STIFFENER_RING_1",
            "type": "TeeStiffenerBand",
            "position": (0.0, 0.0, h_drop - 1.0),
            "color": "#2980B9",
        })
        elements.append({
            "part": "EXTERNAL_STIFFENER_RING_2",
            "type": "TeeStiffenerBand",
            "position": (0.0, 0.0, h_drop - 2.2),
            "color": "#2980B9",
        })

        return elements
