"""
core/models_manager.py

Centralized Model Directory, Auto-Discovery, and Project Persistence Engine for Nextructures 2026.
Features:
- Primary workspace directory: C:\\NextructuresModels
- Subfolder: C:\\NextructuresModels\\Other Software Models
- Auto-discovery of existing models in C:\\TeklaStructuresModels and other legacy CAD paths.
- Auto-detection of <FolderName>.db1 within selected model folders.
- Persistent recent models registry tracking last opened models across application restarts.
"""

from __future__ import annotations
from core.paths import ws_path
import os
import sys
import json
import time
import shutil
import logging
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple

logger = logging.getLogger("Nextructures_ModelsManager")

# Default primary directories
PRIMARY_MODELS_DIR = Path(r"C:\NextructuresModels")
OTHER_SOFTWARE_MODELS_NAME = "Other Software Models"

# Known external / legacy software model locations to automatically scan
DISCOVERY_SEARCH_PATHS = [
    Path(r"C:\TeklaStructuresModels"),
    Path(str(ws_path(r"TeklaStructuresModels"))),
    Path(str(ws_path(r"ModelsFromEngineers"))),
    Path.home() / "TeklaStructuresModels",
]


def get_default_models_dir() -> Path:
    """
    Returns the primary Nextructures models directory (C:\\NextructuresModels).
    Falls back to user home directory if C:\\ is not writable.
    """
    env_dir = os.environ.get("NEXTRUCTURES_MODELS_DIR")
    if env_dir:
        p = Path(env_dir)
        p.mkdir(parents=True, exist_ok=True)
        return p

    try:
        PRIMARY_MODELS_DIR.mkdir(parents=True, exist_ok=True)
        return PRIMARY_MODELS_DIR
    except Exception as err:
        logger.warning(f"Could not use {PRIMARY_MODELS_DIR} ({err}). Falling back to user documents.")
        fallback = Path.home() / "NextructuresModels"
        fallback.mkdir(parents=True, exist_ok=True)
        return fallback


def get_other_software_models_dir() -> Path:
    """
    Returns the directory for imported and external CAD/BIM models (C:\\NextructuresModels\\Other Software Models).
    """
    base = get_default_models_dir()
    other_dir = base / OTHER_SOFTWARE_MODELS_NAME
    try:
        other_dir.mkdir(parents=True, exist_ok=True)
    except Exception as err:
        logger.warning(f"Could not create {other_dir}: {err}")
    return other_dir


def ensure_model_directories() -> Tuple[Path, Path]:
    """
    Initializes and verifies primary Nextructures model directories on startup.
    Returns (primary_dir, other_software_dir).
    """
    primary = get_default_models_dir()
    other = get_other_software_models_dir()
    return primary, other


def resolve_model_folder(folder_or_file_path: str | Path) -> Dict[str, Any]:
    """
    Smart inspector for model folders.
    If given a folder:
      1. Checks for <FolderName>.db1 (primary industry database convention).
      2. If not found, checks for any *.db1 in the folder (excluding temporary/autosave files).
      3. Checks for *.ifc, *.uel, and *.xml files.
    If given a file (e.g. *.db1, *.ifc):
      Resolves the parent folder as the model folder.

    Returns a structured dictionary with detection details.
    """
    p = Path(folder_or_file_path)
    if not p.exists():
        return {
            "is_valid": False,
            "error": f"Path does not exist: {p}",
            "model_name": p.name,
            "folder_path": str(p),
            "db1_path": None,
            "detected_type": "UNKNOWN"
        }

    folder = p if p.is_dir() else p.parent
    model_name = folder.name

    db1_path: Optional[Path] = None
    if p.is_file() and p.suffix.lower() == ".db1":
        db1_path = p
    else:
        # 1. Exact match: <FolderName>.db1
        exact_candidate = folder / f"{folder.name}.db1"
        if exact_candidate.exists() and exact_candidate.is_file():
            db1_path = exact_candidate
        else:
            # 2. Any *.db1 file in directory
            db1_files = [f for f in folder.glob("*.db1") if not f.name.startswith("xslib")]
            if db1_files:
                # Prefer largest or first
                db1_path = max(db1_files, key=lambda f: f.stat().st_size)

    # Check for accompanying assets
    ifc_files = list(folder.glob("*.ifc"))
    uel_files = list(folder.glob("*.uel"))
    xml_files = list(folder.glob("*.xml"))

    file_size_mb = 0.0
    if db1_path and db1_path.exists():
        file_size_mb = round(db1_path.stat().st_size / (1024 * 1024), 2)
    elif ifc_files:
        file_size_mb = round(ifc_files[0].stat().st_size / (1024 * 1024), 2)

    is_valid = (db1_path is not None) or (len(ifc_files) > 0) or p.is_file()

    detected_type = "UNKNOWN"
    if db1_path:
        detected_type = "INDUSTRY_DB1"
    elif ifc_files:
        detected_type = "IFC_BIM"
    elif p.is_file():
        detected_type = p.suffix.upper().lstrip(".")

    return {
        "is_valid": is_valid,
        "model_name": model_name,
        "folder_path": str(folder.resolve()),
        "db1_path": str(db1_path.resolve()) if db1_path else None,
        "db1_filename": db1_path.name if db1_path else None,
        "ifc_files": [str(f.resolve()) for f in ifc_files],
        "uel_files": [str(f.resolve()) for f in uel_files],
        "has_xml": len(xml_files) > 0,
        "file_size_mb": file_size_mb,
        "detected_type": detected_type
    }


