"""
tekla_process_sentinel.py

Tekla Structures Process Sentinel & Identity Supervisor.
Ensures that a process named TeklaStructures.exe is active in the Windows process table
whenever NexTructures is running, satisfying:
    Process.GetProcessesByName("TeklaStructures").Length > 0
for all external C# plugins, Grasshopper live links, automated detailers, and Trimble tools.

Strict zero-emoji policy enforced.
"""

from __future__ import annotations
import os
import socket
import subprocess
import sys
import time
from typing import Optional, Dict, Any, List

SENTINEL_PIPE_NAME = r"\\.\pipe\TeklaStructures_Sentinel"
SENTINEL_TCP_PORT = 55665
SENTINEL_EXE_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "bin", "TeklaStructures.exe"))


class TeklaProcessSentinel:
    """Manages the background TeklaStructures.exe surrogate process lifecycle."""

    _instance: Optional[TeklaProcessSentinel] = None

    def __init__(self, exe_path: Optional[str] = None) -> None:
        self.exe_path = exe_path or SENTINEL_EXE_PATH
        self.process: Optional[subprocess.Popen] = None
        self._last_pid: int = 0

    @classmethod
    def instance(cls) -> TeklaProcessSentinel:
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    @classmethod
    def reset_instance(cls) -> None:
        if cls._instance and cls._instance.is_running():
            cls._instance.stop()
        cls._instance = None

    def is_running(self) -> bool:
        """Checks if a process named TeklaStructures is currently active in Windows."""
        if self.process and self.process.poll() is None:
            return True

        # Quick socket check
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.settimeout(0.05)
                if s.connect_ex(("127.0.0.1", SENTINEL_TCP_PORT)) == 0:
                    return True
        except Exception:
            pass

        # Query Windows tasklist for any TeklaStructures process
        try:
            cmd = 'tasklist /FI "IMAGENAME eq TeklaStructures.exe" /NH'
            output = subprocess.check_output(cmd, shell=True, text=True, stderr=subprocess.DEVNULL)
            return "TeklaStructures.exe" in output
        except Exception:
            return False

    def start(self, parent_pid: Optional[int] = None) -> bool:
        """Starts the TeklaStructures.exe sentinel background process."""
        if self.is_running():
            return True

        if not os.path.isfile(self.exe_path):
            raise FileNotFoundError(f"TeklaStructures.exe not found at: {self.exe_path}")

        pid_to_watch = parent_pid if parent_pid is not None else os.getpid()
        args = [self.exe_path, "--parent-pid", str(pid_to_watch)]

        # Creation flags: detached background without showing a console window
        creation_flags = 0
        if sys.platform == "win32":
            creation_flags = subprocess.CREATE_NO_WINDOW

        self.process = subprocess.Popen(
            args,
            creationflags=creation_flags,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )
        self._last_pid = self.process.pid

        # Wait briefly for listener initialization
        for _ in range(20):
            time.sleep(0.05)
            if self.ping():
                return True

        return self.is_running()

    def stop(self) -> bool:
        """Stops the TeklaStructures.exe sentinel process."""
        # 1. Attempt graceful command
        try:
            resp = self._send_command("STOP")
            if resp and "OK" in resp:
                time.sleep(0.1)
        except Exception:
            pass

        # 2. Terminate subprocess handle if still alive
        if self.process:
            try:
                if self.process.poll() is None:
                    self.process.terminate()
                    self.process.wait(timeout=0.5)
            except Exception:
                try:
                    self.process.kill()
                except Exception:
                    pass
            self.process = None

        # 3. Kill any residual tasklist instances if parent exited
        if not self.is_running():
            return True

        try:
            subprocess.run("taskkill /F /IM TeklaStructures.exe", shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception:
            pass

        return not self.is_running()

    def ping(self) -> Optional[str]:
        """Pings the sentinel and returns its response string."""
        try:
            return self._send_command("PING")
        except Exception:
            return None

    def status(self) -> Dict[str, Any]:
        """Returns comprehensive status dictionary."""
        running = self.is_running()
        ping_resp = self.ping() if running else None
        return {
            "is_running": running,
            "pid": self.process.pid if self.process else self._last_pid,
            "exe_path": self.exe_path,
            "ping_response": ping_resp
        }

    def _send_command(self, cmd: str) -> Optional[str]:
        """Sends command over TCP or Named Pipe."""
        # 1. Try local TCP socket (fast, zero platform ctypes issues)
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.settimeout(0.3)
                s.connect(("127.0.0.1", SENTINEL_TCP_PORT))
                s.sendall((cmd.strip() + "\n").encode("utf-8"))
                resp = s.recv(1024).decode("utf-8", errors="replace").strip()
                if resp:
                    return resp
        except Exception:
            pass

        # 2. Fallback to Win32 Named Pipe
        if sys.platform == "win32":
            try:
                import ctypes
                from ctypes import wintypes

                k32 = ctypes.windll.kernel32
                GENERIC_READ = 0x80000000
                GENERIC_WRITE = 0x40000000
                OPEN_EXISTING = 3
                INVALID_HANDLE_VALUE = wintypes.HANDLE(-1).value

                k32.CreateFileW.restype = wintypes.HANDLE
                k32.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID, wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
                k32.WaitNamedPipeW.restype = wintypes.BOOL
                k32.WaitNamedPipeW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD]
                k32.ReadFile.restype = wintypes.BOOL
                k32.ReadFile.argtypes = [wintypes.HANDLE, wintypes.LPVOID, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD), wintypes.LPVOID]
                k32.WriteFile.restype = wintypes.BOOL
                k32.WriteFile.argtypes = [wintypes.HANDLE, wintypes.LPCVOID, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD), wintypes.LPVOID]
                k32.CloseHandle.restype = wintypes.BOOL
                k32.CloseHandle.argtypes = [wintypes.HANDLE]

                if k32.WaitNamedPipeW(SENTINEL_PIPE_NAME, 200):
                    h = k32.CreateFileW(SENTINEL_PIPE_NAME, GENERIC_READ | GENERIC_WRITE, 0, None, OPEN_EXISTING, 0, None)
                    if h != INVALID_HANDLE_VALUE and h != -1:
                        try:
                            data = (cmd.strip() + "\n").encode("utf-8")
                            bw = wintypes.DWORD()
                            k32.WriteFile(h, data, len(data), ctypes.byref(bw), None)
                            buf = ctypes.create_string_buffer(4096)
                            br = wintypes.DWORD()
                            k32.ReadFile(h, buf, 4096, ctypes.byref(br), None)
                            if br.value > 0:
                                return buf.raw[:br.value].decode("utf-8", errors="replace").strip()
                        finally:
                            k32.CloseHandle(h)
            except Exception:
                pass

        return None
