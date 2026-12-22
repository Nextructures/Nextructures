"""core/embed_engine.py
Tekla Structures 2022 Embedded Steel Plate (Macro 100 / Anchor Plates) Engine.
Models embedded steel plates with Nelson headed studs, rebar anchors, and corner snips.
Strictly adheres to Zero-Emoji Policy.
"""

from enum import Enum


class EmbedAnchorType(Enum):
    HEADED_STUDS = "HEADED_STUDS"
    REBAR_TAILS = "REBAR_TAILS"
    THREADED_RODS = "THREADED_RODS"

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional, Tuple
import math

@dataclass
class EmbedPlateParams:
    """Parameters for Embedded Steel Plate (Macro 100)."""
    plate_width: float = 200.0         # mm (dimension along X)
    plate_length: float = 300.0        # mm (dimension along Y)
    plate_thickness: float = 15.0      # mm (dimension along Z)
    anchor_type: str = "HEADED_STUDS"  # "HEADED_STUDS" or "REBAR_TAILS"
    stud_diameter: float = 19.0        # mm (3/4 in Nelson stud)
    stud_length: float = 150.0         # mm
    stud_head_dia: float = 32.0        # mm
    stud_head_thk: float = 10.0        # mm
    grid_count_x: int = 2
    grid_count_y: int = 3
    spacing_x: float = 120.0           # mm
    spacing_y: float = 100.0           # mm
    edge_margin_x: float = 40.0        # mm
    edge_margin_y: float = 50.0        # mm
    corner_snip: float = 20.0          # mm (45 degree chamfer at corners)
    has_corner_snip: bool = True
    steel_grade: str = "S355JR"
    finish: str = "HOT_DIP_GALVANIZED"



@dataclass
class HeadedStudSpec:
    diameter: float = 19.0
    length: float = 150.0
    head_diameter: float = 32.0
    head_thickness: float = 10.0


@dataclass
class EmbedPlateDefinition:
    width: float = 250.0
    height: float = 250.0
    thickness: float = 16.0
    stud_spec: HeadedStudSpec = field(default_factory=HeadedStudSpec)
    rows: int = 2
    columns: int = 2
    pitch_x: float = 150.0
    pitch_y: float = 150.0
    concrete_fc_mpa: float = 35.0
    material: str = "S355JR"

    def calculate_concrete_breakout_capacity_kn(self) -> float:
        num_studs = self.rows * self.columns
        hef = self.stud_spec.length
        fc = self.concrete_fc_mpa
        nb_n = 10.0 * math.sqrt(fc) * (hef ** 1.5)
        return (nb_n * math.sqrt(num_studs)) / 1000.0

    def calculate_steel_stud_shear_capacity_kn(self) -> float:
        num_studs = self.rows * self.columns
        ase = math.pi * (self.stud_spec.diameter / 2.0) ** 2
        futa = 450.0
        return (num_studs * ase * futa * 0.75) / 1000.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "width": self.width,
            "height": self.height,
            "thickness": self.thickness,
            "stud_diameter": self.stud_spec.diameter,
            "stud_length": self.stud_spec.length,
            "rows": self.rows,
            "columns": self.columns,
            "pitch_x": self.pitch_x,
            "pitch_y": self.pitch_y,
            "concrete_fc_mpa": self.concrete_fc_mpa,
            "material": self.material,
            "tension_capacity_kn": self.calculate_concrete_breakout_capacity_kn(),
            "shear_capacity_kn": self.calculate_steel_stud_shear_capacity_kn(),
        }

