"""
core/subsea_pig_receiver_skid_engine.py

Design and 3D parametric modeling engine for Subsea Pipeline Pig Trap
Receiver Skid & Dual Y-Piece Manifold (Tekla Component 1061).
Compliant with API 17D, DNV-ST-F101, ASME B31.8, ISO 13628-15, and DNV-RP-B401.
"""

import math
from dataclasses import dataclass
from enum import Enum
from typing import List, Dict, Any, Tuple, Optional


class PigTrapReceiverPattern(str, Enum):
    HORIZONTAL_DUAL_Y_BYPASS = "HORIZONTAL_DUAL_Y_BYPASS"       # Horizontal barrel with dual Y-piece flow divergence
    VERTICAL_COMPACT_SUBSEA = "VERTICAL_COMPACT_SUBSEA"         # Vertical orientation for minimal seabed footprint
    RETRIEVABLE_CASSETTE_TRAP = "RETRIEVABLE_CASSETTE_TRAP"     # Modular retrievable barrel cartridge package


@dataclass
class SubseaPigReceiverSkidParameters:
    """Design parameters for Subsea Pipeline Pig Trap Receiver Skid (Component 1061)."""
    receiver_pattern: PigTrapReceiverPattern = PigTrapReceiverPattern.HORIZONTAL_DUAL_Y_BYPASS
    steel_grade: str = "API 5L X65 / S450 (fy=450 MPa)"
    steel_yield_mpa: float = 450.0
    forging_grade: str = "Forged ASTM A694 F65 (fy=450 MPa)"
    forging_yield_mpa: float = 450.0

    # Oversize Receiver Barrel & Reducer
    barrel_od_mm: float = 762.0                         # 30-inch oversize receiver barrel OD (mm)
    barrel_wt_mm: float = 32.0                          # Barrel wall thickness (mm)
    barrel_length_mm: float = 4500.0                    # Receiver barrel chamber length (mm)
    nominal_pipe_od_mm: float = 609.6                   # 24-inch mainline nominal OD (mm)
    nominal_pipe_wt_mm: float = 25.4                    # Mainline nominal wall thickness (mm)
    reducer_length_mm: float = 900.0                    # Forged concentric transition reducer length (mm)
    design_pressure_mpa: float = 25.0                   # Internal pipeline design pressure (MPa / 250 bar)
    design_temp_c: float = 75.0                         # Flowline operating temperature (\u00b0C)
    design_factor: float = 0.72                         # DNV-ST-F101 hoop stress design factor

    # Dual Y-Piece Manifold & Kicker Line
    y_branch_od_mm: float = 406.4                       # 16-inch takeoff branch OD (mm)
    y_branch_wt_mm: float = 22.0                        # Takeoff branch wall thickness (mm)
    kicker_line_od_mm: float = 219.1                    # 8-inch kicker line bypass spool OD (mm)
    kicker_line_wt_mm: float = 16.0                     # Kicker line wall thickness (mm)
    valve_actuator_torque_knm: float = 30.0             # ROV kicker valve actuator torque (kNm)

    # Mudmat Foundation & Penetration Skirts
    skid_length_mm: float = 8400.0                      # Mudmat foundation length along pipeline axis (mm)
    skid_width_mm: float = 4800.0                       # Mudmat foundation width transverse to pipeline (mm)
    skid_height_mm: float = 2600.0                      # Overall crash cage height (mm)
    base_plate_thk_mm: float = 20.0                     # Mudmat base steel plate thickness (mm)
    skirt_depth_mm: float = 500.0                       # Seabed clay penetration skirt depth (mm)
    skirt_thk_mm: float = 14.0                          # Skirt steel plate thickness (mm)
    soil_undrained_shear_kpa: float = 28.0              # Soft marine clay shear strength su (kPa)

    # Operational & Subsea Metocean Loads
    thermal_expansion_thrust_kn: float = 550.0          # Thermal expansion axial pipe drag thrust (kN)
    submerged_weight_kn: float = 340.0                  # Total submerged deadweight of receiver skid (kN)
    rov_impact_force_kn: float = 60.0                   # Accidental ROV berthing/impact force (kN)

    # Cathodic Protection (DNV-RP-B401)
    anode_count: int = 14                               # Number of sacrificial galvanic zinc/aluminum anodes
    anode_mass_kg: float = 160.0                        # Mass of individual anode ingot (kg)
    design_life_years: float = 30.0                     # Operating design life (years)


