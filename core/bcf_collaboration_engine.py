"""core/bcf_collaboration_engine.py
Tekla Structures 2022 BCF 2.1 / 3.0 Collaboration Engine (Trimble Connect Parity).
Serializes and parses BCF topics, viewpoints, camera coordinate vectors, and component selections.
Strictly adheres to Zero-Emoji Policy.
"""

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional, Tuple
import datetime
import json
import uuid

@dataclass
class BcfComment:
    """Individual comment on a BCF topic."""
    comment_guid: str
    author: str
    date: str
    comment_text: str

@dataclass
class BcfViewpoint:
    """3D camera viewpoint associated with a BCF issue."""
    viewpoint_guid: str
    camera_pos: Tuple[float, float, float]
    camera_dir: Tuple[float, float, float]
    camera_up: Tuple[float, float, float]
    selected_guids: List[str] = field(default_factory=list)
    hidden_guids: List[str] = field(default_factory=list)

@dataclass
class BcfTopic:
    """Standard buildingSMART BCF Topic."""
    topic_guid: str
    title: str
    description: str
    author: str
    creation_date: str
    status: str = "Open"               # "Open", "In Progress", "Resolved", "Closed"
    priority: str = "Normal"           # "Low", "Normal", "High", "Critical"
    assigned_to: str = ""
    stage: str = "Fabrication Detailing"
    viewpoints: List[BcfViewpoint] = field(default_factory=list)
    comments: List[BcfComment] = field(default_factory=list)

class BcfCollaborationEngine:
    """Manages BCF issue tracking and serialization for Trimble Connect / Revizto."""

    def __init__(self):
        self.topics: Dict[str, BcfTopic] = {}

    def create_topic(
        self,
        title: str,
        description: str,
        author: str,
        priority: str = "Normal",
        camera_pos: Tuple[float, float, float] = (10000.0, 10000.0, 5000.0),
        camera_dir: Tuple[float, float, float] = (-0.577, -0.577, -0.577),
        selected_guids: Optional[List[str]] = None,
    ) -> BcfTopic:
        t_guid = str(uuid.uuid4())
        vp_guid = str(uuid.uuid4())
        now_str = datetime.datetime.now(datetime.timezone.utc).isoformat()
        
        vp = BcfViewpoint(
            viewpoint_guid=vp_guid,
            camera_pos=camera_pos,
            camera_dir=camera_dir,
            camera_up=(0.0, 0.0, 1.0),
            selected_guids=selected_guids or [],
        )
        
        topic = BcfTopic(
            topic_guid=t_guid,
            title=title,
            description=description,
            author=author,
            creation_date=now_str,
            priority=priority,
            viewpoints=[vp],
        )
        self.topics[t_guid] = topic
        return topic

    def add_comment(self, topic_guid: str, author: str, comment_text: str) -> Optional[BcfComment]:
        if topic_guid in self.topics:
            c_guid = str(uuid.uuid4())
            now_str = datetime.datetime.now(datetime.timezone.utc).isoformat()
            comment = BcfComment(comment_guid=c_guid, author=author, date=now_str, comment_text=comment_text)
            self.topics[topic_guid].comments.append(comment)
            return comment
        return None

    def export_bcf_json(self) -> str:
        """Serializes all topics into standardized BCF JSON payload."""
        data = []
        for t in self.topics.values():
            data.append({
                "guid": t.topic_guid,
                "title": t.title,
                "description": t.description,
                "author": t.author,
                "date": t.creation_date,
                "status": t.status,
                "priority": t.priority,
                "viewpoints": [
                    {
                        "guid": vp.viewpoint_guid,
                        "camera_pos": vp.camera_pos,
                        "camera_dir": vp.camera_dir,
                        "selected_components": vp.selected_guids,
                    }
                    for vp in t.viewpoints
                ],
                "comments": [
                    {"author": c.author, "date": c.date, "text": c.comment_text}
                    for c in t.comments
                ]
            })
        return json.dumps(data, indent=2)

bcf_collaboration_engine = BcfCollaborationEngine()
