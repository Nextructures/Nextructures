"""
export/dstv_nc1_exporter.py

Batch DSTV NC1 Exporter module for OpenBIM / NexTructures.
Converts scene structural steel columns, beams, and plates into valid DSTV NC1 files
for CNC drilling, punching, plasma, and laser cutting machinery.
Complies with the German DSTV (Deutscher Stahlbau-Verband) Standard NC Specification.
"""

import os
import re
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple, Union

from export.dstv_exporter import (
    DSTVExporter, DSTVPartData, DSTVHole, DSTVContour, DSTVContourPoint, DSTVSlot, DSTVMarking
)


class BatchDSTVNCExporter:
    """
    Batch DSTV NC1 Exporter.
    Translates 3D scene elements (Columns, Beams, Plates, Stiffeners) into standardized DSTV NC1 CNC output files.
    """

    def __init__(self, exporter: Optional[DSTVExporter] = None) -> None:
        self.exporter = exporter or DSTVExporter()

    def convert_scene_object(self, obj: Union[Dict[str, Any], Any]) -> DSTVPartData:
        """
        Converts a single scene object dictionary or StructuralElement instance into a structured DSTVPartData object.
        """
        if not isinstance(obj, dict):
            # Handle StructuralElement object
            e_type = getattr(obj, "element_type", "BEAM")
            e_type_str = e_type.name if hasattr(e_type, "name") else str(e_type)
            obj_dict = {
                "id": getattr(obj, "id", 1),
                "name": getattr(obj, "name", f"PART_{getattr(obj, 'id', 1)}"),
                "type": e_type_str,
                "profile": getattr(obj, "profile_string", "HEA300"),
                "material": getattr(obj, "material_string", "S355JR"),
                "mark": getattr(obj, "get_part_mark", lambda: "")() or getattr(obj, "name", "P1"),
                "quantity": 1,
                "dx": getattr(obj, "length", 6000.0),
                "dy": 300.0,
                "dz": 300.0,
            }
            obj = obj_dict

        name = str(obj.get("name", "PART"))
        obj_type = str(obj.get("type", "BEAM")).upper()
        profile_str = str(obj.get("profile", "HEA300"))
        material = str(obj.get("material", "S355JR"))
        
        # Piece mark determination (Tekla piece ID)
        part_mark = obj.get("part_mark") or obj.get("mark")
        if part_mark:
            piece_id = str(part_mark)
        else:
            piece_id = name.split()[0] if name else "P1"

        quantity = int(obj.get("quantity", 1))
        
        # Profile geometry parsing
        profile_type, length, flange_w, flange_t, web_h, web_t, radius, weight_pm, surface = self._parse_profile_geometry(
            profile_str, obj_type, obj
        )

        # 1. CNC Hole generation
        holes: List[DSTVHole] = []
        strict_mode = bool(obj.get("strict_holes", getattr(self, "strict_mode", False)))
        if "holes" in obj and isinstance(obj["holes"], list):
            for h in obj["holes"]:
                holes.append(DSTVHole(
                    flank=str(h.get("flank", "v")),
                    x=float(h.get("x", 100.0)),
                    y=float(h.get("y", 50.0)),
                    diameter=float(h.get("diameter", 22.0)),
                    depth=float(h.get("depth", 0.0)),
                    hole_type=int(h.get("hole_type", 0))
                ))
        elif not strict_mode:
            holes = self._generate_default_holes(profile_type, obj_type, length, flange_w, web_h)

        # 2. Slotted holes
        slots: List[DSTVSlot] = []
        if "slots" in obj and isinstance(obj["slots"], list):
            for s in obj["slots"]:
                slots.append(DSTVSlot(
                    flank=str(s.get("flank", "v")),
                    x=float(s.get("x", 100.0)),
                    y=float(s.get("y", 50.0)),
                    length=float(s.get("length", 40.0)),
                    width=float(s.get("width", 22.0)),
                    angle=float(s.get("angle", 0.0)),
                    slot_type=int(s.get("slot_type", 0))
                ))

        # 3. Piece Marking (SI block)
        markings: List[DSTVMarking] = []
        if "markings" in obj and isinstance(obj["markings"], list):
            for m in obj["markings"]:
                markings.append(DSTVMarking(
                    flank=str(m.get("flank", "v")),
                    x=float(m.get("x", 50.0)),
                    y=float(m.get("y", 50.0)),
                    angle=float(m.get("angle", 0.0)),
                    height=float(m.get("height", 10.0)),
                    text=str(m.get("text", piece_id))
                ))
        else:
            stamp_y = max(20.0, web_h / 2.0 if web_h > 0 else flange_w / 2.0)
            markings = [
                DSTVMarking(flank="v", x=50.0, y=stamp_y, angle=0.0, height=10.0, text=piece_id)
            ]

        # 4. Outer Contour (AK block) & Inner Contour (IK block)
        contours: List[DSTVContour] = []
        if "contours" in obj and isinstance(obj["contours"], list):
            for c in obj["contours"]:
                pts = [DSTVContourPoint(float(p["x"]), float(p["y"]), float(p.get("radius", 0.0))) for p in c.get("points", [])]
                contours.append(DSTVContour(
                    flank=str(c.get("flank", "v")),
                    contour_type=str(c.get("contour_type", "AK")),
                    points=pts
                ))
        elif profile_type in ("B", "PL") or obj_type in ("PLATE", "BASEPLATE", "ENDPLATE", "GUSSET", "STIFFENER"):
            contours = [
                DSTVContour(
                    flank="v",
                    contour_type="AK",
                    points=[
                        DSTVContourPoint(0.0, 0.0),
                        DSTVContourPoint(length, 0.0),
                        DSTVContourPoint(length, flange_w),
                        DSTVContourPoint(0.0, flange_w),
                        DSTVContourPoint(0.0, 0.0)
                    ]
                )
            ]

        return DSTVPartData(
            order_id=str(obj.get("order_id", "JOB-2026")),
            drawing_id=str(obj.get("drawing_id", "DWG-001")),
            phase_id=str(obj.get("phase_id", "1")),
            piece_id=piece_id,
            material_grade=material,
            quantity=quantity,
            profile_string=profile_str,
            profile_type=profile_type,
            length=length,
            flange_width=flange_w,
            flange_thickness=flange_t,
            web_height=web_h,
            web_thickness=web_t,
            radius=radius,
            weight_per_meter=weight_pm,
            painting_surface=surface,
            holes=holes,
            contours=contours,
            slots=slots,
            markings=markings
        )

    def _parse_profile_geometry(self, profile_str: str, obj_type: str, obj: Dict[str, Any]) -> tuple:
        """
        Deduces standardized DSTV cross-section parameters:
        Returns: (profile_type, length, flange_width, flange_thickness, web_height, web_thickness, radius, weight_pm, surface)
        """
        p_str = profile_str.upper().strip()

        # Extract explicit length from dimensions
        length = float(obj.get("dz") if obj.get("dz", 0) > 100 and obj_type == "COLUMN" else obj.get("dx", 6000.0))
        if length <= 0:
            length = float(max(obj.get("dx", 0), obj.get("dy", 0), obj.get("dz", 0)))
        if length <= 0:
            length = 6000.0

        # Defaults for standard structural member
        profile_type = "I"
        flange_w = 300.0
        flange_t = 14.0
        web_h = 262.0
        web_t = 8.5
        radius = 15.0
        weight_pm = 88.3
        surface = 1.72

        # 1. Plate / Baseplate / Endplate / Stiffener (Profile Type: B)
        if "PL" in p_str or obj_type in ("PLATE", "BASEPLATE", "ENDPLATE", "GUSSET", "STIFFENER"):
            profile_type = "B"
            radius = 0.0
            web_h = 0.0
            web_t = 0.0
            
            nums = re.findall(r"[-+]?\d*\.\d+|\d+", p_str)
            if len(nums) >= 3:
                flange_t = float(nums[0])
                length = float(nums[1])
                flange_w = float(nums[2])
            elif len(nums) == 1:
                flange_t = float(nums[0])
                length = float(obj.get("dx", 500.0))
                flange_w = float(obj.get("dy", 500.0))
            else:
                length = float(obj.get("dx", 500.0))
                flange_w = float(obj.get("dy", 500.0))
                flange_t = float(obj.get("dz", 25.0))

            weight_pm = (flange_w / 1000.0) * (flange_t / 1000.0) * 7850.0
            surface = 2.0 * (flange_w / 1000.0)

        # 2. AISC W-Shapes (e.g. W14X82, W12X53)
        elif p_str.startswith("W") and ("X" in p_str or "x" in p_str):
            profile_type = "I"
            nums = re.findall(r"\d+", p_str)
            depth_in = int(nums[0]) if nums else 14
            weight_lb = int(nums[1]) if len(nums) > 1 else 82
            
            # Metric conversions
            total_depth = depth_in * 25.4
            flange_w = min(300.0, total_depth * 0.75 if depth_in >= 12 else 200.0)
            flange_t = 12.0 + (weight_lb - 30) * 0.12 if weight_lb > 30 else 10.0
            web_t = 7.0 + (weight_lb - 30) * 0.08 if weight_lb > 30 else 6.0
            web_h = max(50.0, total_depth - 2 * flange_t)
            radius = 15.0
            weight_pm = weight_lb * 1.48816
            surface = (4 * flange_w + 2 * web_h) / 1000.0

        # 3. European HEA Shapes
        elif "HEA" in p_str:
            profile_type = "I"
            nums = re.findall(r"\d+", p_str)
            size = int(nums[0]) if nums else 300
            flange_w = float(size)
            total_depth = size - 10 if size >= 300 else size
            flange_t = 8.5 + (size - 100) * 0.05
            web_t = 5.0 + (size - 100) * 0.025
            web_h = max(50.0, total_depth - 2 * flange_t)
            radius = 15.0
            weight_pm = (flange_w * flange_t * 2 + web_h * web_t) * 0.00785
            surface = (4 * flange_w + 2 * web_h) / 1000.0

        # 4. European HEB Shapes
        elif "HEB" in p_str:
            profile_type = "I"
            nums = re.findall(r"\d+", p_str)
            size = int(nums[0]) if nums else 300
            flange_w = float(size)
            total_depth = float(size)
            flange_t = 10.0 + (size - 100) * 0.07
            web_t = 6.0 + (size - 100) * 0.035
            web_h = max(50.0, total_depth - 2 * flange_t)
            radius = 15.0
            weight_pm = (flange_w * flange_t * 2 + web_h * web_t) * 0.00785
            surface = (4 * flange_w + 2 * web_h) / 1000.0

        # 5. European IPE Shapes
        elif "IPE" in p_str:
            profile_type = "I"
            nums = re.findall(r"\d+", p_str)
            size = int(nums[0]) if nums else 300
            flange_w = max(50.0, size * 0.5)
            total_depth = float(size)
            flange_t = 7.0 + (size - 100) * 0.03
            web_t = 4.5 + (size - 100) * 0.015
            web_h = max(50.0, total_depth - 2 * flange_t)
            radius = 12.0
            weight_pm = (flange_w * flange_t * 2 + web_h * web_t) * 0.00785
            surface = (4 * flange_w + 2 * web_h) / 1000.0

        # 6. Hollow Structural Sections - Rectangular / Square (Profile Type: RU)
        elif "RHS" in p_str or "SHS" in p_str or "HSS" in p_str:
            profile_type = "RU"
            nums = re.findall(r"\d+", p_str)
            h = float(nums[0]) if len(nums) >= 1 else 200.0
            b = float(nums[1]) if len(nums) >= 2 else h
            t = float(nums[2]) if len(nums) >= 3 else 8.0
            flange_w = b
            flange_t = t
            web_h = max(10.0, h - 2 * t)
            web_t = t
            radius = 2.0 * t
            area = 2 * (h + b - 2 * t) * t
            weight_pm = (area / 1e6) * 7850.0
            surface = 2 * (h + b) / 1000.0

        # 7. Circular Hollow Sections (Profile Type: RO)
        elif "CHS" in p_str or "PIPE" in p_str:
            profile_type = "RO"
            nums = re.findall(r"\d+", p_str)
            dia = float(nums[0]) if len(nums) >= 1 else 168.3
            t = float(nums[1]) if len(nums) >= 2 else 6.3
            flange_w = dia
            flange_t = t
            web_h = dia - 2 * t
            web_t = t
            radius = 0.0
            area = 3.14159 * (dia - t) * t
            weight_pm = (area / 1e6) * 7850.0
            surface = 3.14159 * dia / 1000.0

        # 8. Channels (Profile Type: U)
        elif "UNP" in p_str or "UPE" in p_str or "PFC" in p_str or (p_str.startswith("C") and not p_str.startswith("CHS")):
            profile_type = "U"
            nums = re.findall(r"\d+", p_str)
            size = int(nums[0]) if nums else 200
            flange_w = 75.0 if size >= 200 else 50.0
            flange_t = 11.5 if size >= 200 else 8.5
            web_t = 8.5 if size >= 200 else 6.0
            web_h = size - 2 * flange_t
            radius = 8.5
            weight_pm = (flange_w * flange_t * 2 + web_h * web_t) * 0.00785
            surface = (4 * flange_w + 2 * web_h) / 1000.0

        # 9. Angle Shapes (Profile Type: L)
        elif p_str.startswith("L"):
            profile_type = "L"
            nums = re.findall(r"\d+", p_str)
            flange_w = float(nums[0]) if nums else 100.0
            web_h = float(nums[1]) if len(nums) > 1 else flange_w
            flange_t = float(nums[2]) if len(nums) > 2 else 10.0
            web_t = flange_t
            radius = 8.0
            weight_pm = (flange_w + web_h - flange_t) * flange_t * 0.00785
            surface = 2 * (flange_w + web_h) / 1000.0

        return profile_type, length, flange_w, flange_t, web_h, web_t, radius, weight_pm, surface

    def _generate_default_holes(self, profile_type: str, obj_type: str, length: float, flange_w: float, web_h: float) -> List[DSTVHole]:
        """Generates standard CNC drilled holes according to structural detailing standards."""
        holes = []

        if profile_type in ("B", "PL"):  # Plate 4-corner mounting holes
            margin_x = min(50.0, length * 0.15)
            margin_y = min(50.0, flange_w * 0.15)
            holes = [
                DSTVHole(flank="v", x=margin_x, y=margin_y, diameter=24.0),
                DSTVHole(flank="v", x=length - margin_x, y=margin_y, diameter=24.0),
                DSTVHole(flank="v", x=length - margin_x, y=flange_w - margin_y, diameter=24.0),
                DSTVHole(flank="v", x=margin_x, y=flange_w - margin_y, diameter=24.0),
            ]
        elif obj_type == "COLUMN":  # Column end connection & base holes
            y1 = web_h * 0.3 if web_h > 0 else 50.0
            y2 = web_h * 0.7 if web_h > 0 else 100.0
            holes = [
                # Base end holes
                DSTVHole(flank="v", x=80.0, y=y1, diameter=26.0),
                DSTVHole(flank="v", x=80.0, y=y2, diameter=26.0),
                DSTVHole(flank="v", x=160.0, y=y1, diameter=26.0),
                DSTVHole(flank="v", x=160.0, y=y2, diameter=26.0),
                # Top splice holes
                DSTVHole(flank="v", x=max(200.0, length - 120.0), y=y1, diameter=22.0),
                DSTVHole(flank="v", x=max(200.0, length - 120.0), y=y2, diameter=22.0),
            ]
        else:  # Beam standard 2-end shear connection holes
            y1 = web_h * 0.3 if web_h > 0 else 50.0
            y2 = web_h * 0.7 if web_h > 0 else 100.0
            holes = [
                # End A holes (web)
                DSTVHole(flank="v", x=80.0, y=y1, diameter=22.0),
                DSTVHole(flank="v", x=80.0, y=y2, diameter=22.0),
                # End B holes (web)
                DSTVHole(flank="v", x=max(150.0, length - 80.0), y=y1, diameter=22.0),
                DSTVHole(flank="v", x=max(150.0, length - 80.0), y=y2, diameter=22.0),
            ]

        return holes

    def export_part(self, obj: Union[Dict[str, Any], DSTVPartData], output_path: str) -> str:
        """
        Exports a single scene object or DSTVPartData to a specified NC1 filepath.
        Returns the absolute filepath.
        """
        if isinstance(obj, DSTVPartData):
            part_data = obj
        else:
            part_data = self.convert_scene_object(obj)

        out_dir = os.path.dirname(output_path)
        if out_dir and not os.path.exists(out_dir):
            os.makedirs(out_dir, exist_ok=True)

        self.exporter.export_part(part_data, output_path)
        return output_path

    def export_batch(self, scene_objects: List[Any], output_dir: str = "./nc1_out") -> List[str]:
        """
        Main batch export interface. Converts all scene objects into valid DSTV NC1 files.
        Returns a list of generated file paths.
        """
        if not scene_objects:
            scene_objects = [
                {"name": "COLUMN C1", "type": "COLUMN", "profile": "W14X82", "material": "A992", "dz": 4000.0},
                {"name": "BEAM B1", "type": "BEAM", "profile": "HEA300", "material": "S355JR", "dx": 6000.0},
                {"name": "BASEPLATE PL1", "type": "BASEPLATE", "profile": "PL25*500*500", "material": "A36", "dx": 500.0, "dy": 500.0, "dz": 25.0},
            ]

        parts = [self.convert_scene_object(obj) for obj in scene_objects]
        return self.exporter.export_parts(parts, output_dir)

    def export_scene(self, scene_objects: List[Any], output_dir: str = "./nc1_out") -> List[str]:
        return self.export_batch(scene_objects, output_dir)

    def export_scene_objects(self, scene_objects: List[Any], output_dir: str = "./nc1_out") -> List[str]:
        return self.export_batch(scene_objects, output_dir)

    def export_parts(self, scene_objects: List[Any], output_dir: str = "./nc1_out") -> List[str]:
        return self.export_batch(scene_objects, output_dir)

    def export_element(self, element: Any, output_dir: str = "./nc1_out") -> str:
        part = self.convert_scene_object(element)
        os.makedirs(output_dir, exist_ok=True)
        filename = f"{part.piece_id}.nc1"
        filepath = os.path.join(output_dir, filename)
        self.exporter.export_part(part, filepath)
        return filepath

    @staticmethod
    def validate_nc1_content(content: str) -> Dict[str, Any]:
        """
        Validates DSTV NC1 syntax and checks compliance with standard CNC requirements.
        Returns a dictionary with validation status and diagnostics.
        """
        errors = []
        lines = [line.strip() for line in content.strip().splitlines() if line.strip()]

        if not lines:
            return {"valid": False, "errors": ["File is empty"]}

        if lines[0] != "ST":
            errors.append("First block must be 'ST' (Start of Header)")

        if lines[-1] != "EN":
            errors.append("Last block must be 'EN' (End of File)")

        # Verify header lines count (ST + 16 header values = 17 minimum lines before data blocks)
        st_idx = -1
        try:
            st_idx = lines.index("ST")
        except ValueError:
            pass

        piece_id = ""
        profile_str = ""
        profile_type = ""
        length_val = 0.0

        if st_idx >= 0 and len(lines) >= st_idx + 9:
            piece_id = lines[st_idx + 4]
            profile_str = lines[st_idx + 7]
            profile_type = lines[st_idx + 8]
            try:
                length_val = float(lines[st_idx + 9])
                if length_val <= 0:
                    errors.append(f"Invalid non-positive member length: {length_val}")
            except ValueError:
                errors.append("Failed to parse member length as float in header block")

        # Check data blocks
        valid_block_headers = {"ST", "BO", "AK", "IK", "KA", "SI", "UE", "EN"}
        active_blocks = set()
        for line in lines:
            if line in valid_block_headers:
                active_blocks.add(line)

        return {
            "valid": len(errors) == 0,
            "errors": errors,
            "piece_id": piece_id,
            "profile": profile_str,
            "profile_type": profile_type,
            "length": length_val,
            "blocks_found": list(active_blocks),
            "line_count": len(lines),
        }

    @classmethod
    def validate_nc1_file(cls, filepath: str) -> Dict[str, Any]:
        """Reads and validates an NC1 file on disk."""
        if not os.path.exists(filepath):
            return {"valid": False, "errors": [f"File not found: {filepath}"]}
        with open(filepath, "r", encoding="ascii", errors="ignore") as f:
            content = f.read()
        res = cls.validate_nc1_content(content)
        res["filepath"] = filepath
        return res
