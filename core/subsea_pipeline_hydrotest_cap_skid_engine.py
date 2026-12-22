"""
core/subsea_pipeline_hydrotest_cap_skid_engine.py

Subsea Pipeline Pre-Commissioning Flooding & Hydrotest Cap Skid Engine
Compliant with API Spec 6H (End closures, connectors and swivels), ASME B31.8,
DNV-ST-F101 (Submarine Pipeline Systems), and API Spec 17D.
Tekla Component 1037.
"""

from dataclasses import dataclass, field
from enum import Enum
import math
from typing import Dict, Any, List, Tuple


class HydrotestCapType(Enum):
    COLLET_HYDRAULIC_LOCK = "COLLET_HYDRAULIC_LOCK"
    BOLTED_BLIND_FLANGE = "BOLTED_BLIND_FLANGE"
    INTERNAL_GRIPPER_PLUG = "INTERNAL_GRIPPER_PLUG"


@dataclass
class SubseaPipelineHydrotestCapSkidParameters:
    cap_type: HydrotestCapType = HydrotestCapType.COLLET_HYDRAULIC_LOCK
    steel_grade: str = "S355ML"
    steel_yield_mpa: float = 355.0
    steel_uts_mpa: float = 490.0
    cap_body_material: str = "AISI 4130 / F65 Forged"
    cap_yield_mpa: float = 450.0               # High-strength forging yield strength
    pipeline_nominal_size_inch: float = 16.0   # 16" NB pipeline tie-in stub
    pipeline_od_mm: float = 406.4              # Pipe outer diameter
    pipeline_wall_thk_mm: float = 25.4         # Heavy wall riser pipe
    hydrotest_pressure_mpa: float = 35.0       # 350 bar (35.0 MPa) qualification test
    cap_body_od_mm: float = 580.0              # Forged end cap barrel OD
    cap_body_wall_thk_mm: float = 55.0         # Pressure containment wall thickness
    collet_finger_count: int = 16              # 16 segmented collet locking fingers
    collet_finger_width_mm: float = 60.0       # Finger circumferential width
    collet_finger_thk_mm: float = 38.0         # Finger radial shear engagement thk
    skid_length_mm: float = 1800.0             # Roll-cage skid length
    skid_width_mm: float = 1400.0              # Roll-cage skid width
    skid_height_mm: float = 1500.0             # Roll-cage skid height
    skid_tube_size_mm: float = 100.0           # RHS 100x100x8 protective frame
    skid_tube_thk_mm: float = 8.0
    rov_snag_load_kn: float = 40.0             # ROV accidental snagging force
    skid_dry_weight_kn: float = 45.0           # Total package dry weight
    anode_count: int = 4                       # Sacrificial zinc anodes
    anode_mass_kg: float = 20.0


@dataclass
class SubseaPipelineHydrotestCapSkidReport:
    end_thrust_force_kn: float
    cap_hoop_stress_mpa: float
    allowable_cap_hoop_mpa: float
    cap_hoop_utilization: float
    collet_finger_shear_stress_mpa: float
    allowable_finger_shear_mpa: float
    collet_finger_utilization: float
    frame_snag_bending_stress_mpa: float
    allowable_frame_snag_mpa: float
    frame_snag_utilization: float
    padeye_bearing_stress_mpa: float
    allowable_padeye_bearing_mpa: float
    padeye_bearing_utilization: float
    overall_utilization: float
    status: str
    governing_mode: str


