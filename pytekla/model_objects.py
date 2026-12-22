"""
pytekla.model_objects

Structural model objects mirroring Tekla.Structures.Model namespace for Python and computational tools.
Strict zero-emoji compliance.
"""

from __future__ import annotations
from typing import List, Optional, Any, Union, Dict
from .geometry import Point, Vector, GeometricPlane


class Identifier:
    """Represents a unique identifier mirroring Tekla.Structures.Identifier."""

    def __init__(self, id_val: int = 0) -> None:
        self.ID = int(id_val)

    def __int__(self) -> int:
        return self.ID

    def __repr__(self) -> str:
        return f"Identifier({self.ID})"


class NumberingSeries:
    """Represents part and assembly numbering series matching Tekla.Structures.Model.NumberingSeries."""

    def __init__(self, prefix: str = "", start_number: int = 1) -> None:
        self.Prefix = str(prefix)
        self.StartNumber = int(start_number)

    def __str__(self) -> str:
        return f"{self.Prefix}{self.StartNumber}"

    def __repr__(self) -> str:
        return f"NumberingSeries({self.Prefix!r}, {self.StartNumber})"


class Offset:
    """Represents a 3D coordinate offset matching Tekla.Structures.Model.Offset."""

    def __init__(self, dx: float = 0.0, dy: float = 0.0, dz: float = 0.0) -> None:
        self.Dx = float(dx)
        self.Dy = float(dy)
        self.Dz = float(dz)

    def to_list(self) -> List[float]:
        return [self.Dx, self.Dy, self.Dz]


class DeformingData:
    """Represents member deforming parameters matching Tekla.Structures.Model.DeformingData."""

    def __init__(self) -> None:
        self.Angle = 0.0
        self.Cambering = 0.0
        self.Shortening = 0.0


class Position:
    """Represents object placement and offsets in structural coordinates."""

    class PlaneEnum:
        MIDDLE = "MIDDLE"
        RIGHT = "RIGHT"
        LEFT = "LEFT"

    class RotationEnum:
        TOP = "TOP"
        FRONT = "FRONT"
        BELOW = "BELOW"
        BACK = "BACK"

    class DepthEnum:
        MIDDLE = "MIDDLE"
        FRONT = "FRONT"
        BEHIND = "BEHIND"

    def __init__(self) -> None:
        self.Plane = self.PlaneEnum.MIDDLE
        self.Rotation = self.RotationEnum.TOP
        self.Depth = self.DepthEnum.MIDDLE
        self.PlaneOffset = 0.0
        self.RotationOffset = 0.0
        self.DepthOffset = 0.0


class ModelObject:
    """Base class for all structural model objects."""

    def __init__(self) -> None:
        self.Identifier = Identifier(0)
        self.Guid = ""
        self.model = None
        self._user_properties: Dict[str, Any] = {}
        self.IsUpToDate = True
        self._phase = 1

    def Insert(self) -> bool:
        from .model import Model
        m = self.model or Model.GetActiveModel()
        return m.InsertModelObject(self)

    def Modify(self) -> bool:
        from .model import Model
        m = self.model or Model.GetActiveModel()
        return m.ModifyModelObject(self)

    def Delete(self) -> bool:
        from .model import Model
        m = self.model or Model.GetActiveModel()
        return m.DeleteModelObject(self)

    def Select(self) -> bool:
        """Selects object in active model."""
        return True

    def GetChildren(self) -> List[ModelObject]:
        """Returns hierarchic child model objects."""
        return []

    def GetFatherComponent(self) -> Optional[ModelObject]:
        """Returns parent component if object belongs to a macro/component."""
        return None

    def SetPhase(self, phase: Any) -> bool:
        """Sets object phase number."""
        self._phase = int(getattr(phase, "PhaseNumber", phase) or 1)
        return True

    def GetPhase(self) -> int:
        """Gets object phase number."""
        return self._phase

    def GetCoordinateSystem(self) -> Any:
        """Returns local coordinate system."""
        from .geometry import CoordinateSystem
        return CoordinateSystem()

    def GetReportProperty(self, prop_name: str) -> str:
        from .model import Model
        m = self.model or Model.GetActiveModel()
        return m.GetReportProperty(self.Identifier.ID, prop_name)

    def SetUserProperty(self, name: str, value: Any) -> None:
        self._user_properties[name] = value

    def GetUserProperty(self, name: str) -> Any:
        return self._user_properties.get(name)


