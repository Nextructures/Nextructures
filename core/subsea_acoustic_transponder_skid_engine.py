"""
core/subsea_acoustic_transponder_skid_engine.py

Subsea Pipeline Pre-Commissioning Acoustic Transponder Skid & Frame Engine.
Compliant with DNV-ST-F101 (Subsea Pipeline Systems), ISO 13628-15 (Subsea Structures and Manifolds),
IMCA S 015 (Deepwater Acoustic Positioning), and USBL Navigation Guidelines.
Tekla Component 1024.
"""

from dataclasses import dataclass
from enum import Enum
import math
from typing import Dict, Any, List


class TransponderFrameType(Enum):
    PYRAMID_TRIPOD_STAND = "Tubular 4-Leg Pyramid Skid with Corner Mudmats"
    GRAVITY_BASE_STANDOFF = "Heavy Gravity Base Stand with Retractable Mast"
    BUOYANCY_TETHERED_STAND = "Buoyant Tethered Riser Transponder Frame"


@dataclass
class SubseaAcousticTransponderSkidParameters:
    skid_width_mm: float = 2400.0              # Square footprint width (mm)
    skid_length_mm: float = 2400.0             # Square footprint length (mm)
    skid_height_mm: float = 2200.0             # Total height to transponder apex (mm)
    leg_outer_dia_mm: float = 114.3            # CHS 4" NB pyramid leg outer diameter (mm)
    leg_thk_mm: float = 8.6                    # CHS pyramid leg wall thickness (mm)
    transponder_canister_dia_mm: float = 250.0 # Acoustic beacon cylindrical housing OD (mm)
    transponder_length_mm: float = 1200.0      # Transponder canister total length (mm)
    transponder_mass_dry_kg: float = 65.0      # Beacon instrument dry mass (kg)
    mudmat_pad_size_mm: float = 600.0          # Corner square mudmat pad side length (mm)
    current_velocity_m_s: float = 1.8          # Maximum seabed hydrodynamic bottom current (m/s)
    seabed_shear_strength_su_kpa: float = 15.0 # Soil undrained shear strength Su (kPa)
    rov_grab_bar_dia_mm: float = 48.3          # Perimeter ROV manipulator grab bar outer diameter (mm)
    frame_type: TransponderFrameType = TransponderFrameType.PYRAMID_TRIPOD_STAND
    steel_grade: str = "316L Stainless Steel / Super Duplex"


@dataclass
class SubseaAcousticTransponderSkidReport:
    total_dry_mass_kg: float
    total_submerged_weight_kn: float
    hydrodynamic_drag_kn: float
    seabed_bearing_pressure_kpa: float
    allowable_bearing_kpa: float
    bearing_utilization: float
    clamp_grip_capacity_kn: float
    clamp_grip_utilization: float
    leg_combined_stress_mpa: float
    allowable_leg_stress_mpa: float
    leg_stress_utilization: float
    sliding_resistance_kn: float
    sliding_utilization: float
    overall_utilization: float
    status: str
    governing_mode: str

    @property
    def max_utilization(self) -> float:
        return self.overall_utilization


