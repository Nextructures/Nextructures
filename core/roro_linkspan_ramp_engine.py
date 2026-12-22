"""
core/roro_linkspan_ramp_engine.py

Design and 3D modeling engine for Marine Quayside Ro-Ro Ferry Linkspan Ramp
& Hydraulic Kingpost Pivot Hinge (Tekla Component 1071).
Compliant with BS 6349 (Maritime Structures), PIANC MarCom WG 152, EN 1993-2 (Steel Bridges), and EN 1992-1-1.
"""

import math
from dataclasses import dataclass
from enum import Enum
from typing import List, Dict, Any, Tuple, Optional


class LinkspanSupportType(str, Enum):
    HYDRAULIC_SUSPENDED = "HYDRAULIC_SUSPENDED"         # Seaward end suspended by hydraulic kingpost cylinders
    BUOYANCY_PONTOON = "BUOYANCY_PONTOON"               # Semi-floating linkspan with submerged buoyancy chamber
    WINCH_COUNTERWEIGHT = "WINCH_COUNTERWEIGHT"         # Overhead cable winch tower with counterweights


@dataclass
class RoRoLinkspanRampParameters:
    """Design parameters for Quayside Ro-Ro Ferry Linkspan Ramp (Component 1071)."""
    support_type: LinkspanSupportType = LinkspanSupportType.HYDRAULIC_SUSPENDED
    steel_grade: str = "S355K2 (fy=355 MPa)"
    steel_yield_mpa: float = 355.0
    pin_material_grade: str = "Forged 42CrMo4 QT (fy=750 MPa)"
    pin_yield_mpa: float = 750.0

    # Overall Linkspan Ramp Dimensions
    ramp_span_length_m: float = 32.0                    # Clear linkspan bridge span length (m)
    carriageway_width_m: float = 8.5                    # Roadway width between crash barriers (m)
    overall_deck_width_m: float = 10.5                  # Total deck width including walkways (m)
    articulation_angle_deg: float = 6.0                 # Tidal elevation operational slope (+/- deg)

    # Shore Pivot Hinge & Bearing Pedestals
    hinge_pin_dia_mm: float = 280.0                     # Heavy forged alloy pivot pin OD (mm)
    hinge_pin_length_mm: float = 1100.0                 # Pivot pin length across bearing cheeks (mm)
    pedestal_bearing_width_mm: float = 400.0            # Cast steel bearing saddle width (mm)
    pedestal_base_plate_length_mm: float = 1600.0       # Bankseat embed base plate length (mm)
    pedestal_base_plate_width_mm: float = 900.0         # Bankseat embed base plate width (mm)
    pedestal_anchor_count: int = 8                      # Number of M56 Grade 8.8 anchor rods per pedestal

    # Main Longitudinal Box Girders
    box_girder_depth_mm: float = 2200.0                 # Main longitudinal box girder depth (mm)
    box_girder_width_mm: float = 1000.0                 # Each box girder width (mm)
    box_web_thk_mm: float = 20.0                        # Web plate thickness (mm)
    box_flange_thk_mm: float = 35.0                     # Flange plate thickness (mm)
    box_girder_spacing_mm: float = 5500.0               # Center-to-center girder spacing (mm)

    # Transverse Cross-Girders & Deck Plate
    cross_girder_spacing_m: float = 3.2                 # Transverse cross-girder spacing (m)
    cross_girder_depth_mm: float = 700.0                # Transverse I-beam cross-girder depth (mm)
    deck_plate_thk_mm: float = 16.0                     # Orthotropic steel roadway deck plate thickness (mm)

    # Articulated Seaward Transition Toe Flaps
    toe_flap_length_mm: float = 2800.0                  # Seaward transition finger flap length (mm)
    toe_flap_thk_mm: float = 30.0                       # Finger flap steel plate thickness (mm)
    toe_flap_count: int = 6                             # Number of articulated finger flap segments

    # Hydraulic Suspension Kingpost Lugs
    kingpost_lift_lug_thk_mm: float = 70.0              # Twin hoist cylinder lift lug thickness (mm)
    kingpost_pin_dia_mm: float = 220.0                  # Hydraulic cylinder clevis pin diameter (mm)

    # Quayside Concrete Abutment
    concrete_fck_mpa: float = 40.0                      # Bankseat concrete compressive strength (MPa)

    # Live Vehicle Loading (BS 6349 / EN 1993-2)
    design_vehicle_weight_tonnes: float = 60.0          # Max freight trailer combination (tonnes)
    abnormal_axle_load_kn: float = 200.0                # Max single axle contact load (kN)
    shore_reaction_uls_kn: float = 4200.0               # Factored vertical ULS shore reaction at hinge (kN)


