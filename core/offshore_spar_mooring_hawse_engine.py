"""
core/offshore_spar_mooring_hawse_engine.py

Design and 3D parametric modeling engine for Deepwater Floating Production Spar
Mooring Hawse Pipe & Cast Chain Stopper Node (Tekla Macro S46).
Compliant with DNV-OS-E301, API RP 2SK, ABS MOU, and ISO 19901-7.
"""

import math
from dataclasses import dataclass
from enum import Enum
from typing import List, Dict, Any, Tuple, Optional


class HawseStopperArrangement(str, Enum):
    INTEGRAL_CHAIN_STOPPER_PAWL = "INTEGRAL_CHAIN_STOPPER_PAWL"     # Pivoting ratcheting pawl chain stopper
    GIMBALLED_CHOCK_FAIRLEAD = "GIMBALLED_CHOCK_FAIRLEAD"           # Multi-directional articulated swivel chock
    SHEAVE_WHEEL_TURNING_BLOCK = "SHEAVE_WHEEL_TURNING_BLOCK"       # Heavy low-friction turning sheave wheel block


@dataclass
class OffshoreSparMooringHawseParameters:
    """Design parameters for Spar Mooring Hawse Pipe & Chain Stopper (Component S46)."""
    arrangement: HawseStopperArrangement = HawseStopperArrangement.INTEGRAL_CHAIN_STOPPER_PAWL
    steel_grade: str = "S355ML / NV-E36 (fy=355 MPa)"
    steel_yield_mpa: float = 355.0
    cast_grade: str = "Cast GS-20Mn5 High Toughness (fy=300 MPa)"
    cast_yield_mpa: float = 300.0
    pin_grade: str = "Forged AISI 4340 QT (fy=850 MPa)"
    pin_yield_mpa: float = 850.0

    # Hawse Conduit Pipe Geometry
    hawse_pipe_od_mm: float = 1200.0                    # Heavy hawse conduit pipe outer diameter (mm)
    hawse_pipe_wt_mm: float = 40.0                      # Hawse conduit wall thickness (mm)
    hawse_pipe_length_mm: float = 6500.0                # Total hawse conduit length through hull (mm)
    hawse_inclination_deg: float = 45.0                 # Hawse pipe centerline angle from horizontal (deg)

    # Flared Trumpet Bellmouth Entry Guide
    bellmouth_flare_dia_mm: float = 1800.0              # Mudline flared trumpet entry diameter (mm)
    bellmouth_thk_mm: float = 45.0                      # Bellmouth forged lip thickness (mm)
    bellmouth_bend_radius_mm: float = 2500.0            # Minimum bend curvature radius (mm)

    # Heavy Cast Steel Chain Stopper Stool
    chain_design_mbl_kn: float = 15000.0                # Studless mooring chain Minimum Breaking Load (kN)
    chain_nominal_dia_mm: float = 142.0                 # Heavy R4/R5 mooring chain bar diameter (mm)
    stopper_base_length_mm: float = 2200.0              # Stopper foundation stool length (mm)
    stopper_base_width_mm: float = 1800.0               # Stopper foundation stool width (mm)
    stopper_wall_thk_mm: float = 70.0                   # Heavy cast housing wall thickness (mm)

    # Ratcheting Locking Pawl & Hinge Pin
    pawl_pin_dia_mm: float = 220.0                      # Forged alloy pawl hinge pin diameter (mm)
    pawl_jaw_thk_mm: float = 180.0                      # Chain link bearing pawl jaw thickness (mm)

    # Watertight Hull Penetration Bulkhead & Ring Diaphragms
    hull_bulkhead_thk_mm: float = 40.0                  # Watertight division bulkhead collar plate thk (mm)
    ring_diaphragm_count: int = 3                       # Internal circumferential stiffening ring frames
    ring_diaphragm_width_mm: float = 800.0              # Ring frame radial depth (mm)
    ring_diaphragm_thk_mm: float = 32.0                 # Ring frame web plate thickness (mm)

    # Gusset Stiffener Brackets
    gusset_bracket_count: int = 6                       # Longitudinal triangular transfer gussets
    gusset_bracket_thk_mm: float = 35.0                 # Gusset plate thickness (mm)

    # Cathodic Protection
    anode_count: int = 16                               # Sacrificial galvanic zinc bracelet anodes
    anode_mass_kg: float = 45.0                         # Mass per individual anode block (kg)


