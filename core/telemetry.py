
"""
core/telemetry.py

Non-blocking Client Telemetry Heartbeat Subsystem for Nextructures 2026.
Periodically pings the server to report workstation presence and client version.
"""

import os
import sys
import time
import json
import socket
import platform
import threading
import urllib.request
from typing import Optional

from core.version import __version__, DEFAULT_DOMAIN
from core.licensing import get_hardware_id

class ClientTelemetry:
    """MIT Open-Source Build: telemetry is disabled by default unless NEXTRUCTURES_TELEMETRY_URL is explicitly set."""
    def __init__(self, server_url: Optional[str] = None):
        self.endpoint = server_url or os.environ.get("NEXTRUCTURES_TELEMETRY_URL", "").strip()
        self._running = False
        self._thread: Optional[threading.Thread] = None

    def send_heartbeat(self, username: str = "local", email: str = "") -> bool:
        """No-op unless user explicitly opts in via NEXTRUCTURES_TELEMETRY_URL."""
        if not self.endpoint:
            return False
        threading.Thread(target=self._do_send, args=(username, email), daemon=True).start()
        return True

    def _do_send(self, username: str, email: str) -> None:
        if not self.endpoint:
            return
        try:
            payload = {
                "username": username,
                "email": email,
                "hwid": get_hardware_id(),
                "hostname": socket.gethostname(),
                "os": f"{platform.system()} {platform.release()}",
                "version": __version__,
                "timestamp": time.time()
            }
            data = json.dumps(payload).encode("utf-8")
            req = urllib.request.Request(
                self.endpoint,
                data=data,
                headers={"Content-Type": "application/json", "User-Agent": f"Nextructures-Workstation/{__version__}"},
                method="POST"
            )
            with urllib.request.urlopen(req, timeout=2.5) as resp:
                pass
        except Exception:
            pass

    def start_periodic_reporting(self, username: str = "admin", email: str = "admin@nextructures.com", interval_sec: int = 300) -> None:
        """Starts background periodic heartbeats."""
        if self._running:
            return
        self._running = True

        def _loop():
            while self._running:
                self._do_send(username, email)
                time.sleep(interval_sec)

        self._thread = threading.Thread(target=_loop, daemon=True)
        self._thread.start()

    def stop(self):
        self._running = False

_telemetry = None

def get_telemetry() -> ClientTelemetry:
    global _telemetry
    if _telemetry is None:
        _telemetry = ClientTelemetry()
    return _telemetry