class SubseaPipelineHydrotestCapSkidEngine:
    """
    Parametric calculation and CAD solid generation engine for Subsea Pipeline
    Pre-Commissioning Flooding & Hydrotest Cap Skid (Tekla Component 1037).
    """

    def __init__(self, params: SubseaPipelineHydrotestCapSkidParameters):
        self.params = params

    def calculate(self) -> SubseaPipelineHydrotestCapSkidReport:
        p = self.params

        # 1. End Pressure Thrust Force (Hydrotest Pressure * Pipe Bore Area)
        # Bore ID
        pipe_id_mm = p.pipeline_od_mm - 2.0 * p.pipeline_wall_thk_mm
        bore_area_mm2 = (math.pi / 4.0) * (pipe_id_mm**2)
        end_thrust_n = p.hydrotest_pressure_mpa * bore_area_mm2
        end_thrust_kn = end_thrust_n / 1000.0

        # 2. Cap Body Pressure Containment Hoop Stress (ASME Section VIII Div 2 / API 6H)
        r_i = pipe_id_mm / 2.0
        t_c = p.cap_body_wall_thk_mm
        # ASME thick wall hoop formula: sigma_hoop = P * (r_i + 0.6 * t) / t
        sigma_hoop = (p.hydrotest_pressure_mpa * (r_i + 0.6 * t_c)) / t_c if t_c > 0 else 999.0
        # Allowable test stress = 0.90 * yield
        allowable_hoop = 0.90 * p.cap_yield_mpa
        util_hoop = sigma_hoop / allowable_hoop if allowable_hoop > 0 else 1.0

        # 3. Collet Locking Finger Shear Resistance under End Thrust
        total_finger_area_mm2 = p.collet_finger_count * (p.collet_finger_width_mm * p.collet_finger_thk_mm)
        tau_finger = end_thrust_n / total_finger_area_mm2 if total_finger_area_mm2 > 0 else 999.0
        allowable_finger_shear = 0.50 * p.cap_yield_mpa
        util_collet = tau_finger / allowable_finger_shear if allowable_finger_shear > 0 else 1.0

        # 4. Roll-Cage Protective Frame Snag Bending (API 17D)
        # Snag moment on side frame: M = F * H / 2
        m_snag_knm = (p.rov_snag_load_kn * (p.skid_height_mm / 1000.0)) / 2.0
        # Section modulus of twin RHS 100x100x8
        b = p.skid_tube_size_mm
        t = p.skid_tube_thk_mm
        iz_tube = (b**4 - (b - 2.0 * t)**4) / 12.0
        wel_tube = 2.0 * (iz_tube / (b / 2.0))  # Twin member participation
        sigma_snag = (m_snag_knm * 1e6) / wel_tube if wel_tube > 0 else 999.0
        allowable_snag = 0.75 * p.steel_yield_mpa
        util_snag = sigma_snag / allowable_snag if allowable_snag > 0 else 1.0

        # 5. Rigging 4-Point Lifting Padeye Stress
        # DAF = 2.0 for offshore dynamic lifting
        lift_load_kn = p.skid_dry_weight_kn * 2.0
        load_per_lug_kn = (lift_load_kn / 4.0) / math.sin(math.radians(60.0))  # 60 deg bridle sling
        pin_dia_mm = 45.0
        lug_thk_mm = 30.0
        bearing_area_mm2 = pin_dia_mm * lug_thk_mm
        sigma_lug = (load_per_lug_kn * 1000.0) / bearing_area_mm2
        allowable_lug = 0.90 * p.steel_yield_mpa
        util_lug = sigma_lug / allowable_lug if allowable_lug > 0 else 1.0

        # 6. Governing Utilization & Mode
        utils = [
            (util_hoop, "Cap Body Hydrotest Hoop Stress"),
            (util_collet, "Collet Finger Locking Shear"),
            (util_snag, "Roll-Cage ROV Snag Bending"),
            (util_lug, "Lifting Padeye Pin Bearing")
        ]
        gov_util, gov_mode = max(utils, key=lambda x: x[0])
        status = "PASS" if gov_util <= 1.0 else "FAIL"

        return SubseaPipelineHydrotestCapSkidReport(
            end_thrust_force_kn=round(end_thrust_kn, 1),
            cap_hoop_stress_mpa=round(sigma_hoop, 1),
            allowable_cap_hoop_mpa=round(allowable_hoop, 1),
            cap_hoop_utilization=round(util_hoop, 3),
            collet_finger_shear_stress_mpa=round(tau_finger, 1),
            allowable_finger_shear_mpa=round(allowable_finger_shear, 1),
            collet_finger_utilization=round(util_collet, 3),
            frame_snag_bending_stress_mpa=round(sigma_snag, 1),
            allowable_frame_snag_mpa=round(allowable_snag, 1),
            frame_snag_utilization=round(util_snag, 3),
            padeye_bearing_stress_mpa=round(sigma_lug, 1),
            allowable_padeye_bearing_mpa=round(allowable_lug, 1),
            padeye_bearing_utilization=round(util_lug, 3),
            overall_utilization=round(gov_util, 3),
            status=status,
            governing_mode=gov_mode
        )

    def generate_3d_solids(self) -> List[Dict[str, Any]]:
        """
        Generates 3D CAD solids representing the tubular roll-cage chassis,
        mudmat base, forged collet test cap head, locking sleeve, tie-in pipe stub,
        ROV valve manifold block, hot-stab receptacle, lifting lugs, and anodes.
        """
        p = self.params
        solids: List[Dict[str, Any]] = []

        lx = p.skid_length_mm
        ly = p.skid_width_mm
        lz = p.skid_height_mm
        ts = p.skid_tube_size_mm

        # 1. Chassis Base Runners & Mudmat Baseplate
        solids.append({
            "name": "chassis_mudmat_baseplate",
            "type": "box",
            "dimensions": [lx, ly, 25.0],
            "position": [0.0, 0.0, 12.5],
            "material": "S355ML",
            "color": "#334155",
            "description": "Mudmat foundation steel baseplate"
        })
        # Base runners
        solids.append({
            "name": "base_runner_longitudinal_left",
            "type": "box",
            "dimensions": [lx, ts, ts],
            "position": [0.0, -(ly / 2.0 - ts / 2.0), 25.0 + ts / 2.0],
            "material": p.steel_grade,
            "color": "#1E293B",
            "description": "Chassis bottom longitudinal runner beam left"
        })
        solids.append({
            "name": "base_runner_longitudinal_right",
            "type": "box",
            "dimensions": [lx, ts, ts],
            "position": [0.0, ly / 2.0 - ts / 2.0, 25.0 + ts / 2.0],
            "material": p.steel_grade,
            "color": "#1E293B",
            "description": "Chassis bottom longitudinal runner beam right"
        })

        # 2. Four Vertical Corner Columns
        dx = lx / 2.0 - ts / 2.0
        dy = ly / 2.0 - ts / 2.0
        for i, (cx, cy) in enumerate([(-dx, -dy), (dx, -dy), (-dx, dy), (dx, dy)]):
            solids.append({
                "name": f"corner_protection_column_{i+1}",
                "type": "box",
                "dimensions": [ts, ts, lz - 2.0 * ts],
                "position": [cx, cy, lz / 2.0],
                "material": p.steel_grade,
                "color": "#0284C7",
                "description": f"Chassis vertical corner roll-cage column {i+1}"
            })

        # 3. Top Roof Protective Perimeter Chords
        top_z = lz - ts / 2.0
        solids.append({
            "name": "roof_perimeter_chord_left",
            "type": "box",
            "dimensions": [lx, ts, ts],
            "position": [0.0, -dy, top_z],
            "material": p.steel_grade,
            "color": "#0369A1",
            "description": "Chassis top roof longitudinal member left"
        })
        solids.append({
            "name": "roof_perimeter_chord_right",
            "type": "box",
            "dimensions": [lx, ts, ts],
            "position": [0.0, dy, top_z],
            "material": p.steel_grade,
            "color": "#0369A1",
            "description": "Chassis top roof longitudinal member right"
        })
        solids.append({
            "name": "roof_transverse_chord_front",
            "type": "box",
            "dimensions": [ts, ly - 2.0 * ts, ts],
            "position": [-dx, 0.0, top_z],
            "material": p.steel_grade,
            "color": "#0369A1",
            "description": "Chassis top roof transverse member front"
        })
        solids.append({
            "name": "roof_transverse_chord_rear",
            "type": "box",
            "dimensions": [ts, ly - 2.0 * ts, ts],
            "position": [dx, 0.0, top_z],
            "material": p.steel_grade,
            "color": "#0369A1",
            "description": "Chassis top roof transverse member rear"
        })

        # 4. Pipeline Tie-In Stub Pipe Spool
        mid_z = lz * 0.45
        solids.append({
            "name": "pipeline_tie_in_stub",
            "type": "cylinder",
            "radius": p.pipeline_od_mm / 2.0,
            "height": 700.0,
            "position": [-lx * 0.25, 0.0, mid_z],
            "rotation": [0.0, 90.0, 0.0],
            "material": "API 5L X65",
            "color": "#475569",
            "description": "Rigid pipeline flowline stub pipe awaiting hydrotest"
        })

        # 5. Forged Collet Test Cap Body Head
        solids.append({
            "name": "forged_collet_test_cap_body",
            "type": "cylinder",
            "radius": p.cap_body_od_mm / 2.0,
            "height": 550.0,
            "position": [lx * 0.10, 0.0, mid_z],
            "rotation": [0.0, 90.0, 0.0],
            "material": p.cap_body_material,
            "color": "#F59E0B",
            "description": "Heavy forged steel collet hydrotest end cap containment body"
        })

        # 6. Collet Hydraulic Locking Sleeve Piston
        solids.append({
            "name": "collet_locking_sleeve_piston",
            "type": "cylinder",
            "radius": (p.cap_body_od_mm / 2.0) + 30.0,
            "height": 320.0,
            "position": [lx * 0.05, 0.0, mid_z],
            "rotation": [0.0, 90.0, 0.0],
            "material": "42CrMo4",
            "color": "#D97706",
            "description": "Hydraulic actuated collet locking collar ring sleeve"
        })

        # 7. ROV Valve Manifold Block & Hot-Stab Receptacle
        solids.append({
            "name": "rov_valve_manifold_block",
            "type": "box",
            "dimensions": [250.0, 320.0, 200.0],
            "position": [0.0, ly * 0.28, mid_z + 280.0],
            "material": "AISI 316L Stainless",
            "color": "#10B981",
            "description": "High-pressure flooding/venting needle valve manifold block"
        })
        solids.append({
            "name": "rov_needle_valve_stem_1",
            "type": "cylinder",
            "radius": 22.0,
            "height": 140.0,
            "position": [-60.0, ly * 0.28, mid_z + 420.0],
            "material": "Inconel 625",
            "color": "#059669",
            "description": "ROV operated high-pressure flooding needle valve stem"
        })
        solids.append({
            "name": "rov_needle_valve_stem_2",
            "type": "cylinder",
            "radius": 22.0,
            "height": 140.0,
            "position": [60.0, ly * 0.28, mid_z + 420.0],
            "material": "Inconel 625",
            "color": "#059669",
            "description": "ROV operated high-pressure dewatering/vent needle valve stem"
        })
        solids.append({
            "name": "rov_hot_stab_receptacle",
            "type": "cylinder",
            "radius": 45.0,
            "height": 180.0,
            "position": [140.0, ly * 0.28, mid_z + 280.0],
            "rotation": [0.0, 90.0, 0.0],
            "material": "Super Duplex 25Cr",
            "color": "#EAB308",
            "description": "API 17D dual-port ROV hydraulic hot-stab receptacle"
        })

        # 8. Four Corner Lifting Padeyes
        for i, (cx, cy) in enumerate([(-dx, -dy), (dx, -dy), (-dx, dy), (dx, dy)]):
            solids.append({
                "name": f"skid_lifting_padeye_{i+1}",
                "type": "box",
                "dimensions": [120.0, 30.0, 160.0],
                "position": [cx, cy, top_z + ts / 2.0 + 80.0],
                "material": "S355ML",
                "color": "#E11D48",
                "description": f"Heavy offshore 4-point rigging lifting padeye {i+1}"
            })

        # 9. Sacrificial Cathodic Zinc Anodes
        for i, (ax, ay) in enumerate([(-dx * 0.7, -dy), (dx * 0.7, -dy), (-dx * 0.7, dy), (dx * 0.7, dy)]):
            solids.append({
                "name": f"zinc_anode_block_{i+1}",
                "type": "box",
                "dimensions": [140.0, 60.0, 70.0],
                "position": [ax, ay, 25.0 + ts + 35.0],
                "material": "US Mil-A-18001K Zinc",
                "color": "#E2E8F0",
                "description": f"Cathodic sacrificial zinc anode {i+1}"
            })

        return solids

    def generate_cad_elements(self) -> List[Dict[str, Any]]:
        return self.generate_3d_solids()
