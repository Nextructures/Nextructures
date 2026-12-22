"""
core/offshore_turbine_transformer_deck_engine.py

Offshore Wind Turbine Monopile Internal Suspended Transformer Deck & Elastomeric Shear Mounts Engine.
Compliant with IEC 61400-1, DNV-ST-0126 (Support Structures for Wind Turbines),
ISO 19902 (Fixed Steel Offshore Structures), and DNV-GL-SE-0436.
Tekla Macro S15.
"""

from dataclasses import dataclass
from enum import Enum
import math
from typing import Dict, Any, List


class TransformerDeckSupportType(Enum):
    SUSPENDED_RING_HANGERS = "Suspended Hanger Brackets from Monopile Flange"
    INTERNAL_GIRDER_GUSSETS = "Direct Radial Welded Gusset Girders to Shell"
    MODULAR_DROP_IN_CASSETTE = "Modular Drop-In Deck Cassette with Anti-Vibration Pads"


@dataclass
class OffshoreTurbineTransformerDeckParameters:
    monopile_inner_dia_mm: float = 7200.0       # Monopile/TP inner shell diameter (mm)
    deck_length_mm: float = 4400.0              # Primary longitudinal girder span (mm)
    deck_width_mm: float = 3600.0               # Transverse deck width (mm)
    transformer_operating_mass_tonnes: float = 28.0 # Step-up transformer operating mass (tonnes)
    transformer_oil_volume_liters: float = 4500.0   # Transformer mineral/ester oil volume (L)
    coaming_curb_height_mm: float = 350.0       # Oil spill containment bund coaming curb height (mm)
    main_girder_profile: str = "HE 400 B"       # Primary support girder profile
    girder_depth_mm: float = 400.0              # Main girder depth (mm)
    girder_flange_w_mm: float = 300.0           # Main girder flange width (mm)
    girder_flange_thk_mm: float = 24.0          # Main girder flange thickness (mm)
    girder_web_thk_mm: float = 13.5             # Main girder web thickness (mm)
    isolator_stiffness_kn_per_mm: float = 14.0  # Dynamic shear stiffness per elastomeric mount (kN/mm)
    isolator_count: int = 4                     # Number of elastomeric shear isolation mounts
    transformer_forcing_freq_hz: float = 100.0  # Hum excitation frequency (2x 50Hz grid frequency)
    wave_heave_accel_m_s2: float = 3.5          # Extreme vertical wave heave dynamic acceleration (m/s^2)
    handrail_height_mm: float = 1100.0          # Safety perimeter handrail height (mm)
    support_type: TransformerDeckSupportType = TransformerDeckSupportType.SUSPENDED_RING_HANGERS
    steel_grade: str = "S355ML High-Toughness Offshore Structural Steel"


@dataclass
class OffshoreTurbineTransformerDeckReport:
    total_deck_dead_weight_kn: float
    dynamic_vertical_load_kn: float
    girder_bending_stress_mpa: float
    allowable_bending_mpa: float
    girder_bending_utilization: float
    girder_deflection_mm: float
    allowable_deflection_mm: float
    deflection_utilization: float
    isolator_natural_freq_hz: float
    vibration_frequency_ratio: float
    vibration_isolation_efficiency: float
    vibration_utilization: float
    oil_bund_capacity_liters: float
    oil_bund_utilization: float
    overall_utilization: float
    status: str
    governing_mode: str

    @property
    def max_utilization(self) -> float:
        return self.overall_utilization


