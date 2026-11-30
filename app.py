import logging
import os
import threading
import time
import requests

from flask import Flask, jsonify
from bs4 import BeautifulSoup
from collector import fetch_feed, fetch_article
from dedup import TTLCache
from filters import matches_keywords
from notifier import format_message, send_message

app = Flask(__name__)
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
RSS_URL = os.getenv("PTT_RSS_URL", "https://www.ptt.cc/atom/Drama-Ticket.xml")
POLL_INTERVAL = max(1, int(os.getenv("POLL_INTERVAL", "30")))
KEYWORDS = [word.strip() for word in os.getenv("KEYWORDS", "").split(",") if word.strip()]
TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")
processed = TTLCache()
last_success = None
last_error = None
article_blocked_until = 0
last_stats = None

def error_reason(exc):
    if isinstance(exc, requests.HTTPError) and exc.response is not None:
        return f'HTTP {exc.response.status_code}'
    if isinstance(exc, ValueError):
        return str(exc)
    return type(exc).__name__

def process_feed():
    global article_blocked_until, last_stats
    entries = fetch_feed(RSS_URL)
    stats = dict(entries=len(entries), sent=0, failed=0, fallback=0, uncertain=0)
    for entry in entries:
        title, link = entry.get("title", ""), entry.get("link")
        if not link or link in processed:
            continue
        raw = entry.get("summary") or " ".join(
            item.get("value", "") for item in entry.get("content", []))
        content = BeautifulSoup(raw, "html.parser").get_text(" ", strip=True)
        fallback = True
        if time.monotonic() >= article_blocked_until:
            try:
                content = fetch_article(link)
                fallback = False
            except Exception as exc:
                logger.warning("Article retrieval failed: %s", error_reason(exc))
                if isinstance(exc, requests.HTTPError) and exc.response is not None and exc.response.status_code == 403:
                    article_blocked_until = time.monotonic() + 3600
                    logger.warning("Article access forbidden; pausing article requests for one hour")
        if fallback:
            stats["fallback"] += 1
        if not matches_keywords(title, content, KEYWORDS):
            if fallback:
                stats["uncertain"] += 1
            else:
                processed.add(link)
            continue
        message = format_message(title, content, link)
        if fallback:
            message += "\n\nℹ️ RSS 摘要通知（完整內文未取得）"
        if send_message(TOKEN, CHAT_ID, message):
            processed.add(link)
            stats["sent"] += 1
        else:
            stats["failed"] += 1
    last_stats = stats
    logger.info("Poll completed: entries=%d sent=%d failed=%d fallback=%d uncertain=%d",
                stats["entries"], stats["sent"], stats["failed"], stats["fallback"], stats["uncertain"])
    return stats

def monitor():
    global last_success, last_error
    while True:
        try:
            stats = process_feed()
            last_success = time.time()
            last_error = f'{stats["failed"]} notification failures' if stats['failed'] else None
        except Exception as exc:
            last_error = error_reason(exc)
            logger.warning('Feed processing failed: %s; will retry on next poll', last_error)
        time.sleep(POLL_INTERVAL)

def article_status():
    if time.monotonic() < article_blocked_until:
        return "paused"
    if last_stats is None:
        return "unknown"
    return "fallback" if last_stats["fallback"] else "ok"

@app.get("/")
def home():
    return jsonify(status="ok", service="ptt-ticket-alert-bot", keyword_filter=KEYWORDS,
                   last_completed_poll=last_success, last_error=last_error, poll_stats=last_stats, article_status=article_status())

@app.get("/health")
def health():
    return jsonify(status="healthy", monitor_status=("degraded" if last_error else "starting" if last_success is None else "stale" if time.time() - last_success > max(120, POLL_INTERVAL * 4) else "degraded" if article_status() != "ok" else "ok"), last_completed_poll=last_success, last_error=last_error)

def start_monitor():
    logger.info('RSS monitor started; interval=%ds', POLL_INTERVAL)
    threading.Thread(target=monitor, daemon=True, name="rss-monitor").start()

if __name__ == "__main__":
    start_monitor()
    app.run(use_reloader=False)
