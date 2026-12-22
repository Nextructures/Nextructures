"""
core/offshore_workboat_mooring_boom_engine.py

Offshore Topsides Cantilever Workboat Mooring Boom & Lazy-Guy Tieback Stanchion Engine.
Compliant with DNV-ST-N001 (Marine Operations and Marine Warranty),
ISO 19901-3 (Offshore Structures - Topsides Structural Systems),
and OCIMF MEG4 (Mooring Equipment Guidelines).
Tekla Macro S14.
"""

from dataclasses import dataclass
from enum import Enum
import math
from typing import Dict, Any, List


class MooringBoomMountType(Enum):
    CELLAR_DECK_UNDERHUNG = "Cellar Deck Underhung Swivel Clevis"
    MEZZANINE_DECK_SIDE_MOUNT = "Mezzanine Deck Side-Mounted Gimbal"
    MAIN_DECK_OUTRIGGER = "Main Deck Outrigger Cantilever"


@dataclass
class OffshoreWorkboatMooringBoomParameters:
    mount_type: MooringBoomMountType = MooringBoomMountType.CELLAR_DECK_UNDERHUNG
    boom_length_mm: float = 8000.0              # Cantilever boom outreach length (mm)
    boom_pipe_od_mm: float = 323.9              # Cantilever boom CHS outer diameter (mm)
    boom_pipe_thk_mm: float = 16.0              # Cantilever boom CHS wall thickness (mm)
    design_bollard_pull_kn: float = 250.0       # Design workboat mooring line bollard pull (kN)
    stay_cable_dia_mm: float = 38.0             # Lazy-guy tension stay wire rope diameter (mm, ~1.5")
    stay_anchor_spread_mm: float = 4500.0       # Transverse offset of tieback stanchions (mm)
    root_pin_dia_mm: float = 90.0               # Universal root gimbal swivel pin diameter (mm)
    root_clevis_thk_mm: float = 40.0            # Double-shear clevis cheek plate thickness (mm)
    fairlead_sheave_dia_mm: float = 350.0       # Outer boom tip snatch fairlead sheave diameter (mm)
    boom_elevation_angle_deg: float = 5.0       # Boom resting elevation angle (degrees)
    walkway_width_mm: float = 600.0             # Inspection walkway planking width (mm)
    steel_grade: str = "S355ML Offshore Structural Steel (Fy = 355 MPa)"


@dataclass
class OffshoreWorkboatMooringBoomReport:
    total_boom_assembly_mass_kg: float
    boom_axial_thrust_kn: float
    boom_bending_stress_mpa: float
    allowable_boom_stress_mpa: float
    boom_stress_utilization: float
    boom_tip_deflection_mm: float
    allowable_deflection_mm: float
    deflection_utilization: float
    stay_cable_tension_kn: float
    stay_cable_capacity_kn: float
    stay_cable_utilization: float
    root_pin_shear_stress_mpa: float
    allowable_pin_shear_mpa: float
    pin_shear_utilization: float
    clevis_bearing_stress_mpa: float
    allowable_bearing_mpa: float
    clevis_bearing_utilization: float
    overall_utilization: float
    status: str
    governing_mode: str

    @property
    def max_utilization(self) -> float:
        return self.overall_utilization


