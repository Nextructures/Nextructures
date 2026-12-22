"""
core/weld_symbol_engine.py

AWS D1.1 / ISO 2553 Structural Welding Metallurgy & Symbol Engine for NexTructures.
Provides parametric weld definitions, groove/fillet geometry specifications, dual-side
weld notation (Arrow Side / Other Side), intermittent staggered pitch calculations,
and AWS/ISO 2D/3D symbol paths.
"""

from __future__ import annotations
import math
from enum import Enum
from typing import Dict, Any, Optional, List, Tuple
from dataclasses import dataclass, field


class WeldType(str, Enum):
    FILLET = "FILLET"
    SQUARE = "SQUARE"
    V_GROOVE = "V_GROOVE"
    BEVEL = "BEVEL"
    FLARE_BEVEL = "FLARE_BEVEL"
    PLUG = "PLUG"
    SPOT = "SPOT"
    SEAM = "SEAM"


class WeldContour(str, Enum):
    NONE = "NONE"
    FLUSH = "FLUSH"
    CONVEX = "CONVEX"
    CONCAVE = "CONCAVE"


class WeldFinish(str, Enum):
    NONE = "NONE"
    CHIPPING = "CHIPPING"
    GRINDING = "GRINDING"
    MACHINING = "MACHINING"


class NDTLevel(str, Enum):
    NONE = "NONE"
    VISUAL = "VISUAL"               # VT
    MAGNETIC_PARTICLE = "MT"       # MT
    ULTRASONIC = "UT"              # UT
    RADIOGRAPHIC = "RT"            # RT


@dataclass
class WeldSideSpec:
    """Specification for one side of the welded joint (Arrow Side or Other Side)."""
    weld_type: str = WeldType.FILLET.value
    size_mm: float = 6.0
    length_mm: float = 0.0          # 0.0 = continuous full-length
    pitch_mm: float = 0.0           # Center-to-center pitch for intermittent welds
    root_opening_mm: float = 0.0
    groove_angle_deg: float = 0.0
    contour: str = WeldContour.NONE.value
    finish: str = WeldFinish.NONE.value

    def is_intermittent(self) -> bool:
        return self.length_mm > 0.0 and self.pitch_mm > self.length_mm

    def get_dimension_string(self) -> str:
        """Returns standard AWS dimension string, e.g., '6' or '6 50-150'."""
        s_str = f"{self.size_mm:.1f}".rstrip("0").rstrip(".")
        if self.is_intermittent():
            l_str = f"{self.length_mm:.0f}"
            p_str = f"{self.pitch_mm:.0f}"
            return f"{s_str} ({l_str}-{p_str})"
        elif self.length_mm > 0.0:
            return f"{s_str} ({self.length_mm:.0f})"
        return s_str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "weld_type": self.weld_type,
            "size_mm": self.size_mm,
            "length_mm": self.length_mm,
            "pitch_mm": self.pitch_mm,
            "root_opening_mm": self.root_opening_mm,
            "groove_angle_deg": self.groove_angle_deg,
            "contour": self.contour,
            "finish": self.finish,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> WeldSideSpec:
        return cls(
            weld_type=data.get("weld_type", WeldType.FILLET.value),
            size_mm=float(data.get("size_mm", 6.0)),
            length_mm=float(data.get("length_mm", 0.0)),
            pitch_mm=float(data.get("pitch_mm", 0.0)),
            root_opening_mm=float(data.get("root_opening_mm", 0.0)),
            groove_angle_deg=float(data.get("groove_angle_deg", 0.0)),
            contour=data.get("contour", WeldContour.NONE.value),
            finish=data.get("finish", WeldFinish.NONE.value),
        )


