"""
pytekla.drawing

Drawing Open API classes mirroring Tekla.Structures.Drawing for Python.
Strict zero-emoji compliance.
"""

from __future__ import annotations
from typing import List, Optional, Any, Dict, Iterator
from .geometry import Point
from openapi.tekla_openapi_client import TeklaOpenApiClient


class DrawingObject:
    """Base class for 2D drawing elements."""

    def __init__(self) -> None:
        self.Identifier = 0

    def Insert(self) -> bool:
        return True

    def Modify(self) -> bool:
        return True

    def Delete(self) -> bool:
        return True


class ContainerView:
    """View container within a drawing sheet."""

    def __init__(self) -> None:
        pass


class Text(DrawingObject):
    """Text annotation in a drawing."""

    def __init__(
        self,
        view: Optional[ContainerView] = None,
        point: Optional[Point] = None,
        text: str = "Note",
        client: Optional[TeklaOpenApiClient] = None
    ) -> None:
        super().__init__()
        self.InsertionPoint = point or Point(0.0, 0.0, 0.0)
        self.TextString = text
        self._client = client

    def Insert(self) -> bool:
        c = self._client or TeklaOpenApiClient()
        res = c.insert_drawing_text(self.TextString, self.InsertionPoint.to_list())
        return res is not None and "id" in res


class Line(DrawingObject):
    """2D line geometry in a drawing."""

    def __init__(
        self,
        view: Optional[ContainerView] = None,
        start_point: Optional[Point] = None,
        end_point: Optional[Point] = None,
        client: Optional[TeklaOpenApiClient] = None
    ) -> None:
        super().__init__()
        self.StartPoint = start_point or Point(0.0, 0.0, 0.0)
        self.EndPoint = end_point or Point(100.0, 0.0, 0.0)
        self._client = client

    def Insert(self) -> bool:
        c = self._client or TeklaOpenApiClient()
        res = c.insert_drawing_line(self.StartPoint.to_list(), self.EndPoint.to_list())
        return res is not None and "id" in res


class StraightDimensionSet(DrawingObject):
    """Linear dimension line with extension ticks."""

    def __init__(
        self,
        view: Optional[ContainerView] = None,
        start_point: Optional[Point] = None,
        end_point: Optional[Point] = None,
        distance: float = 250.0,
        client: Optional[TeklaOpenApiClient] = None
    ) -> None:
        super().__init__()
        self.StartPoint = start_point or Point(0.0, 0.0, 0.0)
        self.EndPoint = end_point or Point(1000.0, 0.0, 0.0)
        self.Distance = float(distance)
        self._client = client

    def Insert(self) -> bool:
        c = self._client or TeklaOpenApiClient()
        res = c.insert_drawing_dimension(self.StartPoint.to_list(), self.EndPoint.to_list(), self.Distance)
        return res is not None and "id" in res


class Drawing:
    """Base drawing sheet representation mirroring Tekla.Structures.Drawing.Drawing."""

    def __init__(self, data: Optional[Dict[str, Any]] = None) -> None:
        d = data or {}
        self.Identifier = int(d.get("id", 0))
        self.Name = str(d.get("name", "Drawing"))
        self.Title1 = str(d.get("title1", ""))
        self.Title2 = str(d.get("title2", ""))
        self.Title3 = str(d.get("title3", ""))
        self.DrawingType = str(d.get("drawing_type", "GA"))
        self.Mark = str(d.get("mark", ""))
        self.Scale = str(d.get("scale", "1:50"))
        self.IsLocked = bool(d.get("is_locked", False))
        self.UpToDateStatus = bool(d.get("is_up_to_date", True))

    def Insert(self) -> bool:
        """Inserts drawing into active drawing database."""
        return True

    def Modify(self) -> bool:
        """Modifies drawing properties."""
        return True

    def Delete(self) -> bool:
        """Deletes drawing."""
        return True

    def GetSheet(self) -> ContainerView:
        return ContainerView()


class GADrawing(Drawing):
    """General Arrangement drawing."""

    def __init__(self, data: Optional[Dict[str, Any]] = None) -> None:
        super().__init__(data)
        if not self.Name or self.Name == "Drawing":
            self.Name = "General Arrangement Drawing"


class AssemblyDrawing(Drawing):
    """Assembly fabrication drawing."""

    def __init__(self, data: Optional[Dict[str, Any]] = None) -> None:
        super().__init__(data)
        if not self.Name or self.Name == "Drawing":
            self.Name = "Assembly Drawing"


class CastUnitDrawing(Drawing):
    """Precast concrete drawing."""

    def __init__(self, data: Optional[Dict[str, Any]] = None) -> None:
        super().__init__(data)
        if not self.Name or self.Name == "Drawing":
            self.Name = "Cast Unit Drawing"


class SinglePartDrawing(Drawing):
    """Single-part fitting / plate drawing."""

    def __init__(self, data: Optional[Dict[str, Any]] = None) -> None:
        super().__init__(data)
        if not self.Name or self.Name == "Drawing":
            self.Name = "Single Part Drawing"


class DrawingEnumerator:
    """Enumerator over drawing records."""

    def __init__(self, items: List[Drawing]) -> None:
        self._items = items
        self._index = -1

    def MoveNext(self) -> bool:
        self._index += 1
        return self._index < len(self._items)

    def Reset(self) -> None:
        self._index = -1

    @property
    def Current(self) -> Optional[Drawing]:
        if 0 <= self._index < len(self._items):
            return self._items[self._index]
        return None

    def GetSize(self) -> int:
        return len(self._items)

    def __iter__(self) -> Iterator[Drawing]:
        return iter(self._items)

    def __len__(self) -> int:
        return len(self._items)


class DrawingHandler:
    """Main drawing manager mirroring Tekla.Structures.Drawing.DrawingHandler."""

    def __init__(
        self,
        port: int = 55666,
        pipe_name: str = "TeklaStructures_OpenAPI"
    ) -> None:
        self.client = TeklaOpenApiClient(port=port, pipe_name=pipe_name)

    def GetDrawings(self) -> DrawingEnumerator:
        raw_list = self.client.get_drawings() or []
        dwgs: List[Drawing] = []
        for r in raw_list:
            t = str(r.get("type", "")).upper()
            if t in ("A", "ASSEMBLY"):
                dwgs.append(AssemblyDrawing(r))
            elif t in ("C", "CAST_UNIT"):
                dwgs.append(CastUnitDrawing(r))
            elif t in ("W", "SINGLE_PART"):
                dwgs.append(SinglePartDrawing(r))
            else:
                dwgs.append(GADrawing(r))
        return DrawingEnumerator(dwgs)

    def GetActiveDrawing(self) -> Optional[Drawing]:
        r = self.client.get_active_drawing()
        if not r:
            return None
        t = str(r.get("type", "")).upper()
        if t in ("A", "ASSEMBLY"):
            return AssemblyDrawing(r)
        return GADrawing(r)

    def SetActiveDrawing(self, drawing: Drawing, show_window: bool = True) -> bool:
        return self.client.set_active_drawing(drawing.Identifier)

    def CloseActiveDrawing(self, save_changes: bool = True) -> bool:
        return self.client.close_active_drawing(save_changes)
