"""
Precast & Cast-in-Place Anchor Channel Engine (Halfen / Jordahl C-Channels).
Provides parametric channel profiles, welded anchor studs, and design capacities
per EN 1992-4 / ACI 318 Annex D.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Tuple, Any, Optional
import math


@dataclass
class AnchorStudSpec:
    """Welded rear anchor stud on cast-in channel."""
    anchor_type: str = "ROUND_STUD"  # "ROUND_STUD" or "I_ANCHOR"
    diameter: float = 12.0           # mm (e.g. 10, 12, 16, 20)
    length: float = 100.0            # embedment depth hef (mm)
    yield_strength: float = 500.0    # MPa (fya)
    tensile_strength: float = 600.0  # MPa (fua)


@dataclass
class AnchorChannelProfile:
    """Cross-section profile geometry for standard Halfen / Jordahl C-channels."""
    name: str
    width: float           # b (mm) - channel outer width
    height: float          # h (mm) - channel depth
    thickness: float       # t (mm) - channel wall thickness
    slot_width: float      # c (mm) - front lips slot opening
    default_stud_dia: float = 12.0
    default_stud_len: float = 105.0
    material: str = "S275"


# Standard catalog of Halfen / Jordahl cast-in channel profiles
HALFEN_CHANNEL_CATALOG: Dict[str, AnchorChannelProfile] = {
    "HTA 28/15": AnchorChannelProfile("HTA 28/15", width=28.0, height=15.25, thickness=2.25, slot_width=12.0, default_stud_dia=10.0, default_stud_len=75.0),
    "HTA 38/17": AnchorChannelProfile("HTA 38/17", width=38.0, height=17.5, thickness=3.0, slot_width=18.0, default_stud_dia=12.0, default_stud_len=85.0),
    "HTA 40/22": AnchorChannelProfile("HTA 40/22", width=39.5, height=23.0, thickness=2.75, slot_width=18.0, default_stud_dia=12.0, default_stud_len=105.0),
    "HTA 50/30": AnchorChannelProfile("HTA 50/30", width=49.0, height=30.0, thickness=3.25, slot_width=22.5, default_stud_dia=16.0, default_stud_len=125.0),
    "HTA 52/34": AnchorChannelProfile("HTA 52/34", width=52.5, height=33.5, thickness=4.0, slot_width=22.5, default_stud_dia=16.0, default_stud_len=155.0),
    "HTA 72/48": AnchorChannelProfile("HTA 72/48", width=72.0, height=48.5, thickness=5.0, slot_width=33.0, default_stud_dia=20.0, default_stud_len=175.0),
    "HZA 41/22": AnchorChannelProfile("HZA 41/22", width=41.0, height=22.0, thickness=2.75, slot_width=18.0, default_stud_dia=12.0, default_stud_len=105.0, material="S355"),
}


@dataclass
class AnchorChannelDefinition:
    """Complete specification for a cast-in fixing channel assembly."""
    profile_name: str = "HTA 50/30"
    length: float = 350.0            # Channel length L (mm)
    num_anchors: int = 2             # Number of welded anchor studs (2 to 8)
    end_distance: float = 50.0       # Distance from channel end to first anchor (mm)
    concrete_fc_mpa: float = 30.0    # Concrete compressive strength (MPa)
    material: str = "S275"
    anchor_type: str = "ROUND_STUD"
    stud_diameter: Optional[float] = None
    stud_length: Optional[float] = None

    def __post_init__(self):
        cat = HALFEN_CHANNEL_CATALOG.get(self.profile_name)
        if cat:
            if self.stud_diameter is None:
                self.stud_diameter = cat.default_stud_dia
            if self.stud_length is None:
                self.stud_length = cat.default_stud_len
            if self.material == "S275" and cat.material != "S275":
                self.material = cat.material
        else:
            if self.stud_diameter is None:
                self.stud_diameter = 12.0
            if self.stud_length is None:
                self.stud_length = 105.0

    @property
    def profile(self) -> AnchorChannelProfile:
        return HALFEN_CHANNEL_CATALOG.get(
            self.profile_name,
            AnchorChannelProfile(self.profile_name, width=49.0, height=30.0, thickness=3.25, slot_width=22.5)
        )

    @property
    def anchor_pitch(self) -> float:
        """Calculates distance between consecutive anchor studs."""
        if self.num_anchors <= 1:
            return 0.0
        available_span = self.length - 2.0 * self.end_distance
        return max(50.0, available_span / float(self.num_anchors - 1))

    def get_stud_offsets(self) -> List[float]:
        """Returns longitudinal X-offsets of anchor studs relative to channel center."""
        if self.num_anchors <= 1:
            return [0.0]
        half_l = self.length / 2.0
        first_x = -half_l + self.end_distance
        pitch = self.anchor_pitch
        return [first_x + i * pitch for i in range(self.num_anchors)]

    def calculate_tension_resistance_kn(self) -> Dict[str, float]:
        """
        Calculates design tension resistance NRd per EN 1992-4 / ACI 318 Annex D.
        NRd,s: Steel tension failure of studs
        NRd,c: Concrete breakout failure (cone)
        """
        dia = float(self.stud_diameter or 12.0)
        hef = float(self.stud_length or 105.0)
        fc = max(15.0, self.concrete_fc_mpa)
        n = self.num_anchors

        # 1. Steel failure: NRd,s = n * As * fya / gamma_Ms (gamma_Ms = 1.25)
        as_stud = (math.pi / 4.0) * (dia ** 2)
        fya = 500.0  # MPa
        n_rd_s = (n * as_stud * fya) / 1.25 / 1000.0  # kN

        # 2. Concrete cone breakout: NRd,c0 = k_cr * sqrt(fck) * hef^1.5 / gamma_Mc (gamma_Mc = 1.5)
        # For cracked concrete k_cr ~ 7.7, uncracked ~ 11.0
        k_cr = 8.5
        n_rd_c0 = (k_cr * math.sqrt(fc) * (hef ** 1.5)) / 1.5 / 1000.0  # single anchor cone in kN
        # Group influence factor based on spacing s vs 3*hef
        s = self.anchor_pitch
        scr_n = 3.0 * hef
        alpha_group = 1.0 + (n - 1) * min(1.0, s / max(1.0, scr_n))
        n_rd_c = n_rd_c0 * alpha_group

        n_rd = min(n_rd_s, n_rd_c)
        return {
            "n_rd_s_kn": round(n_rd_s, 2),
            "n_rd_c_kn": round(n_rd_c, 2),
            "n_rd_kn": round(n_rd, 2),
            "governing_mode": "Steel Tensile Yield" if n_rd_s <= n_rd_c else "Concrete Cone Breakout"
        }

    def calculate_shear_resistance_kn(self) -> Dict[str, float]:
        """
        Calculates design shear resistance VRd per EN 1992-4.
        VRd,s: Steel shear failure of studs
        VRd,cp: Concrete pryout failure
        """
        dia = float(self.stud_diameter or 12.0)
        as_stud = (math.pi / 4.0) * (dia ** 2)
        fua = 600.0  # MPa
        n = self.num_anchors

        # 1. Steel shear: VRd,s = n * 0.6 * As * fua / gamma_Ms (gamma_Ms = 1.25)
        v_rd_s = (n * 0.6 * as_stud * fua) / 1.25 / 1000.0  # kN

        # 2. Concrete pryout: VRd,cp = k8 * NRd,c (k8 = 2.0 for hef >= 60mm)
        tens = self.calculate_tension_resistance_kn()
        k8 = 2.0 if (self.stud_length or 105.0) >= 60.0 else 1.0
        v_rd_cp = k8 * tens["n_rd_c_kn"]

        v_rd = min(v_rd_s, v_rd_cp)
        return {
            "v_rd_s_kn": round(v_rd_s, 2),
            "v_rd_cp_kn": round(v_rd_cp, 2),
            "v_rd_kn": round(v_rd, 2),
            "governing_mode": "Steel Stud Shear" if v_rd_s <= v_rd_cp else "Concrete Pryout"
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "profile_name": self.profile_name,
            "length": self.length,
            "num_anchors": self.num_anchors,
            "end_distance": self.end_distance,
            "concrete_fc_mpa": self.concrete_fc_mpa,
            "material": self.material,
            "anchor_type": self.anchor_type,
            "stud_diameter": self.stud_diameter,
            "stud_length": self.stud_length,
            "anchor_pitch": round(self.anchor_pitch, 1),
            "tension_capacity": self.calculate_tension_resistance_kn(),
            "shear_capacity": self.calculate_shear_resistance_kn(),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AnchorChannelDefinition":
        return cls(
            profile_name=str(data.get("profile_name", "HTA 50/30")),
            length=float(data.get("length", 350.0)),
            num_anchors=int(data.get("num_anchors", 2)),
            end_distance=float(data.get("end_distance", 50.0)),
            concrete_fc_mpa=float(data.get("concrete_fc_mpa", 30.0)),
            material=str(data.get("material", "S275")),
            anchor_type=str(data.get("anchor_type", "ROUND_STUD")),
            stud_diameter=float(data.get("stud_diameter", 16.0)) if data.get("stud_diameter") else None,
            stud_length=float(data.get("stud_length", 125.0)) if data.get("stud_length") else None,
        )
