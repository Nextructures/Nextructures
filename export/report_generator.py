"""
report_generator.py

Production-Grade Bill of Materials (BOM) & Material Takeoff Report Generator.
Generates HTML, Markdown, CSV, and Text reports for structural steel,
bolts, welds, and concrete reinforcement.
"""

from __future__ import annotations
import csv
import io
from typing import List, Dict, Any

class ReportGenerator:
    """BOM & Material Takeoff Report Generator."""
    def __init__(self, project_name: str = "OpenBIM Project"):
        self.project_name = project_name

    def generate_html_bom(self, items: List[Dict[str, Any]]) -> str:
        """Generate an HTML formatted Bill of Materials report."""
        html = [
            "<!DOCTYPE html>",
            "<html>",
            "<head>",
            f"<title>BOM Report - {self.project_name}</title>",
            "<style>",
            "  body { font-family: Arial, sans-serif; margin: 20px; background-color: #f4f6f8; }",
            "  h1 { color: #1e293b; }",
            "  table { width: 100%; border-collapse: collapse; margin-top: 15px; background: #ffffff; }",
            "  th { background-color: #0f172a; color: #ffffff; padding: 10px; text-align: left; }",
            "  td { border-bottom: 1px solid #cbd5e1; padding: 8px; }",
            "  tr:nth-child(even) { background-color: #f8fafc; }",
            "  .total-row { font-weight: bold; background-color: #e2e8f0; }",
            "</style>",
            "</head>",
            "<body>",
            f"<h1>Bill of Materials (BOM) -- {self.project_name}</h1>",
            "<table>",
            "  <thead>",
            "    <tr><th>Pos Mark</th><th>Type</th><th>Profile / Spec</th><th>Material</th><th>Quantity</th><th>Length (mm)</th><th>Weight (kg)</th></tr>",
            "  </thead>",
            "  <tbody>"
        ]

        total_weight = 0.0
        total_qty = 0

        for item in items:
            mark = item.get("mark", "P1")
            type_name = item.get("type", "STEEL")
            profile = item.get("profile", "W12X26")
            material = item.get("material", "A992")
            qty = item.get("quantity", 1)
            length = item.get("length", 0.0)
            weight = item.get("weight", 0.0)

            total_weight += weight * qty
            total_qty += qty

            html.append(
                f"    <tr><td>{mark}</td><td>{type_name}</td><td>{profile}</td><td>{material}</td>"
                f"<td>{qty}</td><td>{length:.1f}</td><td>{weight:.2f}</td></tr>"
            )

        html.extend([
            "  </tbody>",
            "  <tfoot>",
            f"    <tr class='total-row'><td colspan='4'>TOTALS</td><td>{total_qty}</td><td>-</td><td>{total_weight:.2f} kg</td></tr>",
            "  </tfoot>",
            "</table>",
            "</body>",
            "</html>"
        ])

        return "\n".join(html)

    def generate_csv_bom(self, items: List[Dict[str, Any]]) -> str:
        """Generate CSV formatted Bill of Materials."""
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["Mark", "Type", "Profile", "Material", "Quantity", "Length_mm", "Weight_kg"])
        for item in items:
            writer.writerow([
                item.get("mark", ""),
                item.get("type", ""),
                item.get("profile", ""),
                item.get("material", ""),
                item.get("quantity", 1),
                item.get("length", 0.0),
                item.get("weight", 0.0)
            ])
        return output.getvalue()
