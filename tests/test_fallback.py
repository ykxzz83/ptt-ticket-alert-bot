from unittest.mock import patch
import requests
import app
from dedup import TTLCache

def test_forbidden_article_fallback(monkeypatch):
    monkeypatch.setattr(app, "processed", TTLCache())
    monkeypatch.setattr(app, "article_blocked_until", 0)
    monkeypatch.setattr(app, "KEYWORDS", [])
    response = requests.Response()
    response.status_code = 403
    entries = [{"title": "ticket", "link": "https://example.com/1", "summary": "<p>票價：500</p>"},
               {"title": "ticket 2", "link": "https://example.com/2"}]
    with patch("app.fetch_feed", return_value=entries), patch("app.fetch_article", side_effect=requests.HTTPError(response=response)) as article, patch("app.send_message", return_value=True) as send:
        stats = app.process_feed()
        assert stats["sent"] == 2 and stats["fallback"] == 2
        assert article.call_count == 1
        assert "RSS 摘要通知" in send.call_args_list[0].args[2]
        assert "500" in send.call_args_list[0].args[2]
        assert app.process_feed()["sent"] == 0

def test_unmatched_fallback_remains_eligible(monkeypatch):
    monkeypatch.setattr(app, "processed", TTLCache())
    monkeypatch.setattr(app, "article_blocked_until", float("inf"))
    monkeypatch.setattr(app, "KEYWORDS", ["Jay Chou"])
    link = "https://example.com/3"
    with patch("app.fetch_feed", return_value=[{"title": "ticket", "link": link}]), patch("app.send_message") as send:
        assert app.process_feed()["uncertain"] == 1
        assert link not in app.processed
        send.assert_not_called()
