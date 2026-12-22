"""
OpenBIM - Self-Supporting Reticulated Aluminum Geodesic Domed Roof Engine (Tekla Component 1099)
Compliant with API 650 Appendix G / AWWA D108 / ASCE 7 / Aluminum Design Manual (AA ADM).
"""

import math
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Dict, Any


class DomeHubType(str, Enum):
    EXTRUDED_STAR_HUB = "EXTRUDED_STAR_HUB"      # Extruded aluminum star clamping hub with cap plate
    GUSSET_SANDWICH_HUB = "GUSSET_SANDWICH_HUB"  # Dual aluminum gusset plates with shear bolts
    SOLID_FORGED_NODE = "SOLID_FORGED_NODE"      # Precision forged 3D spatial node


@dataclass
class AluminumGeodesicDomeParameters:
    """Design parameters for Self-Supporting Aluminum Geodesic Dome (1099)."""
    # Dome Geometry
    dome_span_diameter_mm: float = 45000.0       # Tank top shell diameter (45 m)
    dome_rise_height_mm: float = 7500.0          # Dome apex rise (7.5 m, rise/span = 1/6)
    frequency_division: int = 8                  # Geodesic triangulation frequency division (nu)
    hub_type: DomeHubType = DomeHubType.EXTRUDED_STAR_HUB
    
    # Structural Aluminum Strut Profile (6061-T6 Extruded I-Beam)
    strut_depth_mm: float = 180.0                # Beam depth (mm)
    strut_flange_width_mm: float = 100.0         # Flange width (mm)
    strut_web_thickness_mm: float = 6.0          # Web thickness (mm)
    strut_flange_thickness_mm: float = 8.0       # Flange thickness (mm)
    aluminum_modulus_mpa: float = 70000.0        # Young's modulus E (70,000 MPa)
    aluminum_yield_strength_mpa: float = 240.0   # Yield strength fy (MPa for 6061-T6)
    aluminum_ultimate_strength_mpa: float = 260.0 # Tensile strength fu (MPa)
    
    # Cladding & Fasteners
    cladding_panel_thickness_mm: float = 1.2     # 3003-H14 aluminum sheet thickness (mm)
    hub_bolt_diameter_mm: float = 20.0           # Stainless steel 316 clamping bolts (M20 A4-70)
    num_bolts_per_strut_end: int = 2             # Bolts securing each strut into the hub
    
    # Environmental Design Loads
    dead_load_kpa: float = 0.25                  # Frame + panels + batten bars self weight (kPa)
    live_load_kpa: float = 1.20                  # API 650 G.4.2.1 maintenance live/snow load (kPa)
    wind_speed_ms: float = 40.0                  # Design wind speed (m/s)
    internal_design_pressure_kpa: float = 0.50   # Internal tank vapor/inerting pressure (kPa)
    
    # Perimeter Support Shoes (Sliding Expansion Bearings)
    num_perimeter_support_shoes: int = 24        # Low-friction slotted sliding shoe bearings
    shoe_slide_slot_length_mm: float = 100.0     # Thermal sliding slot length (mm)
    shoe_friction_coefficient: float = 0.05      # PTFE on stainless steel slide plate friction


@dataclass
class AluminumGeodesicDomeDesignReport:
    """API 650 Appendix G & AA ADM structural engineering report."""
    spherical_radius_mm: float
    half_apex_angle_deg: float
    projected_plan_area_m2: float
    spherical_surface_area_m2: float
    total_dome_dead_weight_tonnes: float
    average_strut_length_mm: float
    
    # Global Snap-Through Shell Buckling (API 650 Appendix G.4.2.2 / Tsien)
    factored_downward_pressure_kpa: float
    allowable_buckling_pressure_kpa: float
    global_buckling_factor_of_safety: float
    global_stability_status: str
    
    # Individual Aluminum Strut Column Buckling (AA ADM Section 3.4.7)
    strut_axial_compression_kn: float
    strut_cross_section_area_mm2: float
    strut_moment_of_inertia_cm4: float
    strut_slenderness_ratio: float
    strut_euler_critical_stress_mpa: float
    strut_allowable_compressive_capacity_kn: float
    strut_buckling_utilization: float
    
    # Node Hub Connection Shear & Bolt Capacity
    hub_bolt_shear_load_kn: float
    hub_bolt_shear_capacity_kn: float
    hub_connection_utilization: float
    
    # Thermal Breathing & Perimeter Sliding Bearings
    thermal_radial_expansion_mm: float
    allowable_slot_travel_mm: float
    thermal_breathing_status: str
    
    # Wind Uplift Anchorage
    net_uplift_force_per_shoe_kn: float
    anchor_hold_down_capacity_kn: float
    anchorage_utilization: float
    
    adequacy: str
    summary_message: str


