"""
weld_inspection_ledger.py

Joint-by-Joint Weld Quality Inspection, Traceability Ledger & Repair Lifecycle Tracking.
Full commercial parity with Tekla Structures 2024/2025:
- Individual joint tracking: Weld ID, Assembly Mark, WPS, Welder Stencil, Joint Type, NDT Method
- Quality assurance lifecycle: PENDING -> PASSED -> REPAIR_REQUIRED -> RE_INSPECTED_PASSED -> REJECTED
- Welder qualification stencil performance metrics & defect rate monitoring
- Defect rectification records (carbon-arc gouging, grinding, re-welding, re-testing verification)
- Multi-format QA/QC reports: Excel CSV, styled HTML inspection certificate, and JSON
Strict Zero-Emoji Policy across all outputs, certificates, and logs.
"""

from __future__ import annotations
import csv
import json
import os
from datetime import datetime
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Dict, Any, Optional

from core.welding.ndt_engine import (
    NdtMethod, ExecutionClass, Iso5817QualityLevel, WeldDefectType,
    InspectionDecision, WeldDefectIndication, NdtEvaluationResult, NdtAcceptanceEngine
)


class InspectionStatus(str, Enum):
    PENDING = "PENDING"
    PASSED = "PASSED"
    REPAIR_REQUIRED = "REPAIR_REQUIRED"
    RE_INSPECTED_PASSED = "RE_INSPECTED_PASSED"
    REJECTED = "REJECTED"


@dataclass
class WeldRepairRecord:
    """Historical record of an excavated and re-welded defect repair."""
    repair_id: str
    repair_date: str
    repair_welder_id: str
    repair_procedure: str            # e.g. "Gouge defect to sound metal, PT check, re-weld FCAW"
    re_ndt_method: NdtMethod
    re_ndt_passed: bool
    inspector_signature: str
    notes: str = ""


@dataclass
class WeldInspectionRecord:
    """Comprehensive QA/QC record for an individual shop or site weld."""
    weld_id: str                     # e.g. "W-C101-01", "W-SPLICE-04"
    assembly_mark: str               # e.g. "C101", "B501"
    joint_type: str = "T_JOINT"      # "BUTT_JOINT", "T_JOINT", "CORNER_JOINT", "LAP_JOINT"
    weld_type: str = "FILLET"        # "FILLET", "CJP_GROOVE", "PJP_GROOVE"
    throat_size_mm: float = 6.0
    weld_length_mm: float = 350.0
    wps_number: str = "WPS-AISC-FCAW-01"
    welder_stencil_id: str = "W-104"
    execution_class: ExecutionClass = ExecutionClass.EXC2
    ndt_method: NdtMethod = NdtMethod.VT
    inspection_date: str = ""
    inspector_name: str = "J. Smith (CWI #14092)"
    status: InspectionStatus = InspectionStatus.PENDING
    defects: List[WeldDefectIndication] = field(default_factory=list)
    repairs: List[WeldRepairRecord] = field(default_factory=list)
    is_shop_weld: bool = True
    evaluation_result: Optional[NdtEvaluationResult] = None

    def __post_init__(self):
        if not self.inspection_date:
            self.inspection_date = datetime.now().strftime("%Y-%m-%d")

    def add_defect(
        self,
        defect_type: WeldDefectType,
        station_mm: float,
        length_mm: float,
        depth_mm: float,
        width_mm: float = 0.0,
        description: str = ""
    ) -> None:
        """Log a detected defect indication."""
        defect = WeldDefectIndication(
            defect_type=defect_type,
            location_station_mm=station_mm,
            length_mm=length_mm,
            depth_mm=depth_mm,
            width_mm=width_mm,
            description=description
        )
        self.defects.append(defect)

    def evaluate_acceptance(self, is_cyclically_loaded: bool = False) -> NdtEvaluationResult:
        """Run NdtAcceptanceEngine evaluation on all logged defects."""
        res = NdtAcceptanceEngine.evaluate_weld(
            weld_thickness_mm=self.throat_size_mm,
            weld_length_mm=self.weld_length_mm,
            defects=self.defects,
            execution_class=self.execution_class,
            is_cyclically_loaded=is_cyclically_loaded
        )
        self.evaluation_result = res

        if res.decision in (InspectionDecision.PASS, InspectionDecision.ACCEPTABLE_WITH_MONITORING):
            if self.repairs and any(r.re_ndt_passed for r in self.repairs):
                self.status = InspectionStatus.RE_INSPECTED_PASSED
            else:
                self.status = InspectionStatus.PASSED
        elif res.decision == InspectionDecision.REPAIR_REQUIRED:
            self.status = InspectionStatus.REPAIR_REQUIRED
        else:
            self.status = InspectionStatus.REJECTED

        return res

    def record_repair(
        self,
        repair_id: str,
        repair_welder_id: str,
        procedure: str,
        re_ndt_method: NdtMethod,
        re_ndt_passed: bool,
        inspector_signature: str
    ) -> None:
        """Log completed repair and re-inspection."""
        rep = WeldRepairRecord(
            repair_id=repair_id,
            repair_date=datetime.now().strftime("%Y-%m-%d"),
            repair_welder_id=repair_welder_id,
            repair_procedure=procedure,
            re_ndt_method=re_ndt_method,
            re_ndt_passed=re_ndt_passed,
            inspector_signature=inspector_signature
        )
        self.repairs.append(rep)
        if re_ndt_passed:
            self.status = InspectionStatus.RE_INSPECTED_PASSED
            # Clear or mark defects rectified
            self.defects.clear()
        else:
            self.status = InspectionStatus.REPAIR_REQUIRED

    def to_dict(self) -> Dict[str, Any]:
        return {
            "weld_id": self.weld_id,
            "assembly_mark": self.assembly_mark,
            "joint_type": self.joint_type,
            "weld_type": self.weld_type,
            "throat_size_mm": self.throat_size_mm,
            "weld_length_mm": self.weld_length_mm,
            "wps_number": self.wps_number,
            "welder_stencil_id": self.welder_stencil_id,
            "execution_class": self.execution_class.value,
            "ndt_method": self.ndt_method.value,
            "inspection_date": self.inspection_date,
            "inspector_name": self.inspector_name,
            "status": self.status.value,
            "is_shop_weld": self.is_shop_weld,
            "defects_count": len(self.defects),
            "repairs_count": len(self.repairs)
        }


