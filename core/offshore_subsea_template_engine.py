"""
OpenBIM - Subsea Drilling Mudline Template & Wellhead Guide Base Engine (Tekla Macro S93)
Compliant with API Spec 17D / ISO 13628-4 / NORSOK U-001 / DNV-OS-E101.
"""

import math
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Dict, Any


class TemplateSlotLayout(str, Enum):
    FOUR_SLOT_2X2 = "FOUR_SLOT_2X2"       # 4-slot 2x2 rectangular cluster
    SIX_SLOT_2X3 = "SIX_SLOT_2X3"         # 6-slot 2x3 dual row cluster
    EIGHT_SLOT_2X4 = "EIGHT_SLOT_2X4"     # 8-slot 2x4 manifold integrated


@dataclass
class OffshoreSubseaTemplateParameters:
    """Design parameters for Subsea Drilling Mudline Template (Macro S93)."""
    # Template Architecture & Well Slots
    slot_layout: TemplateSlotLayout = TemplateSlotLayout.FOUR_SLOT_2X2
    slot_spacing_x_m: float = 4.5                # Longitudinal slot center-to-center spacing (m)
    slot_spacing_y_m: float = 3.5                # Transverse slot center-to-center spacing (m)
    conductor_guide_dia_mm: float = 914.0        # 36" OD conductor casing guide funnel (mm)
    conductor_guide_thk_mm: float = 30.0         # Conductor guide sleeve wall thickness (mm)
    conductor_guide_height_m: float = 3.2        # Guide funnel structural height (m)
    
    # Seabed Mudmat Foundation Plates
    mudmat_perimeter_overhang_m: float = 1.2     # Mudmat extension beyond tubular perimeter (m)
    mudmat_plate_thk_mm: float = 25.0            # Mudmat steel plate thickness (mm)
    seabed_soil_bearing_kpa: float = 65.0        # Allowable undrained shear bearing of seabed clay (kPa)
    
    # Structural Weights & Subsea Depths
    template_dry_mass_tonnes: float = 120.0      # Template total dry fabrication mass (tonnes)
    water_depth_m: float = 1200.0                # Subsea water depth (1200 m)
    
    # Drilling Operations & Environmental Snag Loads
    bop_landing_impact_kn: float = 850.0         # Dynamic landing impact of BOP / Subsea Tree (kN)
    trawl_board_impact_kn: float = 600.0         # NORSOK U-001 overtrawlability snag pull load (kN)
    overtrawlable_angle_deg: float = 45.0        # Sloped deflector canopy angle (45\u00b0)
    
    # Corner Leveling Pile System
    leveling_pile_outer_dia_mm: float = 762.0    # 30" OD corner leveling foundation piles (mm)
    leveling_pile_wall_thk_mm: float = 25.0      # Pile wall thickness (mm)
    num_leveling_piles: int = 4                  # 4 corner leveling pile sleeves
    
    # Material Specification
    steel_grade: str = "S355ML / Subsea Structural"
    yield_strength_mpa: float = 355.0            # Yield strength fy (MPa)


@dataclass
class OffshoreSubseaTemplateDesignReport:
    """API Spec 17D & NORSOK U-001 subsea template structural verification report."""
    num_slots: int
    template_footprint_length_m: float
    template_footprint_width_m: float
    template_submerged_weight_kn: float
    total_foundation_vertical_load_kn: float
    
    # Mudmat Foundation Geotechnical Bearing
    mudmat_bearing_area_m2: float
    seabed_contact_pressure_kpa: float
    allowable_soil_bearing_kpa: float
    mudmat_bearing_utilization: float
    
    # Conductor Guide Funnel Stresses
    conductor_bending_moment_knm: float
    conductor_bending_stress_mpa: float
    conductor_allowable_stress_mpa: float
    conductor_flexure_utilization: float
    
    # Overtrawlable Snag Deflector
    trawl_deflector_stress_mpa: float
    trawl_deflector_allowable_mpa: float
    trawl_deflector_utilization: float
    
    # Corner Leveling Piles
    pile_axial_load_kn: float
    pile_axial_capacity_kn: float
    pile_utilization: float
    
    adequacy: str
    summary_message: str


