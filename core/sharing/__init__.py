"""
core/sharing package for multi-user model sharing and conflict resolution.
"""

from core.sharing.sharing_protocol import SharingPacket, SharingProtocolEngine
from core.sharing.conflict_resolver import (
    ConflictResolver, SharingConflict, ConflictType, ResolutionStrategy
)

__all__ = [
    "SharingPacket",
    "SharingProtocolEngine",
    "ConflictResolver",
    "SharingConflict",
    "ConflictType",
    "ResolutionStrategy"
]