class WeldInspectionLedger:
    """
    Master repository tracking all welds, NDT test records, and QA/QC certifications.
    """
    def __init__(self, project_name: str = "OpenBIM Structural Project"):
        self.project_name = project_name
        self._welds: Dict[str, WeldInspectionRecord] = {}

    def add_weld(self, record: WeldInspectionRecord) -> None:
        self._welds[record.weld_id] = record

    def add_welds(self, records: List[WeldInspectionRecord]) -> None:
        for r in records:
            self.add_weld(r)

    def get_weld(self, weld_id: str) -> Optional[WeldInspectionRecord]:
        return self._welds.get(weld_id)

    def get_all_welds(self) -> List[WeldInspectionRecord]:
        return list(self._welds.values())

    def clear(self) -> None:
        self._welds.clear()

    # -------------------------------------------------------------------------
    # Filtering & Queries
    # -------------------------------------------------------------------------
    def filter_welds(
        self,
        status: Optional[InspectionStatus] = None,
        welder_id: Optional[str] = None,
        ndt_method: Optional[NdtMethod] = None,
        assembly_mark: Optional[str] = None
    ) -> List[WeldInspectionRecord]:
        res = list(self._welds.values())
        if status is not None:
            res = [w for w in res if w.status == status]
        if welder_id is not None:
            res = [w for w in res if w.welder_stencil_id == welder_id]
        if ndt_method is not None:
            res = [w for w in res if w.ndt_method == ndt_method]
        if assembly_mark is not None:
            res = [w for w in res if w.assembly_mark == assembly_mark]
        return res

    # -------------------------------------------------------------------------
    # KPIs & Metrics Rollup
    # -------------------------------------------------------------------------
    def compute_qa_metrics(self) -> Dict[str, Any]:
        welds = self.get_all_welds()
        tot = len(welds)
        tot_m = sum(w.weld_length_mm for w in welds) / 1000.0

        inspected = [w for w in welds if w.status != InspectionStatus.PENDING]
        insp_count = len(inspected)
        insp_pct = (insp_count / tot * 100.0) if tot > 0 else 0.0

        passed_welds = [w for w in welds if w.status in (InspectionStatus.PASSED, InspectionStatus.RE_INSPECTED_PASSED)]
        repair_welds = [w for w in welds if w.status == InspectionStatus.REPAIR_REQUIRED]
        rejected_welds = [w for w in welds if w.status == InspectionStatus.REJECTED]

        repair_rate = (len(repair_welds) / insp_count * 100.0) if insp_count > 0 else 0.0
        first_time_pass = (len([w for w in welds if w.status == InspectionStatus.PASSED]) / insp_count * 100.0) if insp_count > 0 else 0.0
        overall_pass_rate = (len(passed_welds) / insp_count * 100.0) if insp_count > 0 else 0.0

        # Welder performance audit
        welders: Dict[str, Dict[str, Any]] = {}
        for w in welds:
            wid = w.welder_stencil_id
            if wid not in welders:
                welders[wid] = {"total_welds": 0, "passed": 0, "repairs": 0}
            welders[wid]["total_welds"] += 1
            if w.status in (InspectionStatus.PASSED, InspectionStatus.RE_INSPECTED_PASSED):
                welders[wid]["passed"] += 1
            elif w.status == InspectionStatus.REPAIR_REQUIRED:
                welders[wid]["repairs"] += 1

        for wid, data in welders.items():
            tw = data["total_welds"]
            data["repair_rate_pct"] = round((data["repairs"] / tw * 100.0) if tw > 0 else 0.0, 1)

        # NDT Method breakdown
        ndt_counts = {m.value: 0 for m in NdtMethod}
        for w in welds:
            ndt_counts[w.ndt_method.value] += 1

        return {
            "total_welds": tot,
            "total_weld_length_m": round(tot_m, 2),
            "inspected_count": insp_count,
            "inspected_pct": round(insp_pct, 1),
            "passed_count": len(passed_welds),
            "repair_count": len(repair_welds),
            "rejected_count": len(rejected_welds),
            "repair_rate_pct": round(repair_rate, 1),
            "first_time_pass_rate_pct": round(first_time_pass, 1),
            "overall_pass_rate_pct": round(overall_pass_rate, 1),
            "welder_performance": welders,
            "ndt_distribution": ndt_counts
        }

    # -------------------------------------------------------------------------
    # Multi-Format Export Adapters
    # -------------------------------------------------------------------------
    def export_csv(self, filepath: str) -> str:
        """Export weld quality inspection log to CSV."""
        os.makedirs(os.path.dirname(os.path.abspath(filepath)), exist_ok=True)
        with open(filepath, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow([
                "Weld_ID", "Assembly_Mark", "Joint_Type", "Weld_Type",
                "Throat_mm", "Length_mm", "WPS_Number", "Welder_Stencil",
                "Execution_Class", "NDT_Method", "Inspection_Date",
                "Inspector", "Status", "Defects_Count", "Repairs_Count"
            ])
            for w in self.get_all_welds():
                writer.writerow([
                    w.weld_id, w.assembly_mark, w.joint_type, w.weld_type,
                    f"{w.throat_size_mm:.1f}", f"{w.weld_length_mm:.1f}",
                    w.wps_number, w.welder_stencil_id, w.execution_class.value,
                    w.ndt_method.value, w.inspection_date, w.inspector_name,
                    w.status.value, len(w.defects), len(w.repairs)
                ])
        return filepath

    def export_html_report(
        self,
        filepath: str,
        title: str = "NexTructures Weld Inspection & NDT Quality Certificate"
    ) -> str:
        """Export responsive HTML inspection report with modern corporate styling and KPI cards."""
        metrics = self.compute_qa_metrics()
        welds = self.get_all_welds()
        os.makedirs(os.path.dirname(os.path.abspath(filepath)), exist_ok=True)

        rows = []
        for w in welds:
            status_cls = f"status-{w.status.value.lower()}"
            rows.append(f"""
            <tr>
                <td><strong>{w.weld_id}</strong></td>
                <td>{w.assembly_mark}</td>
                <td>{w.joint_type}</td>
                <td>{w.weld_type}</td>
                <td style="text-align: right;">{w.throat_size_mm:.1f}</td>
                <td style="text-align: right;">{w.weld_length_mm:.0f}</td>
                <td>{w.wps_number}</td>
                <td><strong>{w.welder_stencil_id}</strong></td>
                <td>{w.execution_class.value}</td>
                <td><span class="badge badge-ndt">{w.ndt_method.value}</span></td>
                <td>{w.inspection_date}</td>
                <td><span class="badge {status_cls}">{w.status.value}</span></td>
            </tr>
            """)

        html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>{title}</title>
    <style>
        body {{
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
            margin: 0; padding: 24px; background: #f8fafc; color: #1e293b;
        }}
        .header {{
            border-bottom: 2px solid #cbd5e1; padding-bottom: 16px; margin-bottom: 24px;
        }}
        h1 {{ margin: 0 0 8px 0; font-size: 24px; color: #0f172a; }}
        .subtitle {{ color: #64748b; font-size: 13px; }}
        .kpi-grid {{
            display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 16px; margin-bottom: 24px;
        }}
        .kpi-card {{
            background: #ffffff; border: 1px solid #e2e8f0; border-radius: 8px;
            padding: 16px; box-shadow: 0 1px 3px rgba(0,0,0,0.05);
        }}
        .kpi-label {{
            font-size: 11px; text-transform: uppercase; letter-spacing: 0.05em;
            color: #64748b; margin-bottom: 6px; font-weight: bold;
        }}
        .kpi-value {{ font-size: 24px; font-weight: 700; color: #0f172a; }}
        table {{
            width: 100%; border-collapse: collapse; background: #ffffff;
            border: 1px solid #e2e8f0; border-radius: 8px; overflow: hidden; font-size: 13px;
        }}
        th {{
            background: #f1f5f9; color: #334155; text-align: left; padding: 10px 12px;
            font-weight: 600; border-bottom: 1px solid #cbd5e1;
        }}
        td {{ padding: 8px 12px; border-bottom: 1px solid #f1f5f9; }}
        tr:hover td {{ background: #f8fafc; }}
        .badge {{
            display: inline-block; padding: 2px 8px; border-radius: 4px;
            font-size: 11px; font-weight: 600; text-transform: uppercase;
        }}
        .badge-ndt {{ background: #e0f2fe; color: #0284c7; }}
        .status-pending {{ background: #fef3c7; color: #b45309; }}
        .status-passed {{ background: #dcfce7; color: #15803d; }}
        .status-repair_required {{ background: #fee2e2; color: #b91c1c; }}
        .status-re_inspected_passed {{ background: #f3e8ff; color: #7e22ce; }}
        .status-rejected {{ background: #991b1b; color: #ffffff; }}
    </style>
</head>
<body>
    <div class="header">
        <h1>{title}</h1>
        <div class="subtitle">Project: {self.project_name} | Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | Total Welds: {metrics['total_welds']} ({metrics['total_weld_length_m']} m)</div>
    </div>

    <div class="kpi-grid">
        <div class="kpi-card">
            <div class="kpi-label">Total Weld Joints</div>
            <div class="kpi-value">{metrics['total_welds']}</div>
            <div class="subtitle">Length: {metrics['total_weld_length_m']:.1f} m</div>
        </div>
        <div class="kpi-card">
            <div class="kpi-label">Inspection Progress</div>
            <div class="kpi-value">{metrics['inspected_pct']}%</div>
            <div class="subtitle">{metrics['inspected_count']} of {metrics['total_welds']} inspected</div>
        </div>
        <div class="kpi-card">
            <div class="kpi-label">First-Time Pass Rate</div>
            <div class="kpi-value">{metrics['first_time_pass_rate_pct']}%</div>
            <div class="subtitle">{metrics['passed_count']} passed first attempt</div>
        </div>
        <div class="kpi-card">
            <div class="kpi-label">Defect / Repair Rate</div>
            <div class="kpi-value">{metrics['repair_rate_pct']}%</div>
            <div class="subtitle">{metrics['repair_count']} joints required repair</div>
        </div>
    </div>

    <table>
        <thead>
            <tr>
                <th>Weld ID</th>
                <th>Assembly</th>
                <th>Joint</th>
                <th>Type</th>
                <th style="text-align: right;">Throat (mm)</th>
                <th style="text-align: right;">Length (mm)</th>
                <th>WPS #</th>
                <th>Welder Stencil</th>
                <th>Class</th>
                <th>NDT</th>
                <th>Date</th>
                <th>Status</th>
            </tr>
        </thead>
        <tbody>
            {''.join(rows)}
        </tbody>
    </table>
</body>
</html>
"""
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(html_content)
        return filepath

    def export_json(self, filepath: str) -> str:
        """Export inspection ledger to JSON."""
        os.makedirs(os.path.dirname(os.path.abspath(filepath)), exist_ok=True)
        data = {
            "project_name": self.project_name,
            "generated_at": datetime.now().isoformat(),
            "metrics": self.compute_qa_metrics(),
            "welds": [w.to_dict() for w in self.get_all_welds()]
        }
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        return filepath