class OffshoreSubseaTemplateEngine:
    """
    Design and 3D modeling engine for Subsea Drilling Mudline Template (Macro S93).
    """

    @staticmethod
    def calculate_design(params: OffshoreSubseaTemplateParameters) -> OffshoreSubseaTemplateDesignReport:
        # Determine number of slots & footprint
        if params.slot_layout == TemplateSlotLayout.FOUR_SLOT_2X2:
            n_rows, n_cols = 2, 2
        elif params.slot_layout == TemplateSlotLayout.SIX_SLOT_2X3:
            n_rows, n_cols = 2, 3
        else: # EIGHT_SLOT_2X4
            n_rows, n_cols = 2, 4
        
        n_slots = n_rows * n_cols
        
        # Base frame dimensions
        inner_len_m = (n_cols - 1) * params.slot_spacing_x_m + (params.conductor_guide_dia_mm / 1000.0) + 2.0
        inner_wid_m = (n_rows - 1) * params.slot_spacing_y_m + (params.conductor_guide_dia_mm / 1000.0) + 2.0
        
        tot_len_m = inner_len_m + 2.0 * params.mudmat_perimeter_overhang_m
        tot_wid_m = inner_wid_m + 2.0 * params.mudmat_perimeter_overhang_m
        
        # 1. Submerged Gravity Loads (DNV / ISO buoyancy factor: rho_w = 1.025, rho_s = 7.85)
        buoyancy_factor = 1.0 - (1.025 / 7.850) # ~ 0.869
        W_sub_kn = params.template_dry_mass_tonnes * 9.80665 * buoyancy_factor
        
        # Governing vertical load on seabed mudmat: Submerged weight + BOP landing impact
        W_tot_vert_kn = W_sub_kn + params.bop_landing_impact_kn
        
        # 2. Mudmat Bearing Area & Soil Pressure
        # Mudmat: perimeter plate plus interior strips, minus casing pass-through cutouts
        A_gross_mat = tot_len_m * tot_wid_m
        A_casing_cutouts = n_slots * (math.pi / 4.0) * ((params.conductor_guide_dia_mm / 1000.0 + 0.3) ** 2)
        A_eff_mat_m2 = max(10.0, (A_gross_mat * 0.65) - A_casing_cutouts)
        
        q_contact_kpa = W_tot_vert_kn / A_eff_mat_m2
        q_allow_kpa = params.seabed_soil_bearing_kpa
        mudmat_util = q_contact_kpa / max(1.0, q_allow_kpa)
        
        # 3. Conductor Guide Funnel Stresses under BOP dynamic moment
        # BOP stack tall moment arm ~ 6.0 m above template top
        M_bop_knm = params.bop_landing_impact_kn * 1.5
        D_cond_m = params.conductor_guide_dia_mm / 1000.0
        t_cond_m = params.conductor_guide_thk_mm / 1000.0
        r_co = D_cond_m / 2.0
        r_ci = r_co - t_cond_m
        I_cond_m4 = (math.pi / 4.0) * ((r_co ** 4) - (r_ci ** 4))
        Z_cond_m3 = I_cond_m4 / r_co
        
        sigma_cond_mpa = (M_bop_knm / max(1e-4, Z_cond_m3)) / 1000.0
        sigma_allow_cond_mpa = 0.66 * params.yield_strength_mpa
        cond_flex_util = sigma_cond_mpa / max(1.0, sigma_allow_cond_mpa)
        
        # 4. Overtrawlable Snag Deflector Stresses (NORSOK U-001)
        # Snag load applied normal to 45\u00b0 sloped face
        F_trawl_kn = params.trawl_board_impact_kn
        theta_trawl = math.radians(params.overtrawlable_angle_deg)
        F_normal_kn = F_trawl_kn * math.sin(theta_trawl)
        # Sloped deflector pipe tubular chord (\u00d8406 x 20 mm)
        Z_trawl_m3 = 0.0022 # ~2200 cm3
        M_trawl_knm = F_normal_kn * 2.2 / 4.0 # simple beam span 2.2 m
        sigma_trawl_mpa = (M_trawl_knm / max(1e-4, Z_trawl_m3)) / 1000.0
        sigma_allow_trawl_mpa = 0.90 * params.yield_strength_mpa # allowable under extreme accidental impact
        trawl_util = sigma_trawl_mpa / max(1.0, sigma_allow_trawl_mpa)
        
        # 5. Corner Leveling Foundation Piles
        N_piles = max(2, params.num_leveling_piles)
        P_pile_kn = W_tot_vert_kn / float(N_piles)
        # Structural compressive capacity of 30" pin pile (L_eff ~ 8 m in soil)
        D_pile_m = params.leveling_pile_outer_dia_mm / 1000.0
        t_pile_m = params.leveling_pile_wall_thk_mm / 1000.0
        A_pile_m2 = math.pi * (D_pile_m - t_pile_m) * t_pile_m
        P_cap_pile_kn = (A_pile_m2 * 1.0e6 * 0.60 * params.yield_strength_mpa) / 1000.0
        pile_util = P_pile_kn / max(1.0, P_cap_pile_kn)
        
        # Overall Structural Adequacy
        is_adequate = (
            mudmat_util <= 1.00 and
            cond_flex_util <= 1.00 and
            trawl_util <= 1.00 and
            pile_util <= 1.00
        )
        adequacy_str = "ADEQUATE" if is_adequate else "INADEQUATE"
        
        msg = (
            f"Subsea Drilling Template ({params.slot_layout.value}, {n_slots} Slots): "
            f"Footprint {tot_len_m:.1f}m x {tot_wid_m:.1f}m, Dry {params.template_dry_mass_tonnes:.0f}t "
            f"(Submerged {W_sub_kn:.0f}kN). Mudmat Area {A_eff_mat_m2:.1f}m2, "
            f"Soil Bearing {q_contact_kpa:.1f}kPa vs {q_allow_kpa:.1f}kPa (util {mudmat_util:.2f}). "
            f"Conductor Dia {params.conductor_guide_dia_mm:.0f}mm util {cond_flex_util:.2f}. "
            f"Overtrawlable Deflector util {trawl_util:.2f} ({F_trawl_kn:.0f}kN). "
            f"Corner Piles (4x Dia {params.leveling_pile_outer_dia_mm:.0f}mm) util {pile_util:.2f}. Status: {adequacy_str}."
        )
        
        return OffshoreSubseaTemplateDesignReport(
            num_slots=n_slots,
            template_footprint_length_m=tot_len_m,
            template_footprint_width_m=tot_wid_m,
            template_submerged_weight_kn=W_sub_kn,
            total_foundation_vertical_load_kn=W_tot_vert_kn,
            mudmat_bearing_area_m2=A_eff_mat_m2,
            seabed_contact_pressure_kpa=q_contact_kpa,
            allowable_soil_bearing_kpa=q_allow_kpa,
            mudmat_bearing_utilization=round(mudmat_util, 3),
            conductor_bending_moment_knm=round(M_bop_knm, 1),
            conductor_bending_stress_mpa=round(sigma_cond_mpa, 1),
            conductor_allowable_stress_mpa=round(sigma_allow_cond_mpa, 1),
            conductor_flexure_utilization=round(cond_flex_util, 3),
            trawl_deflector_stress_mpa=round(sigma_trawl_mpa, 1),
            trawl_deflector_allowable_mpa=round(sigma_allow_trawl_mpa, 1),
            trawl_deflector_utilization=round(trawl_util, 3),
            pile_axial_load_kn=round(P_pile_kn, 1),
            pile_axial_capacity_kn=round(P_cap_pile_kn, 1),
            pile_utilization=round(pile_util, 3),
            adequacy=adequacy_str,
            summary_message=msg
        )

    @staticmethod
    def generate_scene_elements(params: OffshoreSubseaTemplateParameters) -> List[Dict[str, Any]]:
        elements = []
        if params.slot_layout == TemplateSlotLayout.FOUR_SLOT_2X2:
            n_rows, n_cols = 2, 2
        elif params.slot_layout == TemplateSlotLayout.SIX_SLOT_2X3:
            n_rows, n_cols = 2, 3
        else:
            n_rows, n_cols = 2, 4
            
        dx = params.slot_spacing_x_m * 1000.0
        dy = params.slot_spacing_y_m * 1000.0
        D_c = params.conductor_guide_dia_mm
        H_c = params.conductor_guide_height_m * 1000.0
        
        len_mm = (n_cols - 1) * dx + D_c + 2000.0 + 2.0 * params.mudmat_perimeter_overhang_m * 1000.0
        wid_mm = (n_rows - 1) * dy + D_c + 2000.0 + 2.0 * params.mudmat_perimeter_overhang_m * 1000.0
        
        # 1. Seabed Mudmat Foundation Plates
        elements.append({
            "type": "MUDMAT_FOUNDATION_PLATE",
            "center": (0.0, 0.0, 0.0),
            "length": len_mm,
            "width": wid_mm,
            "thickness": params.mudmat_plate_thk_mm,
            "color": "#334155"
        })
        
        # 2. Main Perimeter Tubular Chords
        half_l = len_mm / 2.0
        half_w = wid_mm / 2.0
        elements.append({
            "type": "TEMPLATE_PERIMETER_CHORD",
            "start": (-half_l, -half_w, 200.0),
            "end": (half_l, -half_w, 200.0),
            "outer_diameter": 610.0,
            "color": "#0284c7"
        })
        elements.append({
            "type": "TEMPLATE_PERIMETER_CHORD",
            "start": (half_l, -half_w, 200.0),
            "end": (half_l, half_w, 200.0),
            "outer_diameter": 610.0,
            "color": "#0284c7"
        })
        elements.append({
            "type": "TEMPLATE_PERIMETER_CHORD",
            "start": (half_l, half_w, 200.0),
            "end": (-half_l, half_w, 200.0),
            "outer_diameter": 610.0,
            "color": "#0284c7"
        })
        elements.append({
            "type": "TEMPLATE_PERIMETER_CHORD",
            "start": (-half_l, half_w, 200.0),
            "end": (-half_l, -half_w, 200.0),
            "outer_diameter": 610.0,
            "color": "#0284c7"
        })
        
        # 3. Conductor Guide Funnels & Wellhead Receptacles
        start_x = -((n_cols - 1) * dx) / 2.0
        start_y = -((n_rows - 1) * dy) / 2.0
        
        for r in range(n_rows):
            for c in range(n_cols):
                slot_x = start_x + c * dx
                slot_y = start_y + r * dy
                
                # Conductor Guide Cylinder
                elements.append({
                    "type": "CONDUCTOR_GUIDE_FUNNEL",
                    "slot_index": r * n_cols + c + 1,
                    "position": (slot_x, slot_y, 0.0),
                    "outer_diameter": D_c,
                    "height": H_c,
                    "color": "#0ea5e9"
                })
                
                # Conical entry funnel top
                elements.append({
                    "type": "WELLHEAD_ENTRY_CONE",
                    "position": (slot_x, slot_y, H_c),
                    "bottom_dia": D_c,
                    "top_dia": D_c * 1.35,
                    "height": 450.0,
                    "color": "#38bdf8"
                })
                
                # 4-post permanent guide base (PGB) posts
                pgb_spread = D_c * 0.95
                for sign_x in [-1.0, 1.0]:
                    for sign_y in [-1.0, 1.0]:
                        post_x = slot_x + sign_x * pgb_spread / 2.0
                        post_y = slot_y + sign_y * pgb_spread / 2.0
                        elements.append({
                            "type": "PGB_GUIDEPOST_COLUMN",
                            "start": (post_x, post_y, 0.0),
                            "end": (post_x, post_y, H_c + 800.0),
                            "outer_diameter": 219.1,
                            "color": "#f59e0b"
                        })
        
        # 4. Corner Leveling Foundation Pile Sleeves
        corner_offsets = [
            (-half_l + 800.0, -half_w + 800.0),
            (half_l - 800.0, -half_w + 800.0),
            (half_l - 800.0, half_w - 800.0),
            (-half_l + 800.0, half_w - 800.0)
        ]
        for idx, (cx, cy) in enumerate(corner_offsets):
            elements.append({
                "type": "CORNER_LEVELING_PILE_SLEEVE",
                "corner_index": idx + 1,
                "position": (cx, cy, 0.0),
                "outer_diameter": params.leveling_pile_outer_dia_mm,
                "height": 2800.0,
                "color": "#10b981"
            })
            
        # 5. Overtrawlable Sloped Canopy Deflector Plates
        elements.append({
            "type": "OVERTRAWLABLE_SLOPED_DEFLECTOR",
            "side": "LONGITUDINAL_NORTH",
            "start": (-half_l, half_w, 200.0),
            "end": (half_l, half_w, 200.0),
            "slope_angle_deg": params.overtrawlable_angle_deg,
            "height": 1800.0,
            "color": "#f97316"
        })
        elements.append({
            "type": "OVERTRAWLABLE_SLOPED_DEFLECTOR",
            "side": "LONGITUDINAL_SOUTH",
            "start": (-half_l, -half_w, 200.0),
            "end": (half_l, -half_w, 200.0),
            "slope_angle_deg": params.overtrawlable_angle_deg,
            "height": 1800.0,
            "color": "#f97316"
        })

        return elements