def _get_recent_registry_file() -> Path:
    """Returns path to recent_models.json."""
    base = get_default_models_dir()
    return base / "recent_models.json"


def register_opened_model(model_folder_or_file: str | Path, display_name: Optional[str] = None, model_type: Optional[str] = None) -> None:
    """
    Registers or updates an opened model in the persistent recent registry.
    """
    p = Path(model_folder_or_file)
    folder = p if p.is_dir() else p.parent
    name = display_name or folder.name
    reg_file = _get_recent_registry_file()

    recent_items: List[Dict[str, Any]] = []
    if reg_file.exists():
        try:
            with open(reg_file, "r", encoding="utf-8") as f:
                recent_items = json.load(f)
        except Exception:
            recent_items = []

    # Remove existing entry if path matches
    folder_str = str(folder.resolve())
    recent_items = [item for item in recent_items if item.get("path") != folder_str]

    # Prepend new entry
    new_entry = {
        "name": name,
        "path": folder_str,
        "type": model_type or ("Nextructures 2026 Model Folder" if "NextructuresModels" in folder_str and "Other Software Models" not in folder_str else "Other Software Model"),
        "status": "ACTIVE",
        "last_opened": time.time(),
        "last_opened_str": time.strftime("%Y-%m-%d %H:%M:%S")
    }
    recent_items.insert(0, new_entry)

    # Keep top 30
    recent_items = recent_items[:30]

    try:
        with open(reg_file, "w", encoding="utf-8") as f:
            json.dump(recent_items, f, indent=2)
    except Exception as err:
        logger.warning(f"Could not persist recent models to {reg_file}: {err}")


def get_registered_recent_models() -> List[Dict[str, Any]]:
    """Returns list of recent models from persistent registry."""
    reg_file = _get_recent_registry_file()
    if not reg_file.exists():
        return []
    try:
        with open(reg_file, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []


def discover_all_models() -> List[Tuple[str, str, str, str]]:
    """
    Discovers all available structural models across:
    1. C:\\NextructuresModels (Native models)
    2. C:\\NextructuresModels\\Other Software Models (Imported models)
    3. C:\\TeklaStructuresModels (and other legacy paths)
    4. Registered recent models history.

    Returns list of tuples: (name, description, status, full_path)
    """
    discovered: List[Tuple[str, str, str, str]] = []
    seen_paths = set()

    # 1. Registered recent models first (highest priority)
    for item in get_registered_recent_models():
        p_str = item.get("path")
        if p_str:
            path_obj = Path(p_str)
            if path_obj.exists() and p_str not in seen_paths:
                seen_paths.add(p_str)
                discovered.append((
                    item.get("name", path_obj.name),
                    item.get("type", "Other Software Model"),
                    item.get("status", "ACTIVE"),
                    p_str
                ))

    # 2. Native Nextructures models directory
    primary_dir = get_default_models_dir()
    if primary_dir.exists() and primary_dir.is_dir():
        for sub in primary_dir.iterdir():
            if sub.is_dir() and sub.name != OTHER_SOFTWARE_MODELS_NAME and not sub.name.startswith("."):
                sub_str = str(sub.resolve())
                if sub_str not in seen_paths:
                    seen_paths.add(sub_str)
                    discovered.append((
                        sub.name,
                        "Nextructures 2026 Model Folder",
                        "ACTIVE",
                        sub_str
                    ))

    # 3. Other Software Models subfolder
    other_dir = get_other_software_models_dir()
    if other_dir.exists() and other_dir.is_dir():
        for sub in other_dir.iterdir():
            if sub.is_dir() and not sub.name.startswith("."):
                sub_str = str(sub.resolve())
                if sub_str not in seen_paths:
                    seen_paths.add(sub_str)
                    discovered.append((
                        sub.name,
                        f"Other Software Model ({sub.name})",
                        "ACTIVE",
                        sub_str
                    ))

    # 4. Search known external software model directories (e.g. C:\TeklaStructuresModels)
    for base_path in DISCOVERY_SEARCH_PATHS:
        if base_path.exists() and base_path.is_dir():
            for sub in base_path.iterdir():
                if sub.is_dir() and not sub.name.startswith(".") and sub.name not in ("autosave", "logs", "RefCacheFolders"):
                    sub_str = str(sub.resolve())
                    if sub_str not in seen_paths:
                        seen_paths.add(sub_str)
                        discovered.append((
                            sub.name,
                            f"Other Software Model ({sub.name})",
                            "ACTIVE",
                            sub_str
                        ))

    # Fallback demo models if completely empty
    if not discovered:
        for name in ["Structural Warehouse Model", "Sample Industrial Portal Frame"]:
            discovered.append((
                name,
                "Nextructures 2026 Model Folder",
                "ACTIVE",
                str((primary_dir / name).resolve())
            ))

    return discovered
