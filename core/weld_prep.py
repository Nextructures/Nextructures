"""
weld_prep.py

Automated Weld Preparation & Edge Beveling Detailing Engine for OpenBIM / NexTructures.
Provides:
- Standard AWS D1.1 / EN ISO 9692-1 weld edge preparation geometries:
  Square butt (I), Single-V, Single-Bevel, Double-V (X), Double-Bevel (K), and Single-U.
- Automated selection based on plate thickness, joint type, access, and welding process.
- Groove cross-sectional area, total weld metal volume (cm\u00b3), and consumable wire mass (kg).
- 3D plate edge chamfer geometry modification.
"""

from __future__ import annotations
import math
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Tuple, Any


class BevelType(str, Enum):
    SQUARE_BUTT = "SQUARE_BUTT"
    SINGLE_V = "SINGLE_V"
    SINGLE_BEVEL = "SINGLE_BEVEL"
    DOUBLE_V = "DOUBLE_V"
    DOUBLE_BEVEL = "DOUBLE_BEVEL"
    SINGLE_U = "SINGLE_U"
    SINGLE_J = "SINGLE_J"


class WeldProcessType(str, Enum):
    FCAW = "FCAW"    # Flux-Cored Arc Welding
    SMAW = "SMAW"    # Shielded Metal Arc Welding (Stick)
    GMAW = "GMAW"    # MIG / MAG
    SAW = "SAW"      # Submerged Arc Welding


class JointAccess(str, Enum):
    SINGLE_SIDED = "SINGLE_SIDED"
    DOUBLE_SIDED = "DOUBLE_SIDED"


class JointType(str, Enum):
    BUTT_JOINT = "BUTT_JOINT"
    T_JOINT = "T_JOINT"
    CORNER_JOINT = "CORNER_JOINT"


@dataclass
class WeldPrepDefinition:
    bevel_type: BevelType = BevelType.SINGLE_V
    included_angle_deg: float = 60.0
    bevel_angle_deg: float = 30.0
    root_face_mm: float = 2.0
    root_gap_mm: float = 2.0
    radius_mm: float = 0.0
    has_backing_bar: bool = False
    backing_bar_thickness_mm: float = 6.0
    backing_bar_width_mm: float = 25.0
    plate_thickness_mm: float = 20.0
    prep_length_mm: float = 500.0
    groove_area_mm2: float = 0.0
    weld_metal_volume_cm3: float = 0.0
    weld_wire_mass_kg: float = 0.0
    process: WeldProcessType = WeldProcessType.FCAW
    access: JointAccess = JointAccess.SINGLE_SIDED

    def to_dict(self) -> Dict[str, Any]:
        return {
            "bevel_type": self.bevel_type.value,
            "included_angle_deg": self.included_angle_deg,
            "bevel_angle_deg": self.bevel_angle_deg,
            "root_face_mm": self.root_face_mm,
            "root_gap_mm": self.root_gap_mm,
            "radius_mm": self.radius_mm,
            "has_backing_bar": self.has_backing_bar,
            "plate_thickness_mm": self.plate_thickness_mm,
            "prep_length_mm": self.prep_length_mm,
            "groove_area_mm2": self.groove_area_mm2,
            "weld_metal_volume_cm3": self.weld_metal_volume_cm3,
            "weld_wire_mass_kg": self.weld_wire_mass_kg,
            "process": self.process.value,
            "access": self.access.value,
        }


