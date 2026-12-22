import pytest
from core.auth_security import AuthManager
from core.social_engine import SocialEngine

def test_auth_manager():
    auth = AuthManager()
    ok, msg = auth.register_user("test_user", "test@openbim.com", "Password123!")
    assert ok is True

    # Duplicate registration rejection
    ok_dup, msg_dup = auth.register_user("test_user2", "test@openbim.com", "Password123!")
    assert ok_dup is False

    # Login verification
    session, l_msg = auth.login("test@openbim.com", "Password123!")
    assert session is not None
    assert session.username == "test_user"

    # Wrong password rejection
    bad_session, b_msg = auth.login("test@openbim.com", "WrongPwd")
    assert bad_session is None

def test_social_engine():
    social = SocialEngine()
    recs = social.get_people_you_may_know()
    assert len(recs) > 0
    assert recs[0].affinity_score > 0

    post = social.create_post("Alex Mercer", "Lead Structural Engineer", "#0284c7", "Test activity wall post")
    assert post.author == "Alex Mercer"
    assert len(social.posts) > 0

    ok = social.add_comment(post.post_id, "Elena Rostova", "Test comment")
    assert ok is True
    assert len(post.comments) == 1
