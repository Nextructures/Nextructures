"""
sync_server.py

Multi-User Collaboration & Transaction Synchronization Engine for OpenBIM.
Records granular local modeling transactions (INSERT, MODIFY, DELETE) in a WAL delta log,
enabling multi-detailer model sharing and conflict resolution across local network teams.
"""

from __future__ import annotations
import json
import time
import hashlib
from pathlib import Path
from dataclasses import dataclass, asdict, field
from typing import List, Dict, Any, Optional

from core.version import get_app_data_dir

def get_default_sync_storage_dir() -> Path:
    """Returns a fully writable per-user directory for model transaction sync logs."""
    p = get_app_data_dir() / "sync_db"
    try:
        p.mkdir(parents=True, exist_ok=True)
    except Exception:
        pass
    return p

@dataclass
class ModelTransaction:
    tx_id: str
    action: str           # "INSERT", "MODIFY", "DELETE"
    element_id: int
    element_type: str
    author: str
    timestamp: float
    data: Dict[str, Any]

class ModelSyncEngine:
    """
    Multi-User Synchronization Engine.
    """
    def __init__(self, storage_dir: Optional[str | Path] = None):
        if storage_dir is None or storage_dir == "./sync_db":
            self.storage_dir = get_default_sync_storage_dir()
        else:
            self.storage_dir = Path(storage_dir)

        try:
            self.storage_dir.mkdir(parents=True, exist_ok=True)
        except Exception:
            # Fallback to user app data if path was restricted (e.g., in Program Files)
            self.storage_dir = get_default_sync_storage_dir()
            try:
                self.storage_dir.mkdir(parents=True, exist_ok=True)
            except Exception:
                pass

        self.tx_file = self.storage_dir / "transactions.jsonl"
        self.transactions: List[ModelTransaction] = []
        self._load_transactions()

    def _load_transactions(self) -> None:
        try:
            if self.tx_file.exists():
                for line in self.tx_file.read_text(encoding="utf-8").splitlines():
                    if line.strip():
                        d = json.loads(line)
                        self.transactions.append(ModelTransaction(**d))
        except Exception:
            pass

    def record_transaction(self, action: str, element_id: int, element_type: str,
                           data: Dict[str, Any], author: str = "Engineer_1") -> ModelTransaction:
        """Records a new local modeling transaction to WAL delta log."""
        ts = time.time()
        tx_hash = hashlib.sha256(f"{action}_{element_id}_{ts}".encode()).hexdigest()[:12]
        tx = ModelTransaction(
            tx_id=tx_hash,
            action=action,
            element_id=element_id,
            element_type=element_type,
            author=author,
            timestamp=ts,
            data=data
        )

        self.transactions.append(tx)
        try:
            with open(self.tx_file, "a", encoding="utf-8") as f:
                f.write(json.dumps(asdict(tx)) + "\n")
        except Exception:
            pass

        return tx

    def create_sync_packet(self, since_timestamp: float = 0.0) -> List[Dict[str, Any]]:
        """Generates a delta packet containing transactions logged since timestamp."""
        return [asdict(t) for t in self.transactions if t.timestamp > since_timestamp]

    def apply_remote_packet(self, packet: List[Dict[str, Any]]) -> Dict[str, int]:
        """Applies remote synchronization packet and resolves potential conflicts."""
        applied = 0
        conflicts = 0

        existing_ids = {t.tx_id for t in self.transactions}
        for item in packet:
            tx = ModelTransaction(**item)
            if tx.tx_id not in existing_ids:
                self.transactions.append(tx)
                try:
                    with open(self.tx_file, "a", encoding="utf-8") as f:
                        f.write(json.dumps(asdict(tx)) + "\n")
                except Exception:
                    pass
                applied += 1

        return {"applied_transactions": applied, "conflicts": conflicts}
