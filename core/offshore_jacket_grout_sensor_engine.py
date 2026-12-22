"""
core/offshore_jacket_grout_sensor_engine.py

Offshore Jacket Grout Monitoring Sensor Bracket & Infill Tubing Clamp Engine.
Compliant with DNV-ST-0126 (Support Structures for Offshore Wind Turbines), ISO 19902,
NORSOK M-001, and DNV-OS-C101.
Tekla Macro S23.
"""

from dataclasses import dataclass, field
from enum import Enum
import math
from typing import Dict, Any, List, Tuple


class GroutSensorTechnology(Enum):
    ACOUSTIC_DENSITY_ARRAY = "Ultrasonic Acoustic Transmission Array"
    ELECTRICAL_CONDUCTIVITY_GRID = "Dual Conductivity Electrode Sensor"
    RADIOMETRIC_GAMMA_DENSITY = "Gamma Radiometric Infill Sensor"


@dataclass
class OffshoreJacketGroutSensorParameters:
    pile_sleeve_od_mm: float = 3200.0          # Foundation pile sleeve OD (3.2 m)
    pile_sleeve_thk_mm: float = 50.0           # Heavy plate sleeve thickness
    grout_infill_pipe_od_mm: float = 114.3     # 4" NB heavy-wall primary grout line
    backup_infill_pipe_od_mm: float = 88.9     # 3" NB backup grout line
    bracket_standoff_mm: float = 280.0         # Standoff clearance from pile sleeve hull
    bracket_height_mm: float = 1200.0          # Total bracket vertical span
    sensor_housing_dia_mm: float = 180.0       # Subsea sensor transducer canister diameter
    sensor_count: int = 3                      # Triplicated sensor array at discrete elevations
    grouting_pressure_mpa: float = 4.5         # 4.5 MPa (45 bar) slurry pumping pressure
    wave_slam_force_kn: float = 18.0           # Extreme hydrodynamic wave slamming load
    clamp_bolt_dia_mm: float = 24.0            # M24 Super Duplex clamping studs
    sensor_type: GroutSensorTechnology = GroutSensorTechnology.ACOUSTIC_DENSITY_ARRAY
    steel_grade: str = "S355ML"


@dataclass
class OffshoreJacketGroutSensorReport:
    bracket_bending_stress_mpa: float
    allowable_bracket_stress_mpa: float
    bracket_flexure_utilization: float
    bracket_weld_stress_mpa: float
    allowable_weld_stress_mpa: float
    bracket_weld_utilization: float
    grout_pipe_hoop_stress_mpa: float
    allowable_pipe_stress_mpa: float
    grout_pipe_utilization: float
    clamp_bolt_tensile_stress_mpa: float
    allowable_bolt_stress_mpa: float
    clamp_bolt_utilization: float
    overall_utilization: float
    status: str
    governing_mode: str