@dataclass
class OffshoreSparMooringHawseReport:
    """Calculated engineering checks and capacity ratios for Component S46."""
    factored_design_tension_kn: float

    stopper_bearing_stress_mpa: float
    allowable_stopper_bearing_mpa: float
    stopper_bearing_utilization: float

    pawl_pin_shear_stress_mpa: float
    allowable_pin_shear_mpa: float
    pawl_pin_shear_utilization: float

    hawse_pipe_hoop_burst_stress_mpa: float
    allowable_pipe_stress_mpa: float
    hawse_pipe_utilization: float

    hull_bulkhead_shear_stress_mpa: float
    allowable_bulkhead_shear_mpa: float
    hull_bulkhead_utilization: float

    ring_diaphragm_bending_stress_mpa: float
    allowable_diaphragm_stress_mpa: float
    ring_diaphragm_utilization: float

    overall_utilization: float
    status: str
    governing_mode: str


class OffshoreSparMooringHawseEngine:
    """Parametric engineering analysis and 3D modeling engine for Mooring Hawse Node (S46)."""

    def __init__(self, params: Optional[OffshoreSparMooringHawseParameters] = None):
        self.params = params or OffshoreSparMooringHawseParameters()

    def calculate(self) -> OffshoreSparMooringHawseReport:
        p = self.params

        # 1. Factored Design Mooring Line Tension (DNV-OS-E301 / API RP 2SK)
        # Extreme storm design tension = 70% of chain MBL (safety factor 1.43)
        t_design_kn = p.chain_design_mbl_kn * 0.70

        # 2. Chain Stopper Jaw Contact Bearing Stress Under Storm Tension
        # Contact projected area: A_contact = 2 * (1.2 * d_chain) * t_jaw
        a_bearing_mm2 = 2.0 * (1.2 * p.chain_nominal_dia_mm) * p.pawl_jaw_thk_mm
        sigma_bearing = (t_design_kn * 1000.0) / max(1.0, a_bearing_mm2)
        allowable_bearing = p.cast_yield_mpa * 0.85
        bearing_util = sigma_bearing / max(1.0, allowable_bearing)

        # 3. Pawl Hinge Pin Double Shear Stress
        # 2 shear planes: A_shear = 2 * (pi * D_pin^2 / 4)
        a_pin_shear_mm2 = 2.0 * (math.pi * (p.pawl_pin_dia_mm ** 2) / 4.0)
        tau_pin = (t_design_kn * 1000.0) / max(1.0, a_pin_shear_mm2)
        allowable_pin = (p.pin_yield_mpa / math.sqrt(3.0)) * 0.75
        pin_util = tau_pin / max(1.0, allowable_pin)

        # 4. Hawse Conduit Pipe Combined Bending & Radial Line Deviation
        # Lateral deflection reaction from line angle deviation (approx 15 deg curvature)
        dev_angle_rad = math.radians(15.0)
        f_radial_n = 2.0 * (t_design_kn * 1000.0) * math.sin(dev_angle_rad * 0.5)
        f_radial_kn = f_radial_n / 1000.0
        # Ring bending under radial reaction distributed over curved hawse contact length L_contact = 3000mm
        # Roark curved ring moment: M = (F_radial * R_mean) / (4 * pi)
        r_mean = (p.hawse_pipe_od_mm - p.hawse_pipe_wt_mm) * 0.5
        m_ring_nmm = (f_radial_n * r_mean) / (4.0 * math.pi)
        l_contact_mm = 3000.0
        w_ring_mm3 = (l_contact_mm * (p.hawse_pipe_wt_mm ** 2)) / 6.0
        sigma_pipe = m_ring_nmm / max(1.0, w_ring_mm3)
        allowable_pipe = p.steel_yield_mpa * 0.72
        pipe_util = sigma_pipe / max(1.0, allowable_pipe)

        # 5. Watertight Hull Bulkhead Collar Shear Stress
        # Perimeter weld length: L_weld = pi * D_pipe
        a_bulkhead_shear_mm2 = math.pi * p.hawse_pipe_od_mm * p.hull_bulkhead_thk_mm
        tau_bulkhead = (t_design_kn * 1000.0) / max(1.0, a_bulkhead_shear_mm2)
        allowable_bulkhead = (p.steel_yield_mpa / math.sqrt(3.0)) * 0.65
        bulkhead_util = tau_bulkhead / max(1.0, allowable_bulkhead)

        # 6. Internal Circumferential Ring Diaphragm Bending
        # Ring carries radial reaction into Spar outer hull
        # Moment M_ring = F_radial * R_ring / (2 * N_rings)
        m_ring_nmm = ((f_radial_kn * 1000.0) * (p.hawse_pipe_od_mm * 0.5)) / max(1, p.ring_diaphragm_count * 4)
        w_ring_mm3 = (p.ring_diaphragm_thk_mm * (p.ring_diaphragm_width_mm ** 2)) / 6.0
        sigma_ring = m_ring_nmm / max(1.0, w_ring_mm3)
        allowable_ring = p.steel_yield_mpa * 0.80
        ring_util = sigma_ring / max(1.0, allowable_ring)

        utils = {
            "Chain Stopper Jaw Bearing": bearing_util,
            "Pawl Hinge Pin Double Shear": pin_util,
            "Hawse Pipe Radial Bending": pipe_util,
            "Hull Bulkhead Penetration Shear": bulkhead_util,
            "Ring Diaphragm Bending": ring_util,
        }
        governing_mode = max(utils, key=utils.get)
        max_util = utils[governing_mode]
        status = "PASS" if max_util <= 1.0 else "FAIL"

        return OffshoreSparMooringHawseReport(
            factored_design_tension_kn=t_design_kn,
            stopper_bearing_stress_mpa=sigma_bearing,
            allowable_stopper_bearing_mpa=allowable_bearing,
            stopper_bearing_utilization=bearing_util,
            pawl_pin_shear_stress_mpa=tau_pin,
            allowable_pin_shear_mpa=allowable_pin,
            pawl_pin_shear_utilization=pin_util,
            hawse_pipe_hoop_burst_stress_mpa=sigma_pipe,
            allowable_pipe_stress_mpa=allowable_pipe,
            hawse_pipe_utilization=pipe_util,
            hull_bulkhead_shear_stress_mpa=tau_bulkhead,
            allowable_bulkhead_shear_mpa=allowable_bulkhead,
            hull_bulkhead_utilization=bulkhead_util,
            ring_diaphragm_bending_stress_mpa=sigma_ring,
            allowable_diaphragm_stress_mpa=allowable_ring,
            ring_diaphragm_utilization=ring_util,
            overall_utilization=max_util,
            status=status,
            governing_mode=governing_mode,
        )

    def generate_cad_elements(
        self,
        origin: Tuple[float, float, float] = (0.0, 0.0, 0.0),
        custom_params: Optional[OffshoreSparMooringHawseParameters] = None
    ) -> List[Dict[str, Any]]:
        p = custom_params or self.params
        ox, oy, oz = origin
        elements: List[Dict[str, Any]] = []

        # 1. Heavy Cylindrical Rolled Steel Hawse Conduit Pipe
        elements.append({
            "type": "CYLINDRICAL_HAWSE_CONDUIT_PIPE",
            "name": f"Heavy Hawse Conduit Pipe \u00d8{p.hawse_pipe_od_mm:.0f}mm (t={p.hawse_pipe_wt_mm:.0f}mm, L={p.hawse_pipe_length_mm:.0f}mm)",
            "material": p.steel_grade,
            "dimensions": {
                "outer_dia_mm": p.hawse_pipe_od_mm,
                "thk_mm": p.hawse_pipe_wt_mm,
                "length_mm": p.hawse_pipe_length_mm,
                "inclination_deg": p.hawse_inclination_deg,
            },
            "position": (ox, oy, oz),
            "color": "#0284c7",
        })

        # 2. Mudline Flared Trumpet Bellmouth Entry Mouth with Hardened Liner
        elements.append({
            "type": "BELLMOUTH_TRUMPET_GUIDE_MOUTH",
            "name": f"Mudline Flared Bellmouth Trumpet Mouth \u00d8{p.bellmouth_flare_dia_mm:.0f}mm (R={p.bellmouth_bend_radius_mm:.0f}mm MBR)",
            "material": "Forged ASTM A694 F65 with Case-Hardened Alloy Liner",
            "dimensions": {
                "flare_dia_mm": p.bellmouth_flare_dia_mm,
                "thk_mm": p.bellmouth_thk_mm,
                "radius_mm": p.bellmouth_bend_radius_mm,
            },
            "position": (ox - p.hawse_pipe_length_mm * 0.40, oy, oz - p.hawse_pipe_length_mm * 0.35),
            "color": "#f59e0b",
        })

        # 3. Cast Steel Heavy Chain Stopper Foundation Stool
        elements.append({
            "type": "CAST_CHAIN_STOPPER_FOUNDATION_STOOL",
            "name": f"Cast Steel Chain Stopper Stool ({p.chain_design_mbl_kn/1000:.0f}MN MBL Rating, t={p.stopper_wall_thk_mm:.0f}mm)",
            "material": p.cast_grade,
            "dimensions": {
                "length_mm": p.stopper_base_length_mm,
                "width_mm": p.stopper_base_width_mm,
                "wall_thk_mm": p.stopper_wall_thk_mm,
                "height_mm": 1200.0,
            },
            "position": (ox + p.hawse_pipe_length_mm * 0.40, oy, oz + p.hawse_pipe_length_mm * 0.35),
            "color": "#ef4444",
        })

        # 4. Bi-Directional Pivoting Chain Locking Pawl Mechanism
        elements.append({
            "type": "CHAIN_LOCKING_PAWL_MECHANISM",
            "name": f"Bi-Directional Chain Retention Pawl (Jaw t={p.pawl_jaw_thk_mm:.0f}mm for Chain \u00d8{p.chain_nominal_dia_mm:.0f}mm)",
            "material": "High-Strength Cast GS-20Mn5 QT",
            "dimensions": {
                "chain_dia_mm": p.chain_nominal_dia_mm,
                "jaw_thk_mm": p.pawl_jaw_thk_mm,
                "pin_dia_mm": p.pawl_pin_dia_mm,
            },
            "position": (ox + p.hawse_pipe_length_mm * 0.40, oy, oz + p.hawse_pipe_length_mm * 0.35 + 300.0),
            "color": "#dc2626",
        })

        # 5. Heavy Forged Alloy Pawl Hinge Pin
        elements.append({
            "type": "ALLOY_PAWL_HINGE_PIN",
            "name": f"Heavy Forged Alloy Pawl Hinge Pin \u00d8{p.pawl_pin_dia_mm:.0f}mm (Double Shear)",
            "material": p.pin_grade,
            "dimensions": {
                "diameter_mm": p.pawl_pin_dia_mm,
                "length_mm": p.stopper_base_width_mm * 0.65,
            },
            "position": (ox + p.hawse_pipe_length_mm * 0.40, oy, oz + p.hawse_pipe_length_mm * 0.35 + 400.0),
            "color": "#64748b",
        })

        # 6. Watertight Hull Penetration Division Bulkhead Collar Plate
        elements.append({
            "type": "HULL_BULKHEAD_PENETRATION_COLLAR",
            "name": f"Watertight Hull Penetration Bulkhead Collar (t={p.hull_bulkhead_thk_mm:.0f}mm Full-Pen Welded)",
            "material": p.steel_grade,
            "dimensions": {
                "collar_dia_mm": p.hawse_pipe_od_mm + 1200.0,
                "thk_mm": p.hull_bulkhead_thk_mm,
            },
            "position": (ox, oy, oz),
            "color": "#1e3a8a",
        })

        # 7. Internal Circumferential Ring Diaphragm Stiffener Frames
        elements.append({
            "type": "CIRCUMFERENTIAL_RING_DIAPHRAGMS",
            "name": f"Internal Circumferential Ring Stiffener Frames ({p.ring_diaphragm_count}x Frames w={p.ring_diaphragm_width_mm:.0f}mm, t={p.ring_diaphragm_thk_mm:.0f}mm)",
            "material": p.steel_grade,
            "dimensions": {
                "count": p.ring_diaphragm_count,
                "width_mm": p.ring_diaphragm_width_mm,
                "thk_mm": p.ring_diaphragm_thk_mm,
            },
            "position": (ox + 400.0, oy, oz + 300.0),
            "color": "#0284c7",
        })

        # 8. Longitudinal Shear Transfer Gusset Brackets
        elements.append({
            "type": "LONGITUDINAL_SHEAR_GUSSET_BRACKETS",
            "name": f"Longitudinal Load Transfer Gusset Stiffener Brackets ({p.gusset_bracket_count}x Array, t={p.gusset_bracket_thk_mm:.0f}mm)",
            "material": p.steel_grade,
            "dimensions": {
                "count": p.gusset_bracket_count,
                "thk_mm": p.gusset_bracket_thk_mm,
                "length_mm": 1800.0,
                "height_mm": 900.0,
            },
            "position": (ox + p.hawse_pipe_length_mm * 0.25, oy, oz + p.hawse_pipe_length_mm * 0.20),
            "color": "#0369a1",
        })

        # 9. High-Pressure Water-Wash Hawse Flushing Nozzles
        elements.append({
            "type": "WATER_WASH_FLUSHING_NOZZLES",
            "name": "High-Pressure Mud & Silt Water-Wash Hawse Flushing Ring & Nozzles",
            "material": "Monel 400 / Super Duplex 25Cr Stainless",
            "dimensions": {
                "manifold_dia_mm": 80.0,
                "nozzle_count": 8,
            },
            "position": (ox + p.hawse_pipe_length_mm * 0.35, oy, oz + p.hawse_pipe_length_mm * 0.30),
            "color": "#06b6d4",
        })

        # 10. ROV High-Visibility Alignment & Inspection Target Markers
        elements.append({
            "type": "ROV_INSPECTION_TARGET_MARKERS",
            "name": "Subsea ROV High-Visibility Optical Alignment Target & Grid Scales",
            "material": "Fluorescent Marine Polycarbonate / Retro-reflective",
            "dimensions": {
                "width_mm": 400.0,
                "height_mm": 400.0,
                "count": 4,
            },
            "position": (ox - p.hawse_pipe_length_mm * 0.35, oy - 700.0, oz - p.hawse_pipe_length_mm * 0.30),
            "color": "#a855f7",
        })

        # 11. Sacrificial Galvanic Zinc Bracelet Anodes
        elements.append({
            "type": "SACRIFICIAL_ZINC_BRACELET_ANODES",
            "name": f"Subsea Cathodic Protection Zinc Half-Shell Bracelet Anodes ({p.anode_count}x {p.anode_mass_kg:.0f}kg US Mil-Spec)",
            "material": "High-Purity Zinc Mil-A-18001K",
            "dimensions": {
                "count": p.anode_count,
                "unit_mass_kg": p.anode_mass_kg,
                "outer_dia_mm": p.hawse_pipe_od_mm + 150.0,
            },
            "position": (ox - p.hawse_pipe_length_mm * 0.20, oy, oz - p.hawse_pipe_length_mm * 0.15),
            "color": "#e2e8f0",
        })

        return elements
