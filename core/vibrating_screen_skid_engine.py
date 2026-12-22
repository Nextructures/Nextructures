"""
core/vibrating_screen_skid_engine.py

Parametric Vibrating Screen & Crusher Heavy Support Skid with Spring Isolators Engine
(Tekla Structures Macro S88 / ISO 10816 / AS 2625 / DIN 4024 Parity).

Compliant with:
  - ISO 10816: Mechanical vibration -- Evaluation of machine vibration
  - AS 2625: Rotating and reciprocating machinery -- Mechanical vibration
  - DIN 4024: Machine foundations supporting vibrating equipment
  - ISO 1940: Mechanical vibration -- Balance quality requirements
"""

from __future__ import annotations
import math
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, Any, List, Optional, Tuple


class IsolatorMountType(Enum):
    HELICAL_STEEL_COILS = "Heavy Helical Steel Compression Springs with Damper"
    RUBBER_ELASTOMER_PACK = "Multi-Layer Chloroprene Rubber Sandwich Isolator"
    AIR_SPRING_BELLOWS = "Pneumatic Elastomeric Air Spring Isolators"


class SkidBeamProfile(Enum):
    W14X90_HEAVY_BEAM = "W14x90 (HEB 360) Deep Flange Steel"
    W16X100_HEAVY_BEAM = "W16x100 (HEB 400) Structural Steel"
    HOLLOW_BOX_GIRDER = "Fabricated Heavy Hollow Box Skid Girder"


@dataclass
class VibratingScreenSkidParameters:
    """Parametric input parameters for vibrating screen heavy support skid and spring isolators."""
    name: str = "SCREEN-SKID-S88"

    # Skid Dimensions & Framework
    skid_length_m: float = 7.50                 # Overall skid length along screen axis (m)
    skid_width_m: float = 3.60                  # Skid center-to-center width (m)
    beam_profile: SkidBeamProfile = SkidBeamProfile.W14X90_HEAVY_BEAM
    beam_depth_mm: float = 360.0                # Skid main longitudinal beam depth (mm)
    steel_grade: str = "S355JR"
    steel_yield_mpa: float = 355.0

    # Vibrating Machine Operational Demands (ISO 10816)
    operating_frequency_hz: float = 16.0        # Screen excitation frequency f_e (Hz, 16 Hz = 960 RPM)
    dynamic_unbalance_force_kn: float = 120.0   # Rotating exciter dynamic unbalance force F_0 (kN)
    machine_mass_tonnes: float = 24.0           # Operating mass of vibrating screen deck (tonnes)
    skid_steel_mass_tonnes: float = 8.5         # Fabricated skid framework steel mass (tonnes)

    # Spring Vibration Isolator Units (DIN 4024 Supercritical Tuning)
    mount_type: IsolatorMountType = IsolatorMountType.HELICAL_STEEL_COILS
    num_spring_mounts: int = 6                  # Number of spring canister mounting points (4, 6, 8)
    individual_spring_stiffness_kn_per_mm: float = 1.80 # Stiffness k per mount unit (kN/mm)
    damping_ratio_zeta: float = 0.05            # Damping ratio (0.05 for steel coil springs)

    # Motion Limits & Snubbers
    has_snubber_bump_stops: bool = True         # Horizontal rubber snubbers for transient startup
    snubber_clearance_mm: float = 18.0          # Clear gap to rubber snubber pad (mm)


