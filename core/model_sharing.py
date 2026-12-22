"""
core/model_sharing.py

Multi-User Model Sharing, Event-Sourced Delta Sync, and Micro-Locking Engine.
Coordinates local WAL transactions, remote packet exchanges (Read-In / Write-Out),
element-level checkout locks, multi-user presence, numbering reservation ranges,
and intelligent 3-way conflict detection and resolution.
Strictly zero-emoji, enterprise-grade structural collaboration.
"""

from __future__ import annotations
import json
import time
import hashlib
from pathlib import Path
from dataclasses import dataclass, asdict, field
from typing import List, Dict, Any, Optional, Tuple, Union

from core.sync_server import ModelSyncEngine, ModelTransaction
from core.lock_manager import ElementLockManager, ElementLock
from core.sharing.sharing_protocol import SharingPacket, SharingProtocolEngine
from core.sharing.conflict_resolver import (
    ConflictResolver, SharingConflict, ConflictType, ResolutionStrategy
)


class ModelSharingManager:
    """
    Central Controller for Tekla Model Sharing, Write-Out commits, Read-In synchronization,
    granular element checkout micro-locking, numbering reservation, and conflict resolution.
    """
    def __init__(self,
                 storage_dir: Optional[str | Path] = None,
                 user_id: int = 1,
                 username: str = "Engineer_1",
                 role: str = "LEAD_ENGINEER",
                 project_id: str = "PRJ-DEFAULT") -> None:
        if storage_dir is None or storage_dir == "./sync_db":
            from core.sync_server import get_default_sync_storage_dir
            self.storage_dir = get_default_sync_storage_dir()
        else:
            self.storage_dir = Path(storage_dir)

        try:
            self.storage_dir.mkdir(parents=True, exist_ok=True)
        except Exception:
            from core.sync_server import get_default_sync_storage_dir
            self.storage_dir = get_default_sync_storage_dir()
            try:
                self.storage_dir.mkdir(parents=True, exist_ok=True)
            except Exception:
                pass

        self.user_id = user_id
        self.username = username
        self.role = role
        self.project_id = project_id

        # Internal Engines
        self.sync_engine = ModelSyncEngine(self.storage_dir)
        self.lock_mgr = ElementLockManager()
        self.protocol_engine = SharingProtocolEngine(self.storage_dir / "packets")
        self.conflict_resolver = ConflictResolver()

        # Local Uncommitted Queue & Remote Inbound Queue
        self.uncommitted_tx: List[ModelTransaction] = []
        self.pending_remote_packets: List[Dict[str, Any]] = []
        self.packet_history: List[Dict[str, Any]] = []
        self.active_conflicts: List[SharingConflict] = []

        # Handover Requests Queue
        self.handover_requests: List[Dict[str, Any]] = []

        # Numbering Reservations Registry: prefix -> list of (start, end)
        self.reserved_numbering_ranges: Dict[str, List[Tuple[int, int]]] = {}

        # Team Presence Registry
        self.active_users: Dict[str, Dict[str, Any]] = {}
        self.update_presence(
            user_id=self.user_id,
            username=self.username,
            role=self.role,
            color_hex="#06b6d4",
            status="ONLINE",
            current_view="3D Viewport"
        )

        # Network Simulation State
        self.is_connected: bool = True
        self.broker_endpoint: str = "cloud-sync.openbim.net:443"
        self.last_sync_timestamp: float = time.time()

        self._load_packet_history()

    def _load_packet_history(self) -> None:
        history_file = self.storage_dir / "packets_history.jsonl"
        if history_file.exists():
            for line in history_file.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    try:
                        self.packet_history.append(json.loads(line))
                    except Exception:
                        pass

    def update_presence(
        self,
        user_id: int | str,
        username: str,
        role: str = "DETAIL_ENGINEER",
        color_hex: str = "#10b981",
        status: str = "ONLINE",
        current_view: str = "3D Viewport"
    ) -> None:
        """Updates team member presence status and last activity timestamp."""
        self.active_users[str(user_id)] = {
            "user_id": user_id,
            "username": username,
            "role": role,
            "color_hex": color_hex,
            "status": status,
            "current_view": current_view,
            "last_active": time.time(),
            "locked_elements_count": len([l for l in self.lock_mgr.get_all_locks() if str(l.locked_by_id) == str(user_id)])
        }

    def get_active_users(self) -> List[Dict[str, Any]]:
        """Returns list of active collaborators sorted by last activity."""
        # Refresh locked element counts
        for uid, user_info in self.active_users.items():
            user_info["locked_elements_count"] = len(
                [l for l in self.lock_mgr.get_all_locks() if str(l.locked_by_id) == str(uid)]
            )
        return sorted(self.active_users.values(), key=lambda u: u["last_active"], reverse=True)

    def reserve_numbering_range(self, prefix: str, count: int = 50) -> Tuple[int, int]:
        """
        Reserves an exclusive numbering series range (e.g. B101 to B150) for this user
        to avoid part mark collisions across concurrent multi-user detailing teams.
        """
        pref = prefix.upper().strip() or "P"
        existing_ranges = self.reserved_numbering_ranges.get(pref, [])
        if existing_ranges:
            start_num = max(r[1] for r in existing_ranges) + 1
        else:
            start_num = 101

        end_num = start_num + count - 1
        alloc = (start_num, end_num)
        if pref not in self.reserved_numbering_ranges:
            self.reserved_numbering_ranges[pref] = []
        self.reserved_numbering_ranges[pref].append(alloc)
        return alloc

    def get_reserved_numbering_ranges(self) -> Dict[str, List[Tuple[int, int]]]:
        return self.reserved_numbering_ranges

    def record_local_change(self,
                            action: str,
                            element_id: int | str,
                            element_type: str,
                            data: Dict[str, Any]) -> ModelTransaction:
        """
        Records a local modeling change (INSERT, MODIFY, DELETE) into the uncommitted queue.
        Enforces micro-locking: if element is locked by another engineer, raises PermissionError.
        """
        elem_id_str = str(element_id)
        lock_info = self.lock_mgr.get_lock_info(elem_id_str)
        if lock_info and str(lock_info.locked_by_id) != str(self.user_id):
            raise PermissionError(
                f"Element [{element_id}] is locked by {lock_info.locked_by_name} "
                f"(User ID: {lock_info.locked_by_id}). Handover request required."
            )

        tx = self.sync_engine.record_transaction(
            action=action.upper(),
            element_id=int(element_id) if isinstance(element_id, int) or str(element_id).isdigit() else 0,
            element_type=element_type,
            data=data,
            author=self.username
        )
        self.uncommitted_tx.append(tx)
        return tx

    def acquire_lock(self,
                      element_id: int | str,
                      element_name: str,
                      color_hex: str = "#06b6d4") -> bool:
        """Locks an element for exclusive editing by current user."""
        return self.lock_mgr.lock_element(
            element_id=str(element_id),
            element_name=element_name,
            engineer_id=str(self.user_id),
            engineer_name=self.username,
            color_hex=color_hex
        )

    def release_lock(self, element_id: int | str) -> bool:
        """Releases an element lock owned by current user."""
        return self.lock_mgr.release_element(str(element_id), str(self.user_id))

    def request_handover(self, element_id: int | str) -> Dict[str, Any]:
        """Submits a handover request for an element locked by a teammate."""
        elem_str = str(element_id)
        lock = self.lock_mgr.get_lock_info(elem_str)
        target_name = lock.locked_by_name if lock else "Unknown"
        req = {
            "req_id": f"req_{int(time.time()*1000)}",
            "element_id": elem_str,
            "from_user_id": self.user_id,
            "from_username": self.username,
            "to_username": target_name,
            "timestamp": time.time(),
            "status": "PENDING"
        }
        self.handover_requests.append(req)
        return req

    def write_out(self, comment: str = "Model updates", release_locks: bool = False) -> Dict[str, Any]:
        """
        Commits local uncommitted transactions into a sealed cryptographic delta packet,
        writes it to disk, and broadcasts to team broker.
        """
        if not self.uncommitted_tx:
            return {"status": "NO_CHANGES", "packet_id": None, "tx_count": 0}

        ts = time.time()
        parent_id = self.packet_history[-1]["packet_id"] if self.packet_history else "ROOT_GENESIS"
        seq_num = len(self.packet_history) + 1

        released: List[str] = []
        if release_locks:
            my_locks = [l.element_id for l in self.lock_mgr.get_all_locks() if str(l.locked_by_id) == str(self.user_id)]
            for lid in my_locks:
                if self.lock_mgr.release_element(lid, str(self.user_id)):
                    released.append(lid)

        # Convert local numbering reservations for packet serialization
        num_res_export = {k: [list(r) for r in v] for k, v in self.reserved_numbering_ranges.items()}

        packet_obj = self.protocol_engine.create_packet(
            parent_packet_id=parent_id,
            project_id=self.project_id,
            sequence_number=seq_num,
            author_id=self.user_id,
            author_name=self.username,
            comment=comment,
            transactions=[asdict(t) for t in self.uncommitted_tx],
            numbering_reservations=num_res_export,
            locks_released=released
        )

        pkt_dict = packet_obj.to_dict()
        self.packet_history.append(pkt_dict)

        # Save packet file (.nextpkt) to storage
        self.protocol_engine.save_packet(packet_obj)

        # Append to persistent packet history file
        try:
            history_file = self.storage_dir / "packets_history.jsonl"
            with open(history_file, "a", encoding="utf-8") as f:
                f.write(json.dumps(pkt_dict) + "\n")
        except Exception:
            pass

        tx_count = len(self.uncommitted_tx)
        self.uncommitted_tx.clear()
        self.last_sync_timestamp = ts

        return {
            "status": "SUCCESS",
            "packet_id": packet_obj.packet_id,
            "sequence_number": seq_num,
            "tx_count": tx_count,
            "packet_hash": packet_obj.packet_hash,
            "locks_released": released
        }

    def stage_remote_packet(self, packet_dict: Dict[str, Any]) -> None:
        """Stages an incoming remote packet (from cloud/LAN broker) for Read-In."""
        self.pending_remote_packets.append(packet_dict)

    def get_incoming_diff(self) -> Dict[str, List[Dict[str, Any]]]:
        """
        Analyzes pending inbound packets and categorizes operations into
        added, modified, and deleted elements for 3D Visual Diff Inspection.
        """
        added: List[Dict[str, Any]] = []
        modified: List[Dict[str, Any]] = []
        deleted: List[Dict[str, Any]] = []

        for pkt in self.pending_remote_packets:
            for tx in pkt.get("transactions", []):
                act = tx.get("action", "").upper()
                elem_info = {
                    "element_id": tx.get("element_id"),
                    "element_type": tx.get("element_type"),
                    "author": tx.get("author", pkt.get("author_name")),
                    "timestamp": tx.get("timestamp", pkt.get("timestamp")),
                    "data": tx.get("data", {})
                }
                if act == "INSERT":
                    added.append(elem_info)
                elif act == "MODIFY":
                    modified.append(elem_info)
                elif act == "DELETE":
                    deleted.append(elem_info)

        return {
            "added": added,
            "modified": modified,
            "deleted": deleted,
            "total_changes": len(added) + len(modified) + len(deleted)
        }

    def _normalize_txs(self, raw_txs: List[Dict[str, Any]], author: str = "Remote User", ts: Optional[float] = None) -> List[Dict[str, Any]]:
        norm = []
        now_t = ts or time.time()
        for i, item in enumerate(raw_txs):
            d = dict(item)
            if "tx_id" not in d or not d["tx_id"]:
                d["tx_id"] = f"tx_{int(now_t*1000)}_{i}_{d.get('element_id', 0)}"
            if "author" not in d or not d["author"]:
                d["author"] = author
            if "timestamp" not in d or not d["timestamp"]:
                d["timestamp"] = now_t
            if "action" not in d:
                d["action"] = "MODIFY"
            if "element_type" not in d:
                d["element_type"] = "ELEMENT"
            if "data" not in d:
                d["data"] = {}
            norm.append(d)
        return norm

    def read_in(
        self,
        scene_objects: Optional[List[Dict[str, Any]]] = None,
        auto_resolve_strategy: Optional[ResolutionStrategy] = None
    ) -> Dict[str, Any]:
        """
        Applies pending remote packets to the local database and scene objects.
        Performs conflict detection against local uncommitted changes:
        - If conflicts exist and auto_resolve_strategy is set, automatically resolves.
        - If conflicts exist and no strategy is set, saves active_conflicts and returns CONFLICTS_DETECTED.
        - If no conflicts exist, applies transactions cleanly.
        """
        if not self.pending_remote_packets:
            return {"status": "UP_TO_DATE", "applied_packets": 0, "applied_transactions": 0, "conflicts": 0}

        # 1. Detect conflicts with local uncommitted transactions
        conflicts = self.conflict_resolver.detect_conflicts(
            local_transactions=self.uncommitted_tx,
            remote_packets=self.pending_remote_packets,
            current_scene=scene_objects
        )

        if conflicts and auto_resolve_strategy is None:
            self.active_conflicts = conflicts
            return {
                "status": "CONFLICTS_DETECTED",
                "conflicts": [c.to_dict() for c in conflicts],
                "conflict_count": len(conflicts),
                "pending_packet_count": len(self.pending_remote_packets)
            }

        # If conflicts exist with auto-strategy, resolve them
        conflicts_resolved_count = 0
        if conflicts and auto_resolve_strategy is not None:
            self.conflict_resolver.resolve_all(conflicts, auto_resolve_strategy)
            conflicts_resolved_count = len(conflicts)
            if scene_objects is not None:
                self.conflict_resolver.apply_resolutions_to_scene(conflicts, scene_objects)
            # Remove resolved elements from uncommitted queue
            resolved_eids = {c.element_id for c in conflicts}
            self.uncommitted_tx = [t for t in self.uncommitted_tx if t.element_id not in resolved_eids]

        # 2. Apply remote packets
        applied_pkts = 0
        applied_txs = 0

        conflicting_eids = {c.element_id for c in conflicts}

        for pkt in self.pending_remote_packets:
            raw_txs = self._normalize_txs(pkt.get("transactions", []), pkt.get("author_name", "Remote User"), pkt.get("timestamp"))
            self.sync_engine.apply_remote_packet(raw_txs)
            applied_pkts += 1
            applied_txs += len(raw_txs)

            # Release locks freed by remote author
            for rel_id in pkt.get("locks_released", []):
                self.lock_mgr.release_element(rel_id)

            # Synchronize remote numbering reservations
            for pref, ranges in pkt.get("numbering_reservations", {}).items():
                if pref not in self.reserved_numbering_ranges:
                    self.reserved_numbering_ranges[pref] = []
                for r in ranges:
                    tuple_r = (r[0], r[1])
                    if tuple_r not in self.reserved_numbering_ranges[pref]:
                        self.reserved_numbering_ranges[pref].append(tuple_r)

            # Replay non-conflicting transactions into scene
            if scene_objects is not None:
                for tx in raw_txs:
                    if tx.get("element_id") not in conflicting_eids:
                        self._apply_tx_to_scene(tx, scene_objects)

            self.packet_history.append(pkt)

        self.pending_remote_packets.clear()
        self.active_conflicts.clear()
        self.last_sync_timestamp = time.time()

        return {
            "status": "SUCCESS",
            "applied_packets": applied_pkts,
            "applied_transactions": applied_txs,
            "conflicts_resolved": conflicts_resolved_count
        }

    def resolve_active_conflicts(
        self,
        resolutions: Dict[str, ResolutionStrategy],
        scene_objects: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        """
        Applies user-selected conflict resolution strategies and finishes Read-In.
        """
        if not self.active_conflicts:
            return {"status": "NO_ACTIVE_CONFLICTS", "resolved_count": 0}

        for c in self.active_conflicts:
            strat = resolutions.get(c.conflict_id, ResolutionStrategy.MERGE_ATTRIBUTES)
            self.conflict_resolver.resolve(c, strat)

        if scene_objects is not None:
            self.conflict_resolver.apply_resolutions_to_scene(self.active_conflicts, scene_objects)

        resolved_eids = {c.element_id for c in self.active_conflicts}
        self.uncommitted_tx = [t for t in self.uncommitted_tx if t.element_id not in resolved_eids]

        # Apply remaining non-conflicting transactions from pending packets
        applied_pkts = 0
        applied_txs = 0
        for pkt in self.pending_remote_packets:
            raw_txs = self._normalize_txs(pkt.get("transactions", []), pkt.get("author_name", "Remote User"), pkt.get("timestamp"))
            self.sync_engine.apply_remote_packet(raw_txs)
            applied_pkts += 1
            applied_txs += len(raw_txs)

            if scene_objects is not None:
                for tx in raw_txs:
                    if tx.get("element_id") not in resolved_eids:
                        self._apply_tx_to_scene(tx, scene_objects)

            self.packet_history.append(pkt)

        count = len(self.active_conflicts)
        self.pending_remote_packets.clear()
        self.active_conflicts.clear()
        self.last_sync_timestamp = time.time()

        return {
            "status": "SUCCESS",
            "resolved_count": count,
            "applied_packets": applied_pkts,
            "applied_transactions": applied_txs
        }

    def _apply_tx_to_scene(self, tx: Dict[str, Any], scene_objects: List[Dict[str, Any]]) -> None:
        """Applies a single transaction to the in-memory scene objects array."""
        act = tx.get("action", "").upper()
        eid = tx.get("element_id")
        data = tx.get("data", {})

        if act == "INSERT":
            new_obj = dict(data)
            if "id" not in new_obj and eid:
                new_obj["id"] = eid
            existing_idx = next((i for i, o in enumerate(scene_objects) if o.get("id") == new_obj.get("id")), None)
            if existing_idx is not None:
                scene_objects[existing_idx] = new_obj
            else:
                scene_objects.append(new_obj)

        elif act == "MODIFY":
            existing = next((o for o in scene_objects if o.get("id") == eid), None)
            if existing:
                existing.update(data)

        elif act == "DELETE":
            idx = next((i for i, o in enumerate(scene_objects) if o.get("id") == eid), None)
            if idx is not None:
                scene_objects.pop(idx)

    def get_sync_status(self) -> Dict[str, Any]:
        """Provides high-level metrics for UI collaboration status pills."""
        my_locks = [l for l in self.lock_mgr.get_all_locks() if str(l.locked_by_id) == str(self.user_id)]
        team_locks = [l for l in self.lock_mgr.get_all_locks() if str(l.locked_by_id) != str(self.user_id)]

        return {
            "connected": self.is_connected,
            "broker": self.broker_endpoint,
            "uncommitted_count": len(self.uncommitted_tx),
            "pending_packet_count": len(self.pending_remote_packets),
            "active_conflicts_count": len(self.active_conflicts),
            "my_locks_count": len(my_locks),
            "team_locks_count": len(team_locks),
            "active_users_count": len(self.active_users),
            "total_packets": len(self.packet_history),
            "last_sync_timestamp": self.last_sync_timestamp
        }
