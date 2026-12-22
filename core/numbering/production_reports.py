"""
production_reports.py

Organizer-Driven Fabrication Status Tracking & Material Takeoff Reports for NexTructures / OpenBIM.
Provides comprehensive Tekla Structures Organizer commercial parity:
- Assembly & Part Bill of Materials (BOM) takeoff with linear meters, surface areas, tonnage, and paint codes
- Multi-tier fabrication status lifecycle (PLANNED -> APPROVED -> IN_SHOP -> FABRICATED -> COATED -> SHIPPED -> ON_SITE -> ERECTED)
- QR/Barcode data generation strings for shop floor and erection tracking
- Multi-criteria filtering (Phases, Storey Levels, Fabricators, Status, Materials)
- Multi-format export adapters: Excel-compatible CSV, Styled HTML with KPI cards, Formatted Text, and JSON
- Zero emojis across all generated reports, headers, logs, and outputs
"""

import csv
import json
import os
from datetime import datetime
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Set, Tuple, Any


class FabricationStatus(Enum):
    PLANNED = "PLANNED"
    APPROVED = "APPROVED"
    IN_SHOP = "IN_SHOP"
    FABRICATED = "FABRICATED"
    COATED = "COATED"
    SHIPPED = "SHIPPED"
    ON_SITE = "ON_SITE"
    ERECTED = "ERECTED"


@dataclass
class ProductionBOMRecord:
    """Detailed Bill of Materials and Fabrication tracking record."""
    mark: str
    mark_type: str = "ASSEMBLY"       # "ASSEMBLY" or "PART"
    name: str = ""
    profile: str = ""
    material: str = ""
    quantity: int = 1
    length_mm: float = 0.0
    width_mm: float = 0.0
    height_mm: float = 0.0
    unit_weight_kg: float = 0.0
    surface_area_m2: float = 0.0      # Total exterior paintable area for this item
    volume_m3: float = 0.0
    paint_code: str = "PRIMER_60UM"   # e.g. "GALV", "FIREPROOF_120MIN", "POLYURETHANE"
    phase: int = 1
    level: str = "Level 00 (+0.000)"
    fabricator: str = "Apex Steel Fabricators Ltd."
    status: FabricationStatus = FabricationStatus.PLANNED
    status_updated_at: str = ""
    sign_off_by: str = ""
    qr_data: str = ""

    def __post_init__(self):
        if not self.status_updated_at:
            self.status_updated_at = datetime.now().isoformat()
        if not self.qr_data:
            self.qr_data = self.generate_qr_string()
        if self.surface_area_m2 <= 0.0 and self.length_mm > 0.0:
            # Estimate surface area if not explicitly supplied (box approx: 2*(w+h)*l)
            w = self.width_mm if self.width_mm > 0 else 200.0
            h = self.height_mm if self.height_mm > 0 else 300.0
            perimeter_m = 2.0 * (w + h) / 1000.0
            self.surface_area_m2 = round(perimeter_m * (self.length_mm / 1000.0) * self.quantity, 3)

    @property
    def linear_meters_m(self) -> float:
        return round((self.length_mm / 1000.0) * self.quantity, 3)

    @property
    def total_weight_kg(self) -> float:
        return round(self.unit_weight_kg * self.quantity, 2)

    @property
    def total_weight_tonnes(self) -> float:
        return round(self.total_weight_kg / 1000.0, 4)

    def generate_qr_string(self) -> str:
        """Tekla-standard QR code pipe-delimited payload."""
        return f"NEXTRUCTURES|ASSEMBLY|{self.mark}|QTY:{self.quantity}|PHASE:{self.phase}|STATUS:{self.status.value}|{self.profile}"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "mark": self.mark,
            "mark_type": self.mark_type,
            "name": self.name,
            "profile": self.profile,
            "material": self.material,
            "quantity": self.quantity,
            "length_mm": self.length_mm,
            "width_mm": self.width_mm,
            "height_mm": self.height_mm,
            "linear_meters_m": self.linear_meters_m,
            "unit_weight_kg": self.unit_weight_kg,
            "total_weight_kg": self.total_weight_kg,
            "total_weight_tonnes": self.total_weight_tonnes,
            "surface_area_m2": self.surface_area_m2,
            "volume_m3": self.volume_m3,
            "paint_code": self.paint_code,
            "phase": self.phase,
            "level": self.level,
            "fabricator": self.fabricator,
            "status": self.status.value,
            "status_updated_at": self.status_updated_at,
            "sign_off_by": self.sign_off_by,
            "qr_data": self.qr_data
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ProductionBOMRecord":
        status_val = data.get("status", "PLANNED")
        status_enum = FabricationStatus[status_val] if status_val in FabricationStatus.__members__ else FabricationStatus.PLANNED
        return cls(
            mark=data["mark"],
            mark_type=data.get("mark_type", "ASSEMBLY"),
            name=data.get("name", ""),
            profile=data.get("profile", ""),
            material=data.get("material", ""),
            quantity=data.get("quantity", 1),
            length_mm=data.get("length_mm", 0.0),
            width_mm=data.get("width_mm", 0.0),
            height_mm=data.get("height_mm", 0.0),
            unit_weight_kg=data.get("unit_weight_kg", 0.0),
            surface_area_m2=data.get("surface_area_m2", 0.0),
            volume_m3=data.get("volume_m3", 0.0),
            paint_code=data.get("paint_code", "PRIMER_60UM"),
            phase=data.get("phase", 1),
            level=data.get("level", "Level 00 (+0.000)"),
            fabricator=data.get("fabricator", "Apex Steel Fabricators Ltd."),
            status=status_enum,
            status_updated_at=data.get("status_updated_at", ""),
            sign_off_by=data.get("sign_off_by", ""),
            qr_data=data.get("qr_data", "")
        )