class OffshoreJacketGroutSensorEngine:
    """
    Parametric calculation and 3D solid element generator for
    Offshore Jacket Grout Monitoring Sensor Bracket & Infill Tubing Clamp (Tekla S23).
    """

    def __init__(self, params: OffshoreJacketGroutSensorParameters = None):
        self.params = params or OffshoreJacketGroutSensorParameters()

    def calculate(self) -> OffshoreJacketGroutSensorReport:
        p = self.params

        # Material strengths (S355ML)
        fy = 355.0  # MPa
        gamma_m0 = 1.05
        f_yd = fy / gamma_m0  # 338.1 MPa
        f_vwd = fy / (math.sqrt(3.0) * 0.9 * 1.25)  # 182.2 MPa

        # 1. Bracket Arm Cantilever Bending under Hydrodynamic Wave Slamming Force
        f_slam_n = p.wave_slam_force_kn * 1000.0
        m_arm_nmm = f_slam_n * p.bracket_standoff_mm
        # Twin cantilever bracket arms: 2x (PL 20 x 120 mm), Wel = 2 * (b * h^2 / 6)
        w_arms_mm3 = 2.0 * (20.0 * (120.0 ** 2) / 6.0)  # 96,000 mm^3
        sigma_arm = m_arm_nmm / w_arms_mm3
        arm_util = sigma_arm / f_yd

        # 2. Bracket Baseplate Attachment Fillet Weld Shear & Bending
        # 6mm fillet weld throat, 2x 400mm vertical weld runs:
        a_weld_mm2 = 2.0 * (6.0 * 400.0)  # 4800 mm^2
        w_weld_mm3 = 2.0 * (6.0 * (400.0 ** 2) / 6.0)  # 320,000 mm^3
        tau_weld = f_slam_n / a_weld_mm2
        sigma_weld_b = m_arm_nmm / w_weld_mm3
        sigma_weld_comb = math.sqrt(sigma_weld_b ** 2 + 3.0 * (tau_weld ** 2))
        weld_util = sigma_weld_comb / f_vwd

        # 3. Grout Infill Primary Pipe Slurry Pumping Hoop Stress
        # 4" NB pipe: OD = 114.3 mm, heavy wall thk ~ 8.6 mm
        t_pipe_mm = 8.6
        dm_pipe_mm = p.grout_infill_pipe_od_mm - t_pipe_mm
        sigma_pipe_hoop = (p.grouting_pressure_mpa * dm_pipe_mm) / (2.0 * t_pipe_mm)
        pipe_util = sigma_pipe_hoop / f_yd

        # 4. Clamping U-Bolt / Stud Dynamic Tensile Stress
        # Clamping studs resist lateral wave force + pumping vibration
        f_bolt_n = f_slam_n / 2.0
        # M24 tensile stress area ~ 353 mm^2
        a_bolt_mm2 = (math.pi * (p.clamp_bolt_dia_mm ** 2) / 4.0) * 0.78
        sigma_bolt = f_bolt_n / a_bolt_mm2
        allow_bolt_mpa = 450.0  # Grade 10.9 / Super Duplex
        bolt_util = sigma_bolt / allow_bolt_mpa

        modes = [
            ("Bracket Arm Wave Slam Bending", arm_util),
            ("Bracket Baseplate Fillet Weld", weld_util),
            ("Grout Infill Line Pumping Pressure", pipe_util),
            ("Clamp Stud Dynamic Tension", bolt_util),
        ]
        modes.sort(key=lambda x: x[1], reverse=True)
        gov_mode, gov_util = modes[0]
        status = "PASS" if gov_util <= 1.0 else "FAIL"

        return OffshoreJacketGroutSensorReport(
            bracket_bending_stress_mpa=round(sigma_arm, 1),
            allowable_bracket_stress_mpa=round(f_yd, 1),
            bracket_flexure_utilization=round(arm_util, 3),
            bracket_weld_stress_mpa=round(sigma_weld_comb, 1),
            allowable_weld_stress_mpa=round(f_vwd, 1),
            bracket_weld_utilization=round(weld_util, 3),
            grout_pipe_hoop_stress_mpa=round(sigma_pipe_hoop, 1),
            allowable_pipe_stress_mpa=round(f_yd, 1),
            grout_pipe_utilization=round(pipe_util, 3),
            clamp_bolt_tensile_stress_mpa=round(sigma_bolt, 1),
            allowable_bolt_stress_mpa=round(allow_bolt_mpa, 1),
            clamp_bolt_utilization=round(bolt_util, 3),
            overall_utilization=round(gov_util, 3),
            status=status,
            governing_mode=gov_mode
        )

    def generate_3d_solids(self) -> List[Dict[str, Any]]:
        p = self.params
        solids = []

        sleeve_r = p.pile_sleeve_od_mm / 2.0
        bh = p.bracket_height_mm
        so = p.bracket_standoff_mm

        # 1. Curved Pile Sleeve Leg Outer Wall Segment
        solids.append({
            "name": "pile_sleeve_hull_segment",
            "type": "box",
            "dimensions": [800.0, p.pile_sleeve_thk_mm, bh + 300.0],
            "position": [0.0, sleeve_r, (bh + 300.0) / 2.0],
            "material": "S355ML Pile Sleeve Plate",
            "color": "#334155",
            "description": f"Jacket pile sleeve leg outer hull plate (\u00d8{p.pile_sleeve_od_mm:.0f} mm)"
        })

        # 2. Bracket Mounting Backing Baseplate
        solids.append({
            "name": "bracket_mounting_baseplate",
            "type": "box",
            "dimensions": [320.0, 25.0, bh],
            "position": [0.0, sleeve_r - 12.5, bh / 2.0],
            "material": p.steel_grade,
            "color": "#475569",
            "description": f"Heavy mounting baseplate welded to jacket leg ({320:.0f}x25x{bh:.0f} mm)"
        })

        # 3. Upper Cantilever Support Bracket Arm
        solids.append({
            "name": "upper_cantilever_bracket_arm",
            "type": "box",
            "dimensions": [120.0, so, 20.0],
            "position": [0.0, sleeve_r - 25.0 - so / 2.0, bh * 0.85],
            "material": p.steel_grade,
            "color": "#64748b",
            "description": "Upper cantilever standoff bracket arm (PL 20x120 mm)"
        })

        # 4. Lower Cantilever Support Bracket Arm
        solids.append({
            "name": "lower_cantilever_bracket_arm",
            "type": "box",
            "dimensions": [120.0, so, 20.0],
            "position": [0.0, sleeve_r - 25.0 - so / 2.0, bh * 0.15],
            "material": p.steel_grade,
            "color": "#64748b",
            "description": "Lower cantilever standoff bracket arm (PL 20x120 mm)"
        })

        # 5. Intermediate Stiffener Gusset Rib Plate
        solids.append({
            "name": "bracket_stiffener_gusset_rib",
            "type": "box",
            "dimensions": [16.0, so * 0.75, bh * 0.60],
            "position": [0.0, sleeve_r - 25.0 - so * 0.375, bh / 2.0],
            "material": p.steel_grade,
            "color": "#475569",
            "description": "Central longitudinal stiffening gusset resisting out-of-plane wave drag"
        })

        # 6. Primary 4" NB Heavy-Wall Grout Infill Riser Pipe
        pipe_y = sleeve_r - 25.0 - so
        solids.append({
            "name": "primary_grout_infill_pipe",
            "type": "cylinder",
            "radius": p.grout_infill_pipe_od_mm / 2.0,
            "height": bh + 400.0,
            "position": [-75.0, pipe_y, (bh + 400.0) / 2.0],
            "rotation": [0.0, 0.0, 0.0],
            "material": "Super Duplex UNS S32750 Grout Pipe",
            "color": "#0284c7",  # Marine blue slurry pipe
            "description": f"Primary 4\" NB grout slurry pumping riser pipe (OD {p.grout_infill_pipe_od_mm:.1f} mm)"
        })

        # 7. Backup 3" NB Secondary Grout Infill Riser Pipe
        solids.append({
            "name": "backup_grout_infill_pipe",
            "type": "cylinder",
            "radius": p.backup_infill_pipe_od_mm / 2.0,
            "height": bh + 400.0,
            "position": [75.0, pipe_y, (bh + 400.0) / 2.0],
            "rotation": [0.0, 0.0, 0.0],
            "material": "Super Duplex UNS S32750 Grout Pipe",
            "color": "#0369a1",
            "description": f"Backup 3\" NB emergency redundant grout riser pipe (OD {p.backup_infill_pipe_od_mm:.1f} mm)"
        })

        # 8-9. Split Saddle Clamps with Fasteners
        solids.append({
            "name": "primary_pipe_saddle_clamp",
            "type": "box",
            "dimensions": [p.grout_infill_pipe_od_mm + 40.0, 24.0, 80.0],
            "position": [-75.0, pipe_y - p.grout_infill_pipe_od_mm / 2.0 - 12.0, bh / 2.0],
            "material": "AISI 316L Clamp Saddle",
            "color": "#94a3b8",
            "description": "Split saddle clamping collar with neoprene isolating liner"
        })
        solids.append({
            "name": "backup_pipe_saddle_clamp",
            "type": "box",
            "dimensions": [p.backup_infill_pipe_od_mm + 40.0, 24.0, 80.0],
            "position": [75.0, pipe_y - p.backup_infill_pipe_od_mm / 2.0 - 12.0, bh / 2.0],
            "material": "AISI 316L Clamp Saddle",
            "color": "#94a3b8",
            "description": "Backup split saddle clamping collar with neoprene isolating liner"
        })

        # 10-12. Triplicated Subsea Grout Infill Sensor Canister Housings
        z_sensors = [bh * 0.25, bh * 0.50, bh * 0.75]
        for idx, sz in enumerate(z_sensors):
            solids.append({
                "name": f"grout_monitoring_sensor_canister_{idx+1}",
                "type": "cylinder",
                "radius": p.sensor_housing_dia_mm / 2.0,
                "height": 130.0,
                "position": [0.0, sleeve_r - 25.0 - 65.0, sz],
                "rotation": [90.0, 0.0, 0.0],
                "material": "Forged Super Duplex Sensor Body",
                "color": "#eab308",  # Amber/Yellow sensor transducer
                "description": f"Subsea grout density transducer {idx+1} ({p.sensor_type.value})"
            })

        # 13. Perforated Protective Shroud Box
        solids.append({
            "name": "sensor_protective_shroud_box",
            "type": "box",
            "dimensions": [260.0, 160.0, bh * 0.70],
            "position": [0.0, sleeve_r - 25.0 - 80.0, bh / 2.0],
            "material": "Perforated 316L Marine Screen",
            "color": "#cbd5e1",
            "description": "Perforated stainless steel shroud shielding sensors from dropped objects"
        })

        # 14. Sacrificial Zinc Anode Block
        solids.append({
            "name": "sacrificial_zinc_anode_block",
            "type": "box",
            "dimensions": [140.0, 70.0, 90.0],
            "position": [180.0, sleeve_r - 25.0 - 35.0, bh * 0.90],
            "material": "High-Purity Zinc MIL-A-18001K",
            "color": "#94a3b8",
            "description": "Sacrificial zinc cathodic protection anode block"
        })

        return solids

    def generate_cad_elements(self) -> List[Dict[str, Any]]:
        return self.generate_3d_solids()
