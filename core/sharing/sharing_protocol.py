"""
core/sharing/sharing_protocol.py

High-performance, event-sourced Model Sharing protocol and WAL change packet serializer.
Manages sealed, cryptographically verified delta packets (.nextpkt), sequence ordering,
numbering reservation ranges, micro-lock releases, and baseline checkpoint snapshots.
Strictly zero-emoji, enterprise-grade openBIM collaboration.
"""

from __future__ import annotations
import json
import time
import hashlib
from pathlib import Path
from dataclasses import dataclass, asdict, field
from typing import List, Dict, Any, Optional, Tuple


@dataclass
class SharingPacket:
    """
    Represents an immutable, sealed delta transaction packet in the model sharing chain.
    """
    packet_id: str
    parent_packet_id: str
    project_id: str
    sequence_number: int
    author_id: int
    author_name: str
    timestamp: float
    comment: str
    transactions: List[Dict[str, Any]]
    numbering_reservations: Dict[str, List[int]] = field(default_factory=dict)
    locks_released: List[str] = field(default_factory=list)
    packet_hash: str = ""

    def calculate_hash(self) -> str:
        """Compute SHA-256 cryptographic digest of packet payload."""
        payload = {
            "parent": self.parent_packet_id,
            "project": self.project_id,
            "seq": self.sequence_number,
            "author_id": self.author_id,
            "author_name": self.author_name,
            "timestamp": self.timestamp,
            "comment": self.comment,
            "transactions": self.transactions,
            "numbering": self.numbering_reservations,
            "locks": self.locks_released
        }
        raw = json.dumps(payload, sort_keys=True).encode("utf-8")
        return hashlib.sha256(raw).hexdigest()

    def seal(self) -> None:
        """Computes and locks the packet hash."""
        self.packet_hash = self.calculate_hash()

    def verify_integrity(self) -> bool:
        """Validates that packet payload matches the cryptographic hash."""
        if not self.packet_hash:
            return False
        return self.packet_hash == self.calculate_hash()

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> SharingPacket:
        return cls(
            packet_id=data.get("packet_id", ""),
            parent_packet_id=data.get("parent_packet_id", "ROOT_GENESIS"),
            project_id=data.get("project_id", "PRJ-DEFAULT"),
            sequence_number=data.get("sequence_number", 1),
            author_id=data.get("author_id", 1),
            author_name=data.get("author_name", "Engineer"),
            timestamp=data.get("timestamp", time.time()),
            comment=data.get("comment", ""),
            transactions=data.get("transactions", []),
            numbering_reservations=data.get("numbering_reservations", {}),
            locks_released=data.get("locks_released", []),
            packet_hash=data.get("packet_hash", "")
        )


class SharingProtocolEngine:
    """
    Handles serialization, packaging, chain verification, and disk persistence
    for multi-user model sharing packets and snapshots.
    """

    def __init__(self, packets_dir: Optional[str | Path] = None):
        if packets_dir is None:
            from core.sync_server import get_default_sync_storage_dir
            self.packets_dir = get_default_sync_storage_dir() / "packets"
        else:
            self.packets_dir = Path(packets_dir)

        self.packets_dir.mkdir(parents=True, exist_ok=True)
        self.snapshots_dir = self.packets_dir / "snapshots"
        self.snapshots_dir.mkdir(parents=True, exist_ok=True)

    def create_packet(
        self,
        parent_packet_id: str,
        project_id: str,
        sequence_number: int,
        author_id: int,
        author_name: str,
        comment: str,
        transactions: List[Dict[str, Any]],
        numbering_reservations: Optional[Dict[str, List[int]]] = None,
        locks_released: Optional[List[str]] = None
    ) -> SharingPacket:
        """Create and seal a new SharingPacket."""
        ts = time.time()
        pkt_hash_seed = hashlib.sha256(f"{project_id}_{sequence_number}_{ts}_{author_id}".encode()).hexdigest()[:12]
        pkt_id = f"pkt_{sequence_number:05d}_{pkt_hash_seed}"

        pkt = SharingPacket(
            packet_id=pkt_id,
            parent_packet_id=parent_packet_id,
            project_id=project_id,
            sequence_number=sequence_number,
            author_id=author_id,
            author_name=author_name,
            timestamp=ts,
            comment=comment,
            transactions=transactions,
            numbering_reservations=numbering_reservations or {},
            locks_released=locks_released or []
        )
        pkt.seal()
        return pkt

    def save_packet(self, packet: SharingPacket, target_path: Optional[str | Path] = None) -> Path:
        """Save a sealed packet to .nextpkt JSON file."""
        if target_path is None:
            target_path = self.packets_dir / f"{packet.packet_id}.nextpkt"
        else:
            target_path = Path(target_path)

        target_path.parent.mkdir(parents=True, exist_ok=True)
        target_path.write_text(json.dumps(packet.to_dict(), indent=2), encoding="utf-8")
        return target_path

    def load_packet(self, file_path: str | Path) -> SharingPacket:
        """Load and parse a packet from disk."""
        p = Path(file_path)
        content = p.read_text(encoding="utf-8")
        data = json.loads(content)
        pkt = SharingPacket.from_dict(data)
        if not pkt.verify_integrity():
            raise ValueError(f"Packet integrity check failed for {p.name}: checksum mismatch.")
        return pkt

    def verify_packet_chain(self, packets: List[SharingPacket]) -> Tuple[bool, Optional[str]]:
        """
        Verifies that a list of packets forms a valid, contiguous, unbroken parent-child chain.
        """
        if not packets:
            return True, None

        for i, pkt in enumerate(packets):
            if not pkt.verify_integrity():
                return False, f"Packet {pkt.packet_id} failed cryptographic hash check."

            if i > 0:
                prev = packets[i - 1]
                if pkt.parent_packet_id != prev.packet_id:
                    return False, f"Chain break at packet {pkt.packet_id}: expected parent {prev.packet_id}, got {pkt.parent_packet_id}."
                if pkt.sequence_number != prev.sequence_number + 1:
                    return False, f"Sequence gap at packet {pkt.packet_id}: expected seq {prev.sequence_number + 1}, got {pkt.sequence_number}."

        return True, None

    def create_checkpoint_snapshot(
        self,
        project_id: str,
        last_packet_id: str,
        sequence_number: int,
        scene_objects: List[Dict[str, Any]],
        numbering_state: Optional[Dict[str, Any]] = None
    ) -> Path:
        """Save a complete model state snapshot for fast client synchronization."""
        snap_id = f"snapshot_seq_{sequence_number:05d}_{int(time.time())}.json"
        snap_file = self.snapshots_dir / snap_id

        data = {
            "project_id": project_id,
            "last_packet_id": last_packet_id,
            "sequence_number": sequence_number,
            "timestamp": time.time(),
            "objects_count": len(scene_objects),
            "scene_objects": scene_objects,
            "numbering_state": numbering_state or {}
        }

        snap_file.write_text(json.dumps(data, indent=2), encoding="utf-8")
        return snap_file

    def load_latest_snapshot(self) -> Optional[Dict[str, Any]]:
        """Load the most recent checkpoint snapshot if one exists."""
        snaps = sorted(self.snapshots_dir.glob("snapshot_seq_*.json"))
        if not snaps:
            return None
        latest = snaps[-1]
        try:
            return json.loads(latest.read_text(encoding="utf-8"))
        except Exception:
            return None
