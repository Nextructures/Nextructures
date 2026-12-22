"""
core/paths.py

Portable workspace path resolution for the OpenBIM package.

All default locations derive from the package location or from explicit
environment overrides, so installations are not tied to a developer drive letter.
"""

from __future__ import annotations

import os
from pathlib import Path


def openbim_root() -> Path:
    """Return the OpenBIM package root."""
    override = os.environ.get("OPENBIM_ROOT")
    if override:
        return Path(override).expanduser().resolve()
    return Path(__file__).resolve().parent.parent


def workspace_root() -> Path:
    """Return the Tekla workspace root containing OpenBIM and Tekla folders."""
    override = os.environ.get("TEKLA_WORKSPACE_ROOT")
    if override:
        return Path(override).expanduser().resolve()
    return openbim_root().parent


def tekla_install_root(version: str = "2022.0") -> Path:
    """Return the Tekla Structures installation/environment root."""
    override = os.environ.get("TEKLA_2022_ROOT") or os.environ.get("TEKLA_INSTALL_ROOT")
    if override:
        return Path(override).expanduser().resolve()
    return workspace_root() / version


def models_root() -> Path:
    """Return the default root holding engineer Tekla model folders."""
    override = os.environ.get("TEKLA_MODELS_ROOT")
    if override:
        return Path(override).expanduser().resolve()
    return workspace_root() / "ModelsFromEngineers"


def tekla_structures_models_root() -> Path:
    """Return the default TeklaStructuresModels directory."""
    override = os.environ.get("TEKLA_STRUCTURES_MODELS_ROOT")
    if override:
        return Path(override).expanduser().resolve()
    return workspace_root() / "TeklaStructuresModels"


def ws_path(relative_path: str) -> Path:
    """Resolve a path relative to the workspace root using portable separators."""
    return workspace_root().joinpath(relative_path.replace("\\", "/").lstrip("/"))


def bridge_exe_path() -> Path:
    """Return the optional user-built Tekla Open API bridge executable path."""
    override = os.environ.get("TEKLA_BRIDGE_EXE")
    if override:
        return Path(override).expanduser().resolve()
    release_exe = openbim_root() / "bridge" / "bin" / "Release" / "net472" / "TeklaBridge.exe"
    if release_exe.is_file():
        return release_exe
    return openbim_root() / "bridge" / "bin" / "Debug" / "net472" / "TeklaBridge.exe"