class SubseaAcousticTransponderSkidEngine:
    """
    Parametric calculation and 3D solid element generator for
    Subsea Pipeline Pre-Commissioning Acoustic Transponder Skid & Frame (Tekla 1024).
    """

    def __init__(self, params: SubseaAcousticTransponderSkidParameters = None):
        self.params = params or SubseaAcousticTransponderSkidParameters()

    def calculate(self) -> SubseaAcousticTransponderSkidReport:
        p = self.params

        # 1. Structural Dry Mass & Submerged Weight (DNV-RP-C205)
        rho_steel = 7850.0  # kg/m^3
        rho_seawater = 1025.0  # kg/m^3
        g = 9.80665

        # Tubular leg volume (4 legs)
        leg_length = math.sqrt((p.skid_width_mm / 2.0)**2 + (p.skid_length_mm / 2.0)**2 + p.skid_height_mm**2)
        leg_area = math.pi * (p.leg_outer_dia_mm * p.leg_thk_mm - p.leg_thk_mm**2)
        legs_vol = 4.0 * (leg_area * leg_length) * 1e-9  # m^3

        # Perimeter base beams (4 sides)
        base_beam_vol = 4.0 * (leg_area * p.skid_width_mm) * 1e-9  # m^3

        # Corner mudmats (4 square plates, t=12mm)
        mudmats_vol = 4.0 * (p.mudmat_pad_size_mm**2 * 12.0) * 1e-9  # m^3

        frame_steel_mass = (legs_vol + base_beam_vol + mudmats_vol) * rho_steel
        total_dry_mass_kg = frame_steel_mass + p.transponder_mass_dry_kg + 45.0  # +45kg collar & anodes
        total_submerged_vol = (legs_vol + base_beam_vol + mudmats_vol) + (math.pi * (p.transponder_canister_dia_mm / 2000.0)**2 * (p.transponder_length_mm / 1000.0))
        total_submerged_weight_kn = (total_dry_mass_kg * g - total_submerged_vol * rho_seawater * g) / 1000.0
        total_submerged_weight_kn = max(1.5, total_submerged_weight_kn)

        # 2. Seabed Hydrodynamic Drag Force (Morison Equation per DNV-RP-C205)
        cd_cylinder = 1.05
        proj_area = ((p.transponder_canister_dia_mm * p.transponder_length_mm) +
                     (4.0 * p.leg_outer_dia_mm * leg_length * 0.707) +
                     (p.skid_width_mm * p.leg_outer_dia_mm)) * 1e-6  # m^2
        f_drag_n = 0.5 * cd_cylinder * rho_seawater * (p.current_velocity_m_s**2) * proj_area
        hydrodynamic_drag_kn = f_drag_n / 1000.0

        # Overturning moment at seabed
        m_overturn_knm = hydrodynamic_drag_kn * (p.skid_height_mm * 0.65) / 1000.0

        # 3. Mudmat Seabed Geotechnical Bearing Check (ISO 19901-4 / API RP 2GEO)
        total_pad_area_m2 = 4.0 * (p.mudmat_pad_size_mm / 1000.0)**2
        q_avg_kpa = total_submerged_weight_kn / total_pad_area_m2
        delta_q_kpa = (m_overturn_knm / (p.skid_width_mm / 1000.0)) / (2.0 * (p.mudmat_pad_size_mm / 1000.0)**2)
        q_max_kpa = q_avg_kpa + delta_q_kpa

        # Ultimate undrained bearing capacity: q_ult = 5.14 * Su (Prandtl-Skempton)
        q_ult_kpa = 5.14 * p.seabed_shear_strength_su_kpa
        fos_bearing = 2.0
        allowable_bearing_kpa = q_ult_kpa / fos_bearing
        bearing_utilization = q_max_kpa / max(0.1, allowable_bearing_kpa)

        # 4. Transponder Canister Clamp Grip Friction Check (IMCA S 015)
        canister_drag_kn = 0.5 * 1.05 * rho_seawater * (p.current_velocity_m_s**2) * (p.transponder_canister_dia_mm * p.transponder_length_mm * 1e-6) / 1000.0
        canister_drag_kn = max(0.5, canister_drag_kn)
        f_preload_clamp_kn = 18.0  # 4x M16 Gr 8.8 bolts preloaded
        mu_elastomer = 0.45
        clamp_grip_capacity_kn = 2.0 * mu_elastomer * f_preload_clamp_kn  # Dual collar halves
        clamp_grip_utilization = canister_drag_kn / max(0.1, clamp_grip_capacity_kn)

        # 5. Tubular Leg Combined Axial/Bending Stress (AISC 360 / DNV-ST-F101)
        z_mod = (math.pi / 4.0) * (p.leg_outer_dia_mm**4 - (p.leg_outer_dia_mm - 2 * p.leg_thk_mm)**4) / p.leg_outer_dia_mm
        p_axial_leg_kn = (total_submerged_weight_kn / 4.0) + (m_overturn_knm / (p.skid_width_mm / 1000.0))
        m_leg_knm = (hydrodynamic_drag_kn / 4.0) * (leg_length / 2000.0)
        sigma_axial = (p_axial_leg_kn * 1000.0) / max(1.0, leg_area)
        sigma_bend = (m_leg_knm * 1e6) / max(1.0, z_mod)
        leg_combined_stress_mpa = sigma_axial + sigma_bend
        allowable_leg_stress_mpa = 260.0  # 316L / UNS S31803 design yield allowable
        leg_stress_utilization = leg_combined_stress_mpa / allowable_leg_stress_mpa

        # 6. Seabed Sliding Resistance Check
        mu_sliding = 0.35
        sliding_resistance_kn = total_submerged_weight_kn * mu_sliding + (total_pad_area_m2 * p.seabed_shear_strength_su_kpa * 0.40)
        sliding_utilization = hydrodynamic_drag_kn / max(0.1, sliding_resistance_kn)

        # 7. Governing Utilization & Status
        utils = {
            "Seabed Mudmat Bearing Pressure": bearing_utilization,
            "Beacon Collar Clamp Friction Grip": clamp_grip_utilization,
            "Tubular Pyramid Leg Bending/Axial": leg_stress_utilization,
            "Seabed Current Sliding Stability": sliding_utilization,
        }
        governing_mode = max(utils, key=utils.get)
        overall_utilization = utils[governing_mode]
        status = "PASS" if overall_utilization <= 1.0 else "FAIL"

        return SubseaAcousticTransponderSkidReport(
            total_dry_mass_kg=round(total_dry_mass_kg, 1),
            total_submerged_weight_kn=round(total_submerged_weight_kn, 2),
            hydrodynamic_drag_kn=round(hydrodynamic_drag_kn, 2),
            seabed_bearing_pressure_kpa=round(q_max_kpa, 2),
            allowable_bearing_kpa=round(allowable_bearing_kpa, 2),
            bearing_utilization=round(bearing_utilization, 3),
            clamp_grip_capacity_kn=round(clamp_grip_capacity_kn, 2),
            clamp_grip_utilization=round(clamp_grip_utilization, 3),
            leg_combined_stress_mpa=round(leg_combined_stress_mpa, 2),
            allowable_leg_stress_mpa=round(allowable_leg_stress_mpa, 2),
            leg_stress_utilization=round(leg_stress_utilization, 3),
            sliding_resistance_kn=round(sliding_resistance_kn, 2),
            sliding_utilization=round(sliding_utilization, 3),
            overall_utilization=round(overall_utilization, 3),
            status=status,
            governing_mode=governing_mode,
        )

    def generate_cad_elements(self) -> List[Dict[str, Any]]:
        """
        Generates 14 parametric 3D CAD solid elements representing the
        Subsea Pipeline Acoustic Transponder Stand & Pyramid Skid (Tekla 1024).
        """
        p = self.params
        solids: List[Dict[str, Any]] = []

        w = p.skid_width_mm
        l = p.skid_length_mm
        h = p.skid_height_mm
        lod = p.leg_outer_dia_mm
        cdia = p.transponder_canister_dia_mm
        clen = p.transponder_length_mm
        pad = p.mudmat_pad_size_mm

        # 1. Base Perimeter Square Tubular Skid Beam Frame
        solids.append({
            "name": "Base Perimeter Square Tubular Skid Beam Frame",
            "type": "PerimeterFrame",
            "size": (w, l, lod),
            "position": (0.0, 0.0, lod / 2.0),
            "color": "#38bdf8",
            "material": p.steel_grade,
            "function": "Grounding Grillage Foundation Ring",
        })

        # 2. Four Corner Seabed Mudmat Anti-Sink Bearing Plates
        solids.append({
            "name": "Four Corner Seabed Mudmat Anti-Sink Bearing Plates",
            "type": "MudmatCornerPads",
            "size": (pad, pad, 12.0),
            "positions": [
                (-w / 2.0, -l / 2.0, 0.0),
                (w / 2.0, -l / 2.0, 0.0),
                (w / 2.0, l / 2.0, 0.0),
                (-w / 2.0, l / 2.0, 0.0),
            ],
            "color": "#0284c7",
            "material": "High-Strength Structural Steel S355ML",
            "function": "Seabed Soft Clay Anti-Sink Bearing Support",
        })

        # 3. Four Inclined Tubular Pyramid Support Legs (CHS 114.3x8.6)
        solids.append({
            "name": "Four Inclined Tubular Pyramid Support Legs (CHS 114.3x8.6)",
            "type": "PyramidLegs",
            "diameter": lod,
            "height": h,
            "position": (0.0, 0.0, h / 2.0),
            "color": "#0ea5e9",
            "material": p.steel_grade,
            "function": "Spatial Truss Inclined Upright Compression Members",
        })

        # 4. Upper Apex Central Clamping Collar Saddle Ring
        solids.append({
            "name": "Upper Apex Central Clamping Collar Saddle Ring",
            "type": "ClampingCollar",
            "outer_dia": cdia + 80.0,
            "inner_dia": cdia,
            "height": 260.0,
            "position": (0.0, 0.0, h * 0.75),
            "color": "#f59e0b",
            "material": "Forged 316L Stainless Steel Split Clamp",
            "function": "Rigid Bolted Friction Grip for Acoustic Canister",
        })

        # 5. Cylindrical Acoustic Transponder Canister Beacon
        solids.append({
            "name": "Cylindrical Acoustic Transponder Canister Beacon",
            "type": "AcousticCanister",
            "diameter": cdia,
            "length": clen,
            "position": (0.0, 0.0, h * 0.75),
            "color": "#fbbf24",
            "material": "Hard Anodized Aluminum / Titanium Instrument Housing",
            "function": "USBL Positioning & Pipeline Metrology Telemetry",
        })

        # 6. Neoprene Vibration Decoupling Lining Sleeve
        solids.append({
            "name": "Neoprene Vibration Decoupling Lining Sleeve",
            "type": "RubberLining",
            "outer_dia": cdia + 16.0,
            "inner_dia": cdia,
            "height": 260.0,
            "position": (0.0, 0.0, h * 0.75),
            "color": "#1e293b",
            "material": "Shore 70A Marine Nitrile / Neoprene Elastomer",
            "function": "Acoustic Noise Decoupling & Shell Scratch Protection",
        })

        # 7. Acoustic Transponder Transducer Dome Cap
        solids.append({
            "name": "Acoustic Transponder Transducer Dome Cap",
            "type": "TransducerDome",
            "diameter": cdia * 0.85,
            "height": 180.0,
            "position": (0.0, 0.0, h * 0.75 + clen / 2.0 + 90.0),
            "color": "#f97316",
            "material": "Piezoelectric Ceramic Array in Polyurethane Matrix",
            "function": "Omnidirectional Deepwater Acoustic Transceiver",
        })

        # 8. Autonomous Acoustic Release Hook Mechanism
        solids.append({
            "name": "Autonomous Acoustic Release Hook Mechanism",
            "type": "AcousticReleaseHook",
            "size": (180.0, 140.0, 240.0),
            "position": (0.0, cdia * 0.70, h * 0.65),
            "color": "#ec4899",
            "material": "Electrochemical Drop Release Latch",
            "function": "Surface Acoustic Command Buoyancy Float Detachment",
        })

        # 9. Perimeter ROV Grab Handle Bar Rail
        solids.append({
            "name": "Perimeter ROV Grab Handle Bar Rail",
            "type": "RovGrabRail",
            "outer_dia": w * 0.80,
            "bar_dia": p.rov_grab_bar_dia_mm,
            "position": (0.0, 0.0, h * 0.45),
            "color": "#eab308",
            "material": "High-Visibility Safety Painted Tube (API 17H)",
            "function": "ROV Manipulator Subsea Docking & Holding Bar",
        })

        # 10. Four ROV Grab Bar Standoff Brackets
        solids.append({
            "name": "Four ROV Grab Bar Standoff Brackets",
            "type": "StandoffBrackets",
            "size": (120.0, 25.0, 200.0),
            "positions": [
                (-w * 0.35, 0.0, h * 0.45),
                (w * 0.35, 0.0, h * 0.45),
                (0.0, -l * 0.35, h * 0.45),
                (0.0, l * 0.35, h * 0.45),
            ],
            "color": "#64748b",
            "material": p.steel_grade,
            "function": "Cantilever Gussets Supporting ROV Grab Rail",
        })

        # 11. Four Top Apex Rigging Sling Lifting Padeyes
        solids.append({
            "name": "Four Top Apex Rigging Sling Lifting Padeyes",
            "type": "RiggingPadeyes",
            "size": (140.0, 25.0, 160.0),
            "positions": [
                (-cdia * 0.6, -cdia * 0.6, h * 0.85),
                (cdia * 0.6, -cdia * 0.6, h * 0.85),
                (cdia * 0.6, cdia * 0.6, h * 0.85),
                (-cdia * 0.6, cdia * 0.6, h * 0.85),
            ],
            "color": "#22c55e",
            "material": "Forged S355ML Double-Shear Padeyes",
            "function": "4-Leg Deployment Sling Bridle Connection Points",
        })

        # 12. Syntactic Foam Buoyancy Recovery Float Bracket
        solids.append({
            "name": "Syntactic Foam Buoyancy Recovery Float Bracket",
            "type": "BuoyancyFloatBracket",
            "size": (450.0, 450.0, 300.0),
            "position": (0.0, 0.0, h * 0.95),
            "color": "#a855f7",
            "material": "Deepwater Syntactic Foam (3000m Rated)",
            "function": "Emergency Recovery Uplift Positive Buoyancy Float",
        })

        # 13. Sacrificial Zinc Anode Block 1
        solids.append({
            "name": "Sacrificial Zinc Anode Block 1",
            "type": "AnodeBlock",
            "size": (200.0, 80.0, 60.0),
            "position": (-w * 0.40, -l * 0.40, lod + 40.0),
            "color": "#94a3b8",
            "material": "US Mil-Spec Zinc Anode Alloy",
            "function": "Cathodic Corrosion Protection (15-Yr Life)",
        })

        # 14. Sacrificial Zinc Anode Block 2
        solids.append({
            "name": "Sacrificial Zinc Anode Block 2",
            "type": "AnodeBlock",
            "size": (200.0, 80.0, 60.0),
            "position": (w * 0.40, l * 0.40, lod + 40.0),
            "color": "#94a3b8",
            "material": "US Mil-Spec Zinc Anode Alloy",
            "function": "Cathodic Corrosion Protection (15-Yr Life)",
        })

        return solids

    def generate_3d_solids(self) -> List[Dict[str, Any]]:
        """Tekla structures CAD solids generation parity alias."""
        return self.generate_cad_elements()
