"""
core.akit_macro_engine

Tekla Structures 2022 Akit macro scripting and automation engine.
Mirrors Tekla.Macros.dll and Tekla.Macros.Runtime.dll.
Provides macro recording, Akit command serializing, script execution sandbox,
directory cataloging, and pre/post event dispatching.
Strict Zero-Emoji Policy.
"""

from __future__ import annotations
import os
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Dict, Any, Optional, Callable


class MacroScope(Enum):
    MODELING = "MODELING"
    DRAWINGS = "DRAWINGS"
    GENERAL = "GENERAL"


class MacroState(Enum):
    IDLE = "IDLE"
    RECORDING = "RECORDING"
    PLAYING = "PLAYING"
    PAUSED = "PAUSED"
    ERROR = "ERROR"


@dataclass
class AkitCommand:
    command_name: str
    arguments: Dict[str, Any] = field(default_factory=dict)
    timestamp: float = field(default_factory=time.time)

    def to_script_line(self) -> str:
        """Converts the Akit command into an executable macro line."""
        args_str = ", ".join(f"{k}={repr(v)}" for k, v in self.arguments.items())
        return f"akit.execute('{self.command_name}', {args_str})"


@dataclass
class MacroRecord:
    name: str
    scope: MacroScope
    file_path: str
    description: str = ""
    is_system: bool = False
    code: str = ""

    def get_extension(self) -> str:
        return os.path.splitext(self.file_path)[1].lower()


class MacroDirectory:
    """Manages macro storage locations (Model, Project, System directories)."""

    def __init__(self, root_paths: Optional[List[str]] = None) -> None:
        self.root_paths: List[str] = root_paths or []
        self._cached_macros: Dict[str, MacroRecord] = {}

    def add_directory(self, path: str) -> None:
        if path not in self.root_paths:
            self.root_paths.append(path)

    def scan_macros(self) -> List[MacroRecord]:
        self._cached_macros.clear()
        for root in self.root_paths:
            if not os.path.exists(root):
                continue
            for fname in os.listdir(root):
                if fname.endswith(".py") or fname.endswith(".cs"):
                    fpath = os.path.join(root, fname)
                    scope = MacroScope.MODELING
                    if "drawing" in fname.lower():
                        scope = MacroScope.DRAWINGS
                    elif "general" in fname.lower():
                        scope = MacroScope.GENERAL

                    try:
                        with open(fpath, "r", encoding="utf-8") as f:
                            content = f.read()
                    except Exception:
                        content = ""

                    rec = MacroRecord(
                        name=os.path.splitext(fname)[0],
                        scope=scope,
                        file_path=fpath,
                        code=content,
                        is_system=False
                    )
                    self._cached_macros[rec.name] = rec
        return list(self._cached_macros.values())

    def get_macro(self, name: str) -> Optional[MacroRecord]:
        return self._cached_macros.get(name)


class AkitRecorder:
    """Records interactive user commands and parameter adjustments."""

    def __init__(self) -> None:
        self.commands: List[AkitCommand] = []
        self.is_recording: bool = False

    def start(self) -> None:
        self.commands.clear()
        self.is_recording = True

    def record_command(self, cmd_name: str, **kwargs: Any) -> None:
        if not self.is_recording:
            return
        self.commands.append(AkitCommand(command_name=cmd_name, arguments=kwargs))

    def stop(self) -> str:
        self.is_recording = False
        return self.generate_script()

    def generate_script(self) -> str:
        lines = [
            "# Tekla Structures 2022 Akit Automation Script",
            "# Automatically recorded macro",
            "import pytekla",
            "from pytekla.model import Model",
            "from pytekla.geometry import Point, Vector",
            "",
            "def run_macro(akit):",
        ]
        if not self.commands:
            lines.append("    pass")
        else:
            for c in self.commands:
                lines.append(f"    {c.to_script_line()}")
        lines.append("")
        return "\n".join(lines)


class AkitPlayer:
    """Executes macro commands sequentially with event dispatching."""

    def __init__(self, command_dispatcher: Optional[Callable[[str, Dict[str, Any]], Any]] = None) -> None:
        self.command_dispatcher = command_dispatcher or (lambda name, args: True)
        self.pre_command_hooks: List[Callable[[str, Dict[str, Any]], None]] = []
        self.post_command_hooks: List[Callable[[str, Dict[str, Any], Any], None]] = []

    def execute_command(self, cmd_name: str, **kwargs: Any) -> Any:
        # Pre-command hook
        for hook in self.pre_command_hooks:
            hook(cmd_name, kwargs)

        result = self.command_dispatcher(cmd_name, kwargs)

        # Post-command hook
        for hook in self.post_command_hooks:
            hook(cmd_name, kwargs, result)

        return result

    def play_commands(self, commands: List[AkitCommand]) -> int:
        count = 0
        for cmd in commands:
            self.execute_command(cmd.command_name, **cmd.arguments)
            count += 1
        return count

    def run_script_sandbox(self, script_code: str) -> bool:
        """Executes a Python macro script in a protected sandbox environment."""
        sandbox_globals = {
            "akit": self,
            "__builtins__": {
                "range": range,
                "len": len,
                "int": int,
                "float": float,
                "str": str,
                "list": list,
                "dict": dict,
                "print": lambda *args: None,
            }
        }
        try:
            exec(script_code, sandbox_globals)
            if "run_macro" in sandbox_globals and callable(sandbox_globals["run_macro"]):
                sandbox_globals["run_macro"](self)
            return True
        except Exception:
            return False


class MacroManager:
    """Master controller coordinating macro discovery, recording, and execution."""

    def __init__(self, macro_dirs: Optional[List[str]] = None) -> None:
        self.directory = MacroDirectory(macro_dirs or [])
        self.recorder = AkitRecorder()
        self.player = AkitPlayer()
        self.state: MacroState = MacroState.IDLE
        self.current_macro: Optional[MacroRecord] = None
        self.action_registry: Dict[str, Callable[..., Any]] = {}

    def register_action(self, action_id: str, handler: Callable[..., Any]) -> None:
        self.action_registry[action_id] = handler

    def start_recording(self) -> None:
        self.state = MacroState.RECORDING
        self.recorder.start()

    def record_action(self, action_id: str, **params: Any) -> None:
        if self.state == MacroState.RECORDING:
            self.recorder.record_command(action_id, **params)

    def stop_recording(self, save_as_name: str = "", save_dir: str = "") -> Optional[MacroRecord]:
        if self.state != MacroState.RECORDING:
            return None
        code = self.recorder.stop()
        self.state = MacroState.IDLE

        if save_as_name and save_dir:
            os.makedirs(save_dir, exist_ok=True)
            fpath = os.path.join(save_dir, f"{save_as_name}.py")
            with open(fpath, "w", encoding="utf-8") as f:
                f.write(code)
            rec = MacroRecord(name=save_as_name, scope=MacroScope.MODELING, file_path=fpath, code=code)
            return rec
        return None

    def play_macro_by_name(self, name: str) -> bool:
        rec = self.directory.get_macro(name)
        if not rec:
            return False
        self.state = MacroState.PLAYING
        ok = self.player.run_script_sandbox(rec.code)
        self.state = MacroState.IDLE if ok else MacroState.ERROR
        return ok
