"""
core/subsea_pipeline_crossing_bridge_engine.py

Subsea Pipeline Free Span Crossing Bridge Support Skid & Adjustable Wedge Jack Engine.
Compliant with DNV-ST-F101 (Submarine Pipeline Systems), ISO 13628-1, and API RP 1111.
Tekla Component 1034.
"""

from dataclasses import dataclass, field
from enum import Enum
import math
from typing import Dict, Any, List, Tuple


class WedgeJackMechanism(Enum):
    SCREW_DRIVEN_WEDGE = "ROV Screw-Driven Mechanical Wedge"
    HYDRAULIC_STEPPING_JACK = "Hydraulic Stepping Ram Jack"
    PIN_INDEXED_STRUT = "Pin-Indexed Telescopic Strut"


@dataclass
class SubseaPipelineCrossingBridgeParameters:
    pipeline_od_mm: float = 406.4                # 16" NB subsea carrier pipeline OD
    pipeline_wall_thk_mm: float = 25.4           # Heavy wall pipe thickness
    crossing_span_clearance_mm: float = 850.0    # Elevation clearance above crossed pipeline
    base_length_mm: float = 4000.0               # Foundation mudmat length
    base_width_mm: float = 2800.0                # Foundation mudmat width
    base_plate_thk_mm: float = 30.0              # Mudmat baseplate thickness
    skirt_depth_mm: float = 600.0                # Perimeter penetration skirt depth
    skirt_thk_mm: float = 14.0                   # Skirt plate thickness
    bridge_beam_profile: str = "HE 360 B"        # Cross bridge transverse support girder
    wedge_jack_type: WedgeJackMechanism = WedgeJackMechanism.SCREW_DRIVEN_WEDGE
    jack_stroke_adjustment_mm: float = 250.0     # Vertical elevation trim stroke
    pipeline_vertical_load_kn: float = 220.0     # Hydrotest flooded pipeline reaction load
    soil_undrained_shear_su_kpa: float = 35.0    # Seabed clay undrained shear strength
    pu_cradle_thk_mm: float = 35.0               # Molded elastomer cradle lining thickness
    anode_count: int = 4                         # 4 sacrificial zinc anodes
    steel_grade: str = "S355ML"


@dataclass
class SubseaPipelineCrossingBridgeReport:
    total_submerged_weight_kn: float
    total_foundation_vertical_load_kn: float
    effective_bearing_area_m2: float
    seabed_bearing_pressure_kpa: float
    allowable_bearing_capacity_kpa: float
    bearing_utilization: float
    bridge_beam_moment_knm: float
    bridge_beam_bending_stress_mpa: float
    allowable_beam_stress_mpa: float
    beam_bending_utilization: float
    jack_contact_stress_mpa: float
    allowable_jack_stress_mpa: float
    jack_utilization: float
    cradle_contact_pressure_mpa: float
    allowable_cradle_pressure_mpa: float
    cradle_contact_utilization: float
    overall_utilization: float
    status: str
    governing_mode: str


