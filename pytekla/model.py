"""
pytekla.model

Primary Model access and transaction manager mirroring Tekla.Structures.Model.Model.
Supports context manager transactions, headless simulation mode, and Grasshopper / automation workflows.
Strict zero-emoji compliance.
"""

from __future__ import annotations
from typing import List, Optional, Any, Dict, Iterator
from openapi.tekla_openapi_client import TeklaOpenApiClient
from .geometry import Point, Vector, CoordinateSystem
from .model_objects import (
    ModelObject, Identifier, Part, Beam, Column, PolyBeam,
    ContourPlate, BoltArray, Weld, Assembly, CutPlane, Fitting
)


class ModelInfo:
    """Model metadata mirroring Tekla.Structures.Model.ModelInfo."""

    def __init__(self, data: Optional[Dict[str, Any]] = None) -> None:
        d = data or {}
        self.ModelPath = d.get("ModelPath", "C:/OpenBIM/Models/ProjectModel")
        self.ModelName = d.get("ModelName", "Tekla Structures 2022 Model")
        self.CurrentPhase = int(d.get("CurrentPhase", 1))
        self.SingleUserMode = bool(d.get("SingleUserMode", True))

    def __repr__(self) -> str:
        return f"ModelInfo(Name='{self.ModelName}', Path='{self.ModelPath}')"


class ProjectInfo:
    """Project metadata mirroring Tekla.Structures.Model.ProjectInfo."""

    def __init__(self, data: Optional[Dict[str, Any]] = None) -> None:
        d = data or {}
        self.ProjectNumber = d.get("ProjectNumber", "PRJ-2022-001")
        self.ProjectName = d.get("ProjectName", "OpenBIM Parity Project")
        self.Designer = d.get("Designer", "Structural Engineer")
        self.Builder = d.get("Builder", "General Contractor")

    def __repr__(self) -> str:
        return f"ProjectInfo(Name='{self.ProjectName}', Number='{self.ProjectNumber}')"


class WorkPlaneHandler:
    """Work plane transformation manager mirroring Tekla.Structures.Model.WorkPlaneHandler."""

    def __init__(self) -> None:
        self._current_plane = CoordinateSystem()

    def GetCurrentTransformationPlane(self) -> CoordinateSystem:
        return self._current_plane

    def SetCurrentTransformationPlane(self, plane: CoordinateSystem) -> bool:
        self._current_plane = plane
        return True


class ModelObjectEnumerator:
    """Enumerator over model objects with Tekla IEnumerator semantics."""

    def __init__(self, items: List[ModelObject]) -> None:
        self._items = items
        self._index = -1

    def MoveNext(self) -> bool:
        self._index += 1
        return self._index < len(self._items)

    def Reset(self) -> None:
        self._index = -1

    @property
    def Current(self) -> Optional[ModelObject]:
        if 0 <= self._index < len(self._items):
            return self._items[self._index]
        return None

    def GetSize(self) -> int:
        return len(self._items)

    def __iter__(self) -> Iterator[ModelObject]:
        return iter(self._items)

    def __len__(self) -> int:
        return len(self._items)


class ModelObjectSelector:
    """Object query selector mirroring Tekla.Structures.Model.ModelObjectSelector."""

    def __init__(self, model: Model) -> None:
        self._model = model

    def GetAllObjects(self) -> ModelObjectEnumerator:
        if self._model.GetConnectionStatus():
            raw_objs = self._model.client.get_model_objects()
            objs = [self._model._wrap_raw_object(o) for o in raw_objs]
        else:
            objs = list(self._model._headless_db.values())
        return ModelObjectEnumerator(objs)

    def GetObjectsByType(self, type_name: str) -> ModelObjectEnumerator:
        type_str = str(type_name).upper()
        if self._model.GetConnectionStatus():
            raw_objs = self._model.client.get_model_objects(obj_type=type_name)
            objs = [self._model._wrap_raw_object(o) for o in raw_objs]
        else:
            objs = [
                o for o in self._model._headless_db.values()
                if type_str in o.__class__.__name__.upper()
            ]
        return ModelObjectEnumerator(objs)