class AluminumGeodesicDomeEngine:
    """
    Design and 3D modeling engine for Self-Supporting Reticulated Aluminum Geodesic Domed Roofs (Tekla 1099).
    """

    @staticmethod
    def calculate_design(params: AluminumGeodesicDomeParameters) -> AluminumGeodesicDomeDesignReport:
        D = params.dome_span_diameter_mm
        f = params.dome_rise_height_mm
        
        # 1. Spherical Geometry
        # R_sph = (D^2 + 4 * f^2) / (8 * f)
        R_sph = (D**2 + 4.0 * f**2) / (8.0 * f)
        sin_apex = min(1.0, (D / 2.0) / R_sph)
        theta_apex_rad = math.asin(sin_apex)
        theta_apex_deg = math.degrees(theta_apex_rad)
        
        # Areas
        R_plan_m = (D / 2.0) / 1000.0
        A_plan_m2 = math.pi * (R_plan_m ** 2)
        A_surf_m2 = 2.0 * math.pi * (R_sph / 1000.0) * (f / 1000.0)
        
        # Dead weight of aluminum dome
        W_dome_kn = A_surf_m2 * params.dead_load_kpa
        M_dome_tonnes = W_dome_kn / 9.80665
        
        # Average strut length based on geodesic subdivision:
        arc_length_apex_mm = R_sph * theta_apex_rad
        freq = max(2, params.frequency_division)
        L_strut_mm = arc_length_apex_mm / freq
        
        # 2. Global Snap-Through Buckling per API 650 Appendix G.4.2.2:
        # q_factored = 1.2 * DL + 1.6 * LL
        q_factored_kpa = 1.2 * params.dead_load_kpa + 1.6 * params.live_load_kpa
        
        # Strut cross section properties:
        d = params.strut_depth_mm
        bf = params.strut_flange_width_mm
        tw = params.strut_web_thickness_mm
        tf = params.strut_flange_thickness_mm
        
        A_strut_mm2 = 2.0 * (bf * tf) + (d - 2.0 * tf) * tw
        # Major Ix and minor Iy
        Ix_mm4 = (bf * d**3 - (bf - tw) * (d - 2.0 * tf)**3) / 12.0
        Iy_mm4 = 2.0 * (tf * bf**3 / 12.0) + (d - 2.0 * tf) * (tw**3 / 12.0)
        
        # Effective moment of inertia per unit width of triangulated dome:
        # Triangle spacing ~ L_strut * sqrt(3)/2
        spacing_m = (L_strut_mm * math.sqrt(3.0) / 2.0) / 1000.0
        I_eff_mm4_per_mm = Ix_mm4 / max(1.0, L_strut_mm)
        A_eff_mm2_per_mm = A_strut_mm2 / max(1.0, L_strut_mm)
        
        # API 650 G.4.2.2 classical Tsien spherical shell buckling formula:
        # w_allow = (1.6 * E * sqrt(I_eff * A_eff)) / (R_sph^2 * SF)
        SF_dome = 1.65
        E = params.aluminum_modulus_mpa
        num_buckle = 1.6 * E * math.sqrt(I_eff_mm4_per_mm * A_eff_mm2_per_mm)
        w_allow_n_mm2 = num_buckle / ((R_sph ** 2) * SF_dome)
        w_allow_kpa = w_allow_n_mm2 * 1000.0  # N/mm2 to kPa
        
        FS_global = w_allow_kpa / max(0.1, q_factored_kpa)
        global_status = "ADEQUATE" if FS_global >= 1.0 else "INADEQUATE"
        
        # 3. Individual Strut Column Buckling (AA ADM Section 3.4.7)
        # Tributary dome thrust in 3-way triangulated lattice:
        # N_strut = (q_factored * R_sph * L_strut) / (2 * sqrt(3))
        q_factored_n_mm2 = q_factored_kpa / 1000.0
        N_strut_n = (q_factored_n_mm2 * R_sph * L_strut_mm) / (2.0 * math.sqrt(3.0))
        N_strut_kn = N_strut_n / 1000.0
        
        # In-plane weak axis is continuously stabilized by batten-clamped roof panels per API 650 G.4.2.3.
        # Out-of-plane radius of gyration rx governs strut Euler column buckling:
        rx_mm = math.sqrt(Ix_mm4 / max(1.0, A_strut_mm2))
        K_strut = 0.85  # semi-rigid node hub restraint
        slenderness = (K_strut * L_strut_mm) / max(1.0, rx_mm)
        
        # Euler critical stress
        Fe_mpa = (math.pi**2 * E) / max(1.0, slenderness**2)
        # Allowable compressive stress per Aluminum Design Manual:
        # Fc = min(fy / 1.65, Fe / 1.95)
        Fc_mpa = min(params.aluminum_yield_strength_mpa / 1.65, Fe_mpa / 1.95)
        P_cap_kn = (A_strut_mm2 * Fc_mpa) / 1000.0
        strut_util = N_strut_kn / max(0.1, P_cap_kn)
        
        # 4. Hub Bolt Connection Shear Capacity
        # Strut axial load transferred via hub bolts
        n_bolts = max(1, params.num_bolts_per_strut_end)
        V_bolt_kn = N_strut_kn / n_bolts
        
        # M16 A4-70 stainless steel bolt shear capacity
        A_bolt_mm2 = (math.pi / 4.0) * (params.hub_bolt_diameter_mm ** 2)
        # Allowable shear stress ~ 160 MPa for A4-70
        V_cap_bolt_kn = (A_bolt_mm2 * 160.0) / 1000.0
        hub_util = V_bolt_kn / max(0.1, V_cap_bolt_kn)
        
        # 5. Thermal Breathing & Sliding Shoe Bearings
        # Alpha aluminum = 23.0e-6 / K, delta T = 45 K
        alpha_al = 23.0e-6
        delta_T = 45.0
        R_span_mm = D / 2.0
        delta_R_therm_mm = alpha_al * delta_T * R_span_mm
        
        allowable_travel_mm = params.shoe_slide_slot_length_mm / 2.0
        thermal_ok = delta_R_therm_mm <= allowable_travel_mm
        thermal_status = "ADEQUATE" if thermal_ok else "EXCEEDS_SLOT"
        
        # 6. Wind Uplift Anchorage (API 650 G.4.2.4)
        # Wind suction q_suction ~ 0.70 * q_wind
        q_wind_kpa = 0.5 * 1.225 * (params.wind_speed_ms ** 2) / 1000.0
        q_suction_kpa = 0.70 * q_wind_kpa
        
        # Net uplift pressure: q_uplift = q_suction - 0.9 * dead_load
        net_uplift_pressure_kpa = max(0.0, q_suction_kpa - 0.90 * params.dead_load_kpa)
        N_shoes = max(4, params.num_perimeter_support_shoes)
        F_uplift_shoe_kn = (net_uplift_pressure_kpa * A_plan_m2) / N_shoes
        
        # Hold-down shoe anchor bolt capacity (2x M24 bolts)
        T_shoe_cap_kn = 120.0  # kN
        anchorage_util = F_uplift_shoe_kn / max(1.0, T_shoe_cap_kn)
        
        # Overall Adequacy
        is_adequate = (
            FS_global >= 1.00 and
            strut_util <= 1.00 and
            hub_util <= 1.00 and
            thermal_ok and
            anchorage_util <= 1.00
        )
        adequacy = "ADEQUATE" if is_adequate else "INADEQUATE"
        
        summary = (
            f"Aluminum Geodesic Dome D={D/1000:.1f}m / Rise={f/1000:.1f}m: Mass {M_dome_tonnes:.1f}t. "
            f"Tsien snap-through buckling FS={FS_global:.2f} (allowable {w_allow_kpa:.2f}kPa vs {q_factored_kpa:.2f}kPa). "
            f"Strut {d:.0f}x{bf:.0f} util {strut_util:.2f} (lambda={slenderness:.1f}). Hub bolts util {hub_util:.2f}. "
            f"Thermal breathing delta_R={delta_R_therm_mm:.1f}mm vs slot {allowable_travel_mm:.1f}mm. Status: {adequacy}."
        )
        
        return AluminumGeodesicDomeDesignReport(
            spherical_radius_mm=round(R_sph, 1),
            half_apex_angle_deg=round(theta_apex_deg, 2),
            projected_plan_area_m2=round(A_plan_m2, 1),
            spherical_surface_area_m2=round(A_surf_m2, 1),
            total_dome_dead_weight_tonnes=round(M_dome_tonnes, 1),
            average_strut_length_mm=round(L_strut_mm, 1),
            factored_downward_pressure_kpa=round(q_factored_kpa, 2),
            allowable_buckling_pressure_kpa=round(w_allow_kpa, 2),
            global_buckling_factor_of_safety=round(FS_global, 2),
            global_stability_status=global_status,
            strut_axial_compression_kn=round(N_strut_kn, 1),
            strut_cross_section_area_mm2=round(A_strut_mm2, 1),
            strut_moment_of_inertia_cm4=round(Ix_mm4 / 1.0e4, 1),
            strut_slenderness_ratio=round(slenderness, 1),
            strut_euler_critical_stress_mpa=round(Fe_mpa, 1),
            strut_allowable_compressive_capacity_kn=round(P_cap_kn, 1),
            strut_buckling_utilization=round(strut_util, 3),
            hub_bolt_shear_load_kn=round(V_bolt_kn, 1),
            hub_bolt_shear_capacity_kn=round(V_cap_bolt_kn, 1),
            hub_connection_utilization=round(hub_util, 3),
            thermal_radial_expansion_mm=round(delta_R_therm_mm, 1),
            allowable_slot_travel_mm=round(allowable_travel_mm, 1),
            thermal_breathing_status=thermal_status,
            net_uplift_force_per_shoe_kn=round(F_uplift_shoe_kn, 1),
            anchor_hold_down_capacity_kn=round(T_shoe_cap_kn, 1),
            anchorage_utilization=round(anchorage_util, 3),
            adequacy=adequacy,
            summary_message=summary
        )

    @staticmethod
    def generate_scene_elements(params: AluminumGeodesicDomeParameters) -> List[Dict[str, Any]]:
        """Generates 3D CAD scene elements for Aluminum Geodesic Domed Roof."""
        elements = []
        D = params.dome_span_diameter_mm
        f = params.dome_rise_height_mm
        R_span = D / 2.0
        
        # 1. Base Perimeter Tension Ring / Curb Angle
        elements.append({
            "type": "PERIMETER_CURB_ANGLE_RING",
            "center": (0.0, 0.0, 0.0),
            "radius": R_span,
            "width": 150.0,
            "thickness": 12.0,
            "color": "#334155"
        })
        
        # 2. Central Apex Node Hub & Vent Hood
        elements.append({
            "type": "APEX_STAR_HUB",
            "center": (0.0, 0.0, f),
            "diameter": 600.0,
            "has_vent_hood": True,
            "color": "#f59e0b"
        })
        
        # 3. Geodesic Rings & Triangular Strut Lattice
        # Frequency rings (capped at 5 for high-performance interactive 3D CAD rendering)
        freq = min(5, max(2, params.frequency_division))
        ring_nodes = []
        for ring_idx in range(freq + 1):
            # Normalized ring elevation and radius
            frac = ring_idx / freq
            r_ring = R_span * (1.0 - frac)
            z_ring = f * (1.0 - (r_ring / R_span)**2)
            
            # Number of nodes on this ring
            num_nodes = max(6, ring_idx * 6) if ring_idx > 0 else 1
            current_nodes = []
            
            if ring_idx == 0:
                current_nodes.append((0.0, 0.0, f))
            else:
                for n in range(num_nodes):
                    theta = n * (2.0 * math.pi / num_nodes)
                    x = r_ring * math.cos(theta)
                    y = r_ring * math.sin(theta)
                    current_nodes.append((x, y, z_ring))
                    
                    # Node Hub Star
                    elements.append({
                        "type": "GEODESIC_NODE_HUB",
                        "position": (x, y, z_ring),
                        "diameter": 250.0,
                        "color": "#e2e8f0"
                    })
            ring_nodes.append(current_nodes)

        # 4. Triangular Struts between rings
        for ring_idx in range(len(ring_nodes) - 1):
            nodes_curr = ring_nodes[ring_idx]
            nodes_next = ring_nodes[ring_idx + 1]
            
            # Circumferential struts on next ring
            if len(nodes_next) > 1:
                for i in range(len(nodes_next)):
                    p1 = nodes_next[i]
                    p2 = nodes_next[(i + 1) % len(nodes_next)]
                    elements.append({
                        "type": "GEODESIC_STRUT",
                        "start": p1,
                        "end": p2,
                        "depth": params.strut_depth_mm,
                        "flange_width": params.strut_flange_width_mm,
                        "color": "#38bdf8"
                    })
                    
            # Radial / diagonal struts connecting curr ring to next ring
            for p_c in nodes_curr:
                # Connect to nearest 2 nodes on next ring
                for p_n in nodes_next[:min(4, len(nodes_next))]:
                    elements.append({
                        "type": "GEODESIC_STRUT",
                        "start": p_c,
                        "end": p_n,
                        "depth": params.strut_depth_mm,
                        "flange_width": params.strut_flange_width_mm,
                        "color": "#0284c7"
                    })

        # 5. Perimeter Low-Friction Sliding Shoe Expansion Bearings
        N_shoes = max(4, params.num_perimeter_support_shoes)
        for i in range(N_shoes):
            theta = i * (2.0 * math.pi / N_shoes)
            x = R_span * math.cos(theta)
            y = R_span * math.sin(theta)
            elements.append({
                "type": "PERIMETER_SLIDING_SHOE",
                "shoe_index": i + 1,
                "position": (x, y, 0.0),
                "slot_length": params.shoe_slide_slot_length_mm,
                "has_ptfe_pad": True,
                "color": "#ef4444"
            })
            
        return elements
