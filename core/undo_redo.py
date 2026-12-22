"""
undo_redo.py

Tekla Structures Command-Pattern Undo/Redo Engine.
Features:
- Robust element creation, deletion, movement, & modification undo commands.
- Type-safe string & integer ID matching.
- 50-Level history stack with properties for easy inspection.
"""

from __future__ import annotations
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional, Callable


class UndoableCommand(ABC):
    """Base class for all undoable commands."""
    @abstractmethod
    def execute(self) -> None: ...
    @abstractmethod
    def undo(self) -> None: ...
    @property
    def description(self) -> str: ...


class AddElementCommand(UndoableCommand):
    """Adds a scene object to the viewport."""
    def __init__(self, scene_objects: list, element: dict):
        self.scene_objects = scene_objects
        self.element = element

    def execute(self):
        if self.element not in self.scene_objects:
            self.scene_objects.append(self.element)

    def undo(self):
        if self.element in self.scene_objects:
            self.scene_objects.remove(self.element)

    @property
    def description(self) -> str:
        return f"Add Element {self.element.get('name', self.element.get('id', ''))}"


class DeleteElementCommand(UndoableCommand):
    """Removes a scene object from the viewport."""
    def __init__(self, scene_objects: list, element_id: Any):
        self.scene_objects = scene_objects
        self.element_id = element_id
        self.element = None
        self.index = -1

    def execute(self):
        for i, obj in enumerate(self.scene_objects):
            if str(obj.get('id')) == str(self.element_id):
                self.element = obj
                self.index = i
                break
        if self.element is not None and 0 <= self.index < len(self.scene_objects):
            self.scene_objects.pop(self.index)

    def undo(self):
        if self.element is not None:
            if 0 <= self.index <= len(self.scene_objects):
                self.scene_objects.insert(self.index, self.element)
            else:
                self.scene_objects.append(self.element)

    @property
    def description(self) -> str:
        name = self.element.get('name', '') if self.element else self.element_id
        return f"Delete Element {name}"


class ModifyElementCommand(UndoableCommand):
    """Modifies properties of a scene object."""
    def __init__(self, scene_objects: list, element_id: Any, changes: dict):
        self.scene_objects = scene_objects
        self.element_id = element_id
        self.changes = changes
        self.old_values = {}
        self.element = None

    def execute(self):
        for obj in self.scene_objects:
            if str(obj.get('id')) == str(self.element_id):
                self.element = obj
                break
        if self.element is not None:
            for k, v in self.changes.items():
                self.old_values[k] = self.element.get(k)
                self.element[k] = v

    def undo(self):
        if self.element is not None:
            for k, v in self.old_values.items():
                self.element[k] = v

    @property
    def description(self) -> str:
        return f"Modify Element {self.element_id}"


class MoveElementCommand(UndoableCommand):
    """Moves a scene object by (dx, dy, dz)."""
    def __init__(self, scene_objects: list, element_id: Any, dx: float, dy: float, dz: float):
        self.scene_objects = scene_objects
        self.element_id = element_id
        self.dx = dx
        self.dy = dy
        self.dz = dz
        self.element = None

    def execute(self):
        for obj in self.scene_objects:
            if str(obj.get('id')) == str(self.element_id):
                self.element = obj
                break
        if self.element is not None:
            self.element['cx'] = self.element.get('cx', 0.0) + self.dx
            self.element['cy'] = self.element.get('cy', 0.0) + self.dy
            self.element['cz'] = self.element.get('cz', 0.0) + self.dz

    def undo(self):
        if self.element is not None:
            self.element['cx'] = self.element.get('cx', 0.0) - self.dx
            self.element['cy'] = self.element.get('cy', 0.0) - self.dy
            self.element['cz'] = self.element.get('cz', 0.0) - self.dz

    @property
    def description(self) -> str:
        return f"Move Element {self.element_id}"


class UndoRedoManager:
    """Manages undo/redo stack with 50-level history."""
    MAX_HISTORY = 50
    
    def __init__(self):
        self._undo_stack: List[UndoableCommand] = []
        self._redo_stack: List[UndoableCommand] = []

    @property
    def history(self) -> List[UndoableCommand]:
        return self._undo_stack

    @property
    def redo_stack(self) -> List[UndoableCommand]:
        return self._redo_stack

    @property
    def can_undo(self) -> bool:
        return len(self._undo_stack) > 0

    @property
    def can_redo(self) -> bool:
        return len(self._redo_stack) > 0
    
    def execute(self, command: UndoableCommand) -> None:
        """Execute command and push to undo stack."""
        command.execute()
        self._undo_stack.append(command)
        if len(self._undo_stack) > self.MAX_HISTORY:
            self._undo_stack.pop(0)
        self._redo_stack.clear()

    def record(self, command: UndoableCommand) -> None:
        """Record an already-executed command into the undo stack."""
        self._undo_stack.append(command)
        if len(self._undo_stack) > self.MAX_HISTORY:
            self._undo_stack.pop(0)
        self._redo_stack.clear()
    
    def undo(self) -> Optional[str]:
        """Undo last command. Returns description of undone action."""
        if not self._undo_stack:
            return None
        cmd = self._undo_stack.pop()
        cmd.undo()
        self._redo_stack.append(cmd)
        return cmd.description
    
    def redo(self) -> Optional[str]:
        """Redo last undone command."""
        if not self._redo_stack:
            return None
        cmd = self._redo_stack.pop()
        cmd.execute()
        self._undo_stack.append(cmd)
        return cmd.description