class EmbedPlateEngine:

    @classmethod
    def create_embed_assembly(cls, embed: EmbedPlateDefinition, origin: Tuple[float, float, float] = (0.0, 0.0, 0.0)) -> Dict[str, Any]:
        """Creates embed assembly with breakout tension and steel shear capacity checks (ACI 318 / EN 1992-4)."""
        stud = embed.stud_spec
        num_studs = embed.rows * embed.columns
        studs = []
        start_x = -((embed.columns - 1) * embed.pitch_x) / 2.0
        start_y = -((embed.rows - 1) * embed.pitch_y) / 2.0
        for r in range(embed.rows):
            for c in range(embed.columns):
                sx = start_x + c * embed.pitch_x
                sy = start_y + r * embed.pitch_y
                studs.append({
                    "x": sx, "y": sy, "z": -embed.thickness,
                    "diameter": stud.diameter,
                    "length": stud.length,
                    "head_diameter": stud.head_diameter,
                    "head_thickness": stud.head_thickness
                })

        hef = stud.length
        fc = embed.concrete_fc_mpa
        nb_n = 10.0 * math.sqrt(fc) * (hef ** 1.5)
        group_tension_kn = (nb_n * math.sqrt(num_studs)) / 1000.0

        ase = math.pi * (stud.diameter / 2.0) ** 2
        futa = 450.0  # MPa
        shear_kn = (num_studs * ase * futa * 0.75) / 1000.0

        plate_dict = {
            "type": "PLATE",
            "is_embed": True,
            "width": embed.width,
            "height": embed.height,
            "thickness": embed.thickness,
            "dx": embed.width,
            "dy": embed.height,
            "dz": embed.thickness,
        }

        return {
            "plate": plate_dict,
            "studs": studs,
            "num_studs": num_studs,
            "tension_capacity_kn": group_tension_kn,
            "shear_capacity_kn": shear_kn,
            "embed_definition": embed
        }
    """Calculates embedded steel plate geometry, stud patterns, and assembly weights."""

    def __init__(self):
        self._standard_studs = {
            13.0: {"head_dia": 25.0, "head_thk": 8.0},
            16.0: {"head_dia": 28.0, "head_thk": 9.0},
            19.0: {"head_dia": 32.0, "head_thk": 10.0},
            22.0: {"head_dia": 35.0, "head_thk": 10.0},
            25.0: {"head_dia": 40.0, "head_thk": 12.0},
        }

    def generate_embed_plate(
        self,
        origin: Tuple[float, float, float] = (0.0, 0.0, 0.0),
        normal: Tuple[float, float, float] = (0.0, 0.0, 1.0),
        params: Optional[EmbedPlateParams] = None
    ) -> Dict[str, Any]:
        """Generates embed plate solid, corner snips, and rear welded studs/rebars."""
        p = params or EmbedPlateParams()
        ox, oy, oz = origin
        
        # Determine stud head dimensions
        head_dia = p.stud_head_dia
        head_thk = p.stud_head_thk
        if p.stud_diameter in self._standard_studs:
            head_dia = self._standard_studs[p.stud_diameter]["head_dia"]
            head_thk = self._standard_studs[p.stud_diameter]["head_thk"]

        # Plate volume and mass
        plate_area = p.plate_width * p.plate_length
        if p.has_corner_snip and p.corner_snip > 0.0:
            # subtract 4 triangular corner cutouts
            snip_area = 4.0 * (0.5 * p.corner_snip * p.corner_snip)
            plate_area -= snip_area
            
        plate_vol_mm3 = plate_area * p.plate_thickness
        steel_density = 7850.0 / 1e9  # kg/mm3
        plate_weight_kg = plate_vol_mm3 * steel_density

        # Calculate stud grid positions relative to plate center
        studs = []
        # Normal determines anchor direction: pointing away from front face into concrete (-Z if normal is +Z)
        sign_z = -1.0 if normal[2] >= 0 else 1.0
        
        # Grid offsets
        start_x = -((p.grid_count_x - 1) * p.spacing_x) / 2.0
        start_y = -((p.grid_count_y - 1) * p.spacing_y) / 2.0
        
        stud_single_vol = math.pi * (p.stud_diameter / 2.0)**2 * p.stud_length
        stud_head_vol = math.pi * (head_dia / 2.0)**2 * head_thk
        total_stud_weight_kg = 0.0
        
        for ix in range(p.grid_count_x):
            for iy in range(p.grid_count_y):
                sx = ox + start_x + ix * p.spacing_x
                sy = oy + start_y + iy * p.spacing_y
                # Base of stud welded to back face of plate
                base_z = oz if normal[2] >= 0 else oz + p.plate_thickness
                tip_z = base_z + sign_z * p.stud_length
                
                if p.anchor_type == "HEADED_STUDS":
                    stud_weight = (stud_single_vol + stud_head_vol) * steel_density
                    studs.append({
                        "type": "HEADED_STUD",
                        "base": (sx, sy, base_z),
                        "tip": (sx, sy, tip_z),
                        "shaft_diameter": p.stud_diameter,
                        "shaft_length": p.stud_length,
                        "head_diameter": head_dia,
                        "head_thickness": head_thk,
                        "weight_kg": stud_weight,
                    })
                else:
                    # REBAR_TAILS: Deformed bar welded with 90-degree hook tail
                    hook_len = p.stud_diameter * 5.0
                    rebar_vol = (stud_single_vol + math.pi * (p.stud_diameter / 2.0)**2 * hook_len)
                    stud_weight = rebar_vol * steel_density
                    studs.append({
                        "type": "REBAR_TAIL",
                        "base": (sx, sy, base_z),
                        "tip": (sx, sy, tip_z),
                        "hook_tail": (sx + hook_len, sy, tip_z),
                        "diameter": p.stud_diameter,
                        "length": p.stud_length + hook_len,
                        "weight_kg": stud_weight,
                    })
                total_stud_weight_kg += stud_weight

        # 4 Corner chamfers
        corners = []
        if p.has_corner_snip and p.corner_snip > 0.0:
            corners = [
                {"corner": "TOP_LEFT", "snip": p.corner_snip},
                {"corner": "TOP_RIGHT", "snip": p.corner_snip},
                {"corner": "BOTTOM_RIGHT", "snip": p.corner_snip},
                {"corner": "BOTTOM_LEFT", "snip": p.corner_snip},
            ]

        total_assembly_weight_kg = plate_weight_kg + total_stud_weight_kg

        return {
            "component_id": 100,
            "component_name": "Embedded Plate (100)",
            "center": origin,
            "dimensions": (p.plate_width, p.plate_length, p.plate_thickness),
            "steel_grade": p.steel_grade,
            "finish": p.finish,
            "plate_weight_kg": round(plate_weight_kg, 2),
            "total_weight_kg": round(total_assembly_weight_kg, 2),
            "stud_count": len(studs),
            "studs": studs,
            "corner_snips": corners,
        }

embed_plate_engine = EmbedPlateEngine()
