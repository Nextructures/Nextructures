"""
core/bolt_clearance_checker.py

AISC 360 Chapter J & Eurocode 3 (EN 1993-1-8) Fastener Clearance & Edge Distance Auditor.
Automates validation of bolt hole diameters, minimum edge distances, bolt spacings,
and impact wrench socket clearances for structural steel detailing.
"""

from __future__ import annotations
import math
from typing import List, Dict, Any, Tuple


class BoltClearanceChecker:
    """Fastener Code Compliance Auditor (AISC 360 / Eurocode 3)."""

    # AISC 360 Table J3.4 Minimum Edge Distances (mm)
    AISC_MIN_EDGE = {
        12: 18.0,
        16: 22.0,
        20: 28.0,
        22: 30.0,
        24: 34.0,
        27: 38.0,
        30: 42.0,
        36: 50.0,
    }

    # Eurocode 3 EN 1993-1-8 Table 3.3 Hole Clearances (mm)
    EC3_HOLE_CLEARANCE = {
        12: 1.0,
        14: 1.0,
        16: 2.0,
        20: 2.0,
        22: 2.0,
        24: 2.0,
        27: 3.0,
        30: 3.0,
    }

    @classmethod
    def get_min_edge_distance(cls, bolt_dia: float, standard: str = "AISC_360") -> float:
        """Computes minimum allowable edge distance (mm) from center of standard hole to part edge."""
        d = int(round(bolt_dia))
        if standard.upper().startswith("AISC"):
            return cls.AISC_MIN_EDGE.get(d, max(20.0, 1.25 * bolt_dia))
        else:
            # Eurocode 3: e1 >= 1.2 * d0 (where d0 = d + clearance)
            clr = cls.EC3_HOLE_CLEARANCE.get(d, 2.0)
            return 1.2 * (bolt_dia + clr)

    @classmethod
    def get_min_bolt_spacing(cls, bolt_dia: float, standard: str = "AISC_360") -> float:
        """Computes minimum allowable center-to-center bolt pitch/gauge spacing (mm)."""
        if standard.upper().startswith("AISC"):
            # AISC 360 Section J3.3: 2.67 * d (preferred 3.0 * d)
            return 2.67 * bolt_dia
        else:
            # Eurocode 3: p1 >= 2.2 * d0
            d = int(round(bolt_dia))
            clr = cls.EC3_HOLE_CLEARANCE.get(d, 2.0)
            return 2.2 * (bolt_dia + clr)

    @classmethod
    def get_socket_wrench_clearance(cls, bolt_dia: float) -> float:
        """Returns standard heavy hex pneumatic impact wrench socket clearance radius (mm)."""
        # Socket outer radius ~ 1.5 * d + 8mm
        return (1.5 * bolt_dia + 8.0) / 2.0

    @classmethod
    def check_bolt_group(cls, bg: Dict[str, Any], standard: str = "AISC_360") -> Dict[str, Any]:
        """Audits a single BOLT_GROUP object against code requirements."""
        dia = float(bg.get("bolt_size", bg.get("diameter", 20.0)))
        pitch = float(bg.get("pitch", 75.0))
        gauge = float(bg.get("gauge", 70.0))
        edge_x = float(bg.get("edge_distance_x", bg.get("edge_distance", 35.0)))
        edge_y = float(bg.get("edge_distance_y", bg.get("edge_distance", 35.0)))

        min_edge = cls.get_min_edge_distance(dia, standard)
        min_space = cls.get_min_bolt_spacing(dia, standard)

        violations = []
        if edge_x < min_edge - 0.1:
            violations.append(f"Longitudinal edge distance {edge_x:.1f}mm < required min {min_edge:.1f}mm")
        if edge_y < min_edge - 0.1:
            violations.append(f"Transverse edge distance {edge_y:.1f}mm < required min {min_edge:.1f}mm")
        if pitch < min_space - 0.1:
            violations.append(f"Bolt pitch spacing {pitch:.1f}mm < required min {min_space:.1f}mm")
        if gauge < min_space - 0.1:
            violations.append(f"Bolt gauge spacing {gauge:.1f}mm < required min {min_space:.1f}mm")

        passed = (len(violations) == 0)
        return {
            "id": bg.get("id"),
            "bolt_size": f"M{int(dia)}",
            "standard": standard,
            "min_edge_required": min_edge,
            "min_spacing_required": min_space,
            "actual_edge": min(edge_x, edge_y),
            "actual_spacing": min(pitch, gauge),
            "passed": passed,
            "violations": violations,
        }

    @classmethod
    def check_model_bolts(cls, scene_objects: List[Dict[str, Any]], standard: str = "AISC_360") -> Dict[str, Any]:
        """Audits all bolt groups in the active 3D model."""
        bolt_groups = [o for o in scene_objects if o.get("type") == "BOLT_GROUP"]

        # Also extract bolt parameters from connections
        for o in scene_objects:
            if "bolts" in o and isinstance(o["bolts"], list):
                for b in o["bolts"]:
                    if isinstance(b, dict):
                        bolt_groups.append(b)

        results = []
        passed_count = 0
        failed_count = 0

        for idx, bg in enumerate(bolt_groups):
            res = cls.check_bolt_group(bg, standard)
            results.append(res)
            if res["passed"]:
                passed_count += 1
            else:
                failed_count += 1

        total = len(results)
        compliance_pct = (passed_count / total * 100.0) if total > 0 else 100.0

        return {
            "total_groups": total,
            "passed_count": passed_count,
            "failed_count": failed_count,
            "compliance_pct": round(compliance_pct, 1),
            "standard": standard,
            "results": results,
        }