class Profile:
    """Represents a structural cross-section profile mirroring Tekla.Structures.Model.Profile."""

    def __init__(self, profile_str: str = "HEA300") -> None:
        self.ProfileString = str(profile_str)

    def __str__(self) -> str:
        return self.ProfileString

    def __repr__(self) -> str:
        return f"Profile({self.ProfileString!r})"

    def __eq__(self, other: object) -> bool:
        if isinstance(other, Profile):
            return self.ProfileString == other.ProfileString
        if isinstance(other, str):
            return self.ProfileString == other
        return False


class Material:
    """Represents a structural material specification mirroring Tekla.Structures.Model.Material."""

    def __init__(self, material_str: str = "S355JR") -> None:
        self.MaterialString = str(material_str)

    def __str__(self) -> str:
        return self.MaterialString

    def __repr__(self) -> str:
        return f"Material({self.MaterialString!r})"

    def __eq__(self, other: object) -> bool:
        if isinstance(other, Material):
            return self.MaterialString == other.MaterialString
        if isinstance(other, str):
            return self.MaterialString == other
        return False


class Part(ModelObject):
    """Base class for all structural physical parts (beams, columns, plates)."""

    def __init__(self) -> None:
        super().__init__()
        self.Name = ""
        self._profile = Profile("HEA300")
        self._material = Material("S355JR")
        self.Class = "1"
        self.Finish = "PAINT"
        self.Position = Position()
        self.PartNumber = NumberingSeries("P", 1)
        self.AssemblyNumber = NumberingSeries("A", 1)
        self.CastUnitType = 0
        self.PourPhase = 0
        self.DeformingData = DeformingData()
        self._assembly: Optional[Assembly] = None

    def GetSolid(self) -> Any:
        """Returns volumetric solid representation."""
        return None

    @property
    def Profile(self) -> Profile:
        return self._profile

    @Profile.setter
    def Profile(self, val: Any) -> None:
        if isinstance(val, Profile):
            self._profile = val
        else:
            self._profile = Profile(str(val))

    @property
    def Material(self) -> Material:
        return self._material

    @Material.setter
    def Material(self, val: Any) -> None:
        if isinstance(val, Material):
            self._material = val
        else:
            self._material = Material(str(val))

    def GetAssembly(self) -> Optional[Assembly]:
        """Returns the assembly to which this part belongs."""
        if self._assembly:
            return self._assembly
        from .model import Model
        m = self.model or Model.GetActiveModel()
        return m.GetAssemblyForPart(self)


class Beam(Part):
    """Linear framing member mirroring Tekla.Structures.Model.Beam."""

    def __init__(self) -> None:
        super().__init__()
        self.Name = "BEAM"
        self.StartPoint = Point(0.0, 0.0, 0.0)
        self.EndPoint = Point(6000.0, 0.0, 0.0)
        self.StartPointOffset = Offset()
        self.EndPointOffset = Offset()
        self.Type = 0  # BEAM

    def to_dict(self) -> dict[str, Any]:
        d = {
            "type": "BEAM",
            "name": self.Name,
            "profile": self.Profile,
            "material": self.Material,
            "class": self.Class,
            "start_point": self.StartPoint.to_list(),
            "end_point": self.EndPoint.to_list(),
            "position": {
                "plane": self.Position.Plane,
                "rotation": self.Position.Rotation,
                "depth": self.Position.Depth,
            }
        }
        if self.Identifier.ID > 0:
            d["id"] = self.Identifier.ID
        return d


class Column(Part):
    """Vertical compression member mirroring Tekla.Structures.Model.Column."""

    def __init__(self) -> None:
        super().__init__()
        self.Name = "COLUMN"
        self.Profile = "HEB300"
        self.Class = "2"
        self.StartPoint = Point(0.0, 0.0, 0.0)
        self.EndPoint = Point(0.0, 0.0, 3600.0)

    @property
    def BottomPoint(self) -> Point:
        return self.StartPoint

    @BottomPoint.setter
    def BottomPoint(self, pt: Point) -> None:
        self.StartPoint = pt

    @property
    def TopPoint(self) -> Point:
        return self.EndPoint

    @TopPoint.setter
    def TopPoint(self, pt: Point) -> None:
        self.EndPoint = pt

    def to_dict(self) -> dict[str, Any]:
        d = {
            "type": "COLUMN",
            "name": self.Name,
            "profile": self.Profile,
            "material": self.Material,
            "class": self.Class,
            "start_point": self.StartPoint.to_list(),
            "end_point": self.EndPoint.to_list(),
            "position": {
                "plane": self.Position.Plane,
                "rotation": self.Position.Rotation,
                "depth": self.Position.Depth,
            }
        }
        if self.Identifier.ID > 0:
            d["id"] = self.Identifier.ID
        return d


