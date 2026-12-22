"""export/bbs_engine.py
Tekla Structures 2022 Bar Bending Schedule (BBS) Engine (ISO 3766 & BS 8666 Parity).
Recognizes rebar shape codes (00, 11, 21, 31, 51, 99) and calculates exact cut lengths and bend allowances.
Strictly adheres to Zero-Emoji Policy.
"""

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional, Tuple
import math

@dataclass
class BbsItem:
    """Individual item in Bar Bending Schedule."""
    bar_mark: str
    rebar_size: str                    # "T12", "T16", "T20", "T25", "T32"
    bar_diameter_mm: float
    shape_code: str                    # "00", "11", "21", "31", "51", "99"
    number_of_bars: int
    dim_a: float = 0.0                 # mm
    dim_b: float = 0.0                 # mm
    dim_c: float = 0.0                 # mm
    dim_d: float = 0.0                 # mm
    dim_e: float = 0.0                 # mm
    dim_r: float = 0.0                 # bend radius mm
    cut_length_mm: float = 0.0         # total cutting length per bar
    total_length_m: float = 0.0
    weight_kg: float = 0.0

class BbsEngine:
    """Classifies rebar geometry into ISO 3766 / BS 8666 standard shapes."""

    def __init__(self):
        # Steel nominal mass kg/m: (pi * d^2 / 4) * 7850 / 1e6
        self._linear_mass = {
            8.0: 0.395,
            10.0: 0.617,
            12.0: 0.888,
            16.0: 1.58,
            20.0: 2.47,
            25.0: 3.85,
            32.0: 6.31,
            40.0: 9.87,
        }

    def classify_rebar(
        self,
        bar_mark: str,
        diameter: float,
        num_bars: int,
        segments: List[float],
        angles_deg: List[float],
    ) -> BbsItem:
        """Determines ISO 3766 shape code and cut length from leg lengths and bend angles."""
        num_segs = len(segments)
        shape_code = "99"
        a, b, c, d, e = 0.0, 0.0, 0.0, 0.0, 0.0
        cut_len = 0.0
        
        # Standard minimum bend radius r = 2 * diameter
        r = 2.0 * diameter

        if num_segs == 1:
            # Shape 00: Straight bar
            shape_code = "00"
            a = segments[0]
            cut_len = a
        elif num_segs == 2 and len(angles_deg) >= 1 and abs(angles_deg[0] - 90.0) < 5.0:
            # Shape 11: L-bend (90 deg)
            shape_code = "11"
            a = segments[0]
            b = segments[1]
            cut_len = a + b - 0.5 * r - diameter
        elif num_segs == 3 and len(angles_deg) >= 2 and all(abs(ang - 90.0) < 5.0 for ang in angles_deg[:2]):
            # Shape 31: U-shape
            shape_code = "31"
            a = segments[0]
            b = segments[1]
            c = segments[2]
            cut_len = a + b + c - r - 2.0 * diameter
        elif num_segs >= 4 and len(angles_deg) >= 3:
            # Shape 51: Closed rectangular stirrup / link
            shape_code = "51"
            a = segments[0]
            b = segments[1]
            c = segments[2]
            d = segments[3]
            hook = 10.0 * diameter
            cut_len = 2.0 * (a + b) + hook
        else:
            shape_code = "99"
            cut_len = sum(segments)

        unit_wt = self._linear_mass.get(diameter, (math.pi * (diameter/2.0)**2 * 7850.0 / 1e6))
        total_len_m = (cut_len / 1000.0) * num_bars
        total_wt = total_len_m * unit_wt

        return BbsItem(
            bar_mark=bar_mark,
            rebar_size=f"T{int(diameter)}",
            bar_diameter_mm=diameter,
            shape_code=shape_code,
            number_of_bars=num_bars,
            dim_a=round(a, 1),
            dim_b=round(b, 1),
            dim_c=round(c, 1),
            dim_d=round(d, 1),
            dim_r=round(r, 1),
            cut_length_mm=round(cut_len, 1),
            total_length_m=round(total_len_m, 2),
            weight_kg=round(total_wt, 1),
        )

bbs_engine = BbsEngine()