def calculate_weld_preparation(
    plate_thickness_mm: float,
    joint_type: JointType = JointType.BUTT_JOINT,
    access: JointAccess = JointAccess.SINGLE_SIDED,
    process: WeldProcessType = WeldProcessType.FCAW,
    prep_length_mm: float = 500.0,
    bevel_override: Optional[BevelType] = None
) -> WeldPrepDefinition:
    """
    Automated weld preparation geometry and consumable calculator per AWS D1.1 / EN ISO 9692-1.
    """
    t = max(2.0, plate_thickness_mm)
    
    # 1. Determine Bevel Type
    if bevel_override:
        b_type = bevel_override
    else:
        if t <= 6.0:
            b_type = BevelType.SQUARE_BUTT
        elif t <= 20.0 or access == JointAccess.SINGLE_SIDED:
            b_type = BevelType.SINGLE_V if joint_type == JointType.BUTT_JOINT else BevelType.SINGLE_BEVEL
        elif t > 20.0 and access == JointAccess.DOUBLE_SIDED:
            b_type = BevelType.DOUBLE_V if joint_type == JointType.BUTT_JOINT else BevelType.DOUBLE_BEVEL
        else:
            b_type = BevelType.SINGLE_V
            
    # 2. Geometric parameters according to AWS D1.1 prequalified joints
    root_face = 2.0
    root_gap = 2.0
    radius = 0.0
    has_backing = False
    
    if b_type == BevelType.SQUARE_BUTT:
        included_angle = 0.0
        bevel_angle = 0.0
        root_face = t
        root_gap = 2.0 if t > 3.0 else 1.0
    elif b_type == BevelType.SINGLE_V:
        included_angle = 60.0
        bevel_angle = 30.0
        root_face = 2.0
        root_gap = 2.5
    elif b_type == BevelType.SINGLE_BEVEL:
        included_angle = 45.0
        bevel_angle = 45.0
        root_face = 2.0
        root_gap = 3.0
    elif b_type == BevelType.DOUBLE_V:
        included_angle = 60.0
        bevel_angle = 30.0
        root_face = 2.0
        root_gap = 2.0
    elif b_type == BevelType.DOUBLE_BEVEL:
        included_angle = 45.0
        bevel_angle = 45.0
        root_face = 2.0
        root_gap = 2.5
    elif b_type in (BevelType.SINGLE_U, BevelType.SINGLE_J):
        included_angle = 40.0
        bevel_angle = 20.0
        root_face = 2.0
        root_gap = 1.5
        radius = 6.0
    else:
        included_angle = 60.0
        bevel_angle = 30.0

    # 3. Groove Area Calculation (mm\u00b2)
    rad_bevel = math.radians(bevel_angle)
    h_bevel = max(0.0, t - root_face)
    
    if b_type == BevelType.SQUARE_BUTT:
        groove_area = t * root_gap
    elif b_type == BevelType.SINGLE_V:
        # 2 triangular bevel wings + root gap rectangle + 1.5mm cap reinforcement
        groove_area = (h_bevel ** 2) * math.tan(rad_bevel) + (t * root_gap)
    elif b_type == BevelType.SINGLE_BEVEL:
        groove_area = 0.5 * (h_bevel ** 2) * math.tan(rad_bevel) + (t * root_gap)
    elif b_type == BevelType.DOUBLE_V:
        # Symmetrical double V: each groove depth is (t - root_face)/2
        h_half = h_bevel / 2.0
        groove_area = 2.0 * ((h_half ** 2) * math.tan(rad_bevel)) + (t * root_gap)
    elif b_type == BevelType.DOUBLE_BEVEL:
        h_half = h_bevel / 2.0
        groove_area = 2.0 * (0.5 * (h_half ** 2) * math.tan(rad_bevel)) + (t * root_gap)
    elif b_type in (BevelType.SINGLE_U, BevelType.SINGLE_J):
        groove_area = (h_bevel ** 2) * math.tan(rad_bevel) + (t * root_gap) + (math.pi * (radius ** 2) * 0.25)
    else:
        groove_area = (h_bevel ** 2) * math.tan(rad_bevel) + (t * root_gap)

    # Add weld reinforcement crown cap (~10% of groove area)
    total_area_mm2 = round(groove_area * 1.10, 1)
    
    # 4. Total Volume (cm\u00b3) and Consumable Mass (kg)
    # Steel density = 7850 kg/m\u00b3 = 7.85 g/cm\u00b3
    vol_cm3 = round((total_area_mm2 * prep_length_mm) / 1000.0, 1)
    
    # Process deposition efficiency:
    # FCAW = 85%, SMAW = 65%, GMAW = 92%, SAW = 98%
    dep_eff = {
        WeldProcessType.FCAW: 0.85,
        WeldProcessType.SMAW: 0.65,
        WeldProcessType.GMAW: 0.92,
        WeldProcessType.SAW: 0.98,
    }.get(process, 0.85)
    
    deposited_mass_kg = (vol_cm3 * 7.85) / 1000.0
    wire_mass_kg = round(deposited_mass_kg / dep_eff, 2)
    
    return WeldPrepDefinition(
        bevel_type=b_type,
        included_angle_deg=included_angle,
        bevel_angle_deg=bevel_angle,
        root_face_mm=root_face,
        root_gap_mm=root_gap,
        radius_mm=radius,
        has_backing_bar=has_backing,
        plate_thickness_mm=t,
        prep_length_mm=prep_length_mm,
        groove_area_mm2=total_area_mm2,
        weld_metal_volume_cm3=vol_cm3,
        weld_wire_mass_kg=wire_mass_kg,
        process=process,
        access=access
    )
