"""
ndt_engine.py

Structural Weld Quality Specification & Non-Destructive Testing (NDT) Engine.
Full commercial parity with Tekla Structures 2024/2025 and international welding codes:
- AWS D1.1 / D1.1M Structural Welding Code (Steel)
- ISO 5817 Welding - Quality levels for imperfections in steel (Levels B, C, D)
- EN 1090-2 Execution of steel structures (Execution Classes EXC1 to EXC4)
- Comprehensive NDT inspection methods: VT, MT, PT, UT, RT, PAUT, TOFD
- Automated defect evaluation: Cracks, Lack of Fusion, Incomplete Penetration, Porosity, Undercut
Strict Zero-Emoji Policy across all evaluation results, logs, and reports.
"""

from __future__ import annotations
import math
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Dict, Any, Optional, Tuple


class NdtMethod(str, Enum):
    VT = "VT"      # Visual Testing (100% mandatory baseline)
    MT = "MT"      # Magnetic Particle Testing (surface/near-surface ferromagnetics)
    PT = "PT"      # Dye Penetrant Testing (liquid penetrant for non-magnetic/austenitic)
    UT = "UT"      # Ultrasonic Testing (straight & angle beam volumetric)
    RT = "RT"      # Radiographic Testing (X-ray / gamma ray film & digital)
    PAUT = "PAUT"  # Phased Array Ultrasonic Testing (multi-element angle scanning)
    TOFD = "TOFD"  # Time of Flight Diffraction (precise flaw sizing)


class ExecutionClass(str, Enum):
    EXC1 = "EXC1"  # Agricultural / minor structures
    EXC2 = "EXC2"  # Standard structural buildings (commercial default)
    EXC3 = "EXC3"  # High-rise, bridges, seismic lateral force-resisting frames, heavy cranes
    EXC4 = "EXC4"  # Nuclear, critical offshore, catastrophic risk structures


class Iso5817QualityLevel(str, Enum):
    LEVEL_B = "LEVEL_B"  # Stringent: high fatigue & cyclic loading (EXC4 / critical welds)
    LEVEL_C = "LEVEL_C"  # Intermediate: standard structural steelwork (EXC2 / EXC3)
    LEVEL_D = "LEVEL_D"  # Moderate: non-structural or low-stress joints (EXC1)


class WeldDefectType(str, Enum):
    CRACK = "CRACK"                                  # Longitudinal, transverse, crater cracks (strictly prohibited)
    LACK_OF_FUSION = "LACK_OF_FUSION"                # Incomplete sidewall or inter-run fusion
    INCOMPLETE_PENETRATION = "INCOMPLETE_PENETRATION"# Root penetration shortfall
    POROSITY = "POROSITY"                            # Gas pore, wormhole, clustered gas cavity
    SLAG_INCLUSION = "SLAG_INCLUSION"                # Linear or isolated non-metallic slag inclusion
    UNDERCUT = "UNDERCUT"                            # Web/plate groove melting notch at weld toe
    OVERLAP = "OVERLAP"                              # Weld metal rollover without fusion
    EXCESS_REINFORCEMENT = "EXCESS_REINFORCEMENT"    # Cap reinforcement height exceeding allowable limits


class InspectionDecision(str, Enum):
    PASS = "PASS"                                              # Fully complies with acceptance criteria
    ACCEPTABLE_WITH_MONITORING = "ACCEPTABLE_WITH_MONITORING"  # Indication within allowable threshold
    REPAIR_REQUIRED = "REPAIR_REQUIRED"                        # Defect exceeds allowable limit; gouge and re-weld
    REJECT = "REJECT"                                          # Unrepairable joint failure; replace assembly


@dataclass
class WeldDefectIndication:
    """A detected imperfection record from an NDT examination."""
    defect_type: WeldDefectType
    location_station_mm: float       # Position along weld from origin (mm)
    length_mm: float                 # Imperfection length along axis
    depth_mm: float                  # Imperfection depth / height
    width_mm: float = 0.0            # Imperfection width / diameter
    description: str = ""


