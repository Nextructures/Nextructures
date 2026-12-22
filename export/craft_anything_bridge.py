# -*- coding: utf-8 -*-
"""
Tekla Structures Parity Engine: Craft Anything Bridge
Provides programmatic Python bindings to the storytold/craft-anything reverse-engineering
and clean-room recreation engine for automated Tekla binary inspection and differential testing.
"""
from core.paths import ws_path

import os
import sys
import json
import logging
import subprocess
from pathlib import Path
from typing import Dict, Any, List, Optional, Union

logger = logging.getLogger("CraftAnythingBridge")


class CraftAnythingBridge:
    """Python bridge for invoking craft-anything-cli tools in Deep and Clean-Room modes."""

    DEFAULT_CLI_PATHS = [
        Path(str(ws_path(r"tools/craft-anything/craft-anything-0.6.0-windows-x64-portable/craft-anything-cli.exe"))),
        Path(str(ws_path(r"tools/craft-anything/craft-anything-cli.exe"))),
        Path(r"C:\Program Files\Craft Anything\craft-anything-cli.exe"),
    ]

    def __init__(self, cli_path: Optional[Union[str, Path]] = None, project_dir: Optional[Union[str, Path]] = None):
        if cli_path is not None:
            self.cli_path = Path(cli_path)
        else:
            self.cli_path = self._locate_cli()

        self.project_dir = Path(project_dir) if project_dir else Path(str(ws_path(r"tools/craft-anything/projects/tekla_parity.cany")))
        self.project_dir.mkdir(parents=True, exist_ok=True)

    def _locate_cli(self) -> Path:
        """Locates the craft-anything-cli executable from standard paths or PATH."""
        for p in self.DEFAULT_CLI_PATHS:
            if p.exists() and p.is_file():
                return p
        import shutil
        which_path = shutil.which("craft-anything-cli")
        if which_path:
            return Path(which_path)
        return self.DEFAULT_CLI_PATHS[0]

    def is_available(self) -> bool:
        """Returns True if craft-anything-cli binary exists and executes cleanly."""
        return self.cli_path.exists() and self.cli_path.is_file()

    def run_command(
        self,
        subcommand: str,
        args: Optional[List[str]] = None,
        deep: bool = True,
        output_format: str = "json",
        timeout_sec: int = 60
    ) -> Dict[str, Any]:
        """
        Executes a craft-anything tool subcommand and returns the parsed JSON response.

        Args:
            subcommand: The tool subcommand name (e.g. 'doctor', 'triage', 'managed-assembly-show').
            args: Additional positional or keyword arguments for the tool.
            deep: Whether to pass --deep mode.
            output_format: Output format ('json', 'text', 'md').
            timeout_sec: Command execution timeout in seconds.

        Returns:
            Dict containing parsed tool result or error dictionary.
        """
        if not self.is_available():
            return {
                "error": "craft-anything-cli binary not found",
                "cli_path": str(self.cli_path),
                "status": "unavailable"
            }

        cmd = [str(self.cli_path)]
        if deep:
            cmd.append("--deep")
        cmd.extend(["--format", output_format])
        cmd.extend(["--project", str(self.project_dir)])
        cmd.append(subcommand)
        if args:
            cmd.extend(args)

        try:
            res = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=timeout_sec,
                check=False
            )
            raw_stdout = res.stdout.strip()
            raw_stderr = res.stderr.strip()

            if output_format == "json":
                if raw_stdout.startswith("{") or raw_stdout.startswith("["):
                    try:
                        parsed = json.loads(raw_stdout)
                        return parsed
                    except json.JSONDecodeError as ex:
                        return {
                            "error": f"JSON decode failed: {ex}",
                            "raw_stdout": raw_stdout,
                            "raw_stderr": raw_stderr,
                            "exit_code": res.returncode
                        }
                return {
                    "raw_output": raw_stdout,
                    "stderr": raw_stderr,
                    "exit_code": res.returncode
                }
            return {
                "text": raw_stdout,
                "stderr": raw_stderr,
                "exit_code": res.returncode
            }
        except subprocess.TimeoutExpired:
            return {"error": f"Command timed out after {timeout_sec}s", "status": "timeout"}
        except Exception as ex:
            return {"error": str(ex), "status": "exception"}

    def doctor(self) -> Dict[str, Any]:
        """Runs craft-anything-cli doctor to check environment and tools."""
        return self.run_command("doctor", deep=False)

    def triage(self, target_path: str, unwrap_result: bool = True) -> Dict[str, Any]:
        """Runs deep triage on a target file (e.g. Tekla binary or assembly)."""
        data = self.run_command("triage", [str(target_path)], deep=True)
        if unwrap_result and isinstance(data, dict) and "result" in data:
            res = dict(data["result"])
            res["_evidence_id"] = data.get("id")
            res["_summary"] = data.get("summary")
            return res
        return data

    def managed_assembly_show(self, assembly_path: str, unwrap_result: bool = True) -> Dict[str, Any]:
        """Extracts high-level .NET assembly metadata, sections, type counts, and references."""
        data = self.run_command("managed-assembly-show", [str(assembly_path)], deep=True)
        if unwrap_result and isinstance(data, dict) and "result" in data:
            res = dict(data["result"])
            res["_evidence_id"] = data.get("id")
            res["_summary"] = data.get("summary")
            return res
        return data

    def managed_members_list(
        self,
        assembly_path: str,
        type_names: Optional[List[str]] = None,
        limit: int = 100,
        offset: int = 0,
        unwrap_result: bool = True
    ) -> Dict[str, Any]:
        """
        Lists types, methods, fields, and CIL call sites from a .NET assembly.

        Args:
            assembly_path: Path to managed assembly (.dll or .exe).
            type_names: Optional list of fully qualified type names to filter.
            limit: Maximum number of types to return per page.
            offset: Starting offset for pagination.
            unwrap_result: If True, returns the inner result payload with evidence ID.
        """
        args = [str(assembly_path), "--limit", str(limit), "--offset", str(offset)]
        if type_names:
            args.extend(["--type-names", ",".join(type_names)])
        data = self.run_command("managed-members-list", args, deep=True)
        if unwrap_result and isinstance(data, dict) and "result" in data:
            res = dict(data["result"])
            res["_evidence_id"] = data.get("id")
            res["_summary"] = data.get("summary")
            return res
        return data

    def managed_ilspy_decompile(self, assembly_path: str, type_name: Optional[str] = None) -> str:
        """Decompiles assembly or specific type to C# source code using ILSpy engine."""
        args = [str(assembly_path)]
        if type_name:
            args.extend(["--type-name", str(type_name)])
        res = self.run_command("managed-ilspy-decompile", args, deep=True, output_format="text")
        return str(res.get("text") or res.get("raw_output") or "")

    def compare_archives(self, path_a: str, path_b: str) -> Dict[str, Any]:
        """Compares two folders or archives file-by-file with SHA256 checksums."""
        return self.run_command("core-archives-compare", [str(path_a), str(path_b)], deep=False)

    def compare_pixels(self, img_a: str, img_b: str, threshold: float = 0.05) -> Dict[str, Any]:
        """Compares two screenshots or render buffers pixel-by-pixel."""
        return self.run_command("web-pixels-compare", [str(img_a), str(img_b), "--threshold", str(threshold)], deep=False)
