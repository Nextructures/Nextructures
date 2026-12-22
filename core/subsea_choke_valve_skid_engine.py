"""
core/subsea_choke_valve_skid_engine.py

Subsea Production Manifold Multipath Choke Valve Skid Engine.
Compliant with API Spec 17D (Subsea Wellhead and Tree Equipment), API Spec 6A,
ISO 13628-4, and NORSOK U-001.
Tekla Component 1029.
"""

from dataclasses import dataclass, field
from enum import Enum
import math
from typing import Dict, Any, List, Tuple


class ChokeTrimType(Enum):
    NEEDLE_AND_SEAT = "Tungsten Carbide Needle & Seat (Fine Control)"
    CAGE_AND_PLUG = "Drilled Multi-Hole Radial Cage & Plug (Cavitation Resistant)"
    EXTERNAL_SLEEVE = "Multi-Orifice External Throttling Sleeve"


@dataclass
class SubseaChokeValveSkidParameters:
    choke_bore_dia_mm: float = 127.0           # 5" nominal bore diameter
    choke_body_od_mm: float = 380.0            # Forged body outer diameter
    design_pressure_mpa: float = 69.0          # 69.0 MPa (10,000 psi) ultra-high pressure rating
    skid_length_mm: float = 2800.0             # Structural skid length
    skid_width_mm: float = 2200.0              # Structural skid width
    skid_height_mm: float = 2400.0             # Overall height with ROV actuator bucket
    flange_class: str = "API 10K BX-155"       # High-pressure metal-to-metal seal flange
    rov_override_torque_knm: float = 2.5       # ROV class 4 torque tool bucket rating
    sand_detector_probe_dia_mm: float = 48.3   # Acoustic sand monitoring nozzle bore
    inlet_pipe_od_mm: float = 168.3            # 6" NB Schedule XXS inlet pipe
    outlet_pipe_od_mm: float = 219.1           # 8" NB heavy-wall outlet pipe
    trim_type: ChokeTrimType = ChokeTrimType.CAGE_AND_PLUG
    steel_grade: str = "AISI 4130 / Inconel 625 Clad"


@dataclass
class SubseaChokeValveSkidReport:
    choke_body_hoop_stress_mpa: float
    allowable_body_stress_mpa: float
    choke_body_stress_utilization: float
    flange_bolt_tensile_stress_mpa: float
    allowable_bolt_stress_mpa: float
    flange_bolt_utilization: float
    skid_frame_bending_stress_mpa: float
    allowable_frame_stress_mpa: float
    skid_frame_utilization: float
    sand_probe_nozzle_stress_mpa: float
    allowable_probe_stress_mpa: float
    sand_probe_utilization: float
    overall_utilization: float
    status: str
    governing_mode: str


