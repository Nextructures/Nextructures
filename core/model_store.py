"""
Unified model persistence engine for NexTructures.
Provides saving/loading of scene objects in IFC4 format (primary) and JSON format (secondary, autosave).
"""

import json
import os
from typing import List, Dict, Any

try:
    import ifcopenshell
except ImportError:
    ifcopenshell = None

from PySide6.QtGui import QColor
from export.ifc_exporter import IfcExporter
from export.ifc_importer import IfcImporter
from core.profiles import ProfileCatalog

class ModelStore:
    """Unified model persistence engine."""
    
    def __init__(self):
        self.profile_catalog = ProfileCatalog()
        # Ensure autosave directory exists
        self.autosave_dir = os.path.expanduser("~/.nextructures/autosave/")
        os.makedirs(self.autosave_dir, exist_ok=True)
    
    def save_ifc(self, scene_objects: List[Dict], filepath: str, project_name: str = "NexTructures Model") -> str:
        """Save model as IFC4 file (Tekla-compatible)."""
        if ifcopenshell is None:
            print("Warning: ifcopenshell is not installed. IFC saving may not work.")
            
        exporter = IfcExporter()
        exporter.create_new_file(project_name=project_name)
        
        for obj in scene_objects:
            obj_type = obj.get("type", "")
            
            # Get bounding box info
            cx = obj.get("cx", 0.0)
            cy = obj.get("cy", 0.0)
            cz = obj.get("cz", 0.0)
            dx = obj.get("dx", 0.0)
            dy = obj.get("dy", 0.0)
            dz = obj.get("dz", 0.0)
            
            # Common IFC fields
            ifc_data = {
                "name": obj.get("name", ""),
                "profile": obj.get("profile", ""),
                "material": obj.get("material", ""),
                "class": obj.get("class", "1"),
            }
            if "part_mark" in obj:
                ifc_data["part_mark"] = obj["part_mark"]
                
            # Profile dims lookup
            prof = self.profile_catalog.get_profile(ifc_data["profile"])
            if prof and hasattr(prof, 'dimensions'):
                ifc_data["profile_d"] = prof.dimensions.d
                ifc_data["profile_bf"] = prof.dimensions.bf
                ifc_data["profile_tf"] = prof.dimensions.tf
                ifc_data["profile_tw"] = prof.dimensions.tw
            else:
                ifc_data["profile_d"] = 200.0
                ifc_data["profile_bf"] = 200.0
                ifc_data["profile_tf"] = 10.0
                ifc_data["profile_tw"] = 10.0
            
            if obj_type == "COLUMN":
                ifc_data["start_point"] = (cx, cy, cz - dz / 2)
                ifc_data["end_point"] = (cx, cy, cz + dz / 2)
                exporter.export_column(ifc_data)
            elif obj_type == "BEAM":
                ifc_data["start_point"] = (cx - dx / 2, cy, cz)
                ifc_data["end_point"] = (cx + dx / 2, cy, cz)
                exporter.export_beam(ifc_data)
            elif obj_type in ("PLATE", "BASEPLATE"):
                # contour_points from cx/cy/cz and dx/dy, thickness = dz
                ifc_data["contour_points"] = [
                    (cx - dx/2, cy - dy/2, cz),
                    (cx + dx/2, cy - dy/2, cz),
                    (cx + dx/2, cy + dy/2, cz),
                    (cx - dx/2, cy + dy/2, cz)
                ]
                ifc_data["thickness"] = dz
                exporter.export_plate(ifc_data)
                
        # Write to file
        exporter.file.write(filepath)
        return filepath
        
    def load_ifc(self, filepath: str) -> List[Dict[str, Any]]:
        """Load IFC4 file and return scene objects list."""
        if ifcopenshell is None:
            print("Warning: ifcopenshell is not installed. IFC loading may fail.")
            
        importer = IfcImporter()
        importer.open_file(filepath)
        
        data = importer.import_all()
        scene_objects = []
        next_id = 1
        
        # Helper to process elements
        def process_elements(elements, default_type):
            nonlocal next_id
            for el in elements:
                el_type = el.get("element_type", default_type)
                name = el.get("name", "")
                profile = el.get("profile", "")
                material = el.get("material", "")
                placement = el.get("placement", {})
                loc = placement.get("location", (0.0, 0.0, 0.0))
                
                # Try to extract class from properties
                cls_str = "1"
                props = el.get("properties", {})
                if "Pset_BeamCommon" in props:
                    cls_str = props["Pset_BeamCommon"].get("Reference", "1")
                
                # Get profile dims
                prof = self.profile_catalog.get_profile(profile)
                dx, dy, dz = 200.0, 200.0, 1000.0
                if prof and hasattr(prof, 'dimensions'):
                    dx = prof.dimensions.bf
                    dy = prof.dimensions.d
                
                # Calculate bounding box dimensions based on type
                if el_type == "COLUMN":
                    cx, cy = loc[0], loc[1]
                    dz = 4000.0 # Default fallback since we only have start location from importer currently
                    cz = loc[2] + dz/2
                elif el_type == "BEAM":
                    cy, cz = loc[1], loc[2]
                    dx = 4000.0
                    cx = loc[0] + dx/2
                else: # PLATE
                    cx, cy, cz = loc[0], loc[1], loc[2]
                    
                obj = {
                    "id": next_id,
                    "name": name,
                    "type": el_type,
                    "profile": profile,
                    "material": material,
                    "class": cls_str,
                    "cx": cx,
                    "cy": cy,
                    "cz": cz,
                    "dx": dx,
                    "dy": dy,
                    "dz": dz,
                    "fill": QColor("#0284c7") if el_type in ("BEAM", "COLUMN") else QColor("#94a3b8"),
                    "border": QColor("#0369a1") if el_type in ("BEAM", "COLUMN") else QColor("#64748b")
                }
                
                # Retain original GUID if available
                if "guid" in el:
                    obj["guid"] = el["guid"]
                if "part_mark" in el:
                    obj["part_mark"] = el["part_mark"]
                    
                scene_objects.append(obj)
                next_id += 1
                
        process_elements(data.get("beams", []), "BEAM")
        process_elements(data.get("columns", []), "COLUMN")
        process_elements(data.get("plates", []), "PLATE")
        
        return scene_objects

    def save_json(self, scene_objects: List[Dict], filepath: str) -> str:
        """Quick JSON save for auto-save/crash recovery."""
        serializable_objs = []
        for obj in scene_objects:
            s_obj = obj.copy()
            # Convert QColor to hex
            if "fill" in s_obj and isinstance(s_obj["fill"], QColor):
                s_obj["fill"] = s_obj["fill"].name()
            if "border" in s_obj and isinstance(s_obj["border"], QColor):
                s_obj["border"] = s_obj["border"].name()
            serializable_objs.append(s_obj)
            
        with open(filepath, 'w') as f:
            json.dump(serializable_objs, f, indent=4)
            
        return filepath
        
    def load_json(self, filepath: str) -> List[Dict[str, Any]]:
        """Load from NexTructures JSON format."""
        with open(filepath, 'r') as f:
            objects = json.load(f)
            
        for obj in objects:
            # Convert hex to QColor
            if "fill" in obj and isinstance(obj["fill"], str):
                obj["fill"] = QColor(obj["fill"])
            if "border" in obj and isinstance(obj["border"], str):
                obj["border"] = QColor(obj["border"])
                
        return objects
        
    def autosave(self, scene_objects: List[Dict]) -> None:
        """Auto-save to default location."""
        filepath = os.path.join(self.autosave_dir, "autosave.json")
        self.save_json(scene_objects, filepath)
