"""
tekla_openapi_client.py

Lightweight pure-Python client for Tekla Structures Open API IPC Server.
Allows external scripts, Grasshopper Python components, and automation tools
to connect to NexTructures over TCP (127.0.0.1:55666) or Named Pipe.

Strict zero-emoji policy enforced.
"""

from __future__ import annotations
import json
import os
import socket
import sys
import time
from typing import Dict, Any, List, Optional

DEFAULT_TCP_HOST = "127.0.0.1"
DEFAULT_TCP_PORT = 55666
DEFAULT_PIPE_NAME = r"\\.\pipe\TeklaStructures_OpenAPI"


class TeklaOpenApiClient:
    """Python client for NexTructures Tekla Open API IPC Server."""

    def __init__(
        self,
        host: str = DEFAULT_TCP_HOST,
        port: int = DEFAULT_TCP_PORT,
        use_named_pipe: bool = False,
        pipe_name: str = DEFAULT_PIPE_NAME,
        use_pipe: Optional[bool] = None
    ) -> None:
        self.host = host
        self.port = port
        if use_pipe is not None:
            use_named_pipe = use_pipe
        self.use_named_pipe = use_named_pipe and sys.platform == "win32"
        self.pipe_name = pipe_name

        self._socket: Optional[socket.socket] = None
        self._pipe = None
        self._req_id = 0

    def connect(self, timeout: float = 3.0) -> bool:
        """Connects to the IPC server via TCP socket or Named Pipe."""
        if os.environ.get("PYTEST_CURRENT_TEST"):
            timeout = 0.05
        start_time = time.time()
        while time.time() - start_time < timeout:
            if self.use_named_pipe:
                try:
                    import ctypes
                    from ctypes import wintypes
                    k32 = ctypes.windll.kernel32
                    GENERIC_READ = 0x80000000
                    GENERIC_WRITE = 0x40000000
                    OPEN_EXISTING = 3
                    INVALID_HANDLE_VALUE = wintypes.HANDLE(-1).value
                    k32.WaitNamedPipeW.restype = wintypes.BOOL
                    k32.WaitNamedPipeW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD]
                    k32.CreateFileW.restype = wintypes.HANDLE
                    k32.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID, wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
                    if k32.WaitNamedPipeW(self.pipe_name, 200):
                        h = k32.CreateFileW(self.pipe_name, GENERIC_READ | GENERIC_WRITE, 0, None, OPEN_EXISTING, 0, None)
                        if h != INVALID_HANDLE_VALUE and h != -1:
                            self._pipe = h
                            return True
                except Exception:
                    pass
            else:
                try:
                    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                    s.settimeout(1.0)
                    s.connect((self.host, self.port))
                    self._socket = s
                    return True
                except Exception:
                    pass
            time.sleep(0.1)
        return False

    def close(self) -> None:
        """Disconnects cleanly from the server."""
        if self._socket:
            try:
                self._socket.close()
            except Exception:
                pass
            self._socket = None

        if self._pipe:
            try:
                import ctypes
                ctypes.windll.kernel32.CloseHandle(self._pipe)
            except Exception:
                pass
            self._pipe = None

    def call_method(self, method: str, params: Optional[Dict[str, Any]] = None) -> Any:
        """Executes a JSON-RPC 2.0 call over the active connection."""
        if not self._socket and not self._pipe:
            if not self.connect():
                raise ConnectionError("Could not connect to Tekla Structures Open API Server.")

        self._req_id += 1
        payload = {
            "jsonrpc": "2.0",
            "id": self._req_id,
            "method": method,
            "params": params or {}
        }
        msg = json.dumps(payload) + "\n"

        if self.use_named_pipe and self._pipe:
            import ctypes
            from ctypes import wintypes
            k32 = ctypes.windll.kernel32
            bw = wintypes.DWORD()
            br = wintypes.DWORD()
            data = msg.encode("utf-8")
            k32.WriteFile(self._pipe, data, len(data), ctypes.byref(bw), None)
            buf = ctypes.create_string_buffer(65536)
            k32.ReadFile(self._pipe, buf, 65536, ctypes.byref(br), None)
            resp_line = buf.raw[:br.value]
        else:
            self._socket.sendall(msg.encode("utf-8"))
            # Read single response line
            chunks = []
            while True:
                c = self._socket.recv(1)
                if not c or c == b"\n":
                    break
                chunks.append(c)
            resp_line = b"".join(chunks)

        if not resp_line:
            raise ConnectionError("Server closed connection unexpectedly.")

        resp = json.loads(resp_line.decode("utf-8", errors="replace"))
        if "error" in resp:
            err = resp["error"]
            raise RuntimeError(f"Open API Error [{err.get('code')}]: {err.get('message')}")
        return resp.get("result")

    # --- Convenience Tekla Open API Methods ---

    def get_connection_status(self) -> bool:
        try:
            res = self.call_method("GetConnectionStatus")
            return bool(res.get("connected", False))
        except Exception:
            return False

    def ping(self) -> bool:
        """Alias for get_connection_status."""
        return self.get_connection_status()


    def get_info(self) -> Dict[str, Any]:
        return self.call_method("GetInfo")

    def get_project_info(self) -> Dict[str, Any]:
        return self.call_method("GetProjectInfo")

    def get_model_objects(self, obj_type: Optional[str] = None) -> List[Dict[str, Any]]:
        return self.call_method("GetModelObjects", {"type": obj_type} if obj_type else {})

    def insert_object(self, obj_data: Dict[str, Any]) -> Dict[str, Any]:
        return self.call_method("InsertObject", obj_data)

    def modify_object(self, obj_data: Dict[str, Any]) -> bool:
        return bool(self.call_method("ModifyObject", obj_data))

    def delete_object(self, obj_id: int) -> bool:
        return bool(self.call_method("DeleteObject", {"id": obj_id}))

    def commit_changes(self, comment: str = "Open API Commit") -> bool:
        return bool(self.call_method("CommitChanges", {"comment": comment}))

    def select_object(self, obj_id: int) -> Optional[Dict[str, Any]]:
        return self.call_method("SelectObject", {"id": obj_id})

    def get_report_property(self, obj_id: int, name: str) -> str:
        res = self.call_method("GetReportProperty", {"id": obj_id, "name": name})
        return str(res) if res is not None else ""

    def insert_beam(
        self,
        start_point: List[float],
        end_point: List[float],
        profile: str = "HEA300",
        material: str = "S355JR",
        class_num: str = "1",
        name: str = "BEAM"
    ) -> Dict[str, Any]:
        return self.insert_object({
            "type": "BEAM",
            "name": name,
            "profile": profile,
            "material": material,
            "class": class_num,
            "start_point": start_point,
            "end_point": end_point
        })

    def insert_column(
        self,
        start_point: List[float],
        end_point: List[float],
        profile: str = "HEB300",
        material: str = "S355JR",
        class_num: str = "2",
        name: str = "COLUMN"
    ) -> Dict[str, Any]:
        return self.insert_object({
            "type": "COLUMN",
            "name": name,
            "profile": profile,
            "material": material,
            "class": class_num,
            "start_point": start_point,
            "end_point": end_point
        })

    def insert_contour_plate(
        self,
        points: List[List[float]],
        profile: str = "PL20",
        material: str = "S275JR",
        class_num: str = "3",
        name: str = "PLATE"
    ) -> Dict[str, Any]:
        return self.insert_object({
            "type": "CONTOURPLATE",
            "name": name,
            "profile": profile,
            "material": material,
            "class": class_num,
            "points": points
        })

    def insert_bolt_array(
        self,
        main_part_id: int,
        secondary_part_id: int,
        p1: List[float],
        p2: List[float],
        bolt_size: float = 20.0,
        bolt_standard: str = "8.8",
        distx: str = "80",
        disty: str = "80"
    ) -> Dict[str, Any]:
        return self.insert_object({
            "type": "BOLT_ARRAY",
            "main_part_id": main_part_id,
            "secondary_part_id": secondary_part_id,
            "bolt_size": bolt_size,
            "bolt_standard": bolt_standard,
            "distx": distx,
            "disty": disty,
            "p1": p1,
            "p2": p2
        })

    def insert_weld(
        self,
        main_id: int,
        secondary_id: int,
        size_above: float = 6.0,
        size_below: float = 0.0,
        type_above: int = 1,
        workshop_weld: bool = True
    ) -> Dict[str, Any]:
        return self.insert_object({
            "type": "WELD",
            "main_id": main_id,
            "secondary_id": secondary_id,
            "size_above": size_above,
            "size_below": size_below,
            "type_above": type_above,
            "workshop_weld": 1 if workshop_weld else 0
        })

    def pick_point(self, prompt: str = "Pick a point") -> Dict[str, float]:
        return self.call_method("PickPoint", {"prompt": prompt})

    def pick_object(self, obj_type: str = "", prompt: str = "Pick an object") -> Optional[Dict[str, Any]]:
        return self.call_method("PickObject", {"type": obj_type, "prompt": prompt})

    # Drawing Open API methods
    def get_drawings(self) -> List[Dict[str, Any]]:
        return self.call_method("GetDrawings")

    def get_active_drawing(self) -> Optional[Dict[str, Any]]:
        return self.call_method("GetActiveDrawing")

    def create_drawing(
        self,
        drawing_type: str = "GA",
        name: str = "",
        title1: str = "",
        title2: str = "",
        title3: str = "",
        scale: str = "1:50",
        mark: str = ""
    ) -> Dict[str, Any]:
        params = {
            "type": drawing_type,
            "name": name or f"{drawing_type} Drawing",
            "title1": title1,
            "title2": title2,
            "title3": title3,
            "scale": scale,
        }
        if mark:
            params["mark"] = mark
        return self.call_method("CreateDrawing", params)

    def set_active_drawing(self, drawing_id: int) -> bool:
        return bool(self.call_method("SetActiveDrawing", {"id": drawing_id}))

    def close_active_drawing(self, save_changes: bool = True) -> bool:
        return bool(self.call_method("CloseActiveDrawing", {"save_changes": save_changes}))

    def insert_drawing_text(self, text: str, point: List[float]) -> Dict[str, Any]:
        return self.call_method("InsertDrawingObject", {
            "type": "TEXT",
            "text": text,
            "point": point
        })

    def insert_drawing_line(self, start_point: List[float], end_point: List[float]) -> Dict[str, Any]:
        return self.call_method("InsertDrawingObject", {
            "type": "LINE",
            "start": start_point,
            "end": end_point
        })

    def insert_drawing_dimension(self, p1: List[float], p2: List[float], distance: float = 250.0) -> Dict[str, Any]:
        return self.call_method("InsertDrawingObject", {
            "type": "DIMENSION",
            "distance": distance,
            "p1": p1,
            "p2": p2
        })

    def get_drawing_objects(self) -> List[Dict[str, Any]]:
        return self.call_method("GetDrawingObjects")