class Model:
    """Primary connection point to Tekla Structures / OpenBIM model."""

    _active_instance: Optional[Model] = None

    def __init__(
        self,
        port: int = 55666,
        pipe_name: str = "TeklaStructures_OpenAPI",
        auto_connect: bool = True
    ) -> None:
        self.port = port
        self.pipe_name = pipe_name
        self.client = TeklaOpenApiClient(port=port, pipe_name=pipe_name)
        self._work_plane_handler = WorkPlaneHandler()
        self._headless_db: Dict[int, ModelObject] = {}
        self._next_id = 1000
        self._assemblies: List[Assembly] = []
        Model._active_instance = self

    @classmethod
    def GetActiveModel(cls) -> Model:
        if cls._active_instance is None:
            cls._active_instance = Model()
        return cls._active_instance

    def GetConnectionStatus(self) -> bool:
        return self.client.get_connection_status()

    def GetInfo(self) -> ModelInfo:
        if self.GetConnectionStatus():
            return ModelInfo(self.client.get_info())
        return ModelInfo()

    def GetModelInfo(self) -> ModelInfo:
        """Official Tekla Structures Open API alias."""
        return self.GetInfo()

    def GetProjectInfo(self) -> ProjectInfo:
        if self.GetConnectionStatus():
            return ProjectInfo(self.client.get_project_info())
        return ProjectInfo()

    def GetWorkPlaneHandler(self) -> WorkPlaneHandler:
        return self._work_plane_handler

    def GetModelObjectSelector(self) -> ModelObjectSelector:
        return ModelObjectSelector(self)

    def CommitChanges(self, comment: str = "Open API Commit") -> bool:
        if self.GetConnectionStatus():
            return self.client.commit_changes(comment)
        return True

    def InsertModelObject(self, obj: ModelObject) -> bool:
        if not hasattr(obj, "to_dict"):
            return False

        if self.GetConnectionStatus():
            res = self.client.insert_object(obj.to_dict())
            if res and "id" in res:
                obj.Identifier = Identifier(res["id"])
                obj.Guid = res.get("guid", f"GUID-{res['id']}")
                obj.model = self
                return True
            return False
        else:
            # Headless in-memory simulation mode
            self._next_id += 1
            obj.Identifier = Identifier(self._next_id)
            obj.Guid = f"GUID-{self._next_id}"
            obj.model = self
            self._headless_db[obj.Identifier.ID] = obj
            if isinstance(obj, Assembly):
                self._assemblies.append(obj)
            return True

    def ModifyModelObject(self, obj: ModelObject) -> bool:
        if not hasattr(obj, "to_dict") or obj.Identifier.ID == 0:
            return False

        if self.GetConnectionStatus():
            return self.client.modify_object(obj.to_dict())
        else:
            self._headless_db[obj.Identifier.ID] = obj
            return True

    def DeleteModelObject(self, obj: ModelObject) -> bool:
        if obj.Identifier.ID == 0:
            return False

        if self.GetConnectionStatus():
            ok = self.client.delete_object(obj.Identifier.ID)
            if ok:
                obj.Identifier = Identifier(0)
            return ok
        else:
            self._headless_db.pop(obj.Identifier.ID, None)
            obj.Identifier = Identifier(0)
            return True

    def GetReportProperty(self, obj_id: int, prop_name: str) -> str:
        if self.GetConnectionStatus():
            return self.client.get_report_property(obj_id, prop_name)
        obj = self._headless_db.get(obj_id)
        if obj:
            if prop_name.upper() == "PROFILE" and hasattr(obj, "Profile"):
                return str(obj.Profile)
            if prop_name.upper() == "MATERIAL" and hasattr(obj, "Material"):
                return str(obj.Material)
            if prop_name.upper() == "NAME" and hasattr(obj, "Name"):
                return str(obj.Name)
        return ""

    def GetAssemblyForPart(self, part: Part) -> Optional[Assembly]:
        """Finds assembly containing the part as main part or secondary."""
        for ass in self._assemblies:
            if ass.MainPart == part or part in ass.Secondaries or (ass.MainPart and ass.MainPart.Identifier.ID == part.Identifier.ID):
                return ass
        from .model_objects import Assembly
        default_ass = Assembly()
        default_ass.SetMainPart(part)
        default_ass.Identifier = Identifier(part.Identifier.ID)
        default_ass.model = self
        self._assemblies.append(default_ass)
        return default_ass

    def _wrap_raw_object(self, data: Dict[str, Any]) -> ModelObject:
        t = str(data.get("type", "")).upper()
        if t == "BEAM":
            b = Beam()
            b.Identifier = Identifier(data.get("id", 0))
            b.Guid = data.get("guid", "")
            b.Name = data.get("name", "BEAM")
            b.Profile = data.get("profile", "HEA300")
            b.Material = data.get("material", "S355JR")
            b.Class = data.get("class", "1")
            b.model = self
            return b
        elif t == "COLUMN":
            c = Column()
            c.Identifier = Identifier(data.get("id", 0))
            c.Guid = data.get("guid", "")
            c.Name = data.get("name", "COLUMN")
            c.Profile = data.get("profile", "HEB300")
            c.Material = data.get("material", "S355JR")
            c.Class = data.get("class", "2")
            c.model = self
            return c
        elif t == "CONTOURPLATE":
            cp = ContourPlate()
            cp.Identifier = Identifier(data.get("id", 0))
            cp.Guid = data.get("guid", "")
            cp.Name = data.get("name", "PLATE")
            cp.Profile = data.get("profile", "PL20")
            cp.Material = data.get("material", "S275JR")
            cp.Class = data.get("class", "3")
            cp.model = self
            return cp
        elif t == "POLYBEAM":
            pb = PolyBeam()
            pb.Identifier = Identifier(data.get("id", 0))
            pb.Guid = data.get("guid", "")
            pb.model = self
            return pb
        elif t == "BOLT_ARRAY":
            ba = BoltArray()
            ba.Identifier = Identifier(data.get("id", 0))
            ba.Guid = data.get("guid", "")
            ba.model = self
            return ba
        elif t == "WELD":
            w = Weld()
            w.Identifier = Identifier(data.get("id", 0))
            w.Guid = data.get("guid", "")
            w.model = self
            return w
        elif t == "ASSEMBLY":
            ass = Assembly()
            ass.Identifier = Identifier(data.get("id", 0))
            ass.Guid = data.get("guid", "")
            ass.model = self
            return ass

        mo = ModelObject()
        mo.Identifier = Identifier(data.get("id", 0))
        mo.Guid = data.get("guid", "")
        mo.model = self
        return mo

    def __enter__(self) -> Model:
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        if exc_type is None:
            self.CommitChanges("Context transaction committed")