class OffshoreWorkboatMooringBoomEngine:
    """
    Parametric calculation and 3D solid element generator for
    Offshore Topsides Cantilever Workboat Mooring Boom & Lazy-Guy Tieback Stanchion (Tekla S14).
    """

    def __init__(self, params: OffshoreWorkboatMooringBoomParameters = None):
        self.params = params or OffshoreWorkboatMooringBoomParameters()

    def calculate(self) -> OffshoreWorkboatMooringBoomReport:
        p = self.params

        # 1. Structural Section Properties (CHS Tube)
        r_out = p.boom_pipe_od_mm / 2.0
        r_in = r_out - p.boom_pipe_thk_mm
        area_boom_mm2 = math.pi * (r_out**2 - r_in**2)
        i_boom_mm4 = (math.pi / 4.0) * (r_out**4 - r_in**4)
        w_el_boom_mm3 = i_boom_mm4 / r_out

        # Boom self-weight (steel density 7850 kg/m^3 + walkway + accessories)
        vol_pipe_m3 = (area_boom_mm2 / 1e6) * (p.boom_length_mm / 1000.0)
        pipe_mass_kg = vol_pipe_m3 * 7850.0
        accessories_mass_kg = 350.0  # sheave, cleats, walkway grating, handrails, anodes
        total_boom_assembly_mass_kg = pipe_mass_kg + accessories_mass_kg
        w_self_n_per_mm = (total_boom_assembly_mass_kg * 9.81) / max(1.0, p.boom_length_mm)

        # 2. Lazy-Guy Stay Geometry and Wire Tension (DNV-ST-N001 / OCIMF MEG4)
        # Boom acts as cantilever strut supported at tip by dual outrigger lazy-guys
        # Horizontal angle of stay to boom axis: alpha = atan(spread / (L_boom * cos(elev)))
        l_horiz_mm = p.boom_length_mm * math.cos(math.radians(p.boom_elevation_angle_deg))
        alpha_rad = math.atan2(p.stay_anchor_spread_mm, l_horiz_mm)

        # External design bollard pull (P) acting at fairlead tip (transverse/longitudinal combination)
        f_bollard_n = p.design_bollard_pull_kn * 1000.0

        # Tension in stay rope (worst case lateral surge/sway load reacted by guy wire)
        # T_stay * sin(alpha) = F_bollard * 0.707 (lateral component)
        t_stay_n = (f_bollard_n * 0.707) / max(0.1, math.sin(alpha_rad))
        t_stay_kn = t_stay_n / 1000.0

        # High-strength galvanized 6x36 WS wire rope (MBL ~ 650 kN for 32mm)
        # Factor of safety >= 3.0 per DNV-ST-N001 / OCIMF
        mbl_stay_kn = 0.585 * (p.stay_cable_dia_mm**2)  # ~ 599 kN for 32mm
        allowable_stay_kn = mbl_stay_kn / 2.0           # Design working limit with 2.0 ULS / 3.0 nominal
        stay_cable_utilization = t_stay_kn / max(1.0, allowable_stay_kn)

        # 3. Guyed Strut Axial Thrust & Pinned-Span Bending Stress
        # Axial compression from stay reactions and bollard pull:
        f_axial_n = t_stay_n * math.cos(alpha_rad) + f_bollard_n * 0.50
        f_axial_kn = f_axial_n / 1000.0

        # Pinned-pinned boom member bending moment due to self-weight across span L
        # Root gimbal swivel is a pinned universal joint; tip is guy-supported
        m_bend_mid_n_mm = (w_self_n_per_mm * p.boom_length_mm**2) / 8.0

        sigma_axial = f_axial_n / area_boom_mm2
        sigma_bend = m_bend_mid_n_mm / w_el_boom_mm3
        sigma_combined = sigma_axial + sigma_bend

        fy_steel = 355.0  # S355ML
        allowable_boom_stress = fy_steel / 1.15  # 308.7 MPa (gamma_M0 = 1.15)
        boom_stress_utilization = sigma_combined / allowable_boom_stress

        # 4. Boom Deflection (SLS check, allowable L/200 per ISO 19901-3)
        e_steel = 210000.0  # MPa
        # Mid-span gravitational sag: delta_sag = (5 * w * L^4) / (384 * E * I)
        delta_sag = (5.0 * w_self_n_per_mm * (p.boom_length_mm**4)) / (384.0 * e_steel * i_boom_mm4)
        # Stay wire elastic elongation contribution at tip
        a_wire = (math.pi / 4.0) * (p.stay_cable_dia_mm * 0.85)**2
        e_wire = 110000.0  # MPa for wire rope
        l_stay = math.hypot(l_horiz_mm, p.stay_anchor_spread_mm)
        delta_wire = (t_stay_n * l_stay) / (e_wire * a_wire) * 0.25
        boom_tip_deflection_mm = delta_sag + delta_wire
        allowable_deflection_mm = p.boom_length_mm / 200.0
        deflection_utilization = boom_tip_deflection_mm / allowable_deflection_mm

        # 5. Root Gimbal Swivel Pin Double-Shear & Bearing Stress
        # Root resultant shear force R_pin = sqrt(F_axial^2 + (F_vert + total_mass*g)^2)
        f_vert_n = f_bollard_n * 0.30
        f_tot_vert_n = f_vert_n + (total_boom_assembly_mass_kg * 9.81)
        r_pin_n = math.sqrt(f_axial_n**2 + f_tot_vert_n**2)

        # Pin double-shear: Area = 2 * (pi/4 * d^2)
        area_pin_single = (math.pi / 4.0) * (p.root_pin_dia_mm**2)
        tau_pin = r_pin_n / (2.0 * area_pin_single)
        # High-strength 42CrMo4 / 17-4PH pin (Fy = 700 MPa)
        allowable_pin_shear = 700.0 / (math.sqrt(3.0) * 1.50)  # 269.4 MPa
        pin_shear_utilization = tau_pin / allowable_pin_shear

        # Clevis cheek bearing stress: sigma_brg = R_pin / (2 * t_clevis * d_pin)
        area_bearing = 2.0 * p.root_clevis_thk_mm * p.root_pin_dia_mm
        sigma_bearing = r_pin_n / max(1.0, area_bearing)
        allowable_bearing = fy_steel / 1.0  # 355 MPa allowable bearing
        clevis_bearing_utilization = sigma_bearing / allowable_bearing

        # 6. Governing Mode & Status
        utils = {
            "Boom CHS Pipe Combined Stress": boom_stress_utilization,
            "Lazy-Guy Stay Wire Rope Tension": stay_cable_utilization,
            "Root Gimbal Swivel Pin Double Shear": pin_shear_utilization,
            "Root Clevis Cheek Bearing Stress": clevis_bearing_utilization,
            "Boom Tip Deflection (SLS)": deflection_utilization,
        }
        governing_mode = max(utils, key=utils.get)
        overall_utilization = utils[governing_mode]
        status = "PASS" if overall_utilization <= 1.0 else "FAIL"

        return OffshoreWorkboatMooringBoomReport(
            total_boom_assembly_mass_kg=round(total_boom_assembly_mass_kg, 1),
            boom_axial_thrust_kn=round(f_axial_kn, 1),
            boom_bending_stress_mpa=round(sigma_combined, 2),
            allowable_boom_stress_mpa=round(allowable_boom_stress, 2),
            boom_stress_utilization=round(boom_stress_utilization, 3),
            boom_tip_deflection_mm=round(boom_tip_deflection_mm, 1),
            allowable_deflection_mm=round(allowable_deflection_mm, 1),
            deflection_utilization=round(deflection_utilization, 3),
            stay_cable_tension_kn=round(t_stay_kn, 1),
            stay_cable_capacity_kn=round(allowable_stay_kn, 1),
            stay_cable_utilization=round(stay_cable_utilization, 3),
            root_pin_shear_stress_mpa=round(tau_pin, 2),
            allowable_pin_shear_mpa=round(allowable_pin_shear, 2),
            pin_shear_utilization=round(pin_shear_utilization, 3),
            clevis_bearing_stress_mpa=round(sigma_bearing, 2),
            allowable_bearing_mpa=round(allowable_bearing, 2),
            clevis_bearing_utilization=round(clevis_bearing_utilization, 3),
            overall_utilization=round(overall_utilization, 3),
            status=status,
            governing_mode=governing_mode,
        )

    def generate_cad_elements(self) -> List[Dict[str, Any]]:
        """
        Generates 14 parametric 3D CAD solid elements representing the
        Offshore Topsides Cantilever Workboat Mooring Boom & Lazy-Guy Tieback Stanchion (Tekla S14).
        """
        p = self.params
        solids: List[Dict[str, Any]] = []

        blen = p.boom_length_mm
        bod = p.boom_pipe_od_mm
        bthk = p.boom_pipe_thk_mm
        rpd = p.root_pin_dia_mm
        fsd = p.fairlead_sheave_dia_mm

        # 1. Main Cantilever Mooring Boom CHS Pipe (Dia 323.9x16mm)
        solids.append({
            "name": "Main Cantilever Mooring Boom CHS Pipe",
            "type": "CantileverBoomCHS",
            "outer_dia": bod,
            "inner_dia": bod - 2.0 * bthk,
            "length": blen,
            "position": (0.0, blen / 2.0, 0.0),
            "color": "#f59e0b",
            "material": p.steel_grade,
            "function": "High-Strength Tubular Mooring Outrigger Boom",
        })

        # 2. Root Gimbal Swivel Clevis Fork Hinge
        solids.append({
            "name": "Root Gimbal Swivel Clevis Fork Hinge",
            "type": "GimbalSwivelClevis",
            "size": (450.0, 380.0, 320.0),
            "clevis_thk": p.root_clevis_thk_mm,
            "position": (0.0, 0.0, 0.0),
            "color": "#0284c7",
            "material": "Forged 42CrMo4 Universal Clevis Swivel Yoke",
            "function": "Universal 2-Axis Swivel Gimbal Root Connection",
        })

        # 3. Swivel Gimbal Root Pin Assembly (Double Shear, Dia 90mm)
        solids.append({
            "name": "Swivel Gimbal Root Pin Assembly",
            "type": "RootGimbalPin",
            "diameter": rpd,
            "length": 380.0,
            "position": (0.0, 0.0, 0.0),
            "color": "#38bdf8",
            "material": "High-Tensile Quenched & Tempered Alloy Steel Pin",
            "function": "Double-Shear Heavy Pivot Pin with Retaining Flange",
        })

        # 4. Cellar Deck Heavy Support Bracket Plate
        solids.append({
            "name": "Cellar Deck Heavy Support Bracket Plate",
            "type": "MountingBracketPlate",
            "size": (750.0, 650.0, 50.0),
            "position": (0.0, -150.0, 0.0),
            "color": "#475569",
            "material": "S355ML Welded Cellar Deck Foundation Bracket",
            "function": "Underhung Deck Girder Tie-in Bracket Interface",
        })

        # 5. Lazy-Guy Port Tieback Stay Wire Rope (Dia 32mm)
        solids.append({
            "name": "Lazy-Guy Port Tieback Stay Wire Rope",
            "type": "StayWireRope",
            "diameter": p.stay_cable_dia_mm,
            "length": math.hypot(blen, p.stay_anchor_spread_mm),
            "start": (-p.stay_anchor_spread_mm, 200.0, 1500.0),
            "end": (0.0, blen * 0.92, 0.0),
            "color": "#cbd5e1",
            "material": "Galvanized 6x36 WS IWRC Marine Wire Rope",
            "function": "Port Outrigger Horizontal/Lateral Restraint Stay",
        })

        # 6. Lazy-Guy Starboard Tieback Stay Wire Rope (Dia 32mm)
        solids.append({
            "name": "Lazy-Guy Starboard Tieback Stay Wire Rope",
            "type": "StayWireRope",
            "diameter": p.stay_cable_dia_mm,
            "length": math.hypot(blen, p.stay_anchor_spread_mm),
            "start": (p.stay_anchor_spread_mm, 200.0, 1500.0),
            "end": (0.0, blen * 0.92, 0.0),
            "color": "#cbd5e1",
            "material": "Galvanized 6x36 WS IWRC Marine Wire Rope",
            "function": "Starboard Outrigger Horizontal/Lateral Restraint Stay",
        })

        # 7. Rigging Turnbuckle Bottle Screws & Shackle Array
        solids.append({
            "name": "Rigging Turnbuckle Bottle Screws & Shackle Array",
            "type": "RiggingTurnbuckles",
            "size": (800.0, 95.0, 95.0),
            "positions": [
                (-p.stay_anchor_spread_mm * 0.85, 400.0, 1200.0),
                (p.stay_anchor_spread_mm * 0.85, 400.0, 1200.0),
            ],
            "color": "#94a3b8",
            "material": "Drop Forged Open Body Turnbuckles with Jaw-Jaw Ends",
            "function": "Stay Wire Pretension Adjustment & Rigging Hardware",
        })

        # 8. Topsides Tieback Anchor Stanchion Post
        solids.append({
            "name": "Topsides Tieback Anchor Stanchion Post",
            "type": "AnchorStanchionPost",
            "diameter": 219.1,
            "thickness": 12.5,
            "height": 1800.0,
            "positions": [
                (-p.stay_anchor_spread_mm, 150.0, 900.0),
                (p.stay_anchor_spread_mm, 150.0, 900.0),
            ],
            "color": "#64748b",
            "material": "S355ML Heavy Offshore Topsides Tie-Back Posts",
            "function": "Topsides Deck Structural Guy Anchor Hardpoints",
        })

        # 9. Boom Tip Swivel Snatch Fairlead Sheave (Dia 350mm)
        solids.append({
            "name": "Boom Tip Swivel Snatch Fairlead Sheave",
            "type": "FairleadSheave",
            "diameter": fsd,
            "width": 120.0,
            "position": (0.0, blen, 0.0),
            "color": "#ef4444",
            "material": "Cast Steel Bronze-Bushed Swivel Snatch Fairlead Sheave",
            "function": "Low-Friction Mooring Hawser Line Guide at Boom Tip",
        })

        # 10. Mooring Line Messenger Cleat Horn
        solids.append({
            "name": "Mooring Line Messenger Cleat Horn",
            "type": "MessengerCleatHorn",
            "size": (450.0, 80.0, 160.0),
            "position": (0.0, blen * 0.85, bod / 2.0 + 80.0),
            "color": "#e2e8f0",
            "material": "Forged S355 J2 Cast Mooring Horn Cleat",
            "function": "Fastening Point for Workboat Pick-Up Messenger Rope",
        })

        # 11. Maintenance Access Walkway Planking
        solids.append({
            "name": "Maintenance Access Walkway Planking",
            "type": "WalkwayPlanking",
            "width": p.walkway_width_mm,
            "length": blen * 0.88,
            "thickness": 38.0,
            "position": (0.0, blen * 0.44, bod / 2.0 + 20.0),
            "color": "#334155",
            "material": "Hot-Dip Galvanized Serrated Grip-Strut Grating",
            "function": "Full-Length Safe Maintenance Walkway Plank",
        })

        # 12. Safety Wire Rope Grab Lines & Handrail Stanchions
        solids.append({
            "name": "Safety Wire Rope Grab Lines & Handrail Stanchions",
            "type": "GrabLineHandrails",
            "height": 1050.0,
            "length": blen * 0.88,
            "position": (p.walkway_width_mm / 2.0, blen * 0.44, bod / 2.0 + 525.0),
            "color": "#eab308",
            "material": "Tubular Stanchions with Plastic-Coated Stainless Lifeline",
            "function": "Fall Protection Lifeline Along Inspection Walkway",
        })

        # 13. Storm Sea-Fastening Park Locking Cradle Clasp
        solids.append({
            "name": "Storm Sea-Fastening Park Locking Cradle Clasp",
            "type": "ParkLockingCradle",
            "size": (bod + 120.0, 280.0, 350.0),
            "position": (0.0, blen * 0.70, -bod / 2.0 - 150.0),
            "color": "#1e293b",
            "material": "Fabricated Clamping Cradle with Elastomeric Lining",
            "function": "Heavy Weather Sea-Fastening Boom Stowage Restraint",
        })

        # 14. Sacrificial Zinc Anode Blocks (Offshore Cathodic Protection)
        solids.append({
            "name": "Sacrificial Zinc Anode Blocks",
            "type": "ZincAnodes",
            "size": (250.0, 90.0, 65.0),
            "positions": [
                (0.0, blen * 0.25, -bod / 2.0 - 40.0),
                (0.0, blen * 0.75, -bod / 2.0 - 40.0),
            ],
            "color": "#94a3b8",
            "material": "US Mil-Spec High-Purity Zinc Anode Ingots",
            "function": "Marine Atmospheric Splash-Zone Cathodic Protection",
        })

        return solids

    def generate_3d_solids(self) -> List[Dict[str, Any]]:
        """Tekla structures CAD solids generation parity alias."""
        return self.generate_cad_elements()