class OffshoreTurbineTransformerDeckEngine:
    """
    Parametric calculation and 3D solid element generator for
    Offshore WTG Monopile Internal Suspended Transformer Deck (Tekla S15).
    """

    def __init__(self, params: OffshoreTurbineTransformerDeckParameters = None):
        self.params = params or OffshoreTurbineTransformerDeckParameters()

    def calculate(self) -> OffshoreTurbineTransformerDeckReport:
        p = self.params
        g = 9.80665

        # 1. Structural Dead Weight & Total Dynamic Vertical Force (DNV-ST-0126)
        # 2x primary HE 400 B (approx 155 kg/m) + cross beams + grating + coaming
        primary_girder_mass = 2.0 * (p.deck_length_mm / 1000.0) * 155.3
        secondary_beams_mass = 4.0 * (p.deck_width_mm / 1000.0) * 60.0
        grating_mass = (p.deck_length_mm * p.deck_width_mm * 1e-6) * 45.0  # 45 kg/m^2 grating
        coaming_mass = (2.0 * (p.deck_length_mm + p.deck_width_mm) * 1e-3) * (p.coaming_curb_height_mm * 1e-3) * 0.008 * 7850.0

        deck_steel_mass_kg = primary_girder_mass + secondary_beams_mass + grating_mass + coaming_mass
        total_deck_dead_weight_kn = (deck_steel_mass_kg * g) / 1000.0

        # Dynamic factored vertical load on deck: (g + a_heave) * M_trans + 1.2 * W_dead
        trans_mass_kg = p.transformer_operating_mass_tonnes * 1000.0
        f_dyn_trans_kn = (trans_mass_kg * (g + p.wave_heave_accel_m_s2)) / 1000.0
        dynamic_vertical_load_kn = f_dyn_trans_kn + 1.2 * total_deck_dead_weight_kn

        # 2. Main Support Girder Section Properties & Bending Stress (Eurocode 3 / AISC 360)
        # HE 400 B section modulus Wel = approx 2880 cm^3 = 2.88e6 mm^3, I = 576.8e6 mm^4
        # Calculate exactly from dimensions:
        h = p.girder_depth_mm
        b = p.girder_flange_w_mm
        tf = p.girder_flange_thk_mm
        tw = p.girder_web_thk_mm
        hw = h - 2.0 * tf

        ixx = (b * h**3 - (b - tw) * hw**3) / 12.0
        wel = (2.0 * ixx) / h

        # 2 main girders share vertical load. 4 isolator reaction points (2 on each girder)
        load_per_girder_kn = dynamic_vertical_load_kn / 2.0
        # Load applied at 1/3 and 2/3 span points: M_max = P * a
        span_m = p.deck_length_mm / 1000.0
        m_max_knm = (load_per_girder_kn / 2.0) * (span_m / 3.0)

        girder_bending_stress_mpa = (m_max_knm * 1e6) / max(1.0, wel)
        allowable_bending_mpa = 355.0 / 1.10  # S355ML gamma_M0 = 1.10 per DNV-ST-0126
        girder_bending_utilization = girder_bending_stress_mpa / allowable_bending_mpa

        # Midspan Deflection (Serviceability Limit State under permanent gravity per DNV-ST-0126)
        e_mod = 210000.0  # MPa
        f_sls_girder_kn = (trans_mass_kg * g / 1000.0 + total_deck_dead_weight_kn) / 2.0
        p_pt_n = (f_sls_girder_kn / 2.0) * 1000.0
        a_len = p.deck_length_mm / 3.0
        l_len = p.deck_length_mm
        # Deflection under two symmetric point loads: delta = P*a*(3*L^2 - 4*a^2)/(24*E*I)
        delta_mm = (p_pt_n * a_len * (3.0 * l_len**2 - 4.0 * a_len**2)) / (24.0 * e_mod * max(1.0, ixx))
        allowable_deflection_mm = l_len / 300.0  # DNV serviceability limit L / 300
        deflection_utilization = delta_mm / max(0.1, allowable_deflection_mm)

        # 3. Elastomeric Shear Mount Vibration Isolation (ISO 10816 / IEC 61400-1)
        # K_total = N * K_each
        k_total_n_m = p.isolator_count * (p.isolator_stiffness_kn_per_mm * 1e6)
        # fn = (1 / 2*pi) * sqrt(K / M)
        fn_hz = (1.0 / (2.0 * math.pi)) * math.sqrt(k_total_n_m / max(1.0, trans_mass_kg))
        freq_ratio = p.transformer_forcing_freq_hz / max(0.1, fn_hz)
        # Isolation efficiency: eta = 1 - 1 / |r^2 - 1|
        if freq_ratio > 1.414:
            transmissibility = 1.0 / (freq_ratio**2 - 1.0)
            isolation_eff = max(0.0, 1.0 - transmissibility)
        else:
            isolation_eff = 0.0

        # We require freq_ratio >= 3.0 (i.e. fn <= 33 Hz for 100 Hz hum, yielding >88% isolation)
        vibration_utilization = 3.0 / max(0.1, freq_ratio)

        # 4. Oil Spill Containment Bund Volume Verification (MARPOL / NORSOK S-002)
        # Required bund capacity >= 110% of total oil volume
        bund_area_m2 = (p.deck_length_mm / 1000.0) * (p.deck_width_mm / 1000.0)
        bund_vol_m3 = bund_area_m2 * (p.coaming_curb_height_mm / 1000.0)
        oil_bund_capacity_liters = bund_vol_m3 * 1000.0
        required_bund_liters = 1.10 * p.transformer_oil_volume_liters
        oil_bund_utilization = required_bund_liters / max(1.0, oil_bund_capacity_liters)

        # 5. Governing Utilization & Status
        utils = {
            "Main Girder Bending Stress (HE 400 B)": girder_bending_utilization,
            "Deck Dynamic Heave Deflection": deflection_utilization,
            "Acoustic Decoupling Frequency Ratio": vibration_utilization,
            "Oil Spill Coaming Bund Capacity": oil_bund_utilization,
        }
        governing_mode = max(utils, key=utils.get)
        overall_utilization = utils[governing_mode]
        status = "PASS" if overall_utilization <= 1.0 else "FAIL"

        return OffshoreTurbineTransformerDeckReport(
            total_deck_dead_weight_kn=round(total_deck_dead_weight_kn, 2),
            dynamic_vertical_load_kn=round(dynamic_vertical_load_kn, 2),
            girder_bending_stress_mpa=round(girder_bending_stress_mpa, 2),
            allowable_bending_mpa=round(allowable_bending_mpa, 2),
            girder_bending_utilization=round(girder_bending_utilization, 3),
            girder_deflection_mm=round(delta_mm, 2),
            allowable_deflection_mm=round(allowable_deflection_mm, 2),
            deflection_utilization=round(deflection_utilization, 3),
            isolator_natural_freq_hz=round(fn_hz, 2),
            vibration_frequency_ratio=round(freq_ratio, 2),
            vibration_isolation_efficiency=round(isolation_eff * 100.0, 1),
            vibration_utilization=round(vibration_utilization, 3),
            oil_bund_capacity_liters=round(oil_bund_capacity_liters, 1),
            oil_bund_utilization=round(oil_bund_utilization, 3),
            overall_utilization=round(overall_utilization, 3),
            status=status,
            governing_mode=governing_mode,
        )

    def generate_cad_elements(self) -> List[Dict[str, Any]]:
        """
        Generates 14 parametric 3D CAD solid elements representing the
        Offshore WTG Monopile Suspended Transformer Deck & Shear Mounts (Tekla S15).
        """
        p = self.params
        solids: List[Dict[str, Any]] = []

        mp_dia = p.monopile_inner_dia_mm
        dl = p.deck_length_mm
        dw = p.deck_width_mm
        gd = p.girder_depth_mm
        ch = p.coaming_curb_height_mm

        # 1. Monopile Cylindrical Inner Shell Segment (Dia 7200mm)
        solids.append({
            "name": "Monopile Cylindrical Inner Shell Segment",
            "type": "MonopileShell",
            "diameter": mp_dia,
            "thickness": 75.0,
            "height": 2800.0,
            "position": (0.0, 0.0, 0.0),
            "color": "#475569",
            "material": "S355ML Heavy Offshore Rolled Can",
            "function": "Primary Monopile Transition Piece Structural Shell",
        })

        # 2. Four Heavy Perimeter Suspension Ring Hanger Brackets
        solids.append({
            "name": "Four Heavy Perimeter Suspension Ring Hanger Brackets",
            "type": "SuspensionHangers",
            "size": (450.0, 350.0, 750.0),
            "positions": [
                (-dl / 2.0, -dw / 2.0, gd),
                (dl / 2.0, -dw / 2.0, gd),
                (dl / 2.0, dw / 2.0, gd),
                (-dl / 2.0, dw / 2.0, gd),
            ],
            "color": "#0284c7",
            "material": "Forged Heavy Clevis Suspension Lugs",
            "function": "Monopile Shell Bolted Suspension Tie-In Brackets",
        })

        # 3. Primary Port HE 400 B Main Support Girder
        solids.append({
            "name": "Primary Port HE 400 B Main Support Girder",
            "type": "MainGirder",
            "profile": p.main_girder_profile,
            "length": dl,
            "position": (0.0, -dw / 2.0 + 200.0, 0.0),
            "color": "#0ea5e9",
            "material": p.steel_grade,
            "function": "Port Primary Longitudinal Load-Bearing Beam",
        })

        # 4. Primary Starboard HE 400 B Main Support Girder
        solids.append({
            "name": "Primary Starboard HE 400 B Main Support Girder",
            "type": "MainGirder",
            "profile": p.main_girder_profile,
            "length": dl,
            "position": (0.0, dw / 2.0 - 200.0, 0.0),
            "color": "#0ea5e9",
            "material": p.steel_grade,
            "function": "Starboard Primary Longitudinal Load-Bearing Beam",
        })

        # 5. Transverse Secondary I-Section Cross Beams
        solids.append({
            "name": "Transverse Secondary I-Section Cross Beams",
            "type": "CrossBeams",
            "size": (dw, 200.0, 260.0),
            "positions": [
                (-dl * 0.33, 0.0, 0.0),
                (0.0, 0.0, 0.0),
                (dl * 0.33, 0.0, 0.0),
            ],
            "color": "#38bdf8",
            "material": p.steel_grade,
            "function": "Transverse Grillage Stiffening Cross Girders",
        })

        # 6. Perimeter Transformer Retention Coaming Curb Bund Wall (H=350mm)
        solids.append({
            "name": "Perimeter Transformer Retention Coaming Curb Bund Wall",
            "type": "CoamingBund",
            "size": (dl, dw, ch),
            "position": (0.0, 0.0, ch / 2.0 + gd / 2.0),
            "color": "#f59e0b",
            "material": "Continuous Welded 10mm Steel Oil Containment Plate",
            "function": "MARPOL 110% Transformer Oil Spill Containment Bund",
        })

        # 7. High-Voltage Step-Up Transformer Core Body Tank (28t)
        solids.append({
            "name": "High-Voltage Step-Up Transformer Core Body Tank",
            "type": "TransformerTank",
            "size": (dl * 0.65, dw * 0.60, 2200.0),
            "position": (0.0, 0.0, 1100.0 + gd / 2.0 + ch),
            "color": "#eab308",
            "material": "66/33kV Cast Resin / Mineral Oil Sealed Transformer",
            "function": "Turbine Grid Step-Up Power Transformer Assembly",
        })

        # 8. Four Heavy-Duty Elastomeric Acoustic Decoupling Shear Mounts
        solids.append({
            "name": "Four Heavy-Duty Elastomeric Acoustic Decoupling Shear Mounts",
            "type": "ElastomericMounts",
            "diameter": 280.0,
            "height": 140.0,
            "positions": [
                (-dl * 0.25, -dw * 0.25, gd / 2.0 + 70.0),
                (dl * 0.25, -dw * 0.25, gd / 2.0 + 70.0),
                (dl * 0.25, dw * 0.25, gd / 2.0 + 70.0),
                (-dl * 0.25, dw * 0.25, gd / 2.0 + 70.0),
            ],
            "color": "#1e293b",
            "material": "Chloroprene Rubber Layered with Steel Interleaves",
            "function": "100Hz Vibration Isolation & Structural Resonance Barrier",
        })

        # 9. Non-Slip Galvanized Safety Grating Deck Floor
        solids.append({
            "name": "Non-Slip Galvanized Safety Grating Deck Floor",
            "type": "GratingFloor",
            "size": (dl, dw, 38.0),
            "position": (0.0, 0.0, gd / 2.0 + 19.0),
            "color": "#64748b",
            "material": "Serrated Hot-Dip Galvanized Safety Grating",
            "function": "Personnel Walking Deck & Walkway Access Surface",
        })

        # 10. High-Voltage Cable Entry Transit Frame Slots
        solids.append({
            "name": "High-Voltage Cable Entry Transit Frame Slots",
            "type": "CableTransitFrame",
            "size": (600.0, 300.0, 200.0),
            "position": (dl / 2.0 - 450.0, 0.0, gd / 2.0),
            "color": "#ec4899",
            "material": "Roxtec E-Class Fire & Gas Tight Cable Transit Sealing",
            "function": "66kV High-Voltage Export Cable Pass-Through Penetration",
        })

        # 11. Coaming Oil Drain Emergency Needle Valve
        solids.append({
            "name": "Coaming Oil Drain Emergency Needle Valve",
            "type": "DrainValve",
            "size": (120.0, 120.0, 160.0),
            "position": (-dl / 2.0 + 150.0, -dw / 2.0 + 150.0, gd / 2.0 + ch / 2.0),
            "color": "#ef4444",
            "material": "316L Stainless Steel Locked-Closed Sampling Valve",
            "function": "Controlled Sump Drainage & Oil Sampling Cock",
        })

        # 12. Perimeter Safety Handrail Stanchions & Kickplate (H=1100mm)
        solids.append({
            "name": "Perimeter Safety Handrail Stanchions & Kickplate",
            "type": "HandrailBarrier",
            "height": p.handrail_height_mm,
            "length": 2.0 * (dl + dw),
            "position": (0.0, 0.0, gd / 2.0 + p.handrail_height_mm / 2.0),
            "color": "#cbd5e1",
            "material": "Galvanized Steel Tubular Handrails with 150mm Kickplate",
            "function": "Fall Protection Perimeter Guard per NORSOK S-002",
        })

        # 13. Transformer Earthing Grounding Copper Busbar Bosses
        solids.append({
            "name": "Transformer Earthing Grounding Copper Busbar Bosses",
            "type": "EarthingBoss",
            "size": (100.0, 50.0, 30.0),
            "positions": [
                (-dl / 2.0 + 200.0, dw / 2.0 - 200.0, gd / 2.0 + 40.0),
                (dl / 2.0 - 200.0, -dw / 2.0 + 200.0, gd / 2.0 + 40.0),
            ],
            "color": "#b45309",
            "material": "Electrolytic High-Conductivity Copper Busbar Terminals",
            "function": "Direct Low-Impedance Monopile Earthing Ground Bond",
        })

        # 14. Four Heavy Rigging Lifting Lugs & Pad Plates
        solids.append({
            "name": "Four Heavy Rigging Lifting Lugs & Pad Plates",
            "type": "LiftingPadeyes",
            "size": (200.0, 35.0, 240.0),
            "positions": [
                (-dl * 0.40, -dw * 0.40, gd / 2.0 + ch + 50.0),
                (dl * 0.40, -dw * 0.40, gd / 2.0 + ch + 50.0),
                (dl * 0.40, dw * 0.40, gd / 2.0 + ch + 50.0),
                (-dl * 0.40, dw * 0.40, gd / 2.0 + ch + 50.0),
            ],
            "color": "#22c55e",
            "material": "Forged Structural Padeyes S355ML with Cheek Washers",
            "function": "Modular Factory Pre-Outfitting Offshore Crane Lift Eyes",
        })

        return solids

    def generate_3d_solids(self) -> List[Dict[str, Any]]:
        """Tekla structures CAD solids generation parity alias."""
        return self.generate_cad_elements()
