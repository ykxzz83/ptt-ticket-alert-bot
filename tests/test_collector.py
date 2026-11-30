from unittest.mock import patch
import pytest
from collector import fetch_feed

@pytest.mark.parametrize("feed, expected", [
    ({"bozo": 1, "bozo_exception": ValueError(), "entries": [{"title": "ticket"}]}, 1),
    ({"bozo": 0, "version": "atom10", "entries": []}, 0),
])
def test_usable_feed(feed, expected):
    from feedparser import FeedParserDict
    with patch("collector.get"), patch("collector.feedparser.parse", return_value=FeedParserDict(feed)):
        assert len(fetch_feed("https://example.com")) == expected

@pytest.mark.parametrize("feed", [
    {"bozo": 1, "bozo_exception": ValueError(), "entries": []},
    {"bozo": 0, "version": "", "entries": []},
])
def test_invalid_feed(feed):
    from feedparser import FeedParserDict
    with patch("collector.get"), patch("collector.feedparser.parse", return_value=FeedParserDict(feed)):
        with pytest.raises(ValueError):
            fetch_feed("https://example.com")