@dataclass
class SubseaPigReceiverSkidReport:
    """Calculated engineering checks and capacity ratios for Component 1061."""
    barrel_hoop_stress_mpa: float
    allowable_hoop_mpa: float
    barrel_hoop_utilization: float

    nominal_pipe_hoop_stress_mpa: float
    nominal_pipe_utilization: float

    y_piece_stress_mpa: float
    allowable_y_piece_mpa: float
    y_piece_utilization: float

    mudmat_sliding_resistance_kn: float
    sliding_utilization: float

    mudmat_bearing_pressure_kpa: float
    allowable_bearing_kpa: float
    bearing_utilization: float

    crash_frame_stress_mpa: float
    allowable_crash_frame_mpa: float
    crash_frame_utilization: float

    anode_required_mass_kg: float
    anode_provided_mass_kg: float
    anode_utilization: float

    overall_utilization: float
    status: str
    governing_mode: str


class SubseaPigReceiverSkidEngine:
    """Parametric engineering analysis and 3D modeling engine for Subsea Pig Receiver Skid (1061)."""

    def __init__(self, params: Optional[SubseaPigReceiverSkidParameters] = None):
        self.params = params or SubseaPigReceiverSkidParameters()

    def calculate(self) -> SubseaPigReceiverSkidReport:
        p = self.params

        # 1. Receiver Barrel Hoop Stress (Barlow / DNV-ST-F101)
        # sigma_h = P * (D_o - t) / (2 * t)
        mean_d_barrel = p.barrel_od_mm - p.barrel_wt_mm
        barrel_hoop_stress = (p.design_pressure_mpa * mean_d_barrel) / (2.0 * max(1.0, p.barrel_wt_mm))
        allowable_hoop = p.steel_yield_mpa * p.design_factor
        barrel_hoop_util = barrel_hoop_stress / max(1.0, allowable_hoop)

        # 2. Nominal Pipe Hoop Stress
        mean_d_nom = p.nominal_pipe_od_mm - p.nominal_pipe_wt_mm
        nom_hoop_stress = (p.design_pressure_mpa * mean_d_nom) / (2.0 * max(1.0, p.nominal_pipe_wt_mm))
        nom_hoop_util = nom_hoop_stress / max(1.0, allowable_hoop)

        # 3. Forged Y-Piece Stress with Crotch Stress Concentration
        y_mean_d = p.y_branch_od_mm - p.y_branch_wt_mm
        nom_y_stress = (p.design_pressure_mpa * y_mean_d) / (2.0 * max(1.0, p.y_branch_wt_mm))
        y_crotch_scf = 1.35
        y_piece_stress = nom_y_stress * y_crotch_scf
        allowable_y = p.forging_yield_mpa * 0.90
        y_piece_util = y_piece_stress / max(1.0, allowable_y)

        # 4. Mudmat Foundation Geotechnical Sliding Resistance (Skirts in Soft Clay)
        # H_slide = W' * tan(delta) + A_base * s_u * alpha_skirt
        base_area_m2 = (p.skid_length_mm * p.skid_width_mm) / 1.0e6
        tan_delta = math.tan(math.radians(22.0))
        friction_cap_kn = p.submerged_weight_kn * tan_delta
        skirt_adhesion_factor = 0.65
        skirt_tip_shear_kn = base_area_m2 * p.soil_undrained_shear_kpa * skirt_adhesion_factor
        mudmat_sliding_cap_kn = friction_cap_kn + skirt_tip_shear_kn
        sliding_util = p.thermal_expansion_thrust_kn / max(1.0, mudmat_sliding_cap_kn)

        # 5. Mudmat Soil Bearing Capacity (Soft Seabed Clay)
        # q_ult = 5.14 * s_u * (1 + 0.2*B/L) * (1 + 0.2*D/B)
        b_m = min(p.skid_width_mm, p.skid_length_mm) / 1000.0
        l_m = max(p.skid_width_mm, p.skid_length_mm) / 1000.0
        shape_factor = 1.0 + 0.2 * (b_m / max(0.1, l_m))
        depth_factor = 1.0 + 0.2 * ((p.skirt_depth_mm / 1000.0) / max(0.1, b_m))
        q_ult_kpa = 5.14 * p.soil_undrained_shear_kpa * shape_factor * depth_factor
        fos_bearing = 2.50
        allowable_bearing_kpa = q_ult_kpa / fos_bearing
        applied_bearing_kpa = p.submerged_weight_kn / max(0.1, base_area_m2)
        bearing_util = applied_bearing_kpa / max(1.0, allowable_bearing_kpa)

        # 6. Crash Frame Structural Impact Resistance (Accidental ROV Berthing)
        # M_impact = F_rov * (H_cage / 2), Section Modulus W = pi/4 * d^2 * t
        chord_od = 219.1
        chord_wt = 12.7
        w_chord_mm3 = (math.pi / 4.0) * (chord_od ** 2) * chord_wt
        m_impact_nmm = p.rov_impact_force_kn * 1000.0 * (p.skid_height_mm * 0.45)
        crash_stress_mpa = (m_impact_nmm / 4.0) / max(1.0, w_chord_mm3)  # Distributed on 4 corner posts
        allowable_crash_mpa = p.steel_yield_mpa * 0.85
        crash_util = crash_stress_mpa / max(1.0, allowable_crash_mpa)

        # 7. Cathodic Protection (DNV-RP-B401)
        exposed_area_m2 = base_area_m2 * 2.8 + (math.pi * (p.barrel_od_mm / 1000.0) * (p.barrel_length_mm / 1000.0))
        mean_current_density_a_m2 = 0.080
        total_current_demand_a = exposed_area_m2 * mean_current_density_a_m2
        anode_capacity_ah_kg = 2000.0
        util_factor = 0.80
        required_anode_mass_kg = (total_current_demand_a * 8760.0 * p.design_life_years) / (anode_capacity_ah_kg * util_factor)
        provided_anode_mass_kg = float(p.anode_count * p.anode_mass_kg)
        anode_util = required_anode_mass_kg / max(1.0, provided_anode_mass_kg)

        utils = {
            "Barrel Hoop Stress": barrel_hoop_util,
            "Nominal Pipe Hoop Stress": nom_hoop_util,
            "Forged Y-Piece Crotch Stress": y_piece_util,
            "Mudmat Foundation Sliding": sliding_util,
            "Mudmat Soil Bearing": bearing_util,
            "Crash Frame Impact": crash_util,
            "Cathodic Anode Capacity": anode_util,
        }
        governing_mode = max(utils, key=utils.get)
        max_util = utils[governing_mode]
        status = "PASS" if max_util <= 1.0 else "FAIL"

        return SubseaPigReceiverSkidReport(
            barrel_hoop_stress_mpa=barrel_hoop_stress,
            allowable_hoop_mpa=allowable_hoop,
            barrel_hoop_utilization=barrel_hoop_util,
            nominal_pipe_hoop_stress_mpa=nom_hoop_stress,
            nominal_pipe_utilization=nom_hoop_util,
            y_piece_stress_mpa=y_piece_stress,
            allowable_y_piece_mpa=allowable_y,
            y_piece_utilization=y_piece_util,
            mudmat_sliding_resistance_kn=mudmat_sliding_cap_kn,
            sliding_utilization=sliding_util,
            mudmat_bearing_pressure_kpa=applied_bearing_kpa,
            allowable_bearing_kpa=allowable_bearing_kpa,
            bearing_utilization=bearing_util,
            crash_frame_stress_mpa=crash_stress_mpa,
            allowable_crash_frame_mpa=allowable_crash_mpa,
            crash_frame_utilization=crash_util,
            anode_required_mass_kg=required_anode_mass_kg,
            anode_provided_mass_kg=provided_anode_mass_kg,
            anode_utilization=anode_util,
            overall_utilization=max_util,
            status=status,
            governing_mode=governing_mode,
        )

    def generate_cad_elements(self, origin: Tuple[float, float, float] = (0.0, 0.0, 0.0),
                              params: Optional[SubseaPigReceiverSkidParameters] = None) -> List[Dict[str, Any]]:
        """Generates >= 10 solid 3D parametric CAD elements for Subsea Pig Receiver Skid (Component 1061)."""
        p = params or self.params
        ox, oy, oz = origin
        elements = []

        # 1. Mudmat Stiffened Base Plate Frame
        elements.append({
            "type": "MUDMAT_BASE_FRAME",
            "name": f"Mudmat Base Frame {p.skid_length_mm/1000:.1f}mx{p.skid_width_mm/1000:.1f}m (t={p.base_plate_thk_mm:.0f}mm)",
            "material": p.steel_grade,
            "dimensions": {
                "length_mm": p.skid_length_mm,
                "width_mm": p.skid_width_mm,
                "thk_mm": p.base_plate_thk_mm,
            },
            "position": (ox, oy, oz),
            "color": "#1e3a8a",
        })

        # 2. Seabed Penetration Clay Skirts
        elements.append({
            "type": "SEABED_PENETRATION_SKIRTS",
            "name": f"Perimeter & Cross Skirts D={p.skirt_depth_mm:.0f}mm (t={p.skirt_thk_mm:.0f}mm)",
            "material": p.steel_grade,
            "dimensions": {
                "depth_mm": p.skirt_depth_mm,
                "thk_mm": p.skirt_thk_mm,
                "perimeter_m": 2.0 * (p.skid_length_mm + p.skid_width_mm) / 1000.0,
            },
            "position": (ox, oy, oz - p.skirt_depth_mm),
            "color": "#0f172a",
        })

        # 3. Oversize Receiver Barrel Chamber
        barrel_z = oz + 1100.0
        elements.append({
            "type": "OVERSIZE_RECEIVER_BARREL",
            "name": f"Receiver Barrel Chamber \u00d8{p.barrel_od_mm:.1f}x{p.barrel_wt_mm:.1f}mm L={p.barrel_length_mm:.0f}mm",
            "material": p.steel_grade,
            "dimensions": {
                "od_mm": p.barrel_od_mm,
                "wt_mm": p.barrel_wt_mm,
                "length_mm": p.barrel_length_mm,
            },
            "position": (ox, oy, barrel_z),
            "color": "#0284c7",
        })

        # 4. Concentric Reducer Transition Cone
        elements.append({
            "type": "REDUCER_TRANSITION_CONE",
            "name": f"Forged Concentric Reducer \u00d8{p.barrel_od_mm:.0f} to \u00d8{p.nominal_pipe_od_mm:.0f}mm",
            "material": p.forging_grade,
            "dimensions": {
                "large_od_mm": p.barrel_od_mm,
                "small_od_mm": p.nominal_pipe_od_mm,
                "length_mm": p.reducer_length_mm,
            },
            "position": (ox - p.barrel_length_mm * 0.5 - p.reducer_length_mm * 0.5, oy, barrel_z),
            "color": "#38bdf8",
        })

        # 5. Quick-Opening Pressure Door Closure & Clamp Hub
        elements.append({
            "type": "QUICK_OPENING_PRESSURE_DOOR",
            "name": f"Subsea Bandlock Quick Closure Door \u00d8{p.barrel_od_mm:.0f}mm (250 bar)",
            "material": p.forging_grade,
            "dimensions": {
                "door_dia_mm": p.barrel_od_mm + 150.0,
                "clamp_thk_mm": 120.0,
                "design_pressure_mpa": p.design_pressure_mpa,
            },
            "position": (ox + p.barrel_length_mm * 0.5 + 80.0, oy, barrel_z),
            "color": "#f59e0b",
        })

        # 6. Forged Symmetrical Dual Y-Piece Manifold
        elements.append({
            "type": "FORGED_DUAL_Y_PIECE_MANIFOLD",
            "name": f"Forged Symmetrical Dual Y-Piece Manifold \u00d8{p.y_branch_od_mm:.1f}mm",
            "material": p.forging_grade,
            "dimensions": {
                "branch_od_mm": p.y_branch_od_mm,
                "branch_wt_mm": p.y_branch_wt_mm,
                "crotch_angle_deg": 45.0,
            },
            "position": (ox - p.barrel_length_mm * 0.5 - p.reducer_length_mm - 600.0, oy, barrel_z),
            "color": "#d97706",
        })

        # 7. Kicker Line Bypass Loop & Isolation Valves
        elements.append({
            "type": "KICKER_BYPASS_LINE_SPOOL",
            "name": f"Kicker Line Bypass Spool \u00d8{p.kicker_line_od_mm:.1f}mm with Double Block Valves",
            "material": p.steel_grade,
            "dimensions": {
                "od_mm": p.kicker_line_od_mm,
                "wt_mm": p.kicker_line_wt_mm,
                "actuator_torque_knm": p.valve_actuator_torque_knm,
            },
            "position": (ox + 500.0, oy + 1200.0, barrel_z + 300.0),
            "color": "#10b981",
        })

        # 8. Pig Signaller Flanged Sensor Nozzles
        elements.append({
            "type": "PIG_SIGNALLER_SENSOR_NOZZLES",
            "name": "Intelligent Ultrasonic & Magnetic Pig Signaller Flanged Nozzles",
            "material": "Forged Duplex Stainless Steel 22Cr",
            "dimensions": {
                "nozzle_dia_mm": 168.3,
                "count": 2,
                "flange_class": "API 10K / ASME 1500#",
            },
            "position": (ox - 400.0, oy, barrel_z + p.barrel_od_mm * 0.5 + 100.0),
            "color": "#a855f7",
        })

        # 9. Articulated Thermal Expansion Saddle Sliders
        elements.append({
            "type": "THERMAL_EXPANSION_SADDLE_SLIDERS",
            "name": f"PTFE/Inconel Sliding Saddle Bearings ({p.thermal_expansion_thrust_kn:.0f}kN Thrust)",
            "material": "Low-Friction PTFE on Inconel 625 Overlay",
            "dimensions": {
                "saddle_width_mm": 650.0,
                "stroke_mm": 250.0,
                "thrust_capacity_kn": p.thermal_expansion_thrust_kn * 1.5,
            },
            "position": (ox - 300.0, oy, oz + 450.0),
            "color": "#64748b",
        })

        # 10. Heavy Tubular Crash Protector Cage & ROV Grab Bars
        elements.append({
            "type": "TUBULAR_CRASH_PROTECTOR_CAGE",
            "name": f"Tubular Crash Protector Cage H={p.skid_height_mm:.0f}mm with ROV Grab Rails",
            "material": p.steel_grade,
            "dimensions": {
                "height_mm": p.skid_height_mm,
                "post_od_mm": 219.1,
                "post_wt_mm": 12.7,
                "rail_count": 6,
            },
            "position": (ox, oy, oz + p.skid_height_mm * 0.5),
            "color": "#eab308",
        })

        # 11. Sacrificial Galvanic Anodes
        elements.append({
            "type": "SACRIFICIAL_GALVANIC_ANODES",
            "name": f"DNV-RP-B401 Al-Zn-In Galvanic Anodes ({p.anode_count}x {p.anode_mass_kg:.0f}kg)",
            "material": "Aluminum-Zinc-Indium Stand-Off Anode Alloy",
            "dimensions": {
                "anode_count": p.anode_count,
                "anode_mass_kg": p.anode_mass_kg,
                "standoff_h_mm": 150.0,
            },
            "position": (ox, oy - p.skid_width_mm * 0.45, oz + 80.0),
            "color": "#94a3b8",
        })

        return elements
