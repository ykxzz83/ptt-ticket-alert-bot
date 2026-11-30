import logging
import os
import threading
import time
import requests

from flask import Flask, jsonify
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

def error_reason(exc):
    if isinstance(exc, requests.HTTPError) and exc.response is not None:
        return f'HTTP {exc.response.status_code}'
    if isinstance(exc, ValueError):
        return str(exc)
    return type(exc).__name__

def process_feed():
    entries = fetch_feed(RSS_URL)
    sent = failed = 0
    for entry in entries:
        title, link = entry.get("title", ""), entry.get("link")
        if not link or link in processed:
            continue
        try:
            content = fetch_article(link)
        except Exception as exc:
            failed += 1
            logger.warning("Article retrieval failed: %s", error_reason(exc))
            continue
        if not matches_keywords(title, content, KEYWORDS):
            processed.add(link)
        elif send_message(TOKEN, CHAT_ID, format_message(title, content, link)):
            processed.add(link)
            sent += 1
            logger.info("Alert sent")
        else:
            failed += 1
    logger.info("Poll completed: entries=%d sent=%d failed=%d", len(entries), sent, failed)
    return failed

def monitor():
    global last_success, last_error
    while True:
        try:
            failed = process_feed()
            last_success = time.time()
            last_error = f'{failed} article or notification failures' if failed else None
        except Exception as exc:
            last_error = error_reason(exc)
            logger.warning('Feed processing failed: %s; will retry on next poll', last_error)
        time.sleep(POLL_INTERVAL)

@app.get("/")
def home():
    return jsonify(status="ok", service="ptt-ticket-alert-bot", keyword_filter=KEYWORDS,
                   last_completed_poll=last_success, last_error=last_error)

@app.get("/health")
def health():
    return jsonify(status="healthy", monitor_status=("degraded" if last_error else "starting" if last_success is None else "stale" if time.time() - last_success > max(120, POLL_INTERVAL * 4) else "ok"), last_completed_poll=last_success, last_error=last_error)

def start_monitor():
    logger.info('RSS monitor started; interval=%ds', POLL_INTERVAL)
    threading.Thread(target=monitor, daemon=True, name="rss-monitor").start()

if __name__ == "__main__":
    start_monitor()
    app.run(use_reloader=False)
