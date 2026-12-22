"""
demo_building.py

End-to-End Demonstration Script for OpenBIM Structural Platform.
Builds a 3D structural steel portal frame, applies connections, runs
deterministic numbering, performs clash detection, exports DSTV NC1 files,
and generates PySide6 2D Shop Drawing sheets with Title Block.
"""

import os
import sys
from pathlib import Path

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).parent))

from core.structural_elements import StructuralBeam, StructuralColumn, ContourPlate, Point3D, Assembly
from core.profiles import ProfileCatalog
from core.materials import MaterialCatalog
from core.grid_system import GridSystem
from core.connections import Baseplate, Endplate, ShearTab
from core.numbering import NumberingEngine, PartGeometrySignature, PartType
from core.clash_detection import ClashDetector, AABB, ElementData
from export.dstv_exporter import DSTVExporter, DSTVPartData, DSTVHole
from drawings.drawing_engine import DrawingEngine, DrawingSheet, ViewProjection, PaperSize, ViewType
from drawings.title_block import TitleBlock

def main():
    print("=" * 60)
    print("  K2 OpenBIM Structural Platform - Full System Integration Demo")
    print("=" * 60)

    # 1. Initialize Catalogs & Grid System
    print("\n[1/6] Initializing Catalogs & Grid System...")
    profiles = ProfileCatalog()
    materials = MaterialCatalog()

    w14 = profiles.get_profile("W14X82")
    a992 = materials.get_material("A992")

    print(f"  * Loaded Profile : {w14.name} (d={w14.dimensions.d}mm, bf={w14.dimensions.bf}mm)")
    print(f"  * Loaded Material: {a992.name} (Fy={a992.yield_strength}MPa, E={a992.elastic_modulus}MPa)")

    grid = GridSystem.create_rectangular_grid(
        x_count=3, x_spacing=6000.0,
        y_count=2, y_spacing=9000.0
    )
    grid.add_elevation("GROUND", 0.0)
    grid.add_elevation("ROOF", 4000.0)
    print(f"  * Created Grid   : {len(grid.x_lines)} X-lines, {len(grid.y_lines)} Y-lines, {len(grid.elevations)} Elevations")

    # 2. Build Structural Model
    print("\n[2/6] Building 3D Structural Steel Frame...")
    columns = []
    beams = []

    # Create 6 Columns at grid intersections (Z=0 to Z=4000)
    for x_idx, x_line in enumerate(grid.x_lines):
        for y_idx, y_line in enumerate(grid.y_lines):
            col = StructuralColumn(
                start_point=Point3D(x_line.coordinate, y_line.coordinate, 0.0),
                end_point=Point3D(x_line.coordinate, y_line.coordinate, 4000.0)
            )
            col.profile_string = "W14X82"
            col.material_string = "A992"
            columns.append(col)

    # Create Beams connecting columns along X-direction at Z=4000
    for y_line in grid.y_lines:
        for i in range(len(grid.x_lines) - 1):
            x1 = grid.x_lines[i].coordinate
            x2 = grid.x_lines[i+1].coordinate
            beam = StructuralBeam(
                start_point=Point3D(x1, y_line.coordinate, 4000.0),
                end_point=Point3D(x2, y_line.coordinate, 4000.0)
            )
            beam.profile_string = "HEA300"
            beam.material_string = "S355JR"
            beams.append(beam)

    print(f"  * Model Created  : {len(columns)} Columns, {len(beams)} Beams")

    # 3. Apply Parametric Connections
    print("\n[3/6] Applying Parametric Connections...")
    baseplates = []
    for col in columns:
        bp = Baseplate(
            column_depth=360.0, column_bf=256.0,
            plate_length=500.0, plate_width=500.0, plate_thickness=25.0
        )
        bp.validate()
        baseplates.append(bp)
    
    endplates = []
    for beam in beams:
        ep = Endplate(beam_depth=290.0, beam_bf=300.0, plate_width=300.0, plate_thickness=20.0)
        ep.validate()
        endplates.append(ep)

    print(f"  * Applied {len(baseplates)} Baseplate connections")
    print(f"  * Applied {len(endplates)} Endplate moment connections")

    # 4. Run Deterministic Part & Assembly Numbering
    print("\n[4/6] Running Deterministic Numbering Engine...")
    numbering = NumberingEngine()
    part_signatures = []

    for idx, col in enumerate(columns):
        sig = PartGeometrySignature("W14X82", "A992", col.length)
        part_signatures.append((idx + 1, PartType.COLUMN, sig))
    
    for idx, beam in enumerate(beams):
        sig = PartGeometrySignature("HEA300", "S355JR", beam.length)
        part_signatures.append((len(columns) + idx + 1, PartType.BEAM, sig))

    position_marks = numbering.run_numbering(part_signatures)
    summary = numbering.get_summary()

    print("  * Numbering Results (Position Marks & Quantities):")
    for mark, qty in summary.items():
        print(f"    - Mark [{mark}]: {qty} identical pieces")

    # 5. Spatial Clash Detection
    print("\n[5/6] Performing Spatial Clash Detection...")
    detector = ClashDetector()
    for idx, col in enumerate(columns):
        elem = ElementData(
            element_id=idx + 1, element_type="COLUMN", name="Column",
            aabb=AABB(col.start_point.x - 200, col.start_point.y - 200, col.start_point.z,
                      col.end_point.x + 200, col.end_point.y + 200, col.end_point.z)
        )
        detector.add_element(elem)

    clashes = detector.run_detection()
    print(f"  * Spatial Clash Analysis Complete: {len(clashes)} potential spatial overlap pairs detected")

    # 6. Export DSTV NC1 Fabrication Data & Generate PySide6 Drawings
    print("\n[6/6] Exporting DSTV NC1 CNC Files & PySide6 2D Shop Drawings...")
    output_dir = Path(__file__).parent / "demo_output"
    output_dir.mkdir(exist_ok=True)

    dstv = DSTVExporter()
    nc1_files = []
    for mark, qty in summary.items():
        dstv_part = DSTVPartData(
            piece_id=mark,
            profile_string="HEA300" if mark.startswith("B") else "W14X82",
            material_grade="S355JR" if mark.startswith("B") else "A992",
            quantity=qty,
            length=6000.0 if mark.startswith("B") else 4000.0,
            holes=[DSTVHole(flank='s', x=150.0, y=75.0, diameter=22.0)]
        )
        nc1_path = output_dir / f"{mark}.nc1"
        dstv.export_part(dstv_part, str(nc1_path))
        nc1_files.append(nc1_path)

    print(f"  * Exported {len(nc1_files)} DSTV NC1 files to: {output_dir}")

    # Generate PySide6 Vector Drawing Sheet & Title Block
    pdf_output = str(output_dir / "GA-001_Plan.pdf")
    engine = DrawingEngine(output_path=pdf_output)
    engine.sheet = DrawingSheet(size=PaperSize.A1, landscape=True)

    title_block = TitleBlock(engine=engine)
    title_block.set_attributes({
        "project_name": "Portal Frame Demo",
        "project_number": "PRJ-2026-001",
        "designer": "K2 OpenBIM Engine",
        "drawing_mark": "GA-001",
        "scale": "1:100",
        "date": "2026-08-08"
    })
    title_block.draw()
    engine.render()

    print(f"  * Generated PySide6 2D Vector Drawing Sheet A1 ({engine.sheet.width}x{engine.sheet.height}mm)")
    print(f"  * Rendered 2D PDF Vector Drawing to: {pdf_output}")

    print("\n" + "=" * 60)
    print("  SUCCESS: OpenBIM Structural Engine Full Demo Complete!")
    print("=" * 60)

if __name__ == "__main__":
    main()
