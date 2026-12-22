"""
tekla_openapi_ipc_server.py

Tekla Structures Open API IPC & Remote Procedure Call Server.
Hosts both:
1. Windows Named Pipe (\\\\.\\pipe\\TeklaStructures_OpenAPI)
2. Local TCP Socket (127.0.0.1:55666)

Provides full JSON-RPC 2.0 communication for Tekla Open API client proxies,
external C# tools, Grasshopper live links, automated detailers, and Python scripts.

Strict zero-emoji policy enforced.
"""

from __future__ import annotations
import json
import os
import socket
import sys
import threading
import time
from typing import Dict, Any, List, Optional, Callable

DEFAULT_TCP_HOST = "127.0.0.1"
DEFAULT_TCP_PORT = 55666
DEFAULT_PIPE_NAME = r"\\.\pipe\TeklaStructures_OpenAPI"


class TeklaOpenApiIpcServer:
    """Multi-channel Open API IPC Server (Named Pipes & TCP)."""

    _instance: Optional[TeklaOpenApiIpcServer] = None

    def __init__(
        self,
        tcp_host: str = DEFAULT_TCP_HOST,
        tcp_port: int = DEFAULT_TCP_PORT,
        pipe_name: str = DEFAULT_PIPE_NAME
    ) -> None:
        self.tcp_host = tcp_host
        self.tcp_port = tcp_port
        self.pipe_name = pipe_name

        self._running = False
        self._tcp_server_socket: Optional[socket.socket] = None
        self._threads: List[threading.Thread] = []

        # Model and scene state provider callbacks
        self.model_data_provider: Optional[Callable[[], Dict[str, Any]]] = None
        self.object_insert_handler: Optional[Callable[[Dict[str, Any]], Dict[str, Any]]] = None
        self.object_modify_handler: Optional[Callable[[Dict[str, Any]], bool]] = None
        self.object_delete_handler: Optional[Callable[[int], bool]] = None
        self.commit_changes_handler: Optional[Callable[[str], bool]] = None
        self.pick_handler: Optional[Callable[[str], Any]] = None

        # Internal state
        self.model_name: str = "StandardModel"
        self.model_path: str = os.getcwd()
        self.current_phase: int = 1
        self.project_info: Dict[str, Any] = {
            "ProjectNumber": "PRJ-2022-01",
            "ProjectName": "NexTructures OpenBIM Industrial",
            "Builder": "General Contractor Inc.",
            "Designer": "Structural Engineer",
            "Location": "Site 1"
        }
        self.in_memory_objects: Dict[int, Dict[str, Any]] = {}
        self._next_id: int = 1000

        # Drawing Open API state
        self.drawings: Dict[int, Dict[str, Any]] = {}
        self.active_drawing_id: Optional[int] = None
        self._next_drawing_id: int = 1

    @classmethod
    def instance(cls) -> TeklaOpenApiIpcServer:
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    @classmethod
    def reset_instance(cls) -> None:
        if cls._instance and cls._instance.is_running():
            cls._instance.stop()
        cls._instance = None

    def is_running(self) -> bool:
        return self._running

    def set_model_context(self, model_path: str, model_name: str = "") -> None:
        """Updates the active model directory and model name."""
        self.model_path = model_path
        self.model_name = model_name or os.path.basename(model_path)

    def get_objects(self) -> List[Dict[str, Any]]:
        """Returns all in-memory model objects registered via Open API."""
        return list(self.in_memory_objects.values())

    def start(self) -> bool:
        """Starts background TCP and Named Pipe servers."""
        if self._running:
            return True

        self._running = True

        # 1. Start TCP Server Thread
        t_tcp = threading.Thread(target=self._run_tcp_server, daemon=True, name="TeklaOpenApi_TCP")
        t_tcp.start()
        self._threads.append(t_tcp)

        # 2. Start Named Pipe Server Thread (Windows)
        if sys.platform == "win32":
            t_pipe = threading.Thread(target=self._run_named_pipe_server, daemon=True, name="TeklaOpenApi_Pipe")
            t_pipe.start()
            self._threads.append(t_pipe)

        # Allow brief setup
        time.sleep(0.05)
        return True

    def stop(self) -> bool:
        """Stops the IPC server cleanly."""
        if not self._running:
            return True

        self._running = False

        if self._tcp_server_socket:
            try:
                self._tcp_server_socket.close()
            except Exception:
                pass
            self._tcp_server_socket = None

        return True

    def dispatch_request(self, raw_json: str) -> str:
        """Parses JSON-RPC 2.0 request and dispatches to appropriate method."""
        try:
            req = json.loads(raw_json)
        except Exception as e:
            return json.dumps({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": f"Parse error: {e}"}})

        req_id = req.get("id")
        method = req.get("method", "")
        params = req.get("params") or {}

        try:
            result = self._execute_method(method, params)
            return json.dumps({"jsonrpc": "2.0", "id": req_id, "result": result})
        except Exception as ex:
            return json.dumps({"jsonrpc": "2.0", "id": req_id, "error": {"code": -32603, "message": str(ex)}})

    def _execute_method(self, method: str, params: Dict[str, Any]) -> Any:
        m = method.strip().lower()

        if m in ("ping", "test"):
            return {
                "status": "ok",
                "application": "NexTructures OpenBIM",
                "version": "2022.0.0.0",
                "tekla_version": "Tekla Structures 2022 SP4"
            }

        elif m in ("getconnectionstatus", "get_connection_status"):
            return {
                "connected": True,
                "model_open": True,
                "model_path": self.model_path,
                "model_name": self.model_name
            }

        elif m in ("getinfo", "get_info", "getmodelinfo"):
            return {
                "ModelPath": self.model_path,
                "ModelName": self.model_name,
                "CurrentPhase": self.current_phase,
                "SingleUserMode": True,
                "NorthDirection": 0.0
            }

        elif m in ("getprojectinfo", "get_project_info"):
            return dict(self.project_info)

        elif m in ("getmodelobjects", "get_model_objects", "getobjects"):
            obj_type = params.get("type")
            res = list(self.in_memory_objects.values())
            if self.model_data_provider:
                data = self.model_data_provider()
                if "elements" in data:
                    res.extend(data["elements"])
            if obj_type:
                res = [o for o in res if str(o.get("type", "")).upper() == str(obj_type).upper()]
            return res

        elif m in ("insertobject", "insert_object", "insert"):
            obj_data = dict(params)
            if not obj_data.get("id"):
                self._next_id += 1
                obj_data["id"] = self._next_id
            if not obj_data.get("guid"):
                obj_data["guid"] = f"GUID-{obj_data['id']}"


            if self.object_insert_handler:
                created = self.object_insert_handler(obj_data)
                return created
            else:
                self.in_memory_objects[obj_data["id"]] = obj_data
                return obj_data

        elif m in ("modifyobject", "modify_object", "modify"):
            oid = params.get("id")
            if oid is None:
                raise ValueError("Missing 'id' parameter for modify")
            if self.object_modify_handler:
                return self.object_modify_handler(params)
            elif oid in self.in_memory_objects:
                self.in_memory_objects[oid].update(params)
                return True
            return False

        elif m in ("deleteobject", "delete_object", "delete"):
            oid = params.get("id")
            if oid is None:
                raise ValueError("Missing 'id' parameter for delete")
            if self.object_delete_handler:
                return self.object_delete_handler(oid)
            elif oid in self.in_memory_objects:
                del self.in_memory_objects[oid]
                return True
            return False

        elif m in ("commitchanges", "commit_changes", "commit"):
            comment = str(params.get("comment", "Open API Commit"))
            if self.commit_changes_handler:
                return self.commit_changes_handler(comment)
            return True

        elif m in ("selectobject", "select_object", "getobject", "get_object"):
            oid = params.get("id")
            if oid is None:
                raise ValueError("Missing 'id' parameter for select")
            # Look in in_memory_objects first
            if oid in self.in_memory_objects:
                return self.in_memory_objects[oid]
            # Look in provider
            if self.model_data_provider:
                data = self.model_data_provider()
                for el in data.get("elements", []):
                    if el.get("id") == oid:
                        return el
            return None

        elif m in ("getreportproperty", "get_report_property"):
            oid = params.get("id")
            prop = str(params.get("name", "")).upper()
            target = None
            if oid in self.in_memory_objects:
                target = self.in_memory_objects[oid]
            elif self.model_data_provider:
                data = self.model_data_provider()
                for el in data.get("elements", []):
                    if el.get("id") == oid:
                        target = el
                        break
            if not target:
                return ""
            if prop in ("PROFILE", "PROFILE.NAME"):
                return target.get("profile", "")
            elif prop in ("MATERIAL", "MATERIAL.NAME"):
                return target.get("material", "")
            elif prop == "CLASS":
                return str(target.get("class", "1"))
            elif prop == "NAME":
                return target.get("name", "")
            elif prop in ("GUID", "ID"):
                return str(target.get("guid", target.get("id", "")))
            return str(target.get(prop.lower(), ""))

        elif m in ("pickpoint", "pick_point"):
            prompt = str(params.get("prompt", "Pick a point"))
            if self.pick_handler:
                return self.pick_handler(prompt)
            return {"x": 0.0, "y": 0.0, "z": 0.0}

        elif m in ("pickobject", "pick_object"):
            prompt = str(params.get("prompt", "Pick an object"))
            obj_type = params.get("type", "")
            objs = self.get_objects()
            if obj_type:
                objs = [o for o in objs if str(o.get("type", "")).upper() == str(obj_type).upper()]
            if objs:
                return objs[0]
            return None

        elif m in ("displayprompt", "display_prompt"):
            message = str(params.get("message", ""))
            return True

        # --- Drawing Open API RPC Methods ---
        elif m in ("getdrawings", "get_drawings"):
            res = list(self.drawings.values())
            if not res and os.path.isdir(self.model_path):
                try:
                    from export.tekla_drawing_indexer import TeklaDrawingIndexer
                    indexed = TeklaDrawingIndexer.index_model_drawings(self.model_path)
                    for d in indexed:
                        did = self._next_drawing_id
                        self._next_drawing_id += 1
                        d["id"] = did
                        self.drawings[did] = d
                    res = list(self.drawings.values())
                except Exception:
                    pass
            return res

        elif m in ("getactivedrawing", "get_active_drawing"):
            if self.active_drawing_id and self.active_drawing_id in self.drawings:
                return self.drawings[self.active_drawing_id]
            # Default or first drawing if any
            if self.drawings:
                first_key = next(iter(self.drawings))
                return self.drawings[first_key]
            return None

        elif m in ("createdrawing", "create_drawing"):
            dwg_type = str(params.get("type", "GA")).upper()
            name = str(params.get("name", f"{dwg_type} Drawing"))
            dwg_id = self._next_drawing_id
            self._next_drawing_id += 1
            record = {
                "id": dwg_id,
                "name": name,
                "type": dwg_type,
                "title1": str(params.get("title1", "")),
                "title2": str(params.get("title2", "")),
                "title3": str(params.get("title3", "")),
                "mark": str(params.get("mark", f"[{dwg_type}.{dwg_id}]")),
                "scale": str(params.get("scale", "1:50")),
                "is_locked": bool(params.get("is_locked", False)),
                "is_up_to_date": True,
                "objects": []
            }
            self.drawings[dwg_id] = record
            self.active_drawing_id = dwg_id
            return record

        elif m in ("setactivedrawing", "set_active_drawing"):
            did = params.get("id")
            if did in self.drawings:
                self.active_drawing_id = did
                return True
            return False

        elif m in ("closeactivedrawing", "close_active_drawing"):
            save = bool(params.get("save_changes", True))
            self.active_drawing_id = None
            return True

        elif m in ("insertdrawingobject", "insert_drawing_object"):
            if not self.active_drawing_id or self.active_drawing_id not in self.drawings:
                # Auto-create active drawing if none exists
                self._execute_method("CreateDrawing", {"type": "GA", "name": "Default Drawing"})

            active = self.drawings[self.active_drawing_id]
            obj = dict(params)
            obj["id"] = len(active.get("objects", [])) + 1
            active.setdefault("objects", []).append(obj)
            return obj

        elif m in ("getdrawingobjects", "get_drawing_objects"):
            if self.active_drawing_id and self.active_drawing_id in self.drawings:
                return self.drawings[self.active_drawing_id].get("objects", [])
            return []

        else:
            raise NotImplementedError(f"Open API method '{method}' is not implemented.")

    def _run_tcp_server(self) -> None:
        """Handles incoming TCP socket connections on 127.0.0.1:55666."""
        try:
            self._tcp_server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self._tcp_server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self._tcp_server_socket.bind((self.tcp_host, self.tcp_port))
            self._tcp_server_socket.listen(10)
            self._tcp_server_socket.settimeout(0.5)

            while self._running:
                try:
                    conn, _ = self._tcp_server_socket.accept()
                except socket.timeout:
                    continue
                except Exception:
                    break

                t_client = threading.Thread(target=self._handle_tcp_client, args=(conn,), daemon=True)
                t_client.start()
        except Exception:
            pass

    def _handle_tcp_client(self, conn: socket.socket) -> None:
        """Processes line-delimited JSON-RPC requests from a TCP client."""
        conn.settimeout(10.0)
        buffer = ""
        try:
            with conn:
                while self._running:
                    chunk = conn.recv(4096)
                    if not chunk:
                        break
                    buffer += chunk.decode("utf-8", errors="replace")
                    while "\n" in buffer:
                        line, buffer = buffer.split("\n", 1)
                        line = line.strip()
                        if not line:
                            continue
                        response_str = self.dispatch_request(line)
                        conn.sendall((response_str + "\n").encode("utf-8"))
        except Exception:
            pass

    def _run_named_pipe_server(self) -> None:
        """Runs the Windows Named Pipe server loop using standard ctypes Win32 Named Pipe API."""
        try:
            import ctypes
            from ctypes import wintypes

            PIPE_ACCESS_DUPLEX = 0x00000003
            PIPE_TYPE_BYTE = 0x00000000
            PIPE_READMODE_BYTE = 0x00000000
            PIPE_WAIT = 0x00000000
            INVALID_HANDLE_VALUE = wintypes.HANDLE(-1).value

            k32 = ctypes.windll.kernel32
            k32.CreateNamedPipeW.restype = wintypes.HANDLE
            k32.CreateNamedPipeW.argtypes = [
                wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.DWORD,
                wintypes.DWORD, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID
            ]
            k32.ConnectNamedPipe.restype = wintypes.BOOL
            k32.ConnectNamedPipe.argtypes = [wintypes.HANDLE, wintypes.LPVOID]
            k32.DisconnectNamedPipe.restype = wintypes.BOOL
            k32.DisconnectNamedPipe.argtypes = [wintypes.HANDLE]
            k32.ReadFile.restype = wintypes.BOOL
            k32.ReadFile.argtypes = [wintypes.HANDLE, wintypes.LPVOID, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD), wintypes.LPVOID]
            k32.WriteFile.restype = wintypes.BOOL
            k32.WriteFile.argtypes = [wintypes.HANDLE, wintypes.LPCVOID, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD), wintypes.LPVOID]
            k32.FlushFileBuffers.restype = wintypes.BOOL
            k32.FlushFileBuffers.argtypes = [wintypes.HANDLE]
            k32.CloseHandle.restype = wintypes.BOOL
            k32.CloseHandle.argtypes = [wintypes.HANDLE]

            while self._running:
                h_pipe = k32.CreateNamedPipeW(
                    self.pipe_name,
                    PIPE_ACCESS_DUPLEX,
                    PIPE_TYPE_BYTE | PIPE_READMODE_BYTE | PIPE_WAIT,
                    255,  # max instances
                    65536, 65536,
                    50,
                    None
                )
                if h_pipe == INVALID_HANDLE_VALUE or h_pipe == -1:
                    time.sleep(0.5)
                    continue

                # Wait for client connection
                connected = k32.ConnectNamedPipe(h_pipe, None)
                if not connected and k32.GetLastError() != 535:  # ERROR_PIPE_CONNECTED = 535
                    k32.CloseHandle(h_pipe)
                    continue

                if not self._running:
                    k32.CloseHandle(h_pipe)
                    break

                # Launch thread to serve this pipe instance
                t = threading.Thread(target=self._handle_win_pipe, args=(h_pipe,), daemon=True)
                t.start()
        except Exception:
            pass

    def _handle_win_pipe(self, h_pipe: Any) -> None:
        """Serves a connected Windows named pipe handle."""
        import ctypes
        from ctypes import wintypes
        k32 = ctypes.windll.kernel32

        buf_size = 65536
        buf = ctypes.create_string_buffer(buf_size)
        bytes_read = wintypes.DWORD()
        bytes_written = wintypes.DWORD()
        accumulator = ""

        try:
            while self._running:
                success = k32.ReadFile(h_pipe, buf, buf_size, ctypes.byref(bytes_read), None)
                if not success or bytes_read.value == 0:
                    break

                raw = buf.raw[:bytes_read.value].decode("utf-8", errors="replace")
                accumulator += raw

                while "\n" in accumulator:
                    line, accumulator = accumulator.split("\n", 1)
                    line = line.strip()
                    if not line:
                        continue
                    resp_json = self.dispatch_request(line) + "\n"
                    resp_bytes = resp_json.encode("utf-8")
                    k32.WriteFile(h_pipe, resp_bytes, len(resp_bytes), ctypes.byref(bytes_written), None)
                    k32.FlushFileBuffers(h_pipe)
        finally:
            k32.DisconnectNamedPipe(h_pipe)
            k32.CloseHandle(h_pipe)
