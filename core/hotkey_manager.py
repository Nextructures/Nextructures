"""
hotkey_manager.py

Tekla Structures Standard Hotkey Manager & Config Persistence.
Features:
- Standard Tekla 2022 default keyboard shortcut mappings.
- Rebindable hotkey engine with JSON config save/load.
"""

from typing import Dict, Any, Optional
import json
from pathlib import Path


DEFAULT_TEKLA_HOTKEYS = {
    "Toggle 2D/3D View": "Ctrl+P",
    "Render Wireframe": "Ctrl+1",
    "Render Shaded Solid": "Ctrl+2",
    "Render Color by Class": "Ctrl+4",
    "Applications & Components Catalog": "Ctrl+F",
    "Master Drawing Catalog": "Ctrl+M",
    "Drawing List Manager": "Ctrl+L",
    "Phase Manager": "Ctrl+H",
    "Generate BOM Report": "Ctrl+B",
    "Quick Launch Command Palette": "Ctrl+Q",
    "Customize Hotkeys Settings": "Ctrl+Shift+K",
    "Toggle Ortho Mode": "F8",
    "Recenter Viewport": "Insert",
    "Cancel Command": "Esc",
    "Delete Selected Member": "Del"
}


from core.version import get_app_data_dir

class HotkeyManager:
    """
    Manages custom and standard Tekla Structures keybindings.
    """
    def __init__(self, config_path: Optional[str | Path] = None) -> None:
        if config_path is None or config_path == "./demo_output/tekla_hotkeys_config.json":
            self.config_path = get_app_data_dir() / "tekla_hotkeys_config.json"
        else:
            self.config_path = Path(config_path)
        self.hotkeys: Dict[str, str] = dict(DEFAULT_TEKLA_HOTKEYS)
        self.load_config()

    def get_shortcut(self, action_name: str) -> str:
        return self.hotkeys.get(action_name, "")

    def set_shortcut(self, action_name: str, key_sequence: str) -> None:
        self.hotkeys[action_name] = key_sequence
        self.save_config()

    def reset_to_defaults(self) -> None:
        self.hotkeys = dict(DEFAULT_TEKLA_HOTKEYS)
        self.save_config()

    def load_config(self) -> None:
        if self.config_path.exists():
            try:
                data = json.loads(self.config_path.read_text(encoding="utf-8"))
                if isinstance(data, dict):
                    self.hotkeys.update(data)
            except Exception:
                pass

    def save_config(self) -> None:
        try:
            self.config_path.parent.mkdir(parents=True, exist_ok=True)
            self.config_path.write_text(json.dumps(self.hotkeys, indent=2), encoding="utf-8")
        except Exception:
            pass
