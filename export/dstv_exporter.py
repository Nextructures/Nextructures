import os
from dataclasses import dataclass, field
from typing import List, Tuple

@dataclass
class DSTVHole:
    flank: str       # 'v', 'h', 'u', 'o', 's'
    x: float         # X position in mm
    y: float         # Y position in mm  
    diameter: float   # Hole diameter in mm
    depth: float = 0  # 0 = through hole
    hole_type: int = 0 # 0=drilled, 1=punched, 2=plasma

@dataclass
class DSTVContourPoint:
    x: float
    y: float
    radius: float = 0.0  # 0 = straight line
    bevel_angle: float = 0.0
    bevel_dim_1: float = 0.0
    bevel_dim_2: float = 0.0
    bevel_dim_3: float = 0.0

@dataclass
class DSTVContour:
    flank: str  # 'v', 'h', 'u', 'o'
    contour_type: str  # 'AK' (outer) or 'IK' (inner)
    points: list[DSTVContourPoint]

@dataclass
class DSTVSlot:
    flank: str
    x: float
    y: float
    length: float
    width: float
    angle: float = 0
    slot_type: int = 0

@dataclass
class DSTVMarking:
    flank: str
    x: float
    y: float
    angle: float = 0
    height: float = 10
    text: str = ''
    marking_type: str = 'SI'  # 'SI' (sign/stamp) or 'PU' (powder / pop-mark)

@dataclass
class DSTVPartData:
    order_id: str = ''
    drawing_id: str = ''
    phase_id: str = ''
    piece_id: str = ''          # Part mark
    material_grade: str = ''
    quantity: int = 1
    profile_string: str = ''
    profile_type: str = 'I'     # I, U, L, M, RO, RU, B, CC
    length: float = 0           # mm
    flange_width: float = 0     # mm
    flange_thickness: float = 0 # mm
    web_height: float = 0       # mm (between flanges)
    web_thickness: float = 0    # mm
    radius: float = 0           # mm
    weight_per_meter: float = 0 # kg/m
    painting_surface: float = 0 # m\u00b2/m
    holes: list[DSTVHole] = field(default_factory=list)
    contours: list[DSTVContour] = field(default_factory=list)
    slots: list[DSTVSlot] = field(default_factory=list)
    markings: list[DSTVMarking] = field(default_factory=list)


class DSTVExporter:
    """
    Exports DSTVPartData objects to the DSTV NC1 format.
    """
    
    def export_part(self, part: DSTVPartData, output_path: str) -> None:
        """
        Export a single part to an NC1 file.
        """
        content = []
        content.append(self._format_header(part))
        
        if part.holes:
            content.append(self._format_holes(part.holes))
            
        if part.contours:
            content.append(self._format_contours(part.contours))
            
        if part.slots:
            content.append(self._format_slots(part.slots))
            
        if part.markings:
            content.append(self._format_markings(part.markings))
            
        content.append("EN")
        
        with open(output_path, 'w', encoding='ascii') as f:
            f.write("\n".join(content) + "\n")

    def export_parts(self, parts: list[DSTVPartData], output_dir: str) -> list[str]:
        """
        Export multiple parts to a directory.
        """
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)
            
        exported_files = []
        for part in parts:
            filename = self._generate_filename(part)
            filepath = os.path.join(output_dir, filename)
            self.export_part(part, filepath)
            exported_files.append(filepath)
            
        return exported_files

    def _format_header(self, part: DSTVPartData) -> str:
        lines = []
        lines.append("ST")
        lines.append(part.order_id[:80])
        lines.append(part.drawing_id[:80])
        lines.append(part.phase_id[:80])
        lines.append(part.piece_id[:80])
        lines.append(part.material_grade[:80])
        lines.append(str(part.quantity))
        lines.append(part.profile_string)
        lines.append(part.profile_type)
        
        header_vals = [
            f"  {part.length:.2f}",
            f"  {part.flange_width:.2f}",
            f"  {part.flange_thickness:.2f}",
            f"  {part.web_height:.2f}",
            f"  {part.web_thickness:.2f}",
            f"  {part.radius:.2f}",
            f"  {part.weight_per_meter:.2f}",
            f"  {part.painting_surface:.3f}"
        ]
        lines.extend(header_vals)
        return "\n".join(lines)

    def _format_holes(self, holes: list[DSTVHole]) -> str:
        lines = ["BO"]
        for h in holes:
            lines.append(f"  {h.flank}  {h.x:.2f}  {h.y:.2f}  {h.diameter:.2f}  {h.depth:.2f}  {h.hole_type}")
        return "\n".join(lines)

    def _format_contours(self, contours: list[DSTVContour]) -> str:
        lines = []
        for c in contours:
            lines.append(c.contour_type)
            has_bevel = any(
                abs(getattr(p, 'bevel_angle', 0.0)) > 1e-4
                or abs(getattr(p, 'bevel_dim_1', 0.0)) > 1e-4
                or abs(getattr(p, 'bevel_dim_2', 0.0)) > 1e-4
                or abs(getattr(p, 'bevel_dim_3', 0.0)) > 1e-4
                for p in c.points
            )
            for idx, p in enumerate(c.points):
                if has_bevel:
                    flank_prefix = f"  {c.flank}" if idx == 0 else "   "
                    b_ang = getattr(p, 'bevel_angle', 0.0)
                    b_d1 = getattr(p, 'bevel_dim_1', 0.0)
                    b_d2 = getattr(p, 'bevel_dim_2', 0.0)
                    b_d3 = getattr(p, 'bevel_dim_3', 0.0)
                    lines.append(
                        f"{flank_prefix}  {p.x:>10.2f}  {p.y:>10.2f}  {p.radius:>10.2f}  {b_ang:>10.2f}  {b_d1:>10.2f}  {b_d2:>10.2f}  {b_d3:>10.2f}"
                    )
                else:
                    lines.append(f"  {c.flank}  {p.x:.2f}  {p.y:.2f}  {p.radius:.2f}")
        return "\n".join(lines)



    def _format_slots(self, slots: list[DSTVSlot]) -> str:
        lines = ["KA"]
        for s in slots:
            lines.append(f"  {s.flank}  {s.x:.2f}  {s.y:.2f}  {s.length:.2f}  {s.width:.2f}  {s.angle:.2f}  {s.slot_type}")
        return "\n".join(lines)

    def _format_markings(self, markings: list[DSTVMarking]) -> str:
        lines = []
        si_markings = [m for m in markings if getattr(m, 'marking_type', 'SI') != 'PU']
        pu_markings = [m for m in markings if getattr(m, 'marking_type', 'SI') == 'PU']

        if si_markings:
            lines.append("SI")
            for m in si_markings:
                lines.append(f"  {m.flank}  {m.x:.2f}  {m.y:.2f}  {m.angle:.2f}  {m.height:.2f}  {m.text}")

        if pu_markings:
            lines.append("PU")
            for m in pu_markings:
                lines.append(f"  {m.flank}  {m.x:.2f}  {m.y:.2f}  {m.angle:.2f}  {m.height:.2f}  {m.text}")

        return "\n".join(lines)

    def _format_number(self, value: float, width: int = 10, decimals: int = 1) -> str:
        return f"{value:{width}.{decimals}f}"

    def _generate_filename(self, part: DSTVPartData) -> str:
        name = part.piece_id if part.piece_id else "part"
        return f"{name}.nc1"