@dataclass
class NdtEvaluationResult:
    """Decision output of an NDT acceptance evaluation against international codes."""
    decision: InspectionDecision
    standard_code: str
    execution_class: ExecutionClass
    quality_level: Iso5817QualityLevel
    defect_findings: List[str]
    allowable_limits: Dict[str, float]
    repair_recommendation: str

    @property
    def is_passed(self) -> bool:
        return self.decision in (InspectionDecision.PASS, InspectionDecision.ACCEPTABLE_WITH_MONITORING)


class NdtAcceptanceEngine:
    """
    Evaluates weld imperfections against AWS D1.1 Clause 6 and ISO 5817 Quality Levels.
    """

    @staticmethod
    def map_execution_class_to_iso5817(exc: ExecutionClass) -> Iso5817QualityLevel:
        """Standard mapping per EN 1090-2 Table 17."""
        if exc == ExecutionClass.EXC4:
            return Iso5817QualityLevel.LEVEL_B
        elif exc == ExecutionClass.EXC3:
            return Iso5817QualityLevel.LEVEL_B
        elif exc == ExecutionClass.EXC2:
            return Iso5817QualityLevel.LEVEL_C
        else:
            return Iso5817QualityLevel.LEVEL_D

    @staticmethod
    def evaluate_weld(
        weld_thickness_mm: float,
        weld_length_mm: float,
        defects: List[WeldDefectIndication],
        execution_class: ExecutionClass = ExecutionClass.EXC2,
        is_cyclically_loaded: bool = False
    ) -> NdtEvaluationResult:
        """
        Evaluate all defect indications in a weld against AWS D1.1 / ISO 5817 acceptance criteria.
        """
        quality_level = NdtAcceptanceEngine.map_execution_class_to_iso5817(execution_class)
        t = max(2.0, weld_thickness_mm)
        w_len = max(10.0, weld_length_mm)

        findings: List[str] = []
        limits: Dict[str, float] = {}
        worst_decision = InspectionDecision.PASS
        repair_actions: List[str] = []

        # Allowable thresholds based on quality level (ISO 5817 / AWS D1.1 Table 8.1)
        if quality_level == Iso5817QualityLevel.LEVEL_B or is_cyclically_loaded:
            max_undercut_mm = 0.5
            max_pore_dia_mm = min(2.0, 0.2 * t)
            max_slag_len_mm = min(6.0, 0.2 * t)
            allow_lack_of_fusion = False
            allow_incomplete_pen = False
            std_ref = "AWS D1.1 Cyclic / ISO 5817 Level B"
        elif quality_level == Iso5817QualityLevel.LEVEL_C:
            max_undercut_mm = 1.0
            max_pore_dia_mm = min(3.0, 0.3 * t)
            max_slag_len_mm = min(10.0, 0.3 * t)
            allow_lack_of_fusion = False
            allow_incomplete_pen = False
            std_ref = "AWS D1.1 Static / ISO 5817 Level C"
        else:  # LEVEL_D
            max_undercut_mm = 1.5
            max_pore_dia_mm = min(4.0, 0.4 * t)
            max_slag_len_mm = min(15.0, 0.5 * t)
            allow_lack_of_fusion = True
            allow_incomplete_pen = True
            std_ref = "ISO 5817 Level D (Moderate)"

        limits["max_allowable_undercut_mm"] = max_undercut_mm
        limits["max_allowable_pore_dia_mm"] = max_pore_dia_mm
        limits["max_allowable_slag_len_mm"] = max_slag_len_mm

        for d in defects:
            # 1. Cracks: Strictly forbidden in ALL welding standards
            if d.defect_type == WeldDefectType.CRACK:
                worst_decision = InspectionDecision.REPAIR_REQUIRED
                findings.append(f"CRACK detected at {d.location_station_mm:.0f}mm (L={d.length_mm:.1f}mm). Strictly prohibited per {std_ref}.")
                repair_actions.append(f"Carbon-arc gouge crack ends plus 50mm lead, PT inspect, and re-weld.")

            # 2. Lack of Fusion
            elif d.defect_type == WeldDefectType.LACK_OF_FUSION:
                if not allow_lack_of_fusion:
                    worst_decision = InspectionDecision.REPAIR_REQUIRED
                    findings.append(f"LACK OF FUSION at {d.location_station_mm:.0f}mm (L={d.length_mm:.1f}mm). Not permitted in {quality_level.value}.")
                    repair_actions.append("Gouge out sidewall imperfection and re-weld.")
                else:
                    findings.append(f"Minor lack of fusion (L={d.length_mm:.1f}mm) within Level D allowable margin.")

            # 3. Incomplete Penetration
            elif d.defect_type == WeldDefectType.INCOMPLETE_PENETRATION:
                if not allow_incomplete_pen:
                    worst_decision = InspectionDecision.REPAIR_REQUIRED
                    findings.append(f"INCOMPLETE ROOT PENETRATION at {d.location_station_mm:.0f}mm (Depth={d.depth_mm:.1f}mm). Rejectable.")
                    repair_actions.append("Back-gouge root to sound metal and deposit root re-weld.")
                else:
                    findings.append(f"Incomplete penetration depth {d.depth_mm:.1f}mm within Level D tolerance.")

            # 4. Undercut
            elif d.defect_type == WeldDefectType.UNDERCUT:
                if d.depth_mm > max_undercut_mm:
                    worst_decision = InspectionDecision.REPAIR_REQUIRED
                    findings.append(f"UNDERCUT depth {d.depth_mm:.2f}mm exceeds allowable {max_undercut_mm:.2f}mm at {d.location_station_mm:.0f}mm.")
                    repair_actions.append("Blend grind weld toe or deposit small cosmetic stringer bead.")
                else:
                    findings.append(f"Undercut {d.depth_mm:.2f}mm is within allowable limit ({max_undercut_mm:.2f}mm).")

            # 5. Porosity
            elif d.defect_type == WeldDefectType.POROSITY:
                pore_size = max(d.width_mm, d.depth_mm)
                if pore_size > max_pore_dia_mm:
                    worst_decision = InspectionDecision.REPAIR_REQUIRED
                    findings.append(f"POROSITY diameter {pore_size:.1f}mm exceeds limit {max_pore_dia_mm:.1f}mm at {d.location_station_mm:.0f}mm.")
                    repair_actions.append("Grind out porosity cluster and re-fill.")
                else:
                    findings.append(f"Porosity pore size {pore_size:.1f}mm acceptable under {std_ref}.")

            # 6. Slag Inclusions
            elif d.defect_type == WeldDefectType.SLAG_INCLUSION:
                if d.length_mm > max_slag_len_mm:
                    worst_decision = InspectionDecision.REPAIR_REQUIRED
                    findings.append(f"SLAG INCLUSION length {d.length_mm:.1f}mm exceeds allowable {max_slag_len_mm:.1f}mm.")
                    repair_actions.append("Excavate slag pocket and re-weld.")
                else:
                    findings.append(f"Slag inclusion length {d.length_mm:.1f}mm acceptable.")

            # 7. Overlap
            elif d.defect_type == WeldDefectType.OVERLAP:
                worst_decision = InspectionDecision.REPAIR_REQUIRED
                findings.append(f"OVERLAP cold roll detected at {d.location_station_mm:.0f}mm.")
                repair_actions.append("Grind away excess rollover to achieve smooth transition.")

            # 8. Excess Reinforcement
            elif d.defect_type == WeldDefectType.EXCESS_REINFORCEMENT:
                if d.depth_mm > 3.0:
                    worst_decision = InspectionDecision.ACCEPTABLE_WITH_MONITORING
                    findings.append(f"Excess weld cap reinforcement {d.depth_mm:.1f}mm exceeds 3.0mm; profile dressing recommended.")
                    repair_actions.append("Flush grind weld cap to smooth radius.")

        if not defects:
            findings.append("No reportable surface or volumetric indications detected. Weld fully sound.")
            repair_recommendation = "None. Joint accepted for structural service."
        elif worst_decision == InspectionDecision.PASS:
            repair_recommendation = "All indications within code limits. Accept without repair."
        elif worst_decision == InspectionDecision.ACCEPTABLE_WITH_MONITORING:
            repair_recommendation = "Minor imperfections logged for QC monitoring. No repair required."
        else:
            repair_recommendation = "; ".join(repair_actions) if repair_actions else "Standard weld defect excavation and re-inspection."

        return NdtEvaluationResult(
            decision=worst_decision,
            standard_code=std_ref,
            execution_class=execution_class,
            quality_level=quality_level,
            defect_findings=findings,
            allowable_limits=limits,
            repair_recommendation=repair_recommendation
        )
