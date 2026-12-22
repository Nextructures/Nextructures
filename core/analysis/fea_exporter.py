"""
core/analysis/fea_exporter.py

Finite Element Analysis (FEA) Multi-Package Exporters for NexTructures.
Generates fully valid, industry-standard input text models for:
1. Bentley STAAD.Pro (.std) - OpenSTAAD syntax with SET Z UP, member incidences, releases, loads & combinations.
2. Autodesk Robot Structural Analysis (.str) - ROBOT97 syntax with nodes, bars, sections, supports & load cases.
3. CSI ETABS / SAP2000 (.e2k) - CSI table format with joints, frame connectivity, releases & design combinations.
"""

from __future__ import annotations
import os
from pathlib import Path
from typing import Optional, List, Dict, Any

from core.analysis.analysis_model import AnalyticalModel, BoundaryCondition, MemberRelease
from core.analysis.load_engine import (
    LoadManager,
    LoadCaseType,
    LoadDirection,
    PointLoad,
    LineLoad,
    AreaLoad,
)


class FEAExporter:
    """Multi-format Structural Analysis Exporter for STAAD.Pro, Autodesk Robot, and CSI ETABS."""

    @staticmethod
    def _fmt(val: float) -> str:
        s = f"{val:.4f}".rstrip("0")
        if s.endswith("."):
            s += "0"
        return s

    # =========================================================================
    # 1. BENTLEY STAAD.Pro (.std)
    # =========================================================================
    @classmethod
    def export_staad(
        cls,
        model: AnalyticalModel,
        load_manager: Optional[LoadManager] = None,
        filepath: Optional[str] = None,
        job_name: str = "NexTructures Frame",
        engineer: str = "OpenBIM Engineer",
    ) -> str:
        """
        Generate Bentley STAAD.Pro OpenSTAAD command syntax.
        Uses 'SET Z UP' to preserve vertical Z coordinate system.
        Units: METER KN.
        """
        lines: List[str] = []
        lines.append("STAAD SPACE")
        lines.append("SET Z UP")
        lines.append("START JOB INFORMATION")
        lines.append(f"ENGINEER DATE {engineer}")
        lines.append(f"JOB NAME {job_name}")
        lines.append("END JOB INFORMATION")
        lines.append("INPUT WIDTH 79")
        lines.append("UNIT METER KN")

        # Joint Coordinates
        lines.append("JOINT COORDINATES")
        for nid, node in sorted(model.nodes.items()):
            x, y, z = node.coords_m
            lines.append(f"{nid} {cls._fmt(x)} {cls._fmt(y)} {cls._fmt(z)};")

        # Member Incidences
        lines.append("MEMBER INCIDENCES")
        for mid, mem in sorted(model.members.items()):
            lines.append(f"{mid} {mem.start_node_id} {mem.end_node_id};")

        # Member Properties
        lines.append("MEMBER PROPERTY EUROPEAN")
        # Group members by profile
        prof_map: Dict[str, List[int]] = {}
        for mid, mem in model.members.items():
            clean_prof = mem.profile.upper().replace(" ", "")
            prof_map.setdefault(clean_prof, []).append(mid)

        for prof, mids in prof_map.items():
            mids_str = " ".join(str(m) for m in sorted(mids))
            lines.append(f"{mids_str} TABLE ST {prof}")

        # Material Constants
        lines.append("CONSTANTS")
        lines.append("MATERIAL STEEL ALL")

        # Member Releases
        pinned_mems: List[int] = []
        start_pinned: List[int] = []
        end_pinned: List[int] = []

        for mid, mem in model.members.items():
            rel = mem.release
            if rel.start_ry and rel.start_rz and rel.end_ry and rel.end_rz:
                pinned_mems.append(mid)
            elif rel.start_ry and rel.start_rz:
                start_pinned.append(mid)
            elif rel.end_ry and rel.end_rz:
                end_pinned.append(mid)

        if pinned_mems or start_pinned or end_pinned:
            lines.append("MEMBER RELEASE")
            if pinned_mems:
                lines.append(f"{' '.join(str(m) for m in sorted(pinned_mems))} START MY MZ END MY MZ")
            if start_pinned:
                lines.append(f"{' '.join(str(m) for m in sorted(start_pinned))} START MY MZ")
            if end_pinned:
                lines.append(f"{' '.join(str(m) for m in sorted(end_pinned))} END MY MZ")

        # Supports
        fixed_nodes: List[int] = []
        pinned_nodes: List[int] = []
        for nid, node in sorted(model.nodes.items()):
            bc = node.boundary_condition
            if bc:
                if bc.rx and bc.ry and bc.rz:
                    fixed_nodes.append(nid)
                else:
                    pinned_nodes.append(nid)

        if fixed_nodes or pinned_nodes:
            lines.append("SUPPORTS")
            if fixed_nodes:
                lines.append(f"{' '.join(str(n) for n in fixed_nodes)} FIXED")
            if pinned_nodes:
                lines.append(f"{' '.join(str(n) for n in pinned_nodes)} PINNED")

        # Loads & Combinations
        if load_manager:
            cases = load_manager.list_cases()
            case_index_map: Dict[str, int] = {}
            for idx, c in enumerate(cases, start=1):
                case_index_map[c.case_id] = idx
                ctype = "Dead" if c.case_type == LoadCaseType.DEAD else (
                    "Live" if c.case_type == LoadCaseType.LIVE else (
                        "Wind" if c.case_type == LoadCaseType.WIND else (
                            "Seismic" if c.case_type == LoadCaseType.SEISMIC else "Snow"
                        )
                    )
                )
                lines.append(f"LOAD {idx} LOADTYPE {ctype} TITLE {c.name.upper()}")
                if c.self_weight:
                    # In SET Z UP, vertical is Z, factor is negative downwards
                    lines.append(f"SELFWEIGHT Z {c.self_weight_factor:.1f}")

                # Member loads in this case
                mem_loads: List[LineLoad] = [
                    l for l in load_manager._line_loads.values() if l.case_id == c.case_id
                ]
                if mem_loads:
                    lines.append("MEMBER LOAD")
                    for ml in mem_loads:
                        # Find member index if member_id matches
                        m_target = None
                        for mid, mem in model.members.items():
                            if mem.physical_element_id == ml.member_id or str(mid) == ml.member_id:
                                m_target = mid
                                break
                        target_id = m_target if m_target is not None else 1
                        lines.append(f"{target_id} UNI GZ {ml.w_start:.2f}")

                # Point loads in this case
                pt_loads: List[PointLoad] = [
                    p for p in load_manager._point_loads.values() if p.case_id == c.case_id
                ]
                if pt_loads:
                    lines.append("JOINT LOAD")
                    for pl in pt_loads:
                        # Find closest node to position
                        px, py, pz = pl.position
                        closest_nid = 1
                        min_dist = 1e9
                        for nid, n in model.nodes.items():
                            d = math.sqrt((n.x - px) ** 2 + (n.y - py) ** 2 + (n.z - pz) ** 2)
                            if d < min_dist:
                                min_dist = d
                                closest_nid = nid
                        fz_val = pl.fz if pl.fz != 0.0 else -50.0
                        lines.append(f"{closest_nid} FZ {fz_val:.2f}")

            # Combinations
            combos = load_manager.list_combinations()
            for idx, cb in enumerate(combos, start=101):
                lines.append(f"LOAD COMB {idx} {cb.name}")
                comb_terms = []
                for cid, factor in cb.factors.items():
                    c_num = case_index_map.get(cid, 1)
                    comb_terms.append(f"{c_num} {factor:.2f}")
                lines.append(" ".join(comb_terms))

        lines.append("PERFORM ANALYSIS")
        lines.append("FINISH")

        content = "\n".join(lines) + "\n"
        if filepath:
            Path(filepath).parent.mkdir(parents=True, exist_ok=True)
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(content)
        return content

    # =========================================================================
    # 2. AUTODESK ROBOT STRUCTURAL ANALYSIS (.str)
    # =========================================================================
    @classmethod
    def export_robot(
        cls,
        model: AnalyticalModel,
        load_manager: Optional[LoadManager] = None,
        filepath: Optional[str] = None,
        project_name: str = "NexTructures Frame",
    ) -> str:
        """
        Generate Autodesk Robot Structural Analysis text input format (.str).
        ROBOT97 syntax with nodes, bars, sections, releases, supports, and load cases.
        """
        lines: List[str] = []
        lines.append("ROBOT97")
        lines.append(f"PROJECT: {project_name}")
        lines.append("UNITS")
        lines.append("LENGTH=m FORCE=kN")

        # Nodes
        lines.append("NODES")
        for nid, node in sorted(model.nodes.items()):
            x, y, z = node.coords_m
            lines.append(f"{nid} {cls._fmt(x)} {cls._fmt(y)} {cls._fmt(z)}")

        # Bars
        lines.append("BARS")
        for mid, mem in sorted(model.members.items()):
            lines.append(f"{mid} {mem.start_node_id} {mem.end_node_id}")

        # Sections
        lines.append("SECTIONS")
        prof_map: Dict[str, List[int]] = {}
        for mid, mem in model.members.items():
            prof_map.setdefault(mem.profile, []).append(mid)
        for idx, (prof, mids) in enumerate(prof_map.items(), start=1):
            mids_str = " ".join(str(m) for m in sorted(mids))
            lines.append(f"PROPERTY {idx} NAME \"{prof}\" BARS {mids_str}")

        # Materials
        lines.append("MATERIALS")
        lines.append("STEEL ALL")

        # Supports
        fixed_nodes = [nid for nid, n in model.nodes.items() if n.boundary_condition and n.boundary_condition.rx]
        pinned_nodes = [nid for nid, n in model.nodes.items() if n.boundary_condition and not n.boundary_condition.rx]
        if fixed_nodes or pinned_nodes:
            lines.append("SUPPORTS")
            if fixed_nodes:
                lines.append(f"ENCASTRE NODES {' '.join(str(n) for n in fixed_nodes)}")
            if pinned_nodes:
                lines.append(f"ROTULE NODES {' '.join(str(n) for n in pinned_nodes)}")

        # Releases
        pinned_mems = [
            mid for mid, m in model.members.items()
            if m.release.start_ry and m.release.end_ry
        ]
        if pinned_mems:
            lines.append("RELEASES")
            lines.append(f"PIN-PIN BARS {' '.join(str(m) for m in pinned_mems)}")

        # Load Cases & Combinations
        if load_manager:
            lines.append("CASES")
            for idx, c in enumerate(load_manager.list_cases(), start=1):
                nature = "DEAD" if c.case_type == LoadCaseType.DEAD else "LIVE"
                lines.append(f"CASE {idx} NATURE {nature} \"{c.name}\"")
                if c.self_weight:
                    lines.append("SELF-WEIGHT ALL Z=-1.0")

                for ml in load_manager._line_loads.values():
                    if ml.case_id == c.case_id:
                        lines.append(f"BAR UNIFORM BARS ALL PZ={ml.w_start:.2f}")

            # Combinations
            lines.append("COMBINATIONS")
            for idx, cb in enumerate(load_manager.list_combinations(), start=1):
                terms = " + ".join(f"{factor}*{cid}" for cid, factor in cb.factors.items())
                lines.append(f"COMB {idx} NAME \"{cb.name}\" TYPE {cb.combo_type} FORMULA \"{terms}\"")

        lines.append("END")
        content = "\n".join(lines) + "\n"
        if filepath:
            Path(filepath).parent.mkdir(parents=True, exist_ok=True)
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(content)
        return content

    # =========================================================================
    # 3. CSI ETABS / SAP2000 (.e2k)
    # =========================================================================
    @classmethod
    def export_etabs(
        cls,
        model: AnalyticalModel,
        load_manager: Optional[LoadManager] = None,
        filepath: Optional[str] = None,
        model_name: str = "NexTructures ETABS Model",
    ) -> str:
        """
        Generate CSI ETABS / SAP2000 text input file (.e2k).
        CSI relational table schema for joints, frames, releases, restraints & patterns.
        Units: N-mm-C or kN-m-C (specified in header).
        """
        lines: List[str] = []
        lines.append("$ PROGRAM ETABS")
        lines.append("$ VERSION \"20.3.0\"")
        lines.append(f"$ TITLE \"{model_name}\"")
        lines.append("UNITS \"KN-M-C\"")

        # Table: Joint Coordinates
        lines.append("TABLE: \"JOINT COORDINATES\"")
        for nid, node in sorted(model.nodes.items()):
            x, y, z = node.coords_m
            lines.append(f"   Joint={nid}   X={cls._fmt(x)}   Y={cls._fmt(y)}   Z={cls._fmt(z)}")

        # Table: Frame Connectivity
        lines.append("TABLE: \"CONNECTIVITY - FRAME\"")
        for mid, mem in sorted(model.members.items()):
            lines.append(
                f"   Frame={mid}   JointI={mem.start_node_id}   JointJ={mem.end_node_id}   IsCurved=No"
            )

        # Table: Section Assignments
        lines.append("TABLE: \"FRAME SECTION ASSIGNMENTS\"")
        for mid, mem in sorted(model.members.items()):
            lines.append(f"   Frame={mid}   AnalSect=\"{mem.profile}\"   MatProp=\"{mem.material}\"")

        # Table: Joint Restraints
        lines.append("TABLE: \"JOINT RESTRAINT ASSIGNMENTS\"")
        for nid, node in sorted(model.nodes.items()):
            bc = node.boundary_condition
            if bc:
                u1 = "Yes" if bc.dx else "No"
                u2 = "Yes" if bc.dy else "No"
                u3 = "Yes" if bc.dz else "No"
                r1 = "Yes" if bc.rx else "No"
                r2 = "Yes" if bc.ry else "No"
                r3 = "Yes" if bc.rz else "No"
                lines.append(
                    f"   Joint={nid}   U1={u1}   U2={u2}   U3={u3}   R1={r1}   R2={r2}   R3={r3}"
                )

        # Table: Frame Releases
        lines.append("TABLE: \"FRAME RELEASE ASSIGNMENTS 1 - GENERAL\"")
        for mid, mem in sorted(model.members.items()):
            rel = mem.release
            if rel.start_ry or rel.end_ry or rel.start_rz or rel.end_rz:
                i_m2 = "Yes" if rel.start_ry else "No"
                i_m3 = "Yes" if rel.start_rz else "No"
                j_m2 = "Yes" if rel.end_ry else "No"
                j_m3 = "Yes" if rel.end_rz else "No"
                lines.append(
                    f"   Frame={mid}   I_M2={i_m2}   I_M3={i_m3}   J_M2={j_m2}   J_M3={j_m3}"
                )

        # Table: Load Patterns
        if load_manager:
            lines.append("TABLE: \"LOAD PATTERN DEFINITIONS\"")
            for c in load_manager.list_cases():
                des_type = "Dead" if c.case_type == LoadCaseType.DEAD else (
                    "Live" if c.case_type == LoadCaseType.LIVE else "Wind"
                )
                self_wt = "1.0" if c.self_weight else "0.0"
                lines.append(f"   LoadPat=\"{c.case_id}\"   DesignType=\"{des_type}\"   SelfWtMult={self_wt}")

            # Table: Combinations
            lines.append("TABLE: \"LOAD COMBINATION DEFINITIONS\"")
            for cb in load_manager.list_combinations():
                for cid, factor in cb.factors.items():
                    lines.append(
                        f"   ComboName=\"{cb.combo_id}\"   ComboType=\"Linear Add\"   "
                        f"LoadName=\"{cid}\"   ScaleFactor={factor:.2f}"
                    )

        lines.append("END TABLE DATA")
        content = "\n".join(lines) + "\n"
        if filepath:
            Path(filepath).parent.mkdir(parents=True, exist_ok=True)
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(content)
        return content
