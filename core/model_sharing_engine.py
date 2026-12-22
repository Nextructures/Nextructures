"""core/model_sharing_engine.py
Tekla Structures 2022 Model Sharing Packet Architecture & Transaction Journal (Tekla.DataSharing Parity).
Implements baseline packets, incremental delta packets, Write In (publish) and Read Out (fetch & merge).
Strictly adheres to Zero-Emoji Policy.
"""

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional, Tuple
import datetime
import json
import hashlib

@dataclass
class ObjectMutation:
    """Represents an atomic creation, modification, or deletion of a model object."""
    object_id: Any
    mutation_type: str                 # "ADD", "MODIFY", "DELETE"
    object_type: str                   # "Beam", "Column", "Plate", "Rebar", "Connection"
    payload: Dict[str, Any]            # Snapshot of object properties

@dataclass
class SharingPacket:
    """Individual incremental or baseline packet in Tekla Model Sharing."""
    packet_id: int
    packet_type: str                   # "BASELINE", "INCREMENTAL"
    author: str
    timestamp: str
    comment: str
    mutations: List[ObjectMutation] = field(default_factory=list)
    checksum: str = ""

    def calculate_checksum(self) -> str:
        s = f"{self.packet_id}:{self.packet_type}:{self.author}:{self.timestamp}:{len(self.mutations)}"
        self.checksum = hashlib.sha256(s.encode("utf-8")).hexdigest()[:16]
        return self.checksum

class ModelSharingEngine:
    """Manages local transaction journal and synchronization with cloud repository."""

    def __init__(self, model_guid: str = "tekla-model-001", user_email: str = "engineer@openbim.org"):
        self.model_guid = model_guid
        self.user_email = user_email
        self.uncommitted_changes: List[ObjectMutation] = []
        self.packets_history: List[SharingPacket] = []
        self.current_packet_id = 0
        self.live_model_state: Dict[Any, Dict[str, Any]] = {}

    def record_change(self, object_id: Any, mutation_type: str, object_type: str, payload: Dict[str, Any]):
        """Records a local change into the pending transaction journal."""
        mut = ObjectMutation(
            object_id=object_id,
            mutation_type=mutation_type.upper(),
            object_type=object_type,
            payload=payload,
        )
        self.uncommitted_changes.append(mut)

    def write_in(self, comment: str = "Standard update") -> Optional[SharingPacket]:
        """Publishes pending local changes as a new incremental sharing packet (Write In)."""
        if not self.uncommitted_changes:
            return None
            
        self.current_packet_id += 1
        now_str = datetime.datetime.now(datetime.timezone.utc).isoformat()
        
        pkt_type = "BASELINE" if self.current_packet_id == 1 else "INCREMENTAL"
        packet = SharingPacket(
            packet_id=self.current_packet_id,
            packet_type=pkt_type,
            author=self.user_email,
            timestamp=now_str,
            comment=comment,
            mutations=list(self.uncommitted_changes),
        )
        packet.calculate_checksum()
        self.packets_history.append(packet)
        
        # Apply mutations to live model state
        for mut in self.uncommitted_changes:
            if mut.mutation_type in ("ADD", "MODIFY"):
                self.live_model_state[mut.object_id] = mut.payload
            elif mut.mutation_type == "DELETE":
                self.live_model_state.pop(mut.object_id, None)
                
        self.uncommitted_changes.clear()
        return packet

    def read_out(self, incoming_packets: List[SharingPacket]) -> int:
        """Downloads and merges remote packets from cloud into local model state (Read Out)."""
        applied_count = 0
        for pkt in incoming_packets:
            if pkt.packet_id > self.current_packet_id:
                for mut in pkt.mutations:
                    if mut.mutation_type in ("ADD", "MODIFY"):
                        self.live_model_state[mut.object_id] = mut.payload
                    elif mut.mutation_type == "DELETE":
                        self.live_model_state.pop(mut.object_id, None)
                    applied_count += 1
                self.packets_history.append(pkt)
                self.current_packet_id = pkt.packet_id
        return applied_count

model_sharing_engine = ModelSharingEngine()