@dataclass
class WeldDefinition:
    """
    Complete AWS D1.1 / ISO 2553 Parametric Weld Specification.
    Includes Arrow Side (Below line), Other Side (Above line), Shop/Site flag,
    All-around perimeter circle, and NDT/process tail notes.
    """
    id: Optional[int] = None
    name: str = "WELD_SPEC"
    arrow_side: WeldSideSpec = field(default_factory=WeldSideSpec)
    other_side: Optional[WeldSideSpec] = None
    is_shop_weld: bool = True       # True = Shop weld, False = Site/Field weld (flag)
    is_all_around: bool = False     # True = All-around circle at leader junction
    tail_text: str = ""             # NDT/Process note (e.g. "UT / E7018")
    electrode: str = "E70XX"        # AWS filler electrode classification
    ndt_level: str = NDTLevel.NONE.value
    joint_length_mm: float = 300.0  # Overall joint length

    def get_effective_throat(self, side: str = "arrow") -> float:
        """Returns effective throat thickness (a = s * 0.707 for fillet welds)."""
        spec = self.arrow_side if side == "arrow" else self.other_side
        if not spec:
            return 0.0
        if spec.weld_type == WeldType.FILLET.value:
            return round(spec.size_mm * 0.7071, 2)
        elif spec.weld_type in (WeldType.V_GROOVE.value, WeldType.BEVEL.value, WeldType.SQUARE.value):
            return spec.size_mm  # Full penetration or specified groove depth
        return spec.size_mm

    def calculate_nominal_shear_capacity_kn(self, side: str = "arrow") -> float:
        """
        Calculates design shear capacity in kN per AISC 360 Section J2.4 / AWS D1.1:
        Rn = 0.60 * Fexx * 0.707 * s * L (with phi = 0.75 LRFD)
        Fexx = 70 ksi = 482.6 MPa for E70XX
        """
        spec = self.arrow_side if side == "arrow" else self.other_side
        if not spec:
            return 0.0

        f_exx = 482.6  # MPa for E70XX
        throat = self.get_effective_throat(side)
        eff_len = spec.length_mm if spec.length_mm > 0.0 else self.joint_length_mm

        # Area of weld throat in mm2
        a_w = throat * eff_len
        # Nominal strength in N: 0.60 * F_exx * A_w
        r_n = 0.60 * f_exx * a_w
        # LRFD design capacity phi * Rn (phi = 0.75)
        phi_rn_kn = (0.75 * r_n) / 1000.0
        return round(phi_rn_kn, 2)

    def get_symbol_summary(self) -> str:
        """Returns concise human-readable weld symbol summary."""
        parts = []
        loc = "Shop" if self.is_shop_weld else "Site [FLAG]"
        parts.append(loc)
        if self.is_all_around:
            parts.append("All-Around \u27d0")
        arrow_str = f"\u25bc {self.arrow_side.weld_type} {self.arrow_side.get_dimension_string()}"
        parts.append(arrow_str)
        if self.other_side:
            other_str = f"\u25b2 {self.other_side.weld_type} {self.other_side.get_dimension_string()}"
            parts.append(other_str)
        if self.tail_text:
            parts.append(f"[{self.tail_text}]")
        return " | ".join(parts)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "arrow_side": self.arrow_side.to_dict(),
            "other_side": self.other_side.to_dict() if self.other_side else None,
            "is_shop_weld": self.is_shop_weld,
            "is_all_around": self.is_all_around,
            "tail_text": self.tail_text,
            "electrode": self.electrode,
            "ndt_level": self.ndt_level,
            "joint_length_mm": self.joint_length_mm,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> WeldDefinition:
        arr_side = WeldSideSpec.from_dict(data.get("arrow_side", {}))
        oth_side = WeldSideSpec.from_dict(data["other_side"]) if data.get("other_side") else None
        return cls(
            id=data.get("id"),
            name=data.get("name", "WELD_SPEC"),
            arrow_side=arr_side,
            other_side=oth_side,
            is_shop_weld=data.get("is_shop_weld", True),
            is_all_around=data.get("is_all_around", False),
            tail_text=data.get("tail_text", ""),
            electrode=data.get("electrode", "E70XX"),
            ndt_level=data.get("ndt_level", NDTLevel.NONE.value),
            joint_length_mm=float(data.get("joint_length_mm", 300.0)),
        )


STANDARD_WELD_PRESETS: Dict[str, WeldDefinition] = {
    "SHOP_FILLET_6": WeldDefinition(
        name="6mm Shop Fillet Weld",
        arrow_side=WeldSideSpec(weld_type=WeldType.FILLET.value, size_mm=6.0),
        is_shop_weld=True,
        is_all_around=False,
        electrode="E70XX",
    ),
    "SHOP_FILLET_8": WeldDefinition(
        name="8mm Shop Fillet Weld",
        arrow_side=WeldSideSpec(weld_type=WeldType.FILLET.value, size_mm=8.0),
        is_shop_weld=True,
        is_all_around=False,
        electrode="E70XX",
    ),
    "SITE_FILLET_6": WeldDefinition(
        name="6mm Field / Site Fillet Weld",
        arrow_side=WeldSideSpec(weld_type=WeldType.FILLET.value, size_mm=6.0),
        is_shop_weld=False,
        is_all_around=False,
        tail_text="FIELD WELD",
        electrode="E7018",
    ),
    "ALL_AROUND_FILLET_6": WeldDefinition(
        name="6mm All-Around Fillet Weld",
        arrow_side=WeldSideSpec(weld_type=WeldType.FILLET.value, size_mm=6.0),
        is_shop_weld=True,
        is_all_around=True,
        electrode="E70XX",
    ),
    "DOUBLE_FILLET_8": WeldDefinition(
        name="8mm Double Fillet Weld (Both Sides)",
        arrow_side=WeldSideSpec(weld_type=WeldType.FILLET.value, size_mm=8.0),
        other_side=WeldSideSpec(weld_type=WeldType.FILLET.value, size_mm=8.0),
        is_shop_weld=True,
        is_all_around=False,
        electrode="E70XX",
    ),
    "CJP_V_GROOVE": WeldDefinition(
        name="Complete Joint Penetration (CJP) V-Groove",
        arrow_side=WeldSideSpec(weld_type=WeldType.V_GROOVE.value, size_mm=12.0, root_opening_mm=3.0, groove_angle_deg=45.0),
        is_shop_weld=True,
        is_all_around=False,
        tail_text="CJP / NDT-UT 100%",
        electrode="E7018",
        ndt_level=NDTLevel.ULTRASONIC.value,
    ),
    "INTERMITTENT_50_150": WeldDefinition(
        name="Intermittent Fillet Weld 50(150)",
        arrow_side=WeldSideSpec(weld_type=WeldType.FILLET.value, size_mm=6.0, length_mm=50.0, pitch_mm=150.0),
        is_shop_weld=True,
        is_all_around=False,
        electrode="E70XX",
    ),
}
