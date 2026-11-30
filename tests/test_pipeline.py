from dedup import TTLCache
from filters import matches_keywords
from ticket_parser import extract_details
from notifier import format_message, send_message
from unittest.mock import patch

def test_cache_expiry_and_capacity():
    now = [0]
    cache = TTLCache(2, 10, lambda: now[0])
    for key in "abc":
        cache.add(key)
    assert "a" not in cache and "b" in cache
    now[0] = 10
    assert "b" not in cache

def test_filter():
    assert matches_keywords("JAY CHOU", "", ["Jay Chou"])
    assert not matches_keywords("other", "", ["周杰倫"])
    assert matches_keywords("", "", [])

def test_parser():
    assert extract_details("日期：12/31 票價：3,880 張數：2張") == {
        "date": "12/31", "price": "3,880", "quantity": "2"}
    assert extract_details("未知") == {}

def test_notification():
    assert "周杰倫" in format_message("周杰倫", "張數：2張", "https://example.com")
    with patch("notifier.requests.post") as post:
        post.return_value.json.return_value = {"ok": False}
        assert not send_message("token", "chat", "message")
        post.return_value.json.return_value = {"ok": True}
        assert send_message("token", "chat", "message")
