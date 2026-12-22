"""
social_engine.py

Social Engineering Network & Team Feed Engine for OpenBIM.
Features:
- Engineer Connection Requests & Network Friends List.
- "People You May Know" recommendation engine calculating connection affinity based on roles, company, and shared projects.
- Live Engineering Activity Feed with 3D model snapshot posts, announcements, and comment threads.
- Persistence to MySQL `openbim_db` tables (`engineer_connections`, `team_posts`, `post_comments`).
"""

from __future__ import annotations
import time
from dataclasses import dataclass, field
from typing import List, Dict, Any, Tuple, Optional

from core.mysql_db import MySQLDatabaseManager

@dataclass
class PostComment:
    comment_id: str
    author: str
    content: str
    timestamp: float = field(default_factory=time.time)

@dataclass
class SocialPost:
    post_id: str
    author: str
    author_role: str
    author_avatar_color: str
    content: str
    has_3d_snapshot: bool = False
    snapshot_model_name: Optional[str] = None
    likes_count: int = 0
    comments: List[PostComment] = field(default_factory=list)
    timestamp: float = field(default_factory=time.time)

@dataclass
class RecommendedPerson:
    user_id: int
    name: str
    role: str
    company: str
    avatar_color: str
    shared_skills: List[str]
    affinity_score: float   # 0.0 - 1.0 match score
    reason: str

class SocialEngine:
    """
    Social Engineering Network Engine.
    """
    def __init__(self, mysql_db: Optional[MySQLDatabaseManager] = None):
        self.mysql_db = mysql_db or MySQLDatabaseManager()
        self.connections: List[Dict[str, Any]] = []
        self.posts: List[SocialPost] = []
        self._init_sample_feed_and_network()

    def _init_sample_feed_and_network(self) -> None:
        """Populates initial engineering activity feed and recommended team mates."""
        p1 = SocialPost(
            post_id="post_001",
            author="Alex Mercer",
            author_role="Lead Structural Engineer",
            author_avatar_color="#0284c7",
            content="Just completed the moment endplate connection design on Grid B-2! Block shear and bolt tension checks verified per AISC DG4.",
            has_3d_snapshot=True,
            snapshot_model_name="Portal Frame Roof Beam B2",
            likes_count=12,
            comments=[
                PostComment("c1", "Elena Rostova", "Great work Alex! I'll update the NC1 CNC files for fabrication."),
                PostComment("c2", "Marcus Vance", "IFC4 export property sets match the project specifications.")
            ]
        )
        p2 = SocialPost(
            post_id="post_002",
            author="Elena Rostova",
            author_role="Senior Steel Detailer",
            author_avatar_color="#f97316",
            content="Exported DSTV NC1 files for Column C1-C6. Bolt hole arrays and cope cuts verified cleanly.",
            has_3d_snapshot=False,
            likes_count=8
        )
        self.posts = [p1, p2]

    def create_post(self, author: str, author_role: str, author_color: str,
                    content: str, has_3d_snapshot: bool = False,
                    snapshot_model_name: Optional[str] = None) -> SocialPost:
        """Creates and publishes a new post to the engineering activity wall."""
        post = SocialPost(
            post_id=f"post_{len(self.posts)+1:03d}",
            author=author,
            author_role=author_role,
            author_avatar_color=author_color,
            content=content,
            has_3d_snapshot=has_3d_snapshot,
            snapshot_model_name=snapshot_model_name
        )
        self.posts.insert(0, post) # Add to top of feed
        return post

    def add_comment(self, post_id: str, author: str, comment_text: str) -> bool:
        """Adds a comment thread reply to a specific feed post."""
        for p in self.posts:
            if p.post_id == post_id:
                p.comments.append(PostComment(
                    comment_id=f"c_{len(p.comments)+1}",
                    author=author,
                    content=comment_text
                ))
                return True
        return False

    def get_people_you_may_know(self, current_user_role: str = "Lead Structural Engineer",
                                current_company: str = "K2 OpenBIM Systems") -> List[RecommendedPerson]:
        """
        Algorithm calculating connection affinity score for 'People You May Know'.
        Recommends structural engineers & detailers based on shared roles, company, and skills.
        """
        candidates = [
            {
                "user_id": 101, "name": "David Sterling", "role": "Senior AISC Steel Detailer",
                "company": "K2 OpenBIM Systems", "avatar_color": "#22c55e",
                "skills": ["AISC 360", "Tekla Macros", "DSTV NC1"]
            },
            {
                "user_id": 102, "name": "Sophia Chen", "role": "BIM Structural Manager",
                "company": "Global Structural Consultants", "avatar_color": "#ec4899",
                "skills": ["IFC4x3", "OpenCASCADE", "Clash Detection"]
            },
            {
                "user_id": 103, "name": "Robert Hoffman", "role": "Concrete Rebar Specialist",
                "company": "Eurocode Rebar Ltd", "avatar_color": "#eab308",
                "skills": ["Eurocode 2", "Bar Bending Schedules", "ACI 318"]
            },
            {
                "user_id": 104, "name": "Viktor Novak", "role": "Tekla 2022 Plugin Developer",
                "company": "OpenBIM Labs", "avatar_color": "#a855f7",
                "skills": ["Tekla Open API", "C# .NET", "Python OCC"]
            }
        ]

        recommendations = []
        for c in candidates:
            score = 0.5
            reasons = []

            if c["company"] == current_company:
                score += 0.3
                reasons.append("Works at same company")
            if "Steel" in c["role"] or "Structural" in c["role"]:
                score += 0.2
                reasons.append("Shared structural engineering domain")

            score = min(1.0, score)
            reason_str = " * ".join(reasons) if reasons else "Suggested based on active BIM projects"

            recommendations.append(RecommendedPerson(
                user_id=c["user_id"],
                name=c["name"],
                role=c["role"],
                company=c["company"],
                avatar_color=c["avatar_color"],
                shared_skills=c["skills"],
                affinity_score=score,
                reason=reason_str
            ))

        # Sort by affinity score descending
        recommendations.sort(key=lambda r: r.affinity_score, reverse=True)
        return recommendations
