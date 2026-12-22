from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional

try:
    from export.ifc_importer import IfcImporter
except ImportError:
    IfcImporter = None
import os

@dataclass
class ReferenceModel:
    id: int
    name: str
    filepath: str
    opacity: float = 0.5
    visible: bool = True
    color_tint: str = "#06b6d4"
    include_in_clash: bool = True
    objects: List[Dict[str, Any]] = field(default_factory=list)

class ReferenceModelManager:
    def __init__(self):
        self._models: Dict[int, ReferenceModel] = {}
        self._next_id = 1

    @property
    def reference_models(self) -> List[ReferenceModel]:
        return list(self._models.values())

    def add_reference_model(self, model: ReferenceModel) -> ReferenceModel:
        model.id = self._next_id
        self._models[self._next_id] = model
        self._next_id += 1
        return model

    def load_reference_ifc(self, filepath: str, opacity: float = 0.5, color_tint: str = "#06b6d4", include_in_clash: bool = True) -> ReferenceModel:
        model_name = os.path.basename(filepath)
        objects = []
        
        if IfcImporter and os.path.exists(filepath):
            try:
                importer = IfcImporter()
                importer.open_file(filepath)
                imported = importer.import_all()
                for cat in ("beams", "columns", "plates"):
                    for item in imported.get(cat, []):
                        item['is_reference'] = True
                        item['read_only'] = True
                        objects.append(item)
            except Exception as ex:
                print(f"Notice loading reference IFC: {ex}")
            
        model = ReferenceModel(
            id=self._next_id,
            name=model_name,
            filepath=filepath,
            opacity=opacity,
            visible=True,
            color_tint=color_tint,
            include_in_clash=include_in_clash,
            objects=objects
        )
        
        self._models[self._next_id] = model
        self._next_id += 1
        return model

    def reload_reference_model(self, model_id: int) -> Optional[ReferenceModel]:
        if model_id in self._models:
            model = self._models[model_id]
            objects = []
            if IfcImporter and os.path.exists(model.filepath):
                try:
                    importer = IfcImporter()
                    importer.open_file(model.filepath)
                    imported = importer.import_all()
                    for cat in ("beams", "columns", "plates"):
                        for item in imported.get(cat, []):
                            item['is_reference'] = True
                            item['read_only'] = True
                            objects.append(item)
                except Exception as ex:
                    print(f"Notice reloading reference IFC: {ex}")
            if objects:
                model.objects = objects
            return model
        return None

    def remove_reference_model(self, model_id: int):
        if model_id in self._models:
            del self._models[model_id]

    def toggle_visibility(self, model_id: int):
        if model_id in self._models:
            self._models[model_id].visible = not self._models[model_id].visible

    def set_opacity(self, model_id: int, opacity: float):
        if model_id in self._models:
            self._models[model_id].opacity = max(0.0, min(1.0, opacity))

    def set_color_tint(self, model_id: int, color_tint: str):
        if model_id in self._models:
            self._models[model_id].color_tint = color_tint

    def set_include_in_clash(self, model_id: int, include: bool):
        if model_id in self._models:
            self._models[model_id].include_in_clash = include

    def get_active_reference_objects(self) -> List[Dict[str, Any]]:
        active_objects = []
        for model in self._models.values():
            if model.visible:
                for obj in model.objects:
                    obj_copy = obj.copy()
                    obj_copy['is_reference'] = True
                    obj_copy['opacity'] = model.opacity
                    obj_copy['color_tint'] = model.color_tint
                    obj_copy['include_in_clash'] = model.include_in_clash
                    active_objects.append(obj_copy)
        return active_objects

