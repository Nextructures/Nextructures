"""
core/wrench_clearance.py

AISC 15th Edition Table 7-15 & Eurocode EN 1090-2 Bolt Wrench Socket Clearance Validator
for OpenBIM / NexTructures.

Evaluates bolt group constructibility and accessibility for field and shop tightening.
Verifies that:
1. Impact wrench sockets fit over nuts without colliding with adjacent beam flanges,
   column flanges, webs, or stiffeners (Clearance C1).
2. Minimum entering distance for open-end / box wrenches is satisfied (Clearance C2).
3. Bolt-to-bolt pitch satisfies AISC J3.3 minimum (2.67 * d, preferred 3.0 * d) and
   does not cause socket-to-socket outer diameter interference.
4. Edge distances satisfy AISC Table J3.4 minimum requirements.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Sequence, Tuple, Union


class ClearanceIssueSeverity(Enum):
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"


class ClearanceIssueType(Enum):
    SOCKET_INTERFERENCE = "SOCKET_INTERFERENCE"         # Nut cannot be tightened with impact wrench socket
    MANUAL_WRENCH_ONLY = "MANUAL_WRENCH_ONLY"           # Fits open-end wrench (C2) but not impact socket (C1)
    BOLT_TO_BOLT_PITCH = "BOLT_TO_BOLT_PITCH"           # Bolt spacing < AISC J3.3 minimum 2.67*d
    SOCKET_TO_SOCKET_CLASH = "SOCKET_TO_SOCKET_CLASH"   # Socket OD overlaps adjacent nut
    EDGE_DISTANCE_DEFICIT = "EDGE_DISTANCE_DEFICIT"     # Distance to plate edge < AISC Table J3.4


@dataclass
class FastenerClearanceSpec:
    """AISC Table 7-15 & EN 1090-2 nominal fastener clearance dimensions in mm."""
    nominal_diameter: float
    name: str
    socket_outer_dia: float        # OD of impact wrench socket
    clearance_c1_impact: float     # Centerline of bolt to obstacle for impact wrench
    clearance_c2_manual: float     # Centerline of bolt to obstacle for open-end wrench
    nut_width_across_flats: float  # Wrench size
    nut_thickness: float           # Height of heavy hex nut
    min_pitch_absolute: float      # 2.67 * d
    min_pitch_preferred: float     # 3.0 * d
    min_edge_distance_sheared: float  # AISC Table J3.4 sheared edges
    min_edge_distance_rolled: float   # AISC Table J3.4 rolled / saw-cut edges


# AISC 15th Edition Table 7-15 Standard Fastener Specifications (Heavy Hex A325 / A490 / Grade 8.8 / 10.9)
FASTENER_SPECS: Dict[float, FastenerClearanceSpec] = {
    12.0: FastenerClearanceSpec(
        nominal_diameter=12.0, name="M12 (1/2\")",
        socket_outer_dia=28.0, clearance_c1_impact=25.0, clearance_c2_manual=20.0,
        nut_width_across_flats=22.0, nut_thickness=12.0,
        min_pitch_absolute=32.0, min_pitch_preferred=40.0,
        min_edge_distance_sheared=22.0, min_edge_distance_rolled=19.0
    ),
    16.0: FastenerClearanceSpec(
        nominal_diameter=16.0, name="M16 (5/8\")",
        socket_outer_dia=34.0, clearance_c1_impact=29.0, clearance_c2_manual=23.0,
        nut_width_across_flats=27.0, nut_thickness=16.0,
        min_pitch_absolute=43.0, min_pitch_preferred=50.0,
        min_edge_distance_sheared=28.0, min_edge_distance_rolled=22.0
    ),
    20.0: FastenerClearanceSpec(
        nominal_diameter=20.0, name="M20 (3/4\")",
        socket_outer_dia=42.0, clearance_c1_impact=32.0, clearance_c2_manual=26.0,
        nut_width_across_flats=32.0, nut_thickness=20.0,
        min_pitch_absolute=54.0, min_pitch_preferred=65.0,
        min_edge_distance_sheared=32.0, min_edge_distance_rolled=26.0
    ),
    22.0: FastenerClearanceSpec(
        nominal_diameter=22.0, name="M22 (7/8\")",
        socket_outer_dia=48.0, clearance_c1_impact=36.0, clearance_c2_manual=29.0,
        nut_width_across_flats=36.0, nut_thickness=22.0,
        min_pitch_absolute=59.0, min_pitch_preferred=70.0,
        min_edge_distance_sheared=38.0, min_edge_distance_rolled=30.0
    ),
    24.0: FastenerClearanceSpec(
        nominal_diameter=24.0, name="M24 (1\")",
        socket_outer_dia=54.0, clearance_c1_impact=41.0, clearance_c2_manual=33.0,
        nut_width_across_flats=41.0, nut_thickness=24.0,
        min_pitch_absolute=64.0, min_pitch_preferred=75.0,
        min_edge_distance_sheared=44.0, min_edge_distance_rolled=34.0
    ),
    27.0: FastenerClearanceSpec(
        nominal_diameter=27.0, name="M27 (1-1/8\")",
        socket_outer_dia=60.0, clearance_c1_impact=45.0, clearance_c2_manual=36.0,
        nut_width_across_flats=46.0, nut_thickness=27.0,
        min_pitch_absolute=72.0, min_pitch_preferred=85.0,
        min_edge_distance_sheared=48.0, min_edge_distance_rolled=38.0
    ),
    30.0: FastenerClearanceSpec(
        nominal_diameter=30.0, name="M30 (1-1/4\")",
        socket_outer_dia=66.0, clearance_c1_impact=50.0, clearance_c2_manual=40.0,
        nut_width_across_flats=50.0, nut_thickness=30.0,
        min_pitch_absolute=80.0, min_pitch_preferred=95.0,
        min_edge_distance_sheared=54.0, min_edge_distance_rolled=42.0
    ),
    36.0: FastenerClearanceSpec(
        nominal_diameter=36.0, name="M36 (1-1/2\")",
        socket_outer_dia=78.0, clearance_c1_impact=60.0, clearance_c2_manual=48.0,
        nut_width_across_flats=60.0, nut_thickness=36.0,
        min_pitch_absolute=96.0, min_pitch_preferred=115.0,
        min_edge_distance_sheared=64.0, min_edge_distance_rolled=50.0
    ),
}


def get_fastener_spec(dia_or_name: Union[float, int, str]) -> FastenerClearanceSpec:
    """Retrieves standard FastenerClearanceSpec for a metric or imperial bolt designation."""
    if isinstance(dia_or_name, (int, float)):
        dia = float(dia_or_name)
    else:
        s = str(dia_or_name).strip().upper()
        # Parse imperial
        if '1/2' in s: dia = 12.0
        elif '5/8' in s: dia = 16.0
        elif '3/4' in s: dia = 20.0
        elif '7/8' in s: dia = 22.0
        elif '1-1/8' in s: dia = 27.0
        elif '1-1/4' in s: dia = 30.0
        elif '1-1/2' in s: dia = 36.0
        elif '1' in s: dia = 24.0
        else:
            import re
            nums = re.findall(r"\d+", s)
            dia = float(nums[0]) if nums else 20.0

    # Find closest standard size in table
    closest_key = min(FASTENER_SPECS.keys(), key=lambda k: abs(k - dia))
    return FASTENER_SPECS[closest_key]


@dataclass
class WrenchClearanceIssue:
    """Detailed constructibility issue detected during bolt clearance verification."""
    issue_type: ClearanceIssueType
    severity: ClearanceIssueSeverity
    bolt_index: int
    bolt_position: Tuple[float, float]
    bolt_diameter: float
    required_clearance_mm: float
    available_clearance_mm: float
    deficit_mm: float
    obstacle_name: str
    message: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "issue_type": self.issue_type.value,
            "severity": self.severity.value,
            "bolt_index": self.bolt_index,
            "bolt_position": list(self.bolt_position),
            "bolt_diameter": self.bolt_diameter,
            "required_clearance_mm": round(self.required_clearance_mm, 1),
            "available_clearance_mm": round(self.available_clearance_mm, 1),
            "deficit_mm": round(self.deficit_mm, 1),
            "obstacle_name": self.obstacle_name,
            "message": self.message,
        }


@dataclass
class WrenchClearanceReport:
    """Summary of bolt group constructibility and wrench clearance audit."""
    total_bolts_checked: int = 0
    is_constructible: bool = True
    issues: List[WrenchClearanceIssue] = field(default_factory=list)
    recommendations: List[str] = field(default_factory=list)

    @property
    def error_count(self) -> int:
        return sum(1 for i in self.issues if i.severity == ClearanceIssueSeverity.ERROR)

    @property
    def warning_count(self) -> int:
        return sum(1 for i in self.issues if i.severity == ClearanceIssueSeverity.WARNING)

    @property
    def summary_counts(self) -> Dict[str, int]:
        return {
            "total_bolts": self.total_bolts_checked,
            "errors": self.error_count,
            "warnings": self.warning_count,
            "issues": len(self.issues)
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "is_constructible": self.is_constructible,
            "summary": self.summary_counts,
            "recommendations": self.recommendations,
            "issues": [i.to_dict() for i in self.issues]
        }

    def to_text(self) -> str:
        lines = [
            "================================================================================",
            "          AISC TABLE 7-15 FASTENER WRENCH CLEARANCE AUDIT REPORT               ",
            "================================================================================",
            f"Total Bolts Evaluated: {self.total_bolts_checked} | Constructible: {'YES (PASS)' if self.is_constructible else 'NO (FAIL)'}",
            f"Violations: Errors: {self.error_count} | Warnings: {self.warning_count}",
            "--------------------------------------------------------------------------------",
        ]
        if self.issues:
            lines.extend([
                f"{'Severity':<10} {'Bolt':<6} {'Issue Type':<24} {'Req(mm)':<9} {'Avail(mm)':<10} {'Deficit':<8} {'Obstacle / Detail'}",
                f"{'-'*10} {'-'*6} {'-'*24} {'-'*9} {'-'*10} {'-'*8} {'-'*15}",
            ])
            for iss in self.issues:
                b_str = f"#{iss.bolt_index+1}"
                lines.append(
                    f"{iss.severity.value:<10} {b_str:<6} {iss.issue_type.value:<24} "
                    f"{iss.required_clearance_mm:<9.1f} {iss.available_clearance_mm:<10.1f} "
                    f"{iss.deficit_mm:<8.1f} {iss.obstacle_name}: {iss.message}"
                )
            lines.append("--------------------------------------------------------------------------------")
            if self.recommendations:
                lines.append("RECOMMENDATIONS FOR DETAILER:")
                for r in self.recommendations:
                    lines.append(f"  -> {r}")
        else:
            lines.append("All bolts satisfy AISC Table 7-15 socket clearance and minimum pitch. No clashes detected.")
        lines.append("================================================================================")
        return "\n".join(lines)


class WrenchClearanceValidator:
    """
    Constructibility validator for fastener wrench socket clearances and spacing.
    """

    @classmethod
    def validate_bolt_pattern(
        cls,
        bolt_positions: Sequence[Tuple[float, float]],
        bolt_diameter: float = 20.0,
        plate_bounds: Optional[Tuple[float, float, float, float]] = None, # (min_x, min_y, max_x, max_y)
        obstacles: Optional[Sequence[Dict[str, Any]]] = None
    ) -> WrenchClearanceReport:
        """
        Evaluates a 2D bolt group against AISC Table 7-15 clearances.
        
        Args:
            bolt_positions: List of (x, y) coordinates of bolt centers.
            bolt_diameter: Nominal bolt diameter in mm.
            plate_bounds: Optional (min_x, min_y, max_x, max_y) of connecting plate boundary.
            obstacles: Optional list of obstacles e.g. [{"name": "Beam Top Flange", "y": 300.0, "type": "HORIZONTAL_PLANE"}, ...]
        """
        spec = get_fastener_spec(bolt_diameter)
        issues: List[WrenchClearanceIssue] = []
        recommendations: List[str] = []

        n_bolts = len(bolt_positions)

        # 1. Bolt-to-Bolt Pitch and Socket-to-Socket Clash Checks
        for i in range(n_bolts):
            p1 = bolt_positions[i]
            for j in range(i + 1, n_bolts):
                p2 = bolt_positions[j]
                dist = math.dist(p1, p2)

                # Check socket OD clash (sockets cannot overlap)
                if dist < spec.socket_outer_dia:
                    deficit = spec.socket_outer_dia - dist
                    issues.append(WrenchClearanceIssue(
                        issue_type=ClearanceIssueType.SOCKET_TO_SOCKET_CLASH,
                        severity=ClearanceIssueSeverity.ERROR,
                        bolt_index=i,
                        bolt_position=p1,
                        bolt_diameter=bolt_diameter,
                        required_clearance_mm=spec.socket_outer_dia,
                        available_clearance_mm=dist,
                        deficit_mm=deficit,
                        obstacle_name=f"Adjacent Bolt #{j+1}",
                        message=f"Sockets clash! Center-to-center distance {dist:.1f}mm < Socket OD {spec.socket_outer_dia:.1f}mm."
                    ))

                # Check AISC J3.3 minimum pitch (2.67 * d)
                elif dist < spec.min_pitch_absolute:
                    deficit = spec.min_pitch_absolute - dist
                    issues.append(WrenchClearanceIssue(
                        issue_type=ClearanceIssueType.BOLT_TO_BOLT_PITCH,
                        severity=ClearanceIssueSeverity.ERROR,
                        bolt_index=i,
                        bolt_position=p1,
                        bolt_diameter=bolt_diameter,
                        required_clearance_mm=spec.min_pitch_absolute,
                        available_clearance_mm=dist,
                        deficit_mm=deficit,
                        obstacle_name=f"Adjacent Bolt #{j+1}",
                        message=f"Bolt spacing {dist:.1f}mm violates AISC J3.3 minimum pitch of {spec.min_pitch_absolute:.1f}mm."
                    ))

        # 2. Obstacle Clearances (AISC Table 7-15 C1 / C2)
        if obstacles:
            for i, p in enumerate(bolt_positions):
                px, py = p
                for obs in obstacles:
                    obs_name = obs.get("name", "Obstacle")
                    obs_type = obs.get("type", "PLANE")

                    dist_to_obs = 9999.0
                    if obs_type == "HORIZONTAL_PLANE" or "y" in obs:
                        dist_to_obs = abs(py - float(obs["y"]))
                    elif obs_type == "VERTICAL_PLANE" or "x" in obs:
                        dist_to_obs = abs(px - float(obs["x"]))
                    elif "line" in obs:
                        # Distance to line segment ((x1, y1), (x2, y2))
                        p1, p2 = obs["line"]
                        dist_to_obs = cls._point_to_segment_distance(p, p1, p2)

                    # Evaluate C1 impact wrench clearance
                    if dist_to_obs < spec.clearance_c2_manual:
                        # Neither impact wrench nor box wrench fits!
                        deficit = spec.clearance_c1_impact - dist_to_obs
                        issues.append(WrenchClearanceIssue(
                            issue_type=ClearanceIssueType.SOCKET_INTERFERENCE,
                            severity=ClearanceIssueSeverity.ERROR,
                            bolt_index=i,
                            bolt_position=p,
                            bolt_diameter=bolt_diameter,
                            required_clearance_mm=spec.clearance_c1_impact,
                            available_clearance_mm=dist_to_obs,
                            deficit_mm=deficit,
                            obstacle_name=obs_name,
                            message=f"Clearance {dist_to_obs:.1f}mm < C1 impact clearance {spec.clearance_c1_impact:.1f}mm. Socket cannot seat on nut!"
                        ))
                    elif dist_to_obs < spec.clearance_c1_impact:
                        # Impact wrench cannot seat, but manual wrench might fit
                        deficit = spec.clearance_c1_impact - dist_to_obs
                        issues.append(WrenchClearanceIssue(
                            issue_type=ClearanceIssueType.MANUAL_WRENCH_ONLY,
                            severity=ClearanceIssueSeverity.WARNING,
                            bolt_index=i,
                            bolt_position=p,
                            bolt_diameter=bolt_diameter,
                            required_clearance_mm=spec.clearance_c1_impact,
                            available_clearance_mm=dist_to_obs,
                            deficit_mm=deficit,
                            obstacle_name=obs_name,
                            message=f"Impact socket clearance deficit ({dist_to_obs:.1f}mm < {spec.clearance_c1_impact:.1f}mm). Requires manual wrench tightening."
                        ))

        # 3. Plate Edge Distance Checks (AISC Table J3.4)
        if plate_bounds:
            min_x, min_y, max_x, max_y = plate_bounds
            for i, p in enumerate(bolt_positions):
                px, py = p
                edge_distances = [
                    (px - min_x, "Left Edge"),
                    (max_x - px, "Right Edge"),
                    (py - min_y, "Bottom Edge"),
                    (max_y - py, "Top Edge"),
                ]
                for dist_e, edge_name in edge_distances:
                    if dist_e < spec.min_edge_distance_rolled:
                        deficit = spec.min_edge_distance_rolled - dist_e
                        issues.append(WrenchClearanceIssue(
                            issue_type=ClearanceIssueType.EDGE_DISTANCE_DEFICIT,
                            severity=ClearanceIssueSeverity.ERROR,
                            bolt_index=i,
                            bolt_position=p,
                            bolt_diameter=bolt_diameter,
                            required_clearance_mm=spec.min_edge_distance_rolled,
                            available_clearance_mm=dist_e,
                            deficit_mm=deficit,
                            obstacle_name=edge_name,
                            message=f"Edge distance {dist_e:.1f}mm violates AISC Table J3.4 minimum of {spec.min_edge_distance_rolled:.1f}mm."
                        ))

        # Build recommendations
        if any(iss.issue_type == ClearanceIssueType.SOCKET_INTERFERENCE for iss in issues):
            recommendations.append(
                f"Shift bolt line at least {max(iss.deficit_mm for iss in issues):.1f}mm away from obstructing flange/web, or increase bolt gauge."
            )
        if any(iss.issue_type == ClearanceIssueType.BOLT_TO_BOLT_PITCH for iss in issues):
            recommendations.append(
                f"Increase vertical bolt pitch to at least {spec.min_pitch_preferred:.0f}mm (3.0*d) to satisfy AISC spacing requirements."
            )
        if any(iss.issue_type == ClearanceIssueType.EDGE_DISTANCE_DEFICIT for iss in issues):
            recommendations.append(
                f"Increase plate dimension by at least {max(iss.deficit_mm for iss in issues):.1f}mm to achieve required edge distance."
            )

        is_constructible = not any(iss.severity == ClearanceIssueSeverity.ERROR for iss in issues)

        return WrenchClearanceReport(
            total_bolts_checked=n_bolts,
            is_constructible=is_constructible,
            issues=issues,
            recommendations=recommendations,
        )

    @staticmethod
    def _point_to_segment_distance(p: Tuple[float, float], a: Tuple[float, float], b: Tuple[float, float]) -> float:
        """Computes Euclidean distance from point p to line segment ab."""
        px, py = p
        ax, ay = a
        bx, by = b
        dx = bx - ax
        dy = by - ay
        l2 = dx * dx + dy * dy
        if l2 < 1e-6:
            return math.dist(p, a)
        t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / l2))
        proj_x = ax + t * dx
        proj_y = ay + t * dy
        return math.dist(p, (proj_x, proj_y))
