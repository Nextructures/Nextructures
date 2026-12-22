"""
core/bent_plate_engine.py

Tekla Structures 2022 Bent Plate & Sheet Metal Unfolding Engine.
Provides:
- Unfolding of multi-segment cylindrical, conical, and angular bent steel plates into flat 2D patterns.
- Neutral axis compensation using industrial K-factor and Bend Allowance (BA) calculations:
    BA = (pi / 180) * angle_deg * (inner_radius + K * thickness)
- Automatic generation of Flat Pattern DXF output:
    * CUTTING_LINE layer: Outer boundary and inner cutouts
    * BEND_LINE layer: Dashed fold lines with bend angle and direction (UP/DOWN)
- Parametric factory presets for L-brackets, U-channels, Z-profiles, and curved chute liners.

Strict zero-emoji compliance.
"""

from __future__ import annotations
import math
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Tuple, Dict, Any, Optional


class BendDirection(str, Enum):
    UP = "UP"
    DOWN = "DOWN"


@dataclass
class BendLine:
    """Represents a press-brake fold line on the developed flat pattern."""
    start_pt: Tuple[float, float]
    end_pt: Tuple[float, float]
    angle_deg: float
    inner_radius: float
    direction: BendDirection = BendDirection.UP
    bend_allowance: float = 0.0

    @property
    def label(self) -> str:
        """Standard manufacturing text callout."""
        return f"{self.direction.value} {abs(self.angle_deg):.0f} DEG R={self.inner_radius:.1f}"


@dataclass
class FlatPattern:
    """Developed 2D flat plate geometry ready for CNC laser, plasma, or waterjet cutting."""
    part_mark: str
    thickness: float
    material: str = "S355JR"
    outer_contour: List[Tuple[float, float]] = field(default_factory=list)
    inner_contours: List[List[Tuple[float, float]]] = field(default_factory=list)
    bend_lines: List[BendLine] = field(default_factory=list)

    @property
    def overall_length(self) -> float:
        """Total developed length along X axis (mm)."""
        if not self.outer_contour:
            return 0.0
        xs = [p[0] for p in self.outer_contour]
        return round(max(xs) - min(xs), 2)

    @property
    def overall_width(self) -> float:
        """Total developed width along Y axis (mm)."""
        if not self.outer_contour:
            return 0.0
        ys = [p[1] for p in self.outer_contour]
        return round(max(ys) - min(ys), 2)

    @property
    def flat_weight_kg(self) -> float:
        """Theoretical steel weight based on bounding area and thickness (7850 kg/m3)."""
        vol_m3 = (self.overall_length / 1000.0) * (self.overall_width / 1000.0) * (self.thickness / 1000.0)
        return round(vol_m3 * 7850.0, 2)

    def to_dxf_string(self) -> str:
        """
        Generates standard AutoCAD DXF R12 string representation.
        Separates geometries onto CUTTING_LINE and BEND_LINE layers.
        """
        lines: List[str] = [
            "0", "SECTION",
            "2", "ENTITIES"
        ]

        # 1. Outer Cutting Contour (Polyline / Lines)
        if len(self.outer_contour) >= 2:
            n = len(self.outer_contour)
            for i in range(n):
                p1 = self.outer_contour[i]
                p2 = self.outer_contour[(i + 1) % n]
                lines.extend([
                    "0", "LINE",
                    "8", "CUTTING_LINE",
                    "10", f"{p1[0]:.3f}",
                    "20", f"{p1[1]:.3f}",
                    "30", "0.000",
                    "11", f"{p2[0]:.3f}",
                    "21", f"{p2[1]:.3f}",
                    "31", "0.000"
                ])

        # 2. Inner Contours / Cutouts
        for cutout in self.inner_contours:
            nc = len(cutout)
            if nc >= 2:
                for i in range(nc):
                    p1 = cutout[i]
                    p2 = cutout[(i + 1) % nc]
                    lines.extend([
                        "0", "LINE",
                        "8", "CUTTING_LINE",
                        "10", f"{p1[0]:.3f}",
                        "20", f"{p1[1]:.3f}",
                        "30", "0.000",
                        "11", f"{p2[0]:.3f}",
                        "21", f"{p2[1]:.3f}",
                        "31", "0.000"
                    ])

        # 3. Bend Lines (Dashed fold lines)
        for bl in self.bend_lines:
            lines.extend([
                "0", "LINE",
                "8", "BEND_LINE",
                "10", f"{bl.start_pt[0]:.3f}",
                "20", f"{bl.start_pt[1]:.3f}",
                "30", "0.000",
                "11", f"{bl.end_pt[0]:.3f}",
                "21", f"{bl.end_pt[1]:.3f}",
                "31", "0.000"
            ])

        lines.extend([
            "0", "ENDSEC",
            "0", "EOF"
        ])

        return "\n".join(lines) + "\n"