class ContourPoint:
    """Point defining a vertex of a contour plate or polybeam."""

    def __init__(self, point: Point) -> None:
        self.Point = point
        self.Chamfer = "NONE"


class Contour:
    """Polygon contour defining a plate shape or beam profile trajectory."""

    def __init__(self, points: Optional[List[Point]] = None) -> None:
        self.Points = points or []

    def AddContourPoint(self, pt: Union[Point, ContourPoint]) -> None:
        if isinstance(pt, ContourPoint):
            self.Points.append(pt.Point)
        else:
            self.Points.append(pt)


class PolyBeam(Part):
    """Curved or multi-segmented beam along a polygon path mirroring Tekla.Structures.Model.PolyBeam."""

    def __init__(self) -> None:
        super().__init__()
        self.Name = "POLYBEAM"
        self.Profile = "HEA300"
        self.Class = "1"
        self.Contour = Contour()

    def to_dict(self) -> dict[str, Any]:
        pts = [p.to_list() if hasattr(p, "to_list") else list(p) for p in self.Contour.Points]
        d = {
            "type": "POLYBEAM",
            "name": self.Name,
            "profile": self.Profile,
            "material": self.Material,
            "class": self.Class,
            "points": pts,
        }
        if self.Identifier.ID > 0:
            d["id"] = self.Identifier.ID
        return d


class ContourPlate(Part):
    """Planar polygonal steel or concrete plate."""

    def __init__(self) -> None:
        super().__init__()
        self.Name = "PLATE"
        self.Profile = "PL20"
        self.Material = "S275JR"
        self.Class = "3"
        self.Contour = Contour()

    def to_dict(self) -> dict[str, Any]:
        pts = [p.to_list() if hasattr(p, "to_list") else list(p) for p in self.Contour.Points]
        d = {
            "type": "CONTOURPLATE",
            "name": self.Name,
            "profile": self.Profile,
            "material": self.Material,
            "class": self.Class,
            "points": pts,
        }
        if self.Identifier.ID > 0:
            d["id"] = self.Identifier.ID
        return d


class BoltArray(ModelObject):
    """Fastener bolt group connecting parts."""

    def __init__(self) -> None:
        super().__init__()
        self.PartToBeBolted: Optional[Part] = None
        self.PartToBoltTo: Optional[Part] = None
        self.OtherPartners: List[Part] = []
        self.FirstPosition = Point(0.0, 0.0, 0.0)
        self.SecondPosition = Point(100.0, 0.0, 0.0)
        self.BoltSize = 20.0
        self.BoltStandard = "8.8"
        self.BoltType = 1  # WORKSHOP
        self.CutLength = 100.0
        self.Length = 0.0
        self.ExtraLength = 0.0
        self.ThreadInMaterial = 0
        self.Bolt = True
        self.Washer1 = True
        self.Washer2 = False
        self.Washer3 = False
        self.Nut1 = True
        self.Nut2 = False
        self.HoleType = 0  # STANDARD
        self.SlottedHoleX = 0.0
        self.SlottedHoleY = 0.0
        self.RotateSlots = False
        self.DistX = "80"
        self.DistY = "80"
        self._dist_x_list: List[float] = [80.0]
        self._dist_y_list: List[float] = [80.0]

    def AddOtherPartner(self, part: Part) -> None:
        if part not in self.OtherPartners:
            self.OtherPartners.append(part)

    def AddDistanceX(self, dist: float) -> None:
        self._dist_x_list.append(float(dist))

    def AddDistanceY(self, dist: float) -> None:
        self._dist_y_list.append(float(dist))

    def to_dict(self) -> dict[str, Any]:
        d = {
            "type": "BOLT_ARRAY",
            "main_part_id": self.PartToBeBolted.Identifier.ID if self.PartToBeBolted else 0,
            "secondary_part_id": self.PartToBoltTo.Identifier.ID if self.PartToBoltTo else 0,
            "bolt_size": self.BoltSize,
            "bolt_standard": self.BoltStandard,
            "distx": str(self.DistX),
            "disty": str(self.DistY),
            "p1": self.FirstPosition.to_list(),
            "p2": self.SecondPosition.to_list(),
        }
        if self.Identifier.ID > 0:
            d["id"] = self.Identifier.ID
        return d