class SubseaChokeValveSkidEngine:
    """
    Parametric engineering calculation and 3D solid element generator for
    Subsea Production Manifold Multipath Choke Valve Skid (Tekla 1029).
    """

    def __init__(self, params: SubseaChokeValveSkidParameters = None):
        self.params = params or SubseaChokeValveSkidParameters()

    def calculate(self) -> SubseaChokeValveSkidReport:
        p = self.params

        # Material properties (AISI 4130 / 75 ksi yield per API 6A/17D)
        fy = 517.0  # MPa
        allow_body_mpa = fy / 1.50  # 344.7 MPa allowable primary membrane stress

        # 1. Thick-Cylinder Lam\u00e9 Burst Hoop Stress (API 6A / ASME VIII Div 2)
        ri = p.choke_bore_dia_mm / 2.0
        ro = p.choke_body_od_mm / 2.0
        # Peak hoop stress at internal bore
        lame_factor = (ro ** 2 + ri ** 2) / max(1.0, (ro ** 2 - ri ** 2))
        sigma_body = p.design_pressure_mpa * lame_factor
        body_util = sigma_body / allow_body_mpa

        # 2. API 10K High-Pressure Flange Stud Bolt Tension
        # Hydrostatic end thrust F = P * pi * ri^2
        f_hyd_n = p.design_pressure_mpa * (math.pi * (ri ** 2))
        f_preload_n = f_hyd_n * 1.60  # Factor including BX gasket seating
        bolt_count = 12
        # 1-3/4" studs: stress area ~ 1190 mm^2
        a_bolt_mm2 = 1190.0
        sigma_bolt = (f_preload_n / bolt_count) / a_bolt_mm2
        allow_bolt_mpa = 550.0 / 1.50  # B7M / L7M alloy steel
        bolt_util = sigma_bolt / allow_bolt_mpa

        # 3. Skid Structural Frame Flexure under Operational & ROV Docking Loads
        span_m = p.skid_length_mm / 1000.0
        # Valve assembly mass ~ 4.5 t + ROV 10 kN push
        f_vert_kn = (4.5 * 9.81) + 10.0
        m_frame_knm = (f_vert_kn * span_m) / 4.0
        # Skid longitudinal beam HE 180 B: Wel ~ 294 cm3 = 294,000 mm3
        w_frame_mm3 = 294000.0
        sigma_frame = (m_frame_knm * 1e6) / w_frame_mm3
        allow_frame_mpa = 355.0 / 1.15
        frame_util = sigma_frame / allow_frame_mpa

        # 4. Acoustic Sand Detector Probe Branch Nozzle Stress
        rn_i = p.sand_detector_probe_dia_mm / 2.0
        rn_o = rn_i + 16.0  # 16 mm heavy nozzle wall
        lame_probe = (rn_o ** 2 + rn_i ** 2) / max(1.0, (rn_o ** 2 - rn_i ** 2))
        sigma_probe = p.design_pressure_mpa * lame_probe
        probe_util = sigma_probe / allow_body_mpa

        modes = [
            ("API 10K Flange Stud Bolt Preload", bolt_util),
            ("Choke Forged Body Lam\u00e9 Burst Stress", body_util),
            ("Acoustic Sand Detector Nozzle Hoop Stress", probe_util),
            ("Skid Base Frame Bending Stress", frame_util),
        ]
        modes.sort(key=lambda x: x[1], reverse=True)
        gov_mode, gov_util = modes[0]
        status = "PASS" if gov_util <= 1.0 else "FAIL"

        return SubseaChokeValveSkidReport(
            choke_body_hoop_stress_mpa=round(sigma_body, 1),
            allowable_body_stress_mpa=round(allow_body_mpa, 1),
            choke_body_stress_utilization=round(body_util, 3),
            flange_bolt_tensile_stress_mpa=round(sigma_bolt, 1),
            allowable_bolt_stress_mpa=round(allow_bolt_mpa, 1),
            flange_bolt_utilization=round(bolt_util, 3),
            skid_frame_bending_stress_mpa=round(sigma_frame, 1),
            allowable_frame_stress_mpa=round(allow_frame_mpa, 1),
            skid_frame_utilization=round(frame_util, 3),
            sand_probe_nozzle_stress_mpa=round(sigma_probe, 1),
            allowable_probe_stress_mpa=round(allow_body_mpa, 1),
            sand_probe_utilization=round(probe_util, 3),
            overall_utilization=round(gov_util, 3),
            status=status,
            governing_mode=gov_mode
        )

    def generate_3d_solids(self) -> List[Dict[str, Any]]:
        p = self.params
        solids = []

        sl_len = p.skid_length_mm
        sl_w = p.skid_width_mm
        sl_h = p.skid_height_mm
        body_r = p.choke_body_od_mm / 2.0
        z_valve = 750.0

        # 1. Structural Skid Base Frame - Left Longitudinal Beam (HE 180 B)
        solids.append({
            "name": "skid_base_beam_left",
            "type": "box",
            "dimensions": [180.0, sl_len, 180.0],
            "position": [-sl_w / 2.0 + 90.0, 0.0, 90.0],
            "material": "S355ML Structural Beam",
            "color": "#1e293b",
            "description": "Left skid base longitudinal structural member HE 180 B"
        })

        # 2. Structural Skid Base Frame - Right Longitudinal Beam (HE 180 B)
        solids.append({
            "name": "skid_base_beam_right",
            "type": "box",
            "dimensions": [180.0, sl_len, 180.0],
            "position": [sl_w / 2.0 - 90.0, 0.0, 90.0],
            "material": "S355ML Structural Beam",
            "color": "#1e293b",
            "description": "Right skid base longitudinal structural member HE 180 B"
        })

        # 3. Skid Base Frame - Central Equipment Support Saddle Girder
        solids.append({
            "name": "equipment_support_saddle_girder",
            "type": "box",
            "dimensions": [sl_w - 360.0, 320.0, 200.0],
            "position": [0.0, 0.0, 280.0],
            "material": "S355ML Heavy Saddle",
            "color": "#334155",
            "description": "Heavy transverse equipment saddle foundation supporting choke body"
        })

        # 4-7. Four Corner Tubular Lift & Protection Stanchions
        col_w = 114.3
        col_h = sl_h
        for i in range(4):
            sx = -sl_w / 2.0 + 90.0 if i in (0, 1) else sl_w / 2.0 - 90.0
            sy = -sl_len / 2.0 + 90.0 if i in (1, 2) else sl_len / 2.0 - 90.0
            solids.append({
                "name": f"corner_lift_stanchion_{i+1}",
                "type": "cylinder",
                "radius": col_w / 2.0,
                "height": col_h,
                "position": [sx, sy, col_h / 2.0],
                "rotation": [0.0, 0.0, 0.0],
                "material": "CHS 114.3x8.8 Column",
                "color": "#475569",
                "description": f"Corner protective tubular stanchion {i+1} with upper lifting trunnion pad"
            })

        # 8. Forged Choke Valve Main Body Block
        solids.append({
            "name": "forged_choke_valve_body",
            "type": "box",
            "dimensions": [460.0, 460.0, 520.0],
            "position": [0.0, 0.0, z_valve],
            "material": p.steel_grade,
            "color": "#0284c7",  # Deep marine blue
            "description": f"Forged high-pressure choke valve body ({p.design_pressure_mpa:.0f} MPa rating)"
        })

        # 9. API 10K Inlet Hub Flange & Spool Pipe
        solids.append({
            "name": "api_10k_inlet_flange_spool",
            "type": "cylinder",
            "radius": p.inlet_pipe_od_mm / 2.0 + 40.0,
            "height": 380.0,
            "position": [-380.0, 0.0, z_valve],
            "rotation": [0.0, 90.0, 0.0],
            "material": "AISI 4130 / API 10K BX Flange",
            "color": "#64748b",
            "description": f"Inlet API 10K BX hub flange (\u00d8{p.inlet_pipe_od_mm:.1f} mm)"
        })

        # 10. API 10K Outlet Hub Flange & Spool Pipe
        solids.append({
            "name": "api_10k_outlet_flange_spool",
            "type": "cylinder",
            "radius": p.outlet_pipe_od_mm / 2.0 + 40.0,
            "height": 420.0,
            "position": [0.0, 380.0, z_valve],
            "rotation": [90.0, 0.0, 0.0],
            "material": "AISI 4130 / API 10K BX Flange",
            "color": "#64748b",
            "description": f"Outlet API 10K BX hub flange (\u00d8{p.outlet_pipe_od_mm:.1f} mm)"
        })

        # 11. Top ROV Hydraulic Actuator Override Bucket
        bucket_h = 420.0
        bucket_z = z_valve + 260.0 + bucket_h / 2.0
        solids.append({
            "name": "rov_actuator_override_bucket",
            "type": "cylinder",
            "radius": 140.0,
            "height": bucket_h,
            "position": [0.0, 0.0, bucket_z],
            "rotation": [0.0, 0.0, 0.0],
            "material": "Super Duplex UNS S32750 Actuator Hub",
            "color": "#eab308",  # Amber/Yellow ROV intervention interface
            "description": f"ROV Class 4 mechanical override torque tool docking bucket ({p.rov_override_torque_knm:.1f} kNm)"
        })

        # 12. Acoustic Sand Detector Monitoring Probe Nozzle Spool
        solids.append({
            "name": "acoustic_sand_detector_probe",
            "type": "cylinder",
            "radius": p.sand_detector_probe_dia_mm / 2.0 + 15.0,
            "height": 240.0,
            "position": [0.0, 220.0, z_valve + 180.0],
            "rotation": [0.0, 0.0, 0.0],
            "material": "Inconel 625 Acoustic Sensor Well",
            "color": "#f97316",  # High-visibility orange sensor probe
            "description": f"Intrusive acoustic sand erosion monitoring sensor probe (\u00d8{p.sand_detector_probe_dia_mm:.1f} mm)"
        })

        # 13. Front ROV Tubular Grab Docking Rail
        solids.append({
            "name": "rov_docking_grab_rail",
            "type": "box",
            "dimensions": [sl_w * 0.70, 48.0, 48.0],
            "position": [0.0, -sl_len / 2.0 + 80.0, z_valve],
            "material": "316L Stainless Tubular Rail",
            "color": "#cbd5e1",
            "description": "Front ROV manipulator claw docking grab rail"
        })

        # 14. Sacrificial Zinc Anode Grounding Block
        solids.append({
            "name": "sacrificial_zinc_anode_block",
            "type": "box",
            "dimensions": [160.0, 80.0, 90.0],
            "position": [sl_w / 2.0 - 180.0, 0.0, 180.0],
            "material": "High-Purity Zinc MIL-A-18001K",
            "color": "#94a3b8",
            "description": "Cathodic protection sacrificial zinc anode ground block"
        })

        return solids

    def generate_cad_elements(self) -> List[Dict[str, Any]]:
        return self.generate_3d_solids()