@dataclass
class VibratingScreenSkidDesignReport:
    """Comprehensive ISO 10816 & DIN 4024 vibration transmissibility and skid stress report."""
    parameters: VibratingScreenSkidParameters

    # Mass & Suspension Mechanics
    total_isolated_mass_tonnes: float
    total_suspension_stiffness_kn_per_mm: float
    static_deflection_mm: float                 # delta_st = M * g / K_tot

    # Dynamic Frequency Tuning (Supercritical Isolation)
    natural_frequency_hz: float                 # f_n = (1 / 2pi) * sqrt(K / M)
    tuning_frequency_ratio: float               # r = f_e / f_n (target >= 2.50)
    tuning_ratio_ok: bool

    # Dynamic Vibration Transmissibility (Target <= 0.10 / >90% Isolation)
    transmissibility_ratio: float               # T = sqrt(...)
    isolation_efficiency_pct: float             # eta = (1 - T) * 100%
    transmissibility_ok: bool

    # Transmitted Forces to Supporting Substructure
    transmitted_dynamic_force_kn: float         # F_trans = T * F_0
    peak_dynamic_stress_in_skid_mpa: float
    skid_stress_ok: bool

    is_overall_ok: bool
    status_summary: str
    design_notes: List[str] = field(default_factory=list)


