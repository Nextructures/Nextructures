"""core/precast_connection_engine.py
Precast concrete connections and corbel macros mirroring Tekla Structures 2022.
Implements Precast Wall-to-Wall Joint and Column Concrete Corbel Macro (Macro 14).
Strictly adheres to Zero-Emoji Policy.
"""

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional, Tuple
import math

@dataclass
class PrecastWallJointParams:
    """Parameters for vertical and horizontal precast wall panel joints."""
    joint_type: str = "vertical"  # "vertical" or "horizontal"
    joint_width: float = 20.0     # mm
    dowel_diameter: float = 16.0  # mm
    dowel_spacing: float = 400.0  # mm
    dowel_embed_length: float = 250.0  # mm
    has_grout_tubes: bool = True
    grout_tube_dia: float = 50.0  # mm
    has_loop_wire_boxes: bool = True
    loop_box_spacing: float = 600.0  # mm
    sealant_depth: float = 15.0   # mm
    grout_material: str = "NON_SHRINK_GROUT"

@dataclass
class ConcreteCorbelParams:
    """Parameters for Concrete Corbel Macro (Macro 14)."""
    corbel_width: float = 300.0        # mm (width along column face)
    cantilever_length: float = 350.0   # mm (projection from column face)
    depth_at_column: float = 500.0     # mm (h1)
    depth_at_end: float = 300.0        # mm (h2)
    chamfer_top: float = 15.0          # mm
    has_bearing_pad: bool = True
    pad_length: float = 200.0          # mm
    pad_width: float = 250.0           # mm
    pad_thickness: float = 20.0        # mm (neoprene / elastomeric)
    pad_edge_distance: float = 50.0    # mm from outer edge
    has_anchor_dowels: bool = True
    dowel_dia: float = 20.0            # mm
    dowel_count: int = 2
    dowel_embed: float = 150.0         # mm into corbel
    reinforcement_main_dia: float = 16.0 # mm
    reinforcement_ties_dia: float = 10.0  # mm
    tie_count: int = 3
    concrete_grade: str = "C35/45"

