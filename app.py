import logging
import os
import threading
import time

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

def process_feed():
    for entry in fetch_feed(RSS_URL):
        title, link = entry.get("title", ""), entry.get("link")
        if not link or link in processed:
            continue
        try:
            content = fetch_article(link)
        except Exception:
            logger.warning("Article retrieval failed; will retry on next poll")
            continue
        if not matches_keywords(title, content, KEYWORDS):
            processed.add(link)
        elif send_message(TOKEN, CHAT_ID, format_message(title, content, link)):
            processed.add(link)
            logger.info("Alert sent")

def monitor():
    global last_success
    while True:
        try:
            process_feed()
            last_success = time.time()
        except Exception:
            logger.warning("Feed processing failed; will retry on next poll")
        time.sleep(POLL_INTERVAL)

@app.get("/")
def home():
    return jsonify(status="ok", service="ptt-ticket-alert-bot", keyword_filter=KEYWORDS,
                   last_completed_poll=last_success)

@app.get("/health")
def health():
    return jsonify(status="healthy")

def start_monitor():
    threading.Thread(target=monitor, daemon=True, name="rss-monitor").start()

if __name__ == "__main__":
    start_monitor()
    app.run(use_reloader=False)
