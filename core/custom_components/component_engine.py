"""
core/custom_components/component_engine.py

Parametric Custom Component Modeling Engine, Tekla .uel Interchange & Component Catalog Manager.
Instantiates custom components on physical BIM elements, evaluates 3D geometric plane bindings,
generates plates, stiffeners, bolt groups, welds, and void cuts, and persists components to disk.
"""

from __future__ import annotations
import json
import math
import os
import uuid
from pathlib import Path
from typing import List, Dict, Tuple, Optional, Any, Union

from core.custom_components.component_schema import (
    ComponentType,
    VariableType,
    ReferencePlane,
    SubPartType,
    ComponentVariable,
    PlaneBinding,
    SubPartDefinition,
    CustomComponentDefinition,
    VariableEngine,
)
from core.profile_parser import parse_profile_dimensions


class CustomComponentEngine:
    """
    Parametric Modeling Engine for Tekla-style Custom Components.
    Evaluates variables and plane constraints to instantiate 3D connection geometry.
    """

    @classmethod
    def evaluate_variables(
        cls,
        component_def: CustomComponentDefinition,
        user_overrides: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Resolve all component variables into evaluated values."""
        return VariableEngine.solve_variables(component_def.variables, user_overrides)

    @classmethod
    def instantiate(
        cls,
        component_def: CustomComponentDefinition,
        input_elements: List[Dict[str, Any]],
        input_points: Optional[List[Tuple[float, float, float]]] = None,
        user_overrides: Optional[Dict[str, Any]] = None,
    ) -> List[Dict[str, Any]]:
        """
        Instantiate custom component geometry on input elements and points.
        Returns list of newly created 3D BIM objects (plates, stiffeners, bolts, welds, cuts).
        """
        resolved_vars = cls.evaluate_variables(component_def, user_overrides)
        created_objects: List[Dict[str, Any]] = []

        # 1. Parse primary input part geometry
        primary = input_elements[0] if input_elements else {}
        primary_id = str(primary.get("id", primary.get("guid", "primary_1")))
        p_sp = primary.get("start_point", (0.0, 0.0, 0.0))
        p_ep = primary.get("end_point", (0.0, 0.0, 4000.0 if "COLUMN" in str(primary.get("type", "")).upper() else 6000.0))
        p_prof = primary.get("profile", "HEA300")
        p_dims = parse_profile_dimensions(p_prof)

        p_d = float(p_dims.get("d", 300.0))
        p_bf = float(p_dims.get("bf", 200.0))
        p_tw = float(p_dims.get("tw", 8.0))
        p_tf = float(p_dims.get("tf", 12.0))

        # Secondary input part (if connection)
        secondary = input_elements[1] if len(input_elements) > 1 else {}
        s_id = str(secondary.get("id", secondary.get("guid", "sec_1")))
        s_sp = secondary.get("start_point", (0.0, 0.0, 4000.0))
        s_ep = secondary.get("end_point", (6000.0, 0.0, 4000.0))
        s_prof = secondary.get("profile", "IPE300")
        s_dims = parse_profile_dimensions(s_prof)

        # Connection work point (intersection or secondary start point or user input point)
        if input_points and len(input_points) > 0:
            work_pt = input_points[0]
        else:
            work_pt = s_sp if secondary else p_sp

        # 2. Iterate through defined sub-parts and generate physical entities
        for sp_def in component_def.subparts:
            # Resolve subpart dimensions from expressions
            sub_dims: Dict[str, float] = {}
            for d_name, d_expr in sp_def.dimensions.items():
                try:
                    val = VariableEngine.evaluate_expression(d_expr, resolved_vars)
                    sub_dims[d_name] = float(val)
                except Exception:
                    sub_dims[d_name] = 10.0

            # Resolve profile string
            prof_str = sp_def.profile_expression
            for var_name, var_val in resolved_vars.items():
                if var_name in prof_str:
                    prof_str = prof_str.replace(var_name, str(var_val))
            if not prof_str:
                thk = int(sub_dims.get("thickness", 10.0))
                wid = int(sub_dims.get("width", 200.0))
                prof_str = f"PL{thk}*{wid}"

            # Calculate base position from Plane Bindings
            base_x, base_y, base_z = work_pt
            for binding in sp_def.bindings:
                try:
                    offset = float(VariableEngine.evaluate_expression(binding.offset_expression, resolved_vars))
                except Exception:
                    offset = 0.0

                ref_part = binding.reference_part.upper()
                plane = binding.reference_plane

                if "PRIMARY" in ref_part:
                    if plane == ReferencePlane.TOP_FLANGE:
                        base_z = p_ep[2] + offset
                    elif plane == ReferencePlane.BOTTOM_FLANGE:
                        base_z = p_sp[2] + offset
                    elif plane == ReferencePlane.WEB_CENTER:
                        base_y = p_sp[1] + offset
                    elif plane == ReferencePlane.START_FACE:
                        base_x = p_sp[0] + offset
                    elif plane == ReferencePlane.END_FACE:
                        base_x = p_ep[0] + offset
                elif "SECONDARY" in ref_part:
                    if plane == ReferencePlane.START_FACE:
                        base_x = s_sp[0] + offset
                    elif plane == ReferencePlane.TOP_FLANGE:
                        base_z = s_sp[2] + (s_dims.get("d", 300.0) / 2.0) + offset
                    elif plane == ReferencePlane.BOTTOM_FLANGE:
                        base_z = s_sp[2] - (s_dims.get("d", 300.0) / 2.0) + offset

            # Generate object according to sub-part type
            obj_id = f"{primary_id}_{sp_def.subpart_id}_{uuid.uuid4().hex[:6]}"

            if sp_def.part_type in (SubPartType.PLATE, SubPartType.STIFFENER):
                thk = sub_dims.get("thickness", 12.0)
                wid = sub_dims.get("width", p_bf)
                leng = sub_dims.get("length", 300.0)

                # 4-corner contour polygon centered around (base_x, base_y, base_z)
                half_w = wid / 2.0
                half_l = leng / 2.0
                contour = [
                    (base_x - half_l, base_y - half_w, base_z),
                    (base_x + half_l, base_y - half_w, base_z),
                    (base_x + half_l, base_y + half_w, base_z),
                    (base_x - half_l, base_y + half_w, base_z),
                ]
                plate_obj = {
                    "id": obj_id,
                    "name": sp_def.name or sp_def.subpart_id,
                    "type": "PLATE",
                    "profile": prof_str,
                    "material": sp_def.material,
                    "thickness": thk,
                    "width": wid,
                    "length": leng,
                    "contour_points": contour,
                    "parent_id": primary_id,
                    "assembly_number": primary.get("assembly_number", "A-1"),
                    "part_mark": f"p_{sp_def.subpart_id[:3]}",
                }
                created_objects.append(plate_obj)

            elif sp_def.part_type == SubPartType.BEAM:
                leng = sub_dims.get("length", 1000.0)
                beam_obj = {
                    "id": obj_id,
                    "name": sp_def.name or sp_def.subpart_id,
                    "type": "BEAM",
                    "profile": prof_str,
                    "material": sp_def.material,
                    "start_point": (base_x, base_y, base_z),
                    "end_point": (base_x + leng, base_y, base_z),
                    "parent_id": primary_id,
                    "assembly_number": primary.get("assembly_number", "A-1"),
                }
                created_objects.append(beam_obj)

            elif sp_def.part_type == SubPartType.BOLT_GROUP:
                b_params = sp_def.bolt_params or {}
                bolt_dia = float(resolved_vars.get("bolt_size", b_params.get("diameter", 20.0)))
                num_rows = int(resolved_vars.get("num_rows", b_params.get("rows", 2)))
                num_cols = int(resolved_vars.get("num_cols", b_params.get("cols", 2)))
                pitch = float(resolved_vars.get("pitch", b_params.get("pitch", 80.0)))
                gauge = float(resolved_vars.get("gauge", b_params.get("gauge", 100.0)))

                bolt_coords = []
                for r in range(num_rows):
                    for c in range(num_cols):
                        bx = base_x + (c - (num_cols - 1) / 2.0) * pitch
                        by = base_y + (r - (num_rows - 1) / 2.0) * gauge
                        bolt_coords.append((bx, by, base_z))

                bolt_obj = {
                    "id": obj_id,
                    "name": sp_def.name or "Bolt Group",
                    "type": "BOLT_GROUP",
                    "standard": b_params.get("standard", "8.8X"),
                    "diameter": bolt_dia,
                    "bolt_count": len(bolt_coords),
                    "positions": bolt_coords,
                    "connected_parts": [primary_id, s_id] if secondary else [primary_id],
                }
                created_objects.append(bolt_obj)

            elif sp_def.part_type == SubPartType.WELD:
                w_params = sp_def.weld_params or {}
                w_size = float(resolved_vars.get("weld_size", w_params.get("size", 6.0)))
                w_leng = float(resolved_vars.get("weld_length", w_params.get("length", 200.0)))
                weld_obj = {
                    "id": obj_id,
                    "name": sp_def.name or "Shop Weld",
                    "type": "WELD",
                    "weld_type": w_params.get("type", "FILLET"),
                    "size": w_size,
                    "length": w_leng,
                    "position": (base_x, base_y, base_z),
                    "is_shop_weld": True,
                    "main_part_id": primary_id,
                    "secondary_part_id": s_id if secondary else "",
                }
                created_objects.append(weld_obj)

            elif sp_def.part_type == SubPartType.CUT_PLANE:
                cut_obj = {
                    "id": obj_id,
                    "name": sp_def.name or "Part Void Cut",
                    "type": "CUT_PLANE",
                    "origin": (base_x, base_y, base_z),
                    "normal": (1.0, 0.0, 0.0),
                    "target_part_id": s_id if secondary else primary_id,
                }
                created_objects.append(cut_obj)

        return created_objects

    # =========================================================================
    # TEKLA .UEL / .NEXTCOMP CATALOG EXPORT & IMPORT
    # =========================================================================
    @classmethod
    def export_uel(
        cls,
        component_def: CustomComponentDefinition,
        filepath: Optional[str] = None,
    ) -> str:
        """
        Serialize custom component to Tekla-compatible .uel / .nextcomp format.
        Produces structured JSON with Tekla UEL schema envelope.
        """
        payload = {
            "format": "TEKLA_CUSTOM_COMPONENT_UEL",
            "version": "2026.1",
            "schema_version": "1.0",
            "component": component_def.to_dict(),
        }
        content = json.dumps(payload, indent=2)
        if filepath:
            Path(filepath).parent.mkdir(parents=True, exist_ok=True)
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(content)
        return content

    @classmethod
    def import_uel(cls, filepath_or_content: Union[str, Path]) -> CustomComponentDefinition:
        """Parse .uel / .nextcomp file or JSON content string into CustomComponentDefinition."""
        path = Path(filepath_or_content)
        if path.is_file():
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
        else:
            data = json.loads(str(filepath_or_content))

        if "component" in data:
            c_data = data["component"]
        else:
            c_data = data
        return CustomComponentDefinition.from_dict(c_data)


class CustomComponentCatalogManager:
    """
    Registry and Storage Manager for Custom Components.
    Discovers, loads, saves, and supplies built-in production templates.
    """

    def __init__(self, catalog_dir: Optional[Path] = None):
        if catalog_dir:
            self.catalog_dir = Path(catalog_dir)
        else:
            # Default to local application custom components folder
            self.catalog_dir = Path("custom_components")
        self.catalog_dir.mkdir(parents=True, exist_ok=True)
        self._components: Dict[str, CustomComponentDefinition] = {}
        self._load_builtins()
        self.reload_from_disk()

    def _load_builtins(self) -> None:
        """Preload standard production custom component templates."""
        # 1. Custom Extended Moment Haunch
        haunch = CustomComponentDefinition(
            component_id="tpl_moment_haunch_1",
            name="Custom Parametric Haunch Splice",
            component_type=ComponentType.CONNECTION,
            description="Tapered moment haunch bracket with bottom flange plate and shear stiffeners.",
            author="NexTructures Core",
            version="1.0",
            inputs=["Primary Column", "Secondary Beam"],
        )
        haunch.add_variable(ComponentVariable("haunch_length", VariableType.DISTANCE, 600.0, label="Haunch Length"))
        haunch.add_variable(ComponentVariable("haunch_depth", VariableType.DISTANCE, 250.0, label="Haunch Apex Depth"))
        haunch.add_variable(ComponentVariable("flange_thk", VariableType.DISTANCE, 15.0, label="Haunch Flange Thickness"))
        haunch.add_variable(ComponentVariable("web_thk", VariableType.DISTANCE, 10.0, label="Haunch Web Thickness"))
        haunch.add_variable(ComponentVariable("bolt_size", VariableType.BOLT_SIZE, 24.0, label="Bolt Diameter"))

        haunch.add_subpart(SubPartDefinition(
            subpart_id="haunch_flange",
            part_type=SubPartType.PLATE,
            name="Haunch Bottom Flange Plate",
            dimensions={"thickness": "flange_thk", "width": "200", "length": "haunch_length"},
            bindings=[PlaneBinding("SECONDARY", ReferencePlane.BOTTOM_FLANGE, "-haunch_depth")],
        ))
        haunch.add_subpart(SubPartDefinition(
            subpart_id="haunch_web",
            part_type=SubPartType.STIFFENER,
            name="Haunch Web Triangular Gusset",
            dimensions={"thickness": "web_thk", "width": "haunch_depth", "length": "haunch_length"},
            bindings=[PlaneBinding("SECONDARY", ReferencePlane.WEB_CENTER, "0.0")],
        ))
        haunch.add_subpart(SubPartDefinition(
            subpart_id="haunch_bolts",
            part_type=SubPartType.BOLT_GROUP,
            name="Flange Splice Bolts",
            bolt_params={"diameter": 24.0, "rows": 4, "cols": 2, "pitch": 90.0, "gauge": 100.0},
            bindings=[PlaneBinding("SECONDARY", ReferencePlane.BOTTOM_FLANGE, "0.0")],
        ))
        self.register(haunch)

        # 2. Four-Bolt Anchor Baseplate
        baseplate = CustomComponentDefinition(
            component_id="tpl_anchor_baseplate_2",
            name="Custom Four-Bolt Anchor Baseplate",
            component_type=ComponentType.DETAIL,
            description="Square column baseplate with four corner foundation anchor rods.",
            author="NexTructures Core",
            version="1.0",
            inputs=["Column", "Foundation Point"],
        )
        baseplate.add_variable(ComponentVariable("plate_thk", VariableType.DISTANCE, 25.0, label="Baseplate Thickness"))
        baseplate.add_variable(ComponentVariable("plate_width", VariableType.DISTANCE, 400.0, label="Baseplate Width"))
        baseplate.add_variable(ComponentVariable("anchor_dia", VariableType.BOLT_SIZE, 24.0, label="Anchor Rod Diameter"))
        baseplate.add_variable(ComponentVariable("bolt_dist", VariableType.DISTANCE, 280.0, label="Anchor Pitch & Gauge"))

        baseplate.add_subpart(SubPartDefinition(
            subpart_id="base_plate",
            part_type=SubPartType.PLATE,
            name="Base Plate",
            dimensions={"thickness": "plate_thk", "width": "plate_width", "length": "plate_width"},
            bindings=[PlaneBinding("PRIMARY", ReferencePlane.BOTTOM_FLANGE, "0.0")],
        ))
        baseplate.add_subpart(SubPartDefinition(
            subpart_id="anchors",
            part_type=SubPartType.BOLT_GROUP,
            name="Anchor Bolts",
            bolt_params={"diameter": 24.0, "rows": 2, "cols": 2, "pitch": 280.0, "gauge": 280.0},
            bindings=[PlaneBinding("PRIMARY", ReferencePlane.BOTTOM_FLANGE, "-plate_thk")],
        ))
        self.register(baseplate)

        # 3. Slotted Extended Shear Tab
        sheartab = CustomComponentDefinition(
            component_id="tpl_extended_sheartab_3",
            name="Custom Slotted Shear Tab Connection",
            component_type=ComponentType.CONNECTION,
            description="Single shear tab welded to column flange with vertical slotted bolt holes.",
            author="NexTructures Core",
            version="1.0",
            inputs=["Primary Column", "Secondary Beam"],
        )
        sheartab.add_variable(ComponentVariable("tab_thk", VariableType.DISTANCE, 10.0, label="Shear Tab Thickness"))
        sheartab.add_variable(ComponentVariable("tab_width", VariableType.DISTANCE, 120.0, label="Tab Width"))
        sheartab.add_variable(ComponentVariable("tab_depth", VariableType.DISTANCE, 240.0, label="Tab Depth"))
        sheartab.add_variable(ComponentVariable("num_bolts", VariableType.INTEGER, 3, label="Bolt Rows"))

        sheartab.add_subpart(SubPartDefinition(
            subpart_id="shear_tab_plate",
            part_type=SubPartType.PLATE,
            name="Shear Tab",
            dimensions={"thickness": "tab_thk", "width": "tab_width", "length": "tab_depth"},
            bindings=[PlaneBinding("SECONDARY", ReferencePlane.WEB_CENTER, "0.0")],
        ))
        sheartab.add_subpart(SubPartDefinition(
            subpart_id="tab_bolts",
            part_type=SubPartType.BOLT_GROUP,
            name="Web Bolts",
            bolt_params={"diameter": 20.0, "rows": 3, "cols": 1, "pitch": 75.0, "gauge": 0.0},
            bindings=[PlaneBinding("SECONDARY", ReferencePlane.WEB_CENTER, "0.0")],
        ))
        self.register(sheartab)

    def register(self, comp: CustomComponentDefinition) -> None:
        self._components[comp.component_id] = comp

    def get(self, comp_id: str) -> Optional[CustomComponentDefinition]:
        return self._components.get(comp_id)

    def list_all(self) -> List[CustomComponentDefinition]:
        return list(self._components.values())

    def save_to_disk(self, comp: CustomComponentDefinition) -> Path:
        """Save custom component to .uel / .nextcomp file in catalog directory."""
        filename = f"{comp.name.lower().replace(' ', '_')}.uel"
        path = self.catalog_dir / filename
        CustomComponentEngine.export_uel(comp, str(path))
        self.register(comp)
        return path

    def reload_from_disk(self) -> int:
        """Scan catalog directory for .uel and .nextcomp files and load them."""
        loaded = 0
        if not self.catalog_dir.exists():
            return loaded

        for p in self.catalog_dir.glob("*.uel"):
            try:
                comp = CustomComponentEngine.import_uel(p)
                self.register(comp)
                loaded += 1
            except Exception:
                pass
        for p in self.catalog_dir.glob("*.nextcomp"):
            try:
                comp = CustomComponentEngine.import_uel(p)
                self.register(comp)
                loaded += 1
            except Exception:
                pass
        return loaded
