from unittest.mock import Mock

from app.services import cache_service


def test_disabled_cache_skips_database_and_redis(monkeypatch):
    db = Mock()
    redis = Mock()
    monkeypatch.setattr(cache_service, "CACHE_ENABLED", False)
    monkeypatch.setattr(cache_service, "redis_client", redis)

    key = cache_service.build_cache_key(db, "Question", "quick", None, 5, 1, owner_id=1)
    assert key is None
    assert cache_service.get_cached_response(key) is None
    cache_service.cache_response(key, {"answer": "Answer"})

    db.execute.assert_not_called()
    assert redis.mock_calls == []


def test_cache_key_changes_with_conversation_and_index(monkeypatch):
    db = Mock()
    rows = db.execute.return_value.all
    rows.return_value = [(1, "hash", 3)]
    monkeypatch.setattr(cache_service, "CACHE_ENABLED", True)

    key = cache_service.build_cache_key(db, "Question", "quick", None, 5, 1, owner_id=1)
    assert key == cache_service.build_cache_key(db, "Question", "quick", None, 5, 1, owner_id=1)
    assert key != cache_service.build_cache_key(db, "Question", "quick", None, 5, 2, owner_id=1)
    assert key != cache_service.build_cache_key(db, "Question", "quick", None, 5, 1, owner_id=2)

    rows.return_value = [(1, "hash", 4)]
    assert key != cache_service.build_cache_key(db, "Question", "quick", None, 5, 1, owner_id=1)