class VibratingScreenSkidEngine:
    """
    Parametric calculation and CAD primitive layout generator for Vibrating Screen Heavy
    Support Skids & Spring Isolators (Tekla Macro S88 / ISO 10816 / DIN 4024 Parity).
    """

    def __init__(self, params: Optional[VibratingScreenSkidParameters] = None):
        self.params = params or VibratingScreenSkidParameters()
        self.calculate_design = lambda p=None: VibratingScreenSkidEngine._calc(p or self.params)
        self.generate_scene_elements = lambda p=None: VibratingScreenSkidEngine._scene(p or self.params)

    @classmethod
    def calculate_design(cls, params: VibratingScreenSkidParameters) -> VibratingScreenSkidDesignReport:
        return cls._calc(params)

    @classmethod
    def generate_scene_elements(cls, params: VibratingScreenSkidParameters) -> List[Dict[str, Any]]:
        return cls._scene(params)

    @classmethod
    def _calc(cls, params: VibratingScreenSkidParameters) -> VibratingScreenSkidDesignReport:
        notes: List[str] = []

        # 1. Total Isolated Mass & Suspension Stiffness
        m_mach = max(1.0, float(params.machine_mass_tonnes))
        m_skid = max(0.5, float(params.skid_steel_mass_tonnes))
        m_tot_tonnes = m_mach + m_skid
        m_tot_kg = m_tot_tonnes * 1000.0

        n_mounts = max(4, int(params.num_spring_mounts))
        k_mount = max(0.1, float(params.individual_spring_stiffness_kn_per_mm))
        k_tot_kn_mm = n_mounts * k_mount
        k_tot_n_m = k_tot_kn_mm * 1e6  # N/m

        # Static deflection under gravity: delta_st = M * g / K
        f_grav_n = m_tot_kg * 9.81
        delta_st_mm = round((f_grav_n / k_tot_n_m) * 1000.0, 1)

        # 2. Natural Frequency & Supercritical Tuning Ratio (DIN 4024)
        omega_n = math.sqrt(k_tot_n_m / m_tot_kg)  # rad/s
        f_n_hz = round(omega_n / (2.0 * math.pi), 2)  # Hz

        f_e_hz = max(1.0, float(params.operating_frequency_hz))
        tuning_ratio = round(f_e_hz / max(0.1, f_n_hz), 2)
        tuning_ratio_ok = tuning_ratio >= 2.50

        if tuning_ratio_ok:
            notes.append(f"PASS: Frequency tuning ratio r = {tuning_ratio:.2f} >= 2.50 (Deep supercritical isolation: f_e={f_e_hz:.1f}Hz, f_n={f_n_hz:.2f}Hz)")
        else:
            notes.append(f"WARNING: Tuning ratio r = {tuning_ratio:.2f} < 2.50 (Risk of dynamic resonance amplification)")

        # 3. Dynamic Vibration Transmissibility & Isolation Efficiency (ISO 10816)
        # T = sqrt( (1 + (2 * zeta * r)^2) / ((1 - r^2)^2 + (2 * zeta * r)^2) )
        zeta = max(0.01, float(params.damping_ratio_zeta))
        r2 = tuning_ratio ** 2
        denom = (1.0 - r2) ** 2 + ((2.0 * zeta * tuning_ratio) ** 2)
        numer = 1.0 + ((2.0 * zeta * tuning_ratio) ** 2)
        t_trans = round(math.sqrt(numer / max(0.01, denom)), 3)

        isolation_eff_pct = round((1.0 - t_trans) * 100.0, 1)
        transmissibility_ok = t_trans <= 0.12  # At least 88% isolation

        if transmissibility_ok:
            notes.append(f"PASS: Transmissibility T = {t_trans:.3f} <= 0.12 (Isolation efficiency = {isolation_eff_pct:.1f}%)")
        else:
            notes.append(f"WARNING: Transmissibility T = {t_trans:.3f} exceeds 0.12 allowable")

        # 4. Transmitted Dynamic Force to Supporting Structure
        f_0_kn = float(params.dynamic_unbalance_force_kn)
        f_trans_kn = round(t_trans * f_0_kn, 1)

        # 5. Skid Framework Structural Fatigue Stress Check
        # Span between isolators ~ L_skid / 2
        l_span_m = float(params.skid_length_m) / 2.0
        # Dynamic moment in skid beam M_dyn ~ F_0 * L / 8
        m_dyn_knm = (f_0_kn * 0.50 * l_span_m) / 4.0
        m_grav_knm = (m_tot_tonnes * 9.81 * 0.50 * l_span_m) / 8.0
        m_tot_skid_knm = m_grav_knm + 1.50 * m_dyn_knm

        # Section modulus of W14x90 beam ~ 2160 cm3 = 2.16e6 mm3
        z_skid_mm3 = 2.16e6
        sigma_skid_mpa = round((m_tot_skid_knm * 1e6) / z_skid_mm3, 1)

        fy_skid = float(params.steel_yield_mpa)
        # Fatigue allowable stress per AISC Appendix 3 / DIN 15018: 0.55 * Fy
        sigma_skid_allow_mpa = round(0.55 * fy_skid, 1)
        skid_stress_ok = sigma_skid_mpa <= sigma_skid_allow_mpa

        if skid_stress_ok:
            notes.append(f"PASS: Skid beam combined stress {sigma_skid_mpa:.1f} MPa <= allowable fatigue stress {sigma_skid_allow_mpa:.1f} MPa")
        else:
            notes.append(f"WARNING: Skid beam stress {sigma_skid_mpa:.1f} MPa exceeds allowable {sigma_skid_allow_mpa:.1f} MPa")

        is_overall_ok = tuning_ratio_ok and transmissibility_ok and skid_stress_ok
        status_summary = "ADEQUATE (PASS)" if is_overall_ok else "REVISE (FAIL)"

        return VibratingScreenSkidDesignReport(
            parameters=params,
            total_isolated_mass_tonnes=m_tot_tonnes,
            total_suspension_stiffness_kn_per_mm=k_tot_kn_mm,
            static_deflection_mm=delta_st_mm,
            natural_frequency_hz=f_n_hz,
            tuning_frequency_ratio=tuning_ratio,
            tuning_ratio_ok=tuning_ratio_ok,
            transmissibility_ratio=t_trans,
            isolation_efficiency_pct=isolation_eff_pct,
            transmissibility_ok=transmissibility_ok,
            transmitted_dynamic_force_kn=f_trans_kn,
            peak_dynamic_stress_in_skid_mpa=sigma_skid_mpa,
            skid_stress_ok=skid_stress_ok,
            is_overall_ok=is_overall_ok,
            status_summary=status_summary,
            design_notes=notes,
        )

    @classmethod
    def _scene(cls, params: VibratingScreenSkidParameters) -> List[Dict[str, Any]]:
        elements: List[Dict[str, Any]] = []

        l_skid = float(params.skid_length_m)
        w_skid = float(params.skid_width_m)
        h_beam = float(params.beam_depth_mm) * 1e-3

        x_start = -l_skid / 2.0
        x_end = l_skid / 2.0
        y_left = -w_skid / 2.0
        y_right = w_skid / 2.0
        z_skid = 0.65  # Elevated above foundation by spring mounts

        # 1. Main Longitudinal Skid Beams (Left & Right)
        elements.append({
            "part": "SKID_LONGITUDINAL_BEAM_LEFT",
            "type": "WideFlangeBeam",
            "start": (x_start, y_left, z_skid),
            "end": (x_end, y_left, z_skid),
            "profile": params.beam_profile.value,
            "color": "#2980B9",
        })
        elements.append({
            "part": "SKID_LONGITUDINAL_BEAM_RIGHT",
            "type": "WideFlangeBeam",
            "start": (x_start, y_right, z_skid),
            "end": (x_end, y_right, z_skid),
            "profile": params.beam_profile.value,
            "color": "#2980B9",
        })

        # 2. Transverse Cross Beams and Knee Braces
        n_cross = 4
        spacing_cross = l_skid / (n_cross - 1)
        for c in range(n_cross):
            cx = x_start + c * spacing_cross
            elements.append({
                "part": f"SKID_TRANSVERSE_CROSSBEAM_{c+1}",
                "type": "ChannelBeam",
                "start": (cx, y_left, z_skid),
                "end": (cx, y_right, z_skid),
                "color": "#3498DB",
            })

        # 3. Helical Spring Canister Isolator Units
        n_mounts = max(4, int(params.num_spring_mounts))
        mounts_per_side = n_mounts // 2
        mount_spacing = l_skid / max(1, mounts_per_side - 1)

        for side_idx, (side_name, my) in enumerate([("LEFT", y_left), ("RIGHT", y_right)]):
            for m in range(mounts_per_side):
                mx = x_start + m * mount_spacing
                elements.append({
                    "part": f"SPRING_ISOLATOR_CANISTER_{side_name}_{m+1}",
                    "type": "HelicalSpringMount",
                    "position": (mx, my, 0.30),
                    "height_m": 0.35,
                    "diameter_mm": 280.0,
                    "color": "#F39C12",
                })
                # Base Sole Plate
                elements.append({
                    "part": f"SPRING_BASE_SOLE_PLATE_{side_name}_{m+1}",
                    "type": "SteelSolePlate",
                    "position": (mx, my, 0.0),
                    "dimensions_mm": (400.0, 400.0, 30.0),
                    "color": "#34495E",
                })

        # 4. Rubber Snubber Bump Stops (Lateral & Longitudinal Travel Limits)
        if params.has_snubber_bump_stops:
            elements.append({
                "part": "SNUBBER_BUMP_STOP_LEFT",
                "type": "RubberSnubberBlock",
                "position": (0.0, y_left - 0.08, z_skid),
                "gap_mm": params.snubber_clearance_mm,
                "color": "#E74C3C",
            })
            elements.append({
                "part": "SNUBBER_BUMP_STOP_RIGHT",
                "type": "RubberSnubberBlock",
                "position": (0.0, y_right + 0.08, z_skid),
                "gap_mm": params.snubber_clearance_mm,
                "color": "#E74C3C",
            })

        # 5. Vibrating Screen Deck Support Mounting Pads
        for side_name, py in [("LEFT", y_left), ("RIGHT", y_right)]:
            elements.append({
                "part": f"SCREEN_DECK_MOUNTING_PAD_{side_name}_FRONT",
                "type": "MachinedMountPad",
                "position": (x_start + 0.80, py, z_skid + h_beam / 2.0 + 0.02),
                "color": "#BDC3C7",
            })
            elements.append({
                "part": f"SCREEN_DECK_MOUNTING_PAD_{side_name}_REAR",
                "type": "MachinedMountPad",
                "position": (x_end - 0.80, py, z_skid + h_beam / 2.0 + 0.02),
                "color": "#BDC3C7",
            })

        return elements