@dataclass
class OrganizerFilter:
    """Filter criteria for Organizer querying and report generation."""
    phases: Optional[Set[int]] = None
    levels: Optional[Set[str]] = None
    fabricators: Optional[Set[str]] = None
    statuses: Optional[Set[FabricationStatus]] = None
    materials: Optional[Set[str]] = None
    profiles: Optional[Set[str]] = None
    min_weight_kg: Optional[float] = None
    max_weight_kg: Optional[float] = None

    def matches(self, record: ProductionBOMRecord) -> bool:
        if self.phases is not None and record.phase not in self.phases:
            return False
        if self.levels is not None and record.level not in self.levels:
            return False
        if self.fabricators is not None and record.fabricator not in self.fabricators:
            return False
        if self.statuses is not None and record.status not in self.statuses:
            return False
        if self.materials is not None and record.material not in self.materials:
            return False
        if self.profiles is not None and record.profile not in self.profiles:
            return False
        if self.min_weight_kg is not None and record.total_weight_kg < self.min_weight_kg:
            return False
        if self.max_weight_kg is not None and record.total_weight_kg > self.max_weight_kg:
            return False
        return True


class ProductionReportEngine:
    """
    Manages production records, status transitions, and multi-format reports.
    """
    def __init__(self):
        self._records: List[ProductionBOMRecord] = []

    def add_record(self, record: ProductionBOMRecord) -> None:
        self._records.append(record)

    def add_records(self, records: List[ProductionBOMRecord]) -> None:
        self._records.extend(records)

    def clear(self) -> None:
        self._records.clear()

    def get_records(self) -> List[ProductionBOMRecord]:
        return list(self._records)

    def update_status(
        self,
        mark: str,
        new_status: FabricationStatus,
        sign_off_by: str = ""
    ) -> int:
        """Update status of all records with the specified mark."""
        updated = 0
        now_str = datetime.now().isoformat()
        for rec in self._records:
            if rec.mark == mark:
                rec.status = new_status
                rec.status_updated_at = now_str
                if sign_off_by:
                    rec.sign_off_by = sign_off_by
                rec.qr_data = rec.generate_qr_string()
                updated += 1
        return updated

    def filter_records(self, criteria: Optional[OrganizerFilter] = None) -> List[ProductionBOMRecord]:
        if criteria is None:
            return list(self._records)
        return [r for r in self._records if criteria.matches(r)]

    def compute_takeoff_summary(self, criteria: Optional[OrganizerFilter] = None) -> Dict[str, Any]:
        """Compute complete project takeoff and progress rollups."""
        recs = self.filter_records(criteria)
        total_parts = sum(r.quantity for r in recs if r.mark_type == "PART")
        total_assemblies = sum(r.quantity for r in recs if r.mark_type == "ASSEMBLY")
        total_elements = sum(r.quantity for r in recs)
        total_weight_kg = sum(r.total_weight_kg for r in recs)
        total_tonnes = total_weight_kg / 1000.0
        total_linear_meters = sum(r.linear_meters_m for r in recs)
        total_surface_area_m2 = sum(r.surface_area_m2 for r in recs)

        status_counts = {s.value: 0 for s in FabricationStatus}
        status_tonnages = {s.value: 0.0 for s in FabricationStatus}
        phase_tonnages: Dict[int, float] = {}
        material_tonnages: Dict[str, float] = {}
        coating_areas: Dict[str, float] = {}

        for r in recs:
            s_val = r.status.value
            status_counts[s_val] += r.quantity
            status_tonnages[s_val] += r.total_weight_tonnes
            phase_tonnages[r.phase] = phase_tonnages.get(r.phase, 0.0) + r.total_weight_tonnes
            material_tonnages[r.material] = material_tonnages.get(r.material, 0.0) + r.total_weight_tonnes
            coating_areas[r.paint_code] = coating_areas.get(r.paint_code, 0.0) + r.surface_area_m2

        # Progress percentages based on total tonnage
        tot_t = total_tonnes if total_tonnes > 0 else 1.0
        pct_approved = sum(status_tonnages[s.value] for s in [
            FabricationStatus.APPROVED, FabricationStatus.IN_SHOP, FabricationStatus.FABRICATED,
            FabricationStatus.COATED, FabricationStatus.SHIPPED, FabricationStatus.ON_SITE, FabricationStatus.ERECTED
        ]) / tot_t * 100.0

        pct_fabricated = sum(status_tonnages[s.value] for s in [
            FabricationStatus.FABRICATED, FabricationStatus.COATED,
            FabricationStatus.SHIPPED, FabricationStatus.ON_SITE, FabricationStatus.ERECTED
        ]) / tot_t * 100.0

        pct_shipped = sum(status_tonnages[s.value] for s in [
            FabricationStatus.SHIPPED, FabricationStatus.ON_SITE, FabricationStatus.ERECTED
        ]) / tot_t * 100.0

        pct_erected = status_tonnages[FabricationStatus.ERECTED.value] / tot_t * 100.0

        return {
            "total_records": len(recs),
            "total_parts": total_parts,
            "total_assemblies": total_assemblies,
            "total_elements": total_elements,
            "total_weight_kg": round(total_weight_kg, 2),
            "total_tonnes": round(total_tonnes, 3),
            "total_linear_meters": round(total_linear_meters, 2),
            "total_surface_area_m2": round(total_surface_area_m2, 2),
            "status_counts": status_counts,
            "status_tonnages": {k: round(v, 3) for k, v in status_tonnages.items()},
            "percent_approved": round(min(100.0, pct_approved), 1),
            "percent_fabricated": round(min(100.0, pct_fabricated), 1),
            "percent_shipped": round(min(100.0, pct_shipped), 1),
            "percent_erected": round(min(100.0, pct_erected), 1),
            "phase_tonnages": {k: round(v, 3) for k, v in sorted(phase_tonnages.items())},
            "material_tonnages": {k: round(v, 3) for k, v in sorted(material_tonnages.items())},
            "coating_areas": {k: round(v, 2) for k, v in sorted(coating_areas.items())}
        }

    def export_csv(self, filepath: str, criteria: Optional[OrganizerFilter] = None) -> str:
        """Export Bill of Materials to Excel-compatible CSV file."""
        recs = self.filter_records(criteria)
        os.makedirs(os.path.dirname(os.path.abspath(filepath)), exist_ok=True)
        with open(filepath, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow([
                "Mark", "Type", "Name", "Profile", "Material", "Qty",
                "Length_mm", "Linear_Meters_m", "Unit_Weight_kg", "Total_Weight_kg",
                "Total_Weight_Tonnes", "Surface_Area_m2", "Paint_Code",
                "Phase", "Level", "Fabricator", "Status", "Sign_Off", "QR_Data"
            ])
            for r in recs:
                writer.writerow([
                    r.mark, r.mark_type, r.name, r.profile, r.material, r.quantity,
                    f"{r.length_mm:.1f}", f"{r.linear_meters_m:.3f}", f"{r.unit_weight_kg:.2f}",
                    f"{r.total_weight_kg:.2f}", f"{r.total_weight_tonnes:.4f}",
                    f"{r.surface_area_m2:.2f}", r.paint_code, r.phase, r.level,
                    r.fabricator, r.status.value, r.sign_off_by, r.qr_data
                ])
        return filepath

    def export_html(
        self,
        filepath: str,
        criteria: Optional[OrganizerFilter] = None,
        title: str = "NexTructures Production & Fabrication Takeoff Report"
    ) -> str:
        """Export responsive HTML report with modern corporate styling, KPI cards, and progress bars."""
        summary = self.compute_takeoff_summary(criteria)
        recs = self.filter_records(criteria)
        os.makedirs(os.path.dirname(os.path.abspath(filepath)), exist_ok=True)

        rows_html = []
        for r in recs:
            status_cls = f"status-{r.status.value.lower()}"
            rows_html.append(f"""
            <tr>
                <td><strong>{r.mark}</strong></td>
                <td>{r.mark_type}</td>
                <td>{r.profile}</td>
                <td>{r.material}</td>
                <td style="text-align: right;">{r.quantity}</td>
                <td style="text-align: right;">{r.length_mm:.0f}</td>
                <td style="text-align: right;">{r.linear_meters_m:.2f}</td>
                <td style="text-align: right;">{r.total_weight_kg:.1f}</td>
                <td style="text-align: right;">{r.total_weight_tonnes:.3f}</td>
                <td style="text-align: right;">{r.surface_area_m2:.1f}</td>
                <td>{r.paint_code}</td>
                <td style="text-align: center;">{r.phase}</td>
                <td>{r.level}</td>
                <td><span class="badge {status_cls}">{r.status.value}</span></td>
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
            margin: 0;
            padding: 24px;
            background-color: #f8fafc;
            color: #1e293b;
        }}
        .header {{
            border-bottom: 2px solid #cbd5e1;
            padding-bottom: 16px;
            margin-bottom: 24px;
        }}
        h1 {{
            margin: 0 0 8px 0;
            font-size: 24px;
            color: #0f172a;
        }}
        .subtitle {{
            color: #64748b;
            font-size: 14px;
        }}
        .kpi-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 16px;
            margin-bottom: 24px;
        }}
        .kpi-card {{
            background: #ffffff;
            border: 1px solid #e2e8f0;
            border-radius: 8px;
            padding: 16px;
            box-shadow: 0 1px 3px rgba(0,0,0,0.05);
        }}
        .kpi-label {{
            font-size: 12px;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            color: #64748b;
            margin-bottom: 6px;
        }}
        .kpi-value {{
            font-size: 24px;
            font-weight: 700;
            color: #0f172a;
        }}
        .progress-bar-container {{
            background: #e2e8f0;
            border-radius: 4px;
            height: 10px;
            overflow: hidden;
            margin-top: 8px;
        }}
        .progress-bar {{
            background: #2563eb;
            height: 100%;
        }}
        table {{
            width: 100%;
            border-collapse: collapse;
            background: #ffffff;
            border: 1px solid #e2e8f0;
            border-radius: 8px;
            overflow: hidden;
            font-size: 13px;
        }}
        th {{
            background: #f1f5f9;
            color: #334155;
            text-align: left;
            padding: 10px 12px;
            font-weight: 600;
            border-bottom: 1px solid #cbd5e1;
        }}
        td {{
            padding: 8px 12px;
            border-bottom: 1px solid #f1f5f9;
        }}
        tr:hover td {{
            background: #f8fafc;
        }}
        .badge {{
            display: inline-block;
            padding: 2px 8px;
            border-radius: 4px;
            font-size: 11px;
            font-weight: 600;
            text-transform: uppercase;
        }}
        .status-planned {{ background: #f1f5f9; color: #475569; }}
        .status-approved {{ background: #e0f2fe; color: #0369a1; }}
        .status-in_shop {{ background: #fef3c7; color: #b45309; }}
        .status-fabricated {{ background: #dbeafe; color: #1d4ed8; }}
        .status-coated {{ background: #ede9fe; color: #6d28d9; }}
        .status-shipped {{ background: #ccfbf1; color: #0f766e; }}
        .status-on_site {{ background: #fed7aa; color: #c2410c; }}
        .status-erected {{ background: #dcfce7; color: #15803d; }}
    </style>
</head>
<body>
    <div class="header">
        <h1>{title}</h1>
        <div class="subtitle">Generated on {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | Total Items: {summary['total_elements']} | Total Weight: {summary['total_tonnes']:.3f} tonnes</div>
    </div>

    <div class="kpi-grid">
        <div class="kpi-card">
            <div class="kpi-label">Total Structural Tonnage</div>
            <div class="kpi-value">{summary['total_tonnes']:.2f} t</div>
            <div class="subtitle">{summary['total_weight_kg']:,.0f} kg</div>
        </div>
        <div class="kpi-card">
            <div class="kpi-label">Total Assemblies / Parts</div>
            <div class="kpi-value">{summary['total_assemblies']} / {summary['total_parts']}</div>
            <div class="subtitle">{summary['total_elements']} total items</div>
        </div>
        <div class="kpi-card">
            <div class="kpi-label">Total Linear Length</div>
            <div class="kpi-value">{summary['total_linear_meters']:,.1f} m</div>
            <div class="subtitle">Surface: {summary['total_surface_area_m2']:,.1f} m2</div>
        </div>
        <div class="kpi-card">
            <div class="kpi-label">Fabrication Progress</div>
            <div class="kpi-value">{summary['percent_fabricated']}%</div>
            <div class="progress-bar-container">
                <div class="progress-bar" style="width: {summary['percent_fabricated']}%;"></div>
            </div>
        </div>
        <div class="kpi-card">
            <div class="kpi-label">Erection Progress</div>
            <div class="kpi-value">{summary['percent_erected']}%</div>
            <div class="progress-bar-container">
                <div class="progress-bar" style="width: {summary['percent_erected']}%; background-color: #16a34a;"></div>
            </div>
        </div>
    </div>

    <table>
        <thead>
            <tr>
                <th>Mark</th>
                <th>Type</th>
                <th>Profile</th>
                <th>Material</th>
                <th style="text-align: right;">Qty</th>
                <th style="text-align: right;">Length (mm)</th>
                <th style="text-align: right;">Linear (m)</th>
                <th style="text-align: right;">Weight (kg)</th>
                <th style="text-align: right;">Tonnage (t)</th>
                <th style="text-align: right;">Area (m2)</th>
                <th>Coating</th>
                <th style="text-align: center;">Phase</th>
                <th>Level</th>
                <th>Status</th>
            </tr>
        </thead>
        <tbody>
            {''.join(rows_html)}
        </tbody>
    </table>
</body>
</html>
"""
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(html_content)
        return filepath

    def export_txt(self, filepath: str, criteria: Optional[OrganizerFilter] = None) -> str:
        """Export monospaced plain text production report."""
        summary = self.compute_takeoff_summary(criteria)
        recs = self.filter_records(criteria)
        os.makedirs(os.path.dirname(os.path.abspath(filepath)), exist_ok=True)

        lines = [
            "=" * 105,
            "NEXTRUCTURES PRODUCTION & FABRICATION TAKEOFF REPORT",
            "=" * 105,
            f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            f"Total Tonnage: {summary['total_tonnes']:.3f} tonnes ({summary['total_weight_kg']:,.1f} kg)",
            f"Total Assemblies: {summary['total_assemblies']}  |  Total Parts: {summary['total_parts']}  |  Total Items: {summary['total_elements']}",
            f"Total Linear Meters: {summary['total_linear_meters']:,.1f} m  |  Total Surface Area: {summary['total_surface_area_m2']:,.1f} m2",
            f"Progress: Fabricated: {summary['percent_fabricated']}% | Shipped: {summary['percent_shipped']}% | Erected: {summary['percent_erected']}%",
            "-" * 105,
            f"{'MARK':<8} {'TYPE':<9} {'PROFILE':<12} {'GRADE':<8} {'QTY':>4} {'LEN(mm)':>8} {'WT(kg)':>10} {'TONS':>8} {'AREA(m2)':>9} {'PH':>3} {'STATUS':<11}",
            "-" * 105
        ]

        for r in recs:
            lines.append(
                f"{r.mark:<8} {r.mark_type:<9} {r.profile:<12} {r.material:<8} {r.quantity:>4} "
                f"{r.length_mm:>8.0f} {r.total_weight_kg:>10.1f} {r.total_weight_tonnes:>8.3f} "
                f"{r.surface_area_m2:>9.2f} {r.phase:>3} {r.status.value:<11}"
            )

        lines.append("=" * 105)
        content = "\n".join(lines)
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)
        return filepath

    def export_json(self, filepath: str, criteria: Optional[OrganizerFilter] = None) -> str:
        """Export machine-readable JSON dictionary for ERP/MIS shop-floor interchange."""
        summary = self.compute_takeoff_summary(criteria)
        recs = self.filter_records(criteria)
        os.makedirs(os.path.dirname(os.path.abspath(filepath)), exist_ok=True)
        data = {
            "metadata": {
                "system": "NexTructures OpenBIM Production Engine",
                "generated_at": datetime.now().isoformat(),
                "report_format_version": "1.0"
            },
            "summary": summary,
            "records": [r.to_dict() for r in recs]
        }
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        return filepath