@dataclass
class RoRoLinkspanRampReport:
    """Calculated engineering checks and capacity ratios for Component 1071."""
    hinge_pin_shear_stress_mpa: float
    allowable_pin_shear_mpa: float
    hinge_pin_shear_utilization: float

    pedestal_bearing_stress_mpa: float
    allowable_pedestal_bearing_mpa: float
    pedestal_bearing_utilization: float

    concrete_bearing_stress_mpa: float
    allowable_concrete_bearing_mpa: float
    concrete_bearing_utilization: float

    box_girder_bending_stress_mpa: float
    allowable_girder_bending_mpa: float
    girder_bending_utilization: float

    live_load_deflection_mm: float
    allowable_deflection_mm: float
    deflection_utilization: float

    deck_plate_local_stress_mpa: float
    deck_plate_utilization: float

    toe_flap_shear_utilization: float

    is_adequate: bool
    status_summary: str


class RoRoLinkspanRampEngine:
    """
    Marine Quayside Ro-Ro Ferry Linkspan Ramp & Kingpost Pivot Hinge (Tekla Component 1071).
    Performs BS 6349 / EN 1993-2 shore hinge pin double shear, cast pedestal bearing stress,
    concrete bankseat bearing, longitudinal box girder flexure & deflection (L/500),
    and orthotropic deck local tire contact patch verification.
    """

    def __init__(self, params: Optional[RoRoLinkspanRampParameters] = None):
        self.params = params or RoRoLinkspanRampParameters()

    def calculate(self, params: Optional[RoRoLinkspanRampParameters] = None) -> RoRoLinkspanRampReport:
        p = params or self.params
        r_vert_n = p.shore_reaction_uls_kn * 1000.0

        # 1. Shore Pivot Hinge Pin Double Shear (EN 1993-2 / BS 6349)
        # Shared between 2 main bearing pedestals: R_ped = R_vert / 2
        r_ped_n = r_vert_n * 0.5
        a_pin_mm2 = (math.pi / 4.0) * (p.hinge_pin_dia_mm ** 2)
        # Double shear planes per pedestal
        tau_pin_mpa = r_ped_n / (2.0 * a_pin_mm2)
        allow_pin_shear = (p.pin_yield_mpa / math.sqrt(3.0)) / 1.15
        pin_shear_util = tau_pin_mpa / max(allow_pin_shear, 1.0)

        # 2. Cast Steel Pedestal Bearing Stress
        sigma_ped_bearing_mpa = r_ped_n / (p.hinge_pin_dia_mm * p.pedestal_bearing_width_mm)
        allow_ped_bearing = (1.5 * p.steel_yield_mpa) / 1.15
        ped_bearing_util = sigma_ped_bearing_mpa / max(allow_ped_bearing, 1.0)

        # 3. Quayside Concrete Bankseat Bearing Stress (EN 1992-1-1)
        a_base_mm2 = p.pedestal_base_plate_length_mm * p.pedestal_base_plate_width_mm
        sigma_conc_mpa = r_ped_n / max(a_base_mm2, 1.0)
        allow_conc_bearing = (0.85 * p.concrete_fck_mpa) / 1.50
        conc_bearing_util = sigma_conc_mpa / max(allow_conc_bearing, 1.0)

        # 4. Main Longitudinal Box Girder Flexural Bending & Deflection
        # Span length in mm
        span_mm = p.ramp_span_length_m * 1000.0
        # Estimated dead load w_dl ~ 35 kN/m per girder
        # Factored mid-span bending moment
        w_dl_n_mm = 35.0  # N/mm
        p_truck_n = (p.design_vehicle_weight_tonnes * 9.81 * 1000.0) * 0.60 * 1.35  # factored truck per girder
        m_ed_nmm = (w_dl_n_mm * (span_mm ** 2) / 8.0) + (p_truck_n * span_mm / 4.0)
        
        # Section modulus of 1 box girder: 2 webs + 2 flanges
        d_g = p.box_girder_depth_mm
        b_g = p.box_girder_width_mm
        tf = p.box_flange_thk_mm
        tw = p.box_web_thk_mm
        i_box_mm4 = 2.0 * ((tw * (d_g ** 3)) / 12.0) + 2.0 * (b_g * tf * ((d_g * 0.5) ** 2))
        z_box_mm3 = i_box_mm4 / (d_g * 0.5)
        sigma_box_mpa = m_ed_nmm / max(z_box_mm3, 1.0)
        allow_box_mpa = p.steel_yield_mpa / 1.10
        box_bending_util = sigma_box_mpa / max(allow_box_mpa, 1.0)

        # Live load deflection check: delta_LL <= L / 500
        es_mpa = 210000.0
        p_truck_unfactored_n = p.design_vehicle_weight_tonnes * 9.81 * 1000.0 * 0.5
        delta_ll_mm = (p_truck_unfactored_n * (span_mm ** 3)) / (48.0 * es_mpa * max(i_box_mm4, 1.0))
        allow_delta_mm = span_mm / 500.0
        deflection_util = delta_ll_mm / max(allow_delta_mm, 1.0)

        # 5. Orthotropic Deck Plate Local Wheel Patch Flexure
        # Wheel load 100 kN spread over 300x300 mm patch, cross-girder span ~ 700 mm
        p_wheel_n = (p.abnormal_axle_load_kn * 0.5) * 1000.0
        m_patch_nmm = (p_wheel_n * 600.0) / 8.0  # approximate strip bending
        z_plate_mm3 = (1000.0 * (p.deck_plate_thk_mm ** 2)) / 6.0  # per 1m width
        sigma_deck_mpa = m_patch_nmm / max(z_plate_mm3, 1.0)
        allow_deck_mpa = p.steel_yield_mpa / 1.05
        deck_util = sigma_deck_mpa / max(allow_deck_mpa, 1.0)

        # 6. Articulated Toe Flap Shear Utilization
        flap_shear_n = p_wheel_n / max(p.toe_flap_count, 1)
        a_flap_shear_mm2 = (p.carriageway_width_m * 1000.0 / p.toe_flap_count) * p.toe_flap_thk_mm
        tau_flap_mpa = flap_shear_n / max(a_flap_shear_mm2, 1.0)
        allow_flap_shear = (p.steel_yield_mpa / math.sqrt(3.0)) / 1.10
        flap_util = tau_flap_mpa / max(allow_flap_shear, 1.0)

        is_adequate = (
            pin_shear_util <= 1.0 and
            ped_bearing_util <= 1.0 and
            conc_bearing_util <= 1.0 and
            box_bending_util <= 1.0 and
            deflection_util <= 1.0 and
            deck_util <= 1.0 and
            flap_util <= 1.0
        )

        status = (
            f"Ro-Ro Linkspan 1071 Status: Pin Shear={tau_pin_mpa:.1f}MPa (util={pin_shear_util:.2f}), "
            f"Girder Bending={sigma_box_mpa:.1f}MPa (util={box_bending_util:.2f}), "
            f"Deflection={delta_ll_mm:.1f}mm (util={deflection_util:.2f}), "
            f"Concrete Brg={sigma_conc_mpa:.1f}MPa (util={conc_bearing_util:.2f}) -> {'ADEQUATE' if is_adequate else 'REVIEW NEEDED'}"
        )

        return RoRoLinkspanRampReport(
            hinge_pin_shear_stress_mpa=round(tau_pin_mpa, 2),
            allowable_pin_shear_mpa=round(allow_pin_shear, 2),
            hinge_pin_shear_utilization=round(pin_shear_util, 3),
            pedestal_bearing_stress_mpa=round(sigma_ped_bearing_mpa, 2),
            allowable_pedestal_bearing_mpa=round(allow_ped_bearing, 2),
            pedestal_bearing_utilization=round(ped_bearing_util, 3),
            concrete_bearing_stress_mpa=round(sigma_conc_mpa, 2),
            allowable_concrete_bearing_mpa=round(allow_conc_bearing, 2),
            concrete_bearing_utilization=round(conc_bearing_util, 3),
            box_girder_bending_stress_mpa=round(sigma_box_mpa, 2),
            allowable_girder_bending_mpa=round(allow_box_mpa, 2),
            girder_bending_utilization=round(box_bending_util, 3),
            live_load_deflection_mm=round(delta_ll_mm, 2),
            allowable_deflection_mm=round(allow_delta_mm, 2),
            deflection_utilization=round(deflection_util, 3),
            deck_plate_local_stress_mpa=round(sigma_deck_mpa, 2),
            deck_plate_utilization=round(deck_util, 3),
            toe_flap_shear_utilization=round(flap_util, 3),
            is_adequate=is_adequate,
            status_summary=status,
        )

    def generate_cad_elements(
        self,
        origin: Tuple[float, float, float] = (0.0, 0.0, 0.0),
        params: Optional[RoRoLinkspanRampParameters] = None
    ) -> List[Dict[str, Any]]:
        """Generates 3D CAD parametric geometry elements for the Ro-Ro ferry linkspan ramp."""
        p = params or self.params
        ox, oy, oz = origin
        elements: List[Dict[str, Any]] = []

        span_mm = p.ramp_span_length_m * 1000.0
        half_spacing = p.box_girder_spacing_mm * 0.5

        # 1. Reinforced Concrete Quayside Abutment Bankseat
        elements.append({
            "name": "Concrete Bankseat Abutment",
            "type": "CONCRETE_STRUCTURE",
            "origin": [ox - 1200.0, oy - p.overall_deck_width_m * 500.0 - 500.0, oz - 1500.0],
            "dimensions": [2400.0, p.overall_deck_width_m * 1000.0 + 1000.0, 1500.0],
            "material": f"Marine Mass Concrete C{p.concrete_fck_mpa:.0f}",
            "color": "#64748b",  # Concrete Gray
            "description": f"Quayside concrete bankseat seat recess C{p.concrete_fck_mpa:.0f}",
        })

        # 2. Quayside Steel Bedding Sole Plates with Anchor Bolt Arrays (Pair)
        sole_positions = [
            [ox, oy - half_spacing, oz],
            [ox, oy + half_spacing, oz],
        ]
        elements.append({
            "name": "Hinge Bedding Sole Plates",
            "type": "SOLE_PLATES_ARRAY",
            "positions": sole_positions,
            "dimensions": [p.pedestal_base_plate_length_mm, p.pedestal_base_plate_width_mm, 50.0],
            "anchor_count": p.pedestal_anchor_count,
            "material": "S355K2 Bedding Plate",
            "color": "#334155",  # Charcoal Plate
            "description": f"Twin machined bedding sole plates with {p.pedestal_anchor_count}x M56 anchor rods",
        })

        # 3. Cast Steel Shore Hinge Pedestal Bearing Housings (Pair)
        elements.append({
            "name": "Hinge Pedestal Bearing Housings",
            "type": "BEARING_HOUSINGS",
            "positions": [
                [ox, oy - half_spacing, oz + 50.0],
                [ox, oy + half_spacing, oz + 50.0],
            ],
            "dimensions": [900.0, p.pedestal_bearing_width_mm, 850.0],
            "bore_diameter": p.hinge_pin_dia_mm + 4.0,
            "material": "Cast Steel G20Mn5",
            "color": "#475569",  # Slate Cast Steel
            "description": f"Cast steel shore pivot bearing pedestals with machined \u00d8{p.hinge_pin_dia_mm:.0f}mm bores",
        })

        # 4. Heavy Forged Alloy Shore Pivot Hinge Pins
        elements.append({
            "name": "Forged Alloy Shore Hinge Pins",
            "type": "HINGE_PINS_PAIR",
            "positions": [
                [ox, oy - half_spacing, oz + 500.0],
                [ox, oy + half_spacing, oz + 500.0],
            ],
            "diameter": p.hinge_pin_dia_mm,
            "length": p.hinge_pin_length_mm,
            "axis": [0.0, 1.0, 0.0],
            "material": p.pin_material_grade,
            "color": "#ef4444",  # Red High-Strength Hinge Pins
            "description": f"Twin alloy forged pivot pins \u00d8{p.hinge_pin_dia_mm:.0f}x{p.hinge_pin_length_mm:.0f}mm (fy={p.pin_yield_mpa:.0f}MPa)",
        })

        # 5. Twin Longitudinal Heavy Steel Box Girders
        elements.append({
            "name": "Twin Longitudinal Steel Box Girders",
            "type": "TWIN_BOX_GIRDERS",
            "spans": [
                {
                    "start": [ox, oy - half_spacing, oz + 500.0],
                    "end": [ox + span_mm, oy - half_spacing, oz + 500.0],
                },
                {
                    "start": [ox, oy + half_spacing, oz + 500.0],
                    "end": [ox + span_mm, oy + half_spacing, oz + 500.0],
                },
            ],
            "depth": p.box_girder_depth_mm,
            "width": p.box_girder_width_mm,
            "web_thickness": p.box_web_thk_mm,
            "flange_thickness": p.box_flange_thk_mm,
            "material": p.steel_grade,
            "color": "#0284c7",  # Structural Marine Blue
            "description": f"Twin longitudinal box girders {p.box_girder_depth_mm:.0f}x{p.box_girder_width_mm:.0f}mm L={p.ramp_span_length_m:.1f}m",
        })

        # 6. Transverse I-Beam Cross-Girders (Array along span)
        cg_count = int(span_mm / (p.cross_girder_spacing_m * 1000.0))
        cg_positions = []
        for i in range(cg_count + 1):
            gx = ox + i * (p.cross_girder_spacing_m * 1000.0)
            cg_positions.append([gx, oy, oz + 500.0 + p.box_girder_depth_mm * 0.5 - p.cross_girder_depth_mm * 0.5])

        elements.append({
            "name": "Transverse Deck Cross-Girders",
            "type": "CROSS_GIRDERS_ARRAY",
            "positions": cg_positions,
            "count": len(cg_positions),
            "depth": p.cross_girder_depth_mm,
            "length": p.box_girder_spacing_mm,
            "spacing_m": p.cross_girder_spacing_m,
            "material": p.steel_grade,
            "color": "#38bdf8",  # Sky Blue Cross Beams
            "description": f"{len(cg_positions)}x Transverse deck cross-girders at {p.cross_girder_spacing_m:.1f}m centers",
        })

        # 7. Orthotropic Steel Roadway Deck Plate with Lane Markings
        elements.append({
            "name": "Orthotropic Roadway Steel Deck",
            "type": "ROADWAY_DECK_PLATE",
            "origin": [ox, oy - p.carriageway_width_m * 500.0, oz + 500.0 + p.box_girder_depth_mm * 0.5],
            "dimensions": [span_mm, p.carriageway_width_m * 1000.0, p.deck_plate_thk_mm],
            "material": "S355K2 with High-Friction Bauxite Surfacing",
            "color": "#1e293b",  # Asphalt Dark Deck
            "description": f"Orthotropic steel roadway deck plate t={p.deck_plate_thk_mm:.0f}mm with anti-skid overlay",
        })

        # 8. Articulated Seaward Transition Toe Finger Flaps
        flap_w = (p.carriageway_width_m * 1000.0) / p.toe_flap_count
        flap_coords = []
        for i in range(p.toe_flap_count):
            fy = oy - (p.carriageway_width_m * 500.0) + i * flap_w
            flap_coords.append([ox + span_mm, fy, oz + 500.0 + p.box_girder_depth_mm * 0.5])

        elements.append({
            "name": "Seaward Articulated Toe Finger Flaps",
            "type": "TOE_FLAPS_ARRAY",
            "positions": flap_coords,
            "flap_count": p.toe_flap_count,
            "dimensions": [p.toe_flap_length_mm, flap_w - 20.0, p.toe_flap_thk_mm],
            "material": "High-Strength Hardox / S460 Articulated Steel",
            "color": "#eab308",  # Yellow Transition Flaps
            "description": f"{p.toe_flap_count}x Articulated toe finger flaps L={p.toe_flap_length_mm:.0f}mm t={p.toe_flap_thk_mm:.0f}mm",
        })

        # 9. Hydraulic Hoist Suspension Kingpost Lift Lugs
        lug_positions = [
            [ox + span_mm - 1500.0, oy - half_spacing, oz + 500.0 + p.box_girder_depth_mm * 0.5 + 400.0],
            [ox + span_mm - 1500.0, oy + half_spacing, oz + 500.0 + p.box_girder_depth_mm * 0.5 + 400.0],
        ]
        elements.append({
            "name": "Hydraulic Hoist Suspension Lugs",
            "type": "KINGPOST_LIFT_LUGS",
            "positions": lug_positions,
            "thickness": p.kingpost_lift_lug_thk_mm,
            "pin_diameter": p.kingpost_pin_dia_mm,
            "material": "Forged Alloy S460ML",
            "color": "#f97316",  # Orange Hoist Lugs
            "description": f"Twin hydraulic cylinder hoist clevis lugs with \u00d8{p.kingpost_pin_dia_mm:.0f}mm pins",
        })

        # 10. Heavy Vehicle Crash Barriers & Safety Handrails
        elements.append({
            "name": "Vehicle Crash Barriers & Handrails",
            "type": "CRASH_BARRIER_SYSTEM",
            "lines": [
                {
                    "start": [ox, oy - p.carriageway_width_m * 500.0 - 50.0, oz + 500.0 + p.box_girder_depth_mm * 0.5],
                    "end": [ox + span_mm, oy - p.carriageway_width_m * 500.0 - 50.0, oz + 500.0 + p.box_girder_depth_mm * 0.5],
                },
                {
                    "start": [ox, oy + p.carriageway_width_m * 500.0 + 50.0, oz + 500.0 + p.box_girder_depth_mm * 0.5],
                    "end": [ox + span_mm, oy + p.carriageway_width_m * 500.0 + 50.0, oz + 500.0 + p.box_girder_depth_mm * 0.5],
                },
            ],
            "height_mm": 1100.0,
            "material": "Galvanized Steel EN 1317 H4b Barrier",
            "color": "#cbd5e1",  # Light Silver Steel Barrier
            "description": "Heavy Ro-Ro vehicle containment crash barrier H4b with integrated pedestrian mesh",
        })

        return elements
