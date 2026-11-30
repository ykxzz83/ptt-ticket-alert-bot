import time
import logging
import requests
import feedparser
from bs4 import BeautifulSoup

def get(url):
    for attempt in range(3):
        try:
            response = requests.get(url, timeout=(5, 10), headers={"User-Agent": "Mozilla/5.0"})
            response.raise_for_status()
            return response
        except requests.RequestException as exc:
            if attempt == 2 or (exc.response is not None and 400 <= exc.response.status_code < 500 and exc.response.status_code not in (408, 429)):
                raise
            time.sleep(2 ** attempt)

def fetch_feed(url):
    # Restore the original feedparser transport; article requests retain timeouts.
    feed = feedparser.parse(url)
    status = feed.get("status")
    if status is not None and status >= 400:
        raise ValueError(f"RSS HTTP {status}")
    if feed.get("bozo"):
        reason = type(feed.get("bozo_exception")).__name__
        if not feed.entries:
            raise ValueError(f"RSS parse failed: {reason}")
        logging.warning("RSS parse warning: %s; retaining %d entries", reason, len(feed.entries))
    if not feed.entries and not feed.get("version"):
        raise ValueError("Response is not a recognized RSS or Atom feed")
    return feed.entries

def fetch_article(url):
    response = get(url)
    response.encoding = "utf-8"
    content = BeautifulSoup(response.text, "html.parser").find("div", id="main-content")
    if content is None:
        raise ValueError("Article content missing")
    for node in content.select(".push, .article-metaline, .article-metaline-right"):
        node.decompose()
    return content.get_text(" ", strip=True)