class BentPlateEngine:
    """
    Core geometric unfolding processor for bent and curved steel plates.
    """

    DEFAULT_K_FACTOR: float = 0.33  # Standard for structural mild steel (S275/S355)

    @classmethod
    def calculate_bend_allowance(
        cls,
        angle_deg: float,
        inner_radius: float,
        thickness: float,
        k_factor: Optional[float] = None
    ) -> float:
        """
        Calculates the developed neutral axis arc length (Bend Allowance) in mm.
        Formula: BA = (pi / 180) * angle * (R + K * t)
        """
        k = k_factor if k_factor is not None else cls.DEFAULT_K_FACTOR
        theta_rad = math.radians(abs(angle_deg))
        ba = theta_rad * (inner_radius + k * thickness)
        return round(ba, 3)

    @classmethod
    def unfold_l_bracket(
        cls,
        flange1_len: float,
        flange2_len: float,
        width: float,
        thickness: float,
        angle_deg: float = 90.0,
        inner_radius: float = 10.0,
        k_factor: Optional[float] = None,
        part_mark: str = "BP1",
        holes: Optional[List[Tuple[float, float, float]]] = None
    ) -> FlatPattern:
        """
        Unfolds a single-bend L-bracket into a flat sheet pattern.
        """
        ba = cls.calculate_bend_allowance(angle_deg, inner_radius, thickness, k_factor)
        
        # Effective flat length = flat leg 1 + bend allowance + flat leg 2
        # Note: Outside setback is deducted if flanges are exterior measurements
        flat1 = max(10.0, flange1_len - (inner_radius + thickness))
        flat2 = max(10.0, flange2_len - (inner_radius + thickness))
        total_len = flat1 + ba + flat2

        # Outer rectangle boundary: (0, 0) to (total_len, width)
        outer_contour = [
            (0.0, 0.0),
            (total_len, 0.0),
            (total_len, width),
            (0.0, width)
        ]

        # Bend line located at centerline of the bend zone: X = flat1 + ba / 2.0
        bend_x = flat1 + ba / 2.0
        bend_line = BendLine(
            start_pt=(round(bend_x, 2), 0.0),
            end_pt=(round(bend_x, 2), width),
            angle_deg=angle_deg,
            inner_radius=inner_radius,
            direction=BendDirection.UP,
            bend_allowance=ba
        )

        inner_contours = []
        if holes:
            for hx, hy, dia in holes:
                # Approximate circular hole as an 8-sided polygon
                pts = []
                r = dia / 2.0
                for a in range(8):
                    ang = math.radians(a * 45.0)
                    pts.append((round(hx + r * math.cos(ang), 2), round(hy + r * math.sin(ang), 2)))
                inner_contours.append(pts)

        return FlatPattern(
            part_mark=part_mark,
            thickness=thickness,
            outer_contour=outer_contour,
            inner_contours=inner_contours,
            bend_lines=[bend_line]
        )

    @classmethod
    def unfold_u_channel(
        cls,
        web_len: float,
        flange1_len: float,
        flange2_len: float,
        width: float,
        thickness: float,
        inner_radius: float = 12.0,
        k_factor: Optional[float] = None,
        part_mark: str = "UC1"
    ) -> FlatPattern:
        """
        Unfolds a dual-bend U-channel profile into a developed flat plate.
        """
        ba = cls.calculate_bend_allowance(90.0, inner_radius, thickness, k_factor)
        
        flat_flange1 = max(10.0, flange1_len - (inner_radius + thickness))
        flat_web = max(10.0, web_len - 2.0 * (inner_radius + thickness))
        flat_flange2 = max(10.0, flange2_len - (inner_radius + thickness))

        total_len = flat_flange1 + ba + flat_web + ba + flat_flange2

        outer_contour = [
            (0.0, 0.0),
            (total_len, 0.0),
            (total_len, width),
            (0.0, width)
        ]

        bend1_x = flat_flange1 + ba / 2.0
        bend2_x = flat_flange1 + ba + flat_web + ba / 2.0

        bend_lines = [
            BendLine(start_pt=(round(bend1_x, 2), 0.0), end_pt=(round(bend1_x, 2), width), angle_deg=90.0, inner_radius=inner_radius, direction=BendDirection.UP, bend_allowance=ba),
            BendLine(start_pt=(round(bend2_x, 2), 0.0), end_pt=(round(bend2_x, 2), width), angle_deg=90.0, inner_radius=inner_radius, direction=BendDirection.UP, bend_allowance=ba)
        ]

        return FlatPattern(
            part_mark=part_mark,
            thickness=thickness,
            outer_contour=outer_contour,
            bend_lines=bend_lines
        )

    @classmethod
    def unfold_cylindrical_panel(
        cls,
        radius: float,
        arc_angle_deg: float,
        height: float,
        thickness: float,
        k_factor: Optional[float] = None,
        part_mark: str = "CYL1"
    ) -> FlatPattern:
        """
        Unfolds a continuously rolled cylindrical steel plate (e.g. spiral chute / pipe section).
        """
        ba = cls.calculate_bend_allowance(arc_angle_deg, radius, thickness, k_factor)
        outer_contour = [
            (0.0, 0.0),
            (ba, 0.0),
            (ba, height),
            (0.0, height)
        ]
        return FlatPattern(
            part_mark=part_mark,
            thickness=thickness,
            outer_contour=outer_contour,
            bend_lines=[]  # Continuously rolled, no discrete brake lines
        )