class PrecastConnectionEngine:
    """Regenerates precast joints and corbels with parametric geometry."""

    def __init__(self):
        self._cache: Dict[str, Any] = {}

    def generate_wall_joint(
        self,
        wall1_bounds: Tuple[float, float, float, float, float, float],
        wall2_bounds: Tuple[float, float, float, float, float, float],
        params: Optional[PrecastWallJointParams] = None
    ) -> Dict[str, Any]:
        """Calculates joint geometry, dowel bars, and grout infill between two precast wall panels.
        Bounds format: (min_x, min_y, min_z, max_x, max_y, max_z)
        """
        p = params or PrecastWallJointParams()
        
        # Determine joint centerline and length
        if p.joint_type == "vertical":
            # Joint along Z axis, gap along X or Y
            joint_x = (wall1_bounds[3] + wall2_bounds[0]) / 2.0
            joint_y = (wall1_bounds[1] + wall1_bounds[4]) / 2.0
            min_z = max(wall1_bounds[2], wall2_bounds[2])
            max_z = min(wall1_bounds[5], wall2_bounds[5])
            joint_len = max_z - min_z
            
            # Grout solid volume
            thick = min(wall1_bounds[4] - wall1_bounds[1], wall2_bounds[4] - wall2_bounds[1])
            grout_vol = p.joint_width * thick * joint_len
            
            # Dowel positions along height
            dowels = []
            num_dowels = max(1, int(joint_len / p.dowel_spacing))
            z_step = joint_len / (num_dowels + 1)
            for i in range(1, num_dowels + 1):
                z_pos = min_z + i * z_step
                dowels.append({
                    "start": (joint_x - p.dowel_embed_length, joint_y, z_pos),
                    "end": (joint_x + p.dowel_embed_length, joint_y, z_pos),
                    "diameter": p.dowel_diameter,
                    "length": p.dowel_embed_length * 2.0,
                })
                
            # Wire loop boxes
            loop_boxes = []
            if p.has_loop_wire_boxes:
                num_boxes = max(1, int(joint_len / p.loop_box_spacing))
                box_step = joint_len / (num_boxes + 1)
                for i in range(1, num_boxes + 1):
                    z_pos = min_z + i * box_step
                    loop_boxes.append({
                        "center": (joint_x, joint_y, z_pos),
                        "size": (p.joint_width, 100.0, 150.0),
                    })
                    
            return {
                "type": "PRECAST_WALL_JOINT",
                "orientation": "VERTICAL",
                "centerline": (joint_x, joint_y, (min_z + max_z) / 2.0),
                "joint_width": p.joint_width,
                "length": joint_len,
                "grout_volume_m3": grout_vol / 1e9,
                "dowels": dowels,
                "loop_boxes": loop_boxes,
                "sealant_strip": {
                    "depth": p.sealant_depth,
                    "length": joint_len,
                }
            }
        else:
            # Horizontal joint between stacked panels
            joint_z = (wall1_bounds[5] + wall2_bounds[2]) / 2.0
            joint_x = (wall1_bounds[0] + wall1_bounds[3]) / 2.0
            joint_len = wall1_bounds[3] - wall1_bounds[0]
            thick = wall1_bounds[4] - wall1_bounds[1]
            grout_vol = p.joint_width * thick * joint_len
            
            dowels = []
            num_dowels = max(1, int(joint_len / p.dowel_spacing))
            x_step = joint_len / (num_dowels + 1)
            for i in range(1, num_dowels + 1):
                x_pos = wall1_bounds[0] + i * x_step
                dowels.append({
                    "start": (x_pos, wall1_bounds[1] + thick / 2.0, joint_z - p.dowel_embed_length),
                    "end": (x_pos, wall1_bounds[1] + thick / 2.0, joint_z + p.dowel_embed_length),
                    "diameter": p.dowel_diameter,
                    "length": p.dowel_embed_length * 2.0,
                })
                
            return {
                "type": "PRECAST_WALL_JOINT",
                "orientation": "HORIZONTAL",
                "centerline": (joint_x, wall1_bounds[1] + thick / 2.0, joint_z),
                "joint_width": p.joint_width,
                "length": joint_len,
                "grout_volume_m3": grout_vol / 1e9,
                "dowels": dowels,
                "shims": [
                    {"x": wall1_bounds[0] + 150.0, "thickness": p.joint_width},
                    {"x": wall1_bounds[3] - 150.0, "thickness": p.joint_width},
                ]
            }

    def generate_corbel(
        self,
        column_pos: Tuple[float, float, float],
        column_size: Tuple[float, float],
        corbel_elevation: float,
        face_direction: Tuple[float, float] = (1.0, 0.0),
        params: Optional[ConcreteCorbelParams] = None
    ) -> Dict[str, Any]:
        """Generates Concrete Corbel (Macro 14) solid profile, bearing pad, dowels and stirrups."""
        p = params or ConcreteCorbelParams()
        col_x, col_y, col_base_z = column_pos
        col_w, col_d = column_size
        dir_x, dir_y = face_direction
        mag = math.sqrt(dir_x * dir_x + dir_y * dir_y) or 1.0
        norm_dir = (dir_x / mag, dir_y / mag)
        
        # Corbel origin at column face
        if abs(norm_dir[0]) > abs(norm_dir[1]):
            # Project along X
            sign = 1.0 if norm_dir[0] > 0 else -1.0
            face_x = col_x + sign * (col_w / 2.0)
            face_y = col_y
            outer_x = face_x + sign * p.cantilever_length
            outer_y = face_y
        else:
            sign = 1.0 if norm_dir[1] > 0 else -1.0
            face_x = col_x
            face_y = col_y + sign * (col_d / 2.0)
            outer_x = face_x
            outer_y = face_y + sign * p.cantilever_length
            
        top_z = corbel_elevation
        bot_col_z = top_z - p.depth_at_column
        bot_end_z = top_z - p.depth_at_end
        
        # Calculate corbel volume (trapezoidal prism)
        area_profile = ((p.depth_at_column + p.depth_at_end) / 2.0) * p.cantilever_length
        corbel_vol_mm3 = area_profile * p.corbel_width
        
        # Neoprene bearing pad placement
        bearing_pad = None
        if p.has_bearing_pad:
            pad_center_dist = p.pad_edge_distance + p.pad_length / 2.0
            if abs(norm_dir[0]) > abs(norm_dir[1]):
                pad_center_x = outer_x - sign * pad_center_dist
                pad_center_y = face_y
            else:
                pad_center_x = face_x
                pad_center_y = outer_y - sign * pad_center_dist
            bearing_pad = {
                "center": (pad_center_x, pad_center_y, top_z + p.pad_thickness / 2.0),
                "length": p.pad_length,
                "width": p.pad_width,
                "thickness": p.pad_thickness,
                "material": "NEOPRENE_SHORE_A_60",
            }
            
        # Anchor dowels
        dowels = []
        if p.has_anchor_dowels:
            for i in range(p.dowel_count):
                offset_y = (i - (p.dowel_count - 1) / 2.0) * (p.pad_width * 0.5)
                if abs(norm_dir[0]) > abs(norm_dir[1]):
                    dx = outer_x - sign * (p.pad_edge_distance + p.pad_length / 2.0)
                    dy = face_y + offset_y
                else:
                    dx = face_x + offset_y
                    dy = outer_y - sign * (p.pad_edge_distance + p.pad_length / 2.0)
                dowels.append({
                    "position": (dx, dy, top_z),
                    "diameter": p.dowel_dia,
                    "embed_depth": p.dowel_embed,
                    "projection": 100.0,
                })
                
        # Main tie reinforcement loops and closed stirrups
        stirrups = []
        z_span = p.depth_at_end * 0.7
        step_z = z_span / max(1, p.tie_count)
        for i in range(p.tie_count):
            sz = top_z - 40.0 - i * step_z
            stirrups.append({
                "z_elevation": sz,
                "diameter": p.reinforcement_ties_dia,
                "shape": "CLOSED_TIE",
                "width": p.corbel_width - 60.0,
                "length": p.cantilever_length - 60.0,
            })
            
        return {
            "component_id": 14,
            "component_name": "Concrete Corbel (14)",
            "face_point": (face_x, face_y, top_z),
            "outer_point": (outer_x, outer_y, top_z),
            "cantilever_length": p.cantilever_length,
            "width": p.corbel_width,
            "depth_column": p.depth_at_column,
            "depth_end": p.depth_at_end,
            "volume_m3": corbel_vol_mm3 / 1e9,
            "concrete_weight_kg": (corbel_vol_mm3 / 1e9) * 2450.0,
            "bearing_pad": bearing_pad,
            "anchor_dowels": dowels,
            "stirrups": stirrups,
            "main_bars": [
                {
                    "diameter": p.reinforcement_main_dia,
                    "shape": "TENSION_LOOP_HOOK",
                    "count": 4,
                }
            ],
        }

precast_connection_engine = PrecastConnectionEngine()