class Weld(ModelObject):
    """Welded structural connection between parts."""

    def __init__(self) -> None:
        super().__init__()
        self.MainObject: Optional[Part] = None
        self.SecondaryObject: Optional[Part] = None
        self.SizeAbove = 6.0
        self.SizeBelow = 0.0
        self.TypeAbove = 1  # Fillet weld
        self.TypeBelow = 0
        self.LengthAbove = 0.0
        self.LengthBelow = 0.0
        self.PitchAbove = 0.0
        self.PitchBelow = 0.0
        self.AngleAbove = 0.0
        self.AngleBelow = 0.0
        self.AroundWeld = False
        self.ShopWeld = True
        self.Position = 0
        self.WorkshopWeld = True

    def to_dict(self) -> dict[str, Any]:
        d = {
            "type": "WELD",
            "main_id": self.MainObject.Identifier.ID if self.MainObject else 0,
            "secondary_id": self.SecondaryObject.Identifier.ID if self.SecondaryObject else 0,
            "size_above": self.SizeAbove,
            "size_below": self.SizeBelow,
            "type_above": self.TypeAbove,
            "workshop_weld": 1 if self.WorkshopWeld else 0,
        }
        if self.Identifier.ID > 0:
            d["id"] = self.Identifier.ID
        return d


class Assembly(ModelObject):
    """Structural assembly container mirroring Tekla.Structures.Model.Assembly."""

    class AssemblyTypeEnum:
        STEEL = "STEEL"
        PRECAST = "PRECAST"
        TIMBER = "TIMBER"
        IN_SITU = "IN_SITU"

    def __init__(self) -> None:
        super().__init__()
        self.MainPart: Optional[Part] = None
        self.Secondaries: List[Part] = []
        self.AssemblyNumber: str = ""
        self.AssemblyType: str = self.AssemblyTypeEnum.STEEL

    def GetMainPart(self) -> Optional[Part]:
        return self.MainPart

    def SetMainPart(self, part: Part) -> bool:
        self.MainPart = part
        part._assembly = self
        return True

    def GetSecondaries(self) -> List[Part]:
        return list(self.Secondaries)

    def Add(self, obj: ModelObject) -> bool:
        if isinstance(obj, Part) and obj not in self.Secondaries:
            if obj.model and hasattr(obj.model, "_assemblies"):
                obj.model._assemblies = [
                    a for a in obj.model._assemblies
                    if not (a.MainPart == obj and len(a.Secondaries) == 0 and a != self)
                ]
            self.Secondaries.append(obj)
            obj._assembly = self
            return True
        return False

    def Remove(self, obj: ModelObject) -> bool:
        if isinstance(obj, Part) and obj in self.Secondaries:
            self.Secondaries.remove(obj)
            obj._assembly = None
            return True
        return False

    def GetAssemblyType(self) -> str:
        return self.AssemblyType

    def to_dict(self) -> dict[str, Any]:
        d = {
            "type": "ASSEMBLY",
            "main_part_id": self.MainPart.Identifier.ID if self.MainPart else 0,
            "secondary_ids": [s.Identifier.ID for s in self.Secondaries],
            "assembly_number": self.AssemblyNumber,
            "assembly_type": self.AssemblyType,
        }
        if self.Identifier.ID > 0:
            d["id"] = self.Identifier.ID
        return d


class CutPlane(ModelObject):
    """Part cut plane mirroring Tekla.Structures.Model.CutPlane."""

    def __init__(self) -> None:
        super().__init__()
        self.Father: Optional[Part] = None
        self.Plane = GeometricPlane()

    def to_dict(self) -> dict[str, Any]:
        d = {
            "type": "CUT_PLANE",
            "father_id": self.Father.Identifier.ID if self.Father else 0,
            "origin": self.Plane.Origin.to_list(),
            "normal": self.Plane.Normal.to_list(),
        }
        if self.Identifier.ID > 0:
            d["id"] = self.Identifier.ID
        return d


class Fitting(ModelObject):
    """Member end fitting plane mirroring Tekla.Structures.Model.Fitting."""

    def __init__(self) -> None:
        super().__init__()
        self.Father: Optional[Part] = None
        self.Plane = GeometricPlane()

    def to_dict(self) -> dict[str, Any]:
        d = {
            "type": "FITTING",
            "father_id": self.Father.Identifier.ID if self.Father else 0,
            "origin": self.Plane.Origin.to_list(),
            "normal": self.Plane.Normal.to_list(),
        }
        if self.Identifier.ID > 0:
            d["id"] = self.Identifier.ID
        return d
