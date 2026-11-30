import time
import requests
import feedparser
from bs4 import BeautifulSoup

def get(url):
    for attempt in range(3):
        try:
            response = requests.get(url, timeout=(5, 10), headers={"User-Agent": "PTT-Ticket-Alert/2.0"})
            response.raise_for_status()
            return response
        except requests.RequestException as exc:
            if attempt == 2 or (exc.response is not None and 400 <= exc.response.status_code < 500 and exc.response.status_code not in (408, 429)):
                raise
            time.sleep(2 ** attempt)

def fetch_feed(url):
    feed = feedparser.parse(get(url).content)
    if feed.bozo:
        raise ValueError("Invalid feed")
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