class SubseaPipelineCrossingBridgeEngine:
    """
    Parametric calculation and 3D solid element generator for
    Subsea Pipeline Free Span Crossing Bridge Support Skid (Tekla 1034).
    """

    def __init__(self, params: SubseaPipelineCrossingBridgeParameters = None):
        self.params = params or SubseaPipelineCrossingBridgeParameters()

    def calculate(self) -> SubseaPipelineCrossingBridgeReport:
        p = self.params

        # 1. Structural self-weight estimation
        # Steel density = 7850 kg/m3 (~77 kN/m3 in air, ~67 kN/m3 submerged)
        mudmat_vol = (p.base_length_mm * p.base_width_mm * p.base_plate_thk_mm) / 1e9
        skirt_perimeter = 2.0 * (p.base_length_mm + p.base_width_mm)
        skirt_vol = (skirt_perimeter * p.skirt_thk_mm * p.skirt_depth_mm) / 1e9
        structural_steel_vol = (mudmat_vol + skirt_vol) * 1.65  # Including bridge girders, stiffeners, jacks
        structural_weight_submerged_kn = structural_steel_vol * 67.0

        total_vert_load_kn = p.pipeline_vertical_load_kn + structural_weight_submerged_kn

        # 2. Seabed bearing capacity (Skempton/Hansen foundation formula)
        area_m2 = (p.base_length_mm * p.base_width_mm) / 1e6
        bearing_pressure_kpa = total_vert_load_kn / area_m2

        # Allowable ultimate bearing capacity for shallow skirted foundation: q_ult = Nc * su * sc * dc
        # Nc = 5.14, shape factor sc ~ 1.15, depth factor dc ~ 1.20 => Nc_eff ~ 7.0
        q_ult_kpa = 7.10 * p.soil_undrained_shear_su_kpa
        fos_bearing = 2.50
        q_allow_kpa = q_ult_kpa / fos_bearing
        bearing_util = bearing_pressure_kpa / max(1.0, q_allow_kpa)

        # 3. Transverse Bridge Beam Bending Stress
        # Span between twin foundation columns ~ 0.70 * base_width
        span_m = (p.base_width_mm * 0.72) / 1000.0
        # Center concentrated point load from pipeline
        m_max_knm = (p.pipeline_vertical_load_kn * span_m) / 4.0
        # Elastic section modulus for HE 360 B: Wy ~ 2400 cm3 = 2.4e-3 m3
        wy_m3 = 0.0024
        beam_bending_stress_mpa = (m_max_knm * 1000.0) / (wy_m3 * 1e6)
        allow_beam_stress_mpa = 355.0 / 1.15
        beam_util = beam_bending_stress_mpa / allow_beam_stress_mpa

        # 4. ROV Adjustable Wedge Jack Contact Stress
        # Each jack bears half the vertical load: F_jack = 0.5 * P_pipe
        f_jack_kn = (p.pipeline_vertical_load_kn * 0.55)
        # Wedge contact bearing area ~ 250 x 200 mm = 50000 mm2
        a_jack_mm2 = 50000.0
        jack_stress_mpa = (f_jack_kn * 1000.0) / a_jack_mm2
        allow_jack_stress_mpa = 250.0  # High-strength quenched bronze/steel wedge
        jack_util = jack_stress_mpa / allow_jack_stress_mpa

        # 5. Elastomer Cradle Contact Pressure
        # Effective contact arc width = 120 deg, projected contact area ~ D * L_cradle * sin(60)
        l_cradle_mm = 800.0
        a_cradle_proj_mm2 = p.pipeline_od_mm * l_cradle_mm * 0.866
        cradle_pressure_mpa = (p.pipeline_vertical_load_kn * 1000.0) / a_cradle_proj_mm2
        allow_cradle_mpa = 20.0  # Shore D60 Polyurethane allowable bearing
        cradle_util = cradle_pressure_mpa / allow_cradle_mpa

        # Overall Governing Utilization
        modes = [
            ("Seabed Geotechnical Bearing", bearing_util),
            ("Transverse Bridge Beam Flexure", beam_util),
            ("ROV Wedge Jack Bearing Stress", jack_util),
            ("Polyurethane Cradle Contact Pressure", cradle_util),
        ]
        modes.sort(key=lambda x: x[1], reverse=True)
        gov_mode, gov_util = modes[0]
        status = "PASS" if gov_util <= 1.0 else "FAIL"

        return SubseaPipelineCrossingBridgeReport(
            total_submerged_weight_kn=round(structural_weight_submerged_kn, 1),
            total_foundation_vertical_load_kn=round(total_vert_load_kn, 1),
            effective_bearing_area_m2=round(area_m2, 2),
            seabed_bearing_pressure_kpa=round(bearing_pressure_kpa, 1),
            allowable_bearing_capacity_kpa=round(q_allow_kpa, 1),
            bearing_utilization=round(bearing_util, 3),
            bridge_beam_moment_knm=round(m_max_knm, 1),
            bridge_beam_bending_stress_mpa=round(beam_bending_stress_mpa, 1),
            allowable_beam_stress_mpa=round(allow_beam_stress_mpa, 1),
            beam_bending_utilization=round(beam_util, 3),
            jack_contact_stress_mpa=round(jack_stress_mpa, 1),
            allowable_jack_stress_mpa=round(allow_jack_stress_mpa, 1),
            jack_utilization=round(jack_util, 3),
            cradle_contact_pressure_mpa=round(cradle_pressure_mpa, 2),
            allowable_cradle_pressure_mpa=round(allow_cradle_mpa, 1),
            cradle_contact_utilization=round(cradle_util, 3),
            overall_utilization=round(gov_util, 3),
            status=status,
            governing_mode=gov_mode
        )

    def generate_3d_solids(self) -> List[Dict[str, Any]]:
        """
        Generates 3D CAD solids for Viewport3D rendering and detailing parity.
        Must generate >= 12 solid elements.
        """
        p = self.params
        solids = []

        lx = p.base_length_mm
        ly = p.base_width_mm
        bp_t = p.base_plate_thk_mm
        sk_d = p.skirt_depth_mm
        sk_t = p.skirt_thk_mm
        clr_h = p.crossing_span_clearance_mm

        # 1. Main Foundation Mudmat Baseplate
        solids.append({
            "name": "mudmat_foundation_baseplate",
            "type": "box",
            "dimensions": [lx, ly, bp_t],
            "position": [0.0, 0.0, bp_t / 2.0],
            "material": p.steel_grade,
            "color": "#334155",
            "description": f"Subsea foundation mudmat baseplate ({lx:.0f}x{ly:.0f}x{bp_t:.0f} mm S355ML)"
        })

        # 2-5. Four Perimeter Blade Skirts
        solids.append({
            "name": "skirt_blade_front",
            "type": "box",
            "dimensions": [lx, sk_t, sk_d],
            "position": [0.0, -ly / 2.0 + sk_t / 2.0, -sk_d / 2.0],
            "material": p.steel_grade,
            "color": "#0284C7",
            "description": "Front longitudinal perimeter penetration blade skirt"
        })
        solids.append({
            "name": "skirt_blade_rear",
            "type": "box",
            "dimensions": [lx, sk_t, sk_d],
            "position": [0.0, ly / 2.0 - sk_t / 2.0, -sk_d / 2.0],
            "material": p.steel_grade,
            "color": "#0284C7",
            "description": "Rear longitudinal perimeter penetration blade skirt"
        })
        solids.append({
            "name": "skirt_blade_left",
            "type": "box",
            "dimensions": [sk_t, ly - 2.0 * sk_t, sk_d],
            "position": [-lx / 2.0 + sk_t / 2.0, 0.0, -sk_d / 2.0],
            "material": p.steel_grade,
            "color": "#0284C7",
            "description": "Left transverse perimeter penetration blade skirt"
        })
        solids.append({
            "name": "skirt_blade_right",
            "type": "box",
            "dimensions": [sk_t, ly - 2.0 * sk_t, sk_d],
            "position": [lx / 2.0 - sk_t / 2.0, 0.0, -sk_d / 2.0],
            "material": p.steel_grade,
            "color": "#0284C7",
            "description": "Right transverse perimeter penetration blade skirt"
        })

        # 6-7. Twin Vertical Stanchion Support Columns (Left and Right)
        col_w = 400.0
        col_h = clr_h - 150.0
        solids.append({
            "name": "vertical_stanchion_column_left",
            "type": "box",
            "dimensions": [col_w, col_w, col_h],
            "position": [-lx * 0.28, 0.0, bp_t + col_h / 2.0],
            "material": p.steel_grade,
            "color": "#475569",
            "description": "Left heavy vertical stanchion box column transferring bridge loads"
        })
        solids.append({
            "name": "vertical_stanchion_column_right",
            "type": "box",
            "dimensions": [col_w, col_w, col_h],
            "position": [lx * 0.28, 0.0, bp_t + col_h / 2.0],
            "material": p.steel_grade,
            "color": "#475569",
            "description": "Right heavy vertical stanchion box column transferring bridge loads"
        })

        # 8. Transverse Support Bridge Beam Girder (HE 360 B)
        bm_len = lx * 0.75
        solids.append({
            "name": "transverse_bridge_beam_girder",
            "type": "box",
            "dimensions": [bm_len, 300.0, 360.0],
            "position": [0.0, 0.0, bp_t + col_h + 180.0],
            "material": p.steel_grade,
            "color": "#0369A1",
            "description": f"Transverse crossing bridge beam girder ({p.bridge_beam_profile}) spanning between stanchions"
        })

        # 9-10. Dual ROV-Operated Adjustable Wedge Jacks (Left & Right)
        jack_size = 280.0
        solids.append({
            "name": "rov_adjustable_wedge_jack_left",
            "type": "box",
            "dimensions": [jack_size, jack_size, 160.0],
            "position": [-250.0, 0.0, bp_t + col_h + 360.0 + 80.0],
            "material": "Alloy Steel / Aluminium Bronze",
            "color": "#F59E0B",
            "description": "Left ROV mechanical screw-driven elevation wedge jack"
        })
        solids.append({
            "name": "rov_adjustable_wedge_jack_right",
            "type": "box",
            "dimensions": [jack_size, jack_size, 160.0],
            "position": [250.0, 0.0, bp_t + col_h + 360.0 + 80.0],
            "material": "Alloy Steel / Aluminium Bronze",
            "color": "#F59E0B",
            "description": "Right ROV mechanical screw-driven elevation wedge jack"
        })

        # 11. Polyurethane-Lined Pipeline Support Saddle Cradle
        cradle_l = 800.0
        cradle_w = p.pipeline_od_mm * 1.35
        solids.append({
            "name": "polyurethane_lined_pipeline_cradle",
            "type": "box",
            "dimensions": [cradle_w, cradle_l, 140.0],
            "position": [0.0, 0.0, bp_t + col_h + 360.0 + 160.0 + 70.0],
            "material": "Polyurethane Shore D60 Lined S355ML",
            "color": "#0284C7",
            "description": f"Molded polyurethane saddle cradle supporting \u00d8{p.pipeline_od_mm:.1f} mm carrier pipeline"
        })

        # 12. Supported Subsea Carrier Pipeline Segment
        pipe_r = p.pipeline_od_mm / 2.0
        pipe_z = bp_t + col_h + 360.0 + 160.0 + 140.0 + pipe_r
        solids.append({
            "name": "supported_subsea_carrier_pipeline",
            "type": "cylinder",
            "radius": pipe_r,
            "height": ly * 1.15,
            "position": [0.0, 0.0, pipe_z],
            "rotation": [90.0, 0.0, 0.0],
            "material": "API 5L X65 (3LPE Coated)",
            "color": "#334155",
            "description": f"Supported subsea hydrocarbon pipeline (\u00d8{p.pipeline_od_mm:.1f}x{p.pipeline_wall_thk_mm:.1f} mm)"
        })

        # 13. Sacrificial Zinc Anode Block
        solids.append({
            "name": "sacrificial_zinc_anode_block",
            "type": "box",
            "dimensions": [300.0, 150.0, 120.0],
            "position": [lx / 2.0 - 250.0, ly / 2.0 - 200.0, bp_t + 60.0],
            "material": "High-Purity Zinc MIL-A-18001K",
            "color": "#CBD5E1",
            "description": "Sacrificial zinc anode block welded to mudmat deck for cathodic protection"
        })

        return solids

    def generate_cad_elements(self) -> List[Dict[str, Any]]:
        return self.generate_3d_solids()
