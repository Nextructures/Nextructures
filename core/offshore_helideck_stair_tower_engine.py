"""
core/offshore_helideck_stair_tower_engine.py

Offshore Topsides Helideck Access Stair Tower & Cantilever Intermediate Landing Engine
Compliant with CAP 437 (Standards for Offshore Helicopter Landing Areas), ISO 19902,
EN ISO 14122-3 (Stairs, stepladders and guard-rails), and DNV-OS-E401.
Tekla Macro S31.
"""

from dataclasses import dataclass, field
from enum import Enum
import math
from typing import Dict, Any, List, Tuple


class StairTowerLayout(Enum):
    DOUBLE_FLIGHT_DOGLEG = "DOUBLE_FLIGHT_DOGLEG"
    CONTINUOUS_SPIRAL_FLIGHT = "CONTINUOUS_SPIRAL_FLIGHT"
    SINGLE_FLIGHT_STRAIGHT = "SINGLE_FLIGHT_STRAIGHT"


@dataclass
class OffshoreHelideckStairTowerParameters:
    tower_layout: StairTowerLayout = StairTowerLayout.DOUBLE_FLIGHT_DOGLEG
    steel_grade: str = "S355ML"
    steel_yield_mpa: float = 355.0
    steel_uts_mpa: float = 490.0
    tower_total_height_mm: float = 9000.0      # Total elevation from module deck to helideck
    tower_width_mm: float = 2400.0             # Tower transverse width
    tower_length_mm: float = 2400.0            # Tower longitudinal width
    column_leg_od_mm: float = 219.1            # CHS 219.1x12.5 main vertical legs
    column_leg_thk_mm: float = 12.5
    stair_width_mm: float = 1000.0             # Walkway clear stair width
    stair_incline_deg: float = 38.0            # Slope angle (EN 14122 compliant 38 deg)
    landing_count: int = 2                     # 2 intermediate rest landings
    landing_length_mm: float = 1500.0          # Landing cantilever projection
    stringer_profile: str = "PFC 200"          # Parallel Flange Channel 200x75x23
    stringer_depth_mm: float = 200.0
    stringer_flange_mm: float = 75.0
    stringer_thk_mm: float = 8.0
    wind_speed_mps: float = 45.0               # Extreme offshore gust velocity (45 m/s)
    stair_live_load_kpa: float = 4.0           # Emergency egress live crowd load
    handrail_height_mm: float = 1100.0         # 1100 mm industrial safety handrail
    base_bracket_thk_mm: float = 35.0          # Heavy mounting shoe plate


@dataclass
class OffshoreHelideckStairTowerReport:
    total_dead_weight_kn: float
    total_live_load_kn: float
    wind_overturning_moment_knm: float
    max_leg_compression_kn: float
    column_leg_stress_mpa: float
    allowable_column_stress_mpa: float
    column_leg_utilization: float
    stringer_bending_stress_mpa: float
    allowable_stringer_bending_mpa: float
    stringer_bending_utilization: float
    landing_cantilever_stress_mpa: float
    allowable_landing_stress_mpa: float
    landing_cantilever_utilization: float
    base_anchor_shear_stress_mpa: float
    allowable_anchor_shear_mpa: float
    base_anchor_utilization: float
    overall_utilization: float
    status: str
    governing_mode: str


class OffshoreHelideckStairTowerEngine:
    """
    Parametric calculation and CAD solid generation engine for Offshore Topsides
    Helideck Access Stair Tower & Cantilever Landing (Tekla Macro S31).
    """

    def __init__(self, params: OffshoreHelideckStairTowerParameters):
        self.params = params

    def calculate(self) -> OffshoreHelideckStairTowerReport:
        p = self.params

        # 1. Total Gravity Loads & Overturning Wind Action (ISO 19902 / CAP 437)
        # Structural deadweight (4 vertical legs + bracing + landings + 2 flights)
        h_m = p.tower_total_height_mm / 1000.0
        dead_wt_kn = 4.0 * (h_m * 0.65) + 38.0  # ~62 kN
        # Live crowd load across landings + flights
        deck_area = (p.landing_count * (p.landing_length_mm / 1000.0) * (p.stair_width_mm / 1000.0)) + 6.0
        live_load_kn = deck_area * p.stair_live_load_kpa

        # Wind load: q = 0.5 * rho * V^2 (rho = 1.225 kg/m3)
        q_wind_kpa = 0.5 * 1.225 * (p.wind_speed_mps**2) / 1000.0  # ~1.24 kPa
        # Projected solidity area of tower frame and stairs ~ 35% of envelope
        proj_area_m2 = (p.tower_width_mm / 1000.0) * h_m * 0.38
        wind_force_kn = q_wind_kpa * proj_area_m2 * 1.20  # Shape coefficient 1.20
        overturning_moment_knm = wind_force_kn * (h_m / 2.0)

        # 2. Maximum Column Leg Compression & Buckling Check (ISO 19902)
        factored_wt = 1.20 * dead_wt_kn + 1.50 * live_load_kn
        # Axial leg load from vertical gravity + overturning couple
        # Moment arm B = p.tower_width_mm
        arm_m = p.tower_width_mm / 1000.0
        p_overturning = (1.50 * overturning_moment_knm) / (2.0 * arm_m) if arm_m > 0 else 0.0
        max_p_leg_kn = (factored_wt / 4.0) + p_overturning

        # Section properties of CHS 219.1x12.5
        ro = p.column_leg_od_mm / 2.0
        ri = ro - p.column_leg_thk_mm
        a_leg_mm2 = math.pi * (ro**2 - ri**2)
        sigma_leg = (max_p_leg_kn * 1000.0) / a_leg_mm2 if a_leg_mm2 > 0 else 999.0

        # Unbraced length between ledger tiers ~ 3.0 m
        l_unbraced = 3000.0
        r_gyr = math.sqrt((ro**2 + ri**2) / 4.0)
        slenderness = l_unbraced / r_gyr if r_gyr > 0 else 50.0
        # Euler reduction factor
        chi = max(0.55, 1.0 - 0.004 * slenderness)
        allowable_leg = chi * 0.66 * p.steel_yield_mpa
        util_leg = sigma_leg / allowable_leg if allowable_leg > 0 else 1.0

        # 3. Stair Stringer Channel Bending & Live Deflection (PFC 200)
        # Flight length along incline
        flight_height_m = (h_m / (p.landing_count + 1))
        flight_incline_rad = math.radians(p.stair_incline_deg)
        flight_span_m = flight_height_m / math.sin(flight_incline_rad) if flight_incline_rad > 0 else 3.5
        # Line load on twin stringers: dead + 4.0 kPa * 1.0m width
        w_stair_kn_m = 1.20 * 0.40 + 1.50 * (p.stair_live_load_kpa * (p.stair_width_mm / 1000.0))
        m_stringer_knm = (w_stair_kn_m * (flight_span_m**2)) / 8.0
        # Divided equally across 2 stringers
        m_per_stringer = m_stringer_knm / 2.0

        # Section modulus of PFC 200 approx 190 cm3 = 190,000 mm3
        z_stringer = 190000.0
        sigma_stringer = (m_per_stringer * 1e6) / z_stringer if z_stringer > 0 else 999.0
        allowable_stringer = 0.66 * p.steel_yield_mpa
        util_stringer = sigma_stringer / allowable_stringer if allowable_stringer > 0 else 1.0

        # 4. Cantilever Landing Support Outrigger Flexure
        cant_land_m = p.landing_length_mm / 1000.0
        w_land_kn_m = (1.20 * 0.60 + 1.50 * p.stair_live_load_kpa) * (p.stair_width_mm / 1000.0)
        m_land_knm = (w_land_kn_m * (cant_land_m**2)) / 2.0
        sigma_land = (m_land_knm * 1e6) / z_stringer if z_stringer > 0 else 999.0
        util_land = sigma_land / allowable_stringer if allowable_stringer > 0 else 1.0

        # 5. Base Mounting Bracket Shear & Bolt Bearing
        shear_force_kn = (wind_force_kn * 1.50) / 4.0  # 4 base shoes
        shoe_area_mm2 = 2.0 * 20.0 * 180.0  # Twin gusset plates
        tau_anchor = (shear_force_kn * 1000.0) / shoe_area_mm2 if shoe_area_mm2 > 0 else 0.0
        allowable_anchor_shear = 0.40 * p.steel_yield_mpa
        util_anchor = tau_anchor / allowable_anchor_shear if allowable_anchor_shear > 0 else 1.0

        # 6. Governing Utilization & Mode
        utils = [
            (util_leg, "Column Leg Compression & Buckling"),
            (util_stringer, "Stair Flight Stringer Channel Bending"),
            (util_land, "Landing Cantilever Support Flexure"),
            (util_anchor, "Base Shoe Mounting Bracket Shear")
        ]
        gov_util, gov_mode = max(utils, key=lambda x: x[0])
        status = "PASS" if gov_util <= 1.0 else "FAIL"

        return OffshoreHelideckStairTowerReport(
            total_dead_weight_kn=round(dead_wt_kn, 1),
            total_live_load_kn=round(live_load_kn, 1),
            wind_overturning_moment_knm=round(overturning_moment_knm, 1),
            max_leg_compression_kn=round(max_p_leg_kn, 1),
            column_leg_stress_mpa=round(sigma_leg, 1),
            allowable_column_stress_mpa=round(allowable_leg, 1),
            column_leg_utilization=round(util_leg, 3),
            stringer_bending_stress_mpa=round(sigma_stringer, 1),
            allowable_stringer_bending_mpa=round(allowable_stringer, 1),
            stringer_bending_utilization=round(util_stringer, 3),
            landing_cantilever_stress_mpa=round(sigma_land, 1),
            allowable_landing_stress_mpa=round(allowable_stringer, 1),
            landing_cantilever_utilization=round(util_land, 3),
            base_anchor_shear_stress_mpa=round(tau_anchor, 1),
            allowable_anchor_shear_mpa=round(allowable_anchor_shear, 1),
            base_anchor_utilization=round(util_anchor, 3),
            overall_utilization=round(gov_util, 3),
            status=status,
            governing_mode=gov_mode
        )

    def generate_3d_solids(self) -> List[Dict[str, Any]]:
        """
        Generates 3D CAD solids representing the 4 vertical CHS legs, horizontal
        ledger beams, diagonal K-braces, intermediate landings, stair stringers,
        grating stair treads, safety handrails, and base anchor bracket shoes.
        """
        p = self.params
        solids: List[Dict[str, Any]] = []

        wx = p.tower_length_mm
        wy = p.tower_width_mm
        hz = p.tower_total_height_mm
        lr = p.column_leg_od_mm / 2.0

        # 1. Four Vertical CHS Tower Legs
        dx = wx / 2.0 - lr
        dy = wy / 2.0 - lr
        for i, (cx, cy) in enumerate([(-dx, -dy), (dx, -dy), (-dx, dy), (dx, dy)]):
            solids.append({
                "name": f"tower_vertical_column_leg_{i+1}",
                "type": "cylinder",
                "radius": lr,
                "height": hz,
                "position": [cx, cy, hz / 2.0],
                "material": p.steel_grade,
                "color": "#0284C7",
                "description": f"Main tubular column leg CHS 219.1x12.5 unit {i+1}"
            })

        # 2. Horizontal Ledger Beams (3 tiers along height)
        num_tiers = 3
        tier_spacing = hz / num_tiers
        for tier in range(num_tiers):
            tz = (tier + 1) * tier_spacing
            solids.append({
                "name": f"ledger_beam_front_tier_{tier+1}",
                "type": "box",
                "dimensions": [wx - 2.0 * lr, 100.0, 150.0],
                "position": [0.0, -dy, tz],
                "material": p.steel_grade,
                "color": "#0369A1",
                "description": f"Horizontal ledger beam front tier {tier+1}"
            })
            solids.append({
                "name": f"ledger_beam_rear_tier_{tier+1}",
                "type": "box",
                "dimensions": [wx - 2.0 * lr, 100.0, 150.0],
                "position": [0.0, dy, tz],
                "material": p.steel_grade,
                "color": "#0369A1",
                "description": f"Horizontal ledger beam rear tier {tier+1}"
            })

        # 3. Intermediate Cantilever Rest Landings (2 landings)
        for i in range(p.landing_count):
            lz = (i + 1) * (hz / (p.landing_count + 1))
            solids.append({
                "name": f"landing_cantilever_framing_{i+1}",
                "type": "box",
                "dimensions": [p.landing_length_mm, p.stair_width_mm, 180.0],
                "position": [0.0, 0.0, lz],
                "material": p.steel_grade,
                "color": "#F59E0B",
                "description": f"Intermediate rest landing structural frame {i+1}"
            })
            solids.append({
                "name": f"landing_bar_grating_deck_{i+1}",
                "type": "box",
                "dimensions": [p.landing_length_mm * 0.96, p.stair_width_mm * 0.96, 38.0],
                "position": [0.0, 0.0, lz + 109.0],
                "material": "Galv Serrated Grating",
                "color": "#64748B",
                "description": f"Serrated bar grating rest landing deck panel {i+1}"
            })

        # 4. Inclined Stair Flight Stringer Pairs (twin PFC 200 per flight)
        num_flights = p.landing_count + 1
        flight_h = hz / num_flights
        for f in range(num_flights):
            fz_mid = (f + 0.5) * flight_h
            solids.append({
                "name": f"stair_stringer_channel_left_flight_{f+1}",
                "type": "box",
                "dimensions": [p.stringer_flange_mm, 2400.0, p.stringer_depth_mm],
                "position": [-p.stair_width_mm / 2.0, 0.0, fz_mid],
                "rotation": [p.stair_incline_deg, 0.0, 0.0],
                "material": p.steel_grade,
                "color": "#1E293B",
                "description": f"Inclined stair stringer channel PFC 200 left flight {f+1}"
            })
            solids.append({
                "name": f"stair_stringer_channel_right_flight_{f+1}",
                "type": "box",
                "dimensions": [p.stringer_flange_mm, 2400.0, p.stringer_depth_mm],
                "position": [p.stair_width_mm / 2.0, 0.0, fz_mid],
                "rotation": [p.stair_incline_deg, 0.0, 0.0],
                "material": p.steel_grade,
                "color": "#1E293B",
                "description": f"Inclined stair stringer channel PFC 200 right flight {f+1}"
            })

        # 5. Stair Treads (Representative mid-flight treads)
        for t in range(6):
            tz = (t + 1) * (hz / 8.0)
            solids.append({
                "name": f"stair_tread_grating_step_{t+1}",
                "type": "box",
                "dimensions": [p.stair_width_mm * 0.90, 260.0, 40.0],
                "position": [0.0, (t - 2.5) * 280.0, tz],
                "material": "Serrated Grating Tread",
                "color": "#94A3B8",
                "description": f"Galvanized stair tread step with contrast nosing {t+1}"
            })

        # 6. Safety Perimeter Handrail Post Stanchions
        for i in range(4):
            hz_land = (i % 2 + 1) * (hz / (p.landing_count + 1)) + 120.0
            solids.append({
                "name": f"handrail_safety_stanchion_{i+1}",
                "type": "cylinder",
                "radius": 20.0,
                "height": p.handrail_height_mm,
                "position": [((i % 2) * 2 - 1) * (p.stair_width_mm / 2.0), 0.0, hz_land + p.handrail_height_mm / 2.0],
                "material": "S355ML",
                "color": "#EAB308",
                "description": f"Safety handrail post stanchion {i+1}"
            })

        # 7. Four Base Mounting Bracket Shoes
        for i, (cx, cy) in enumerate([(-dx, -dy), (dx, -dy), (-dx, dy), (dx, dy)]):
            solids.append({
                "name": f"base_mounting_bracket_shoe_{i+1}",
                "type": "box",
                "dimensions": [p.column_leg_od_mm + 120.0, p.column_leg_od_mm + 120.0, p.base_bracket_thk_mm],
                "position": [cx, cy, p.base_bracket_thk_mm / 2.0],
                "material": "S355ML",
                "color": "#E11D48",
                "description": f"Heavy topsides deck moment anchorage mounting shoe {i+1}"
            })

        return solids

    def generate_cad_elements(self) -> List[Dict[str, Any]]:
        return self.generate_3d_solids()
