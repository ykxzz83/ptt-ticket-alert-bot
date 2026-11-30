# PTT Ticket Alert Bot

![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-Web%20Service-000000?logo=flask)
![Telegram](https://img.shields.io/badge/Telegram-Bot%20API-26A5E4?logo=telegram&logoColor=white)
![Render](https://img.shields.io/badge/Render-Deployment%20Config-46E3B7?logo=render)

A lightweight, near-real-time data ingestion and notification service that monitors Taiwan's PTT Drama-Ticket board and delivers relevant ticket listings to Telegram.

## Overview

Ticket exchange posts can appear and disappear quickly, making manual monitoring inefficient. This project automates the discovery process by combining RSS ingestion, HTML parsing, configurable keyword matching, and event-driven notifications based on periodic polling.

The project demonstrates practical Python automation, external API integration, data processing, and cloud deployment configuration.

## Key Features

- **Automated ingestion:** Poll the PTT Drama-Ticket Atom feed every 30 seconds by default.
- **Content extraction:** Retrieve article text using Requests and BeautifulSoup.
- **Configurable filtering:** Match any configured keyword against the article title or body, case-insensitively.
- **Deduplication:** Track processed article URLs in memory during the current process lifetime.
- **Telegram integration:** Deliver matching posts with a title, a 200-character preview, and a source link.
- **Operational visibility:** Provide HTTP status endpoints and application logging.
- **Deployment configuration:** Run the Flask application through Gunicorn with a Render service definition.

## System Architecture

```mermaid
flowchart TD
    A[PTT Drama-Ticket Atom Feed] --> B[Periodic RSS Ingestion]
    B --> C{URL Already Processed?}
    C -->|Yes| D[Skip]
    C -->|No| E[Fetch and Parse Article]
    E --> F{Keyword Match?}
    F -->|No| G[Record Processed URL]
    F -->|Yes| H[Format Notification]
    H --> I[Telegram Bot API]
    I -->|HTTP Success| G
    I -->|Request Failure| J[Retry on Subsequent Poll if Still in Feed]
```

The monitor runs in a daemon thread within the Flask application process. Each polling cycle processes the available feed entries. URLs are recorded after a successful notification request or when an article does not match the filter.

## Technology Stack

| Layer | Technology |
| --- | --- |
| Language | Python 3.11 |
| Feed ingestion | Feedparser |
| HTTP requests | Requests |
| HTML parsing | BeautifulSoup4 |
| Web service | Flask, Gunicorn |
| Notification | Telegram Bot API |
| Deployment | Render |
| Dependency management | pip, Poetry |

## Example Notification

Illustrative output (not a live listing):

```text
📌 [讓票] 五月天演唱會

📝 Article preview containing ticket details...

🔗 https://www.ptt.cc/bbs/Drama-Ticket/...
```

## Getting Started

### 1. Install dependencies

Requires Python 3.11. The following commands use a POSIX shell.

```bash
git clone https://github.com/ykxzz83/ptt-ticket-alert-bot.git
cd ptt-ticket-alert-bot
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure Telegram and filtering

Create a Telegram bot using [BotFather](https://t.me/BotFather), start a conversation with the bot, and obtain the destination chat ID.

```bash
export TELEGRAM_BOT_TOKEN="your-bot-token"
export TELEGRAM_CHAT_ID="your-chat-id"
export KEYWORDS="五月天,mayday"
export POLL_INTERVAL=30
```

| Environment variable | Required | Default / purpose |
| --- | --- | --- |
| `TELEGRAM_BOT_TOKEN` | Yes | Telegram bot credential |
| `TELEGRAM_CHAT_ID` | Yes | Destination chat identifier |
| `KEYWORDS` | No | Empty; send all posts. Comma-separated keywords use OR matching |
| `POLL_INTERVAL` | No | `30` seconds between processing cycles |
| `PTT_RSS_URL` | No | `https://www.ptt.cc/atom/Drama-Ticket.xml` |

Keep credentials out of version control. The application reads environment variables directly; it does not automatically load a local .env file.

### 3. Start the service

```bash
gunicorn --workers 1 --bind 127.0.0.1:8000 app:app
```

Use a single worker to avoid duplicate monitoring loops. On startup, matching entries already present in the feed may also trigger notifications.

### 4. Check the service

```bash
curl http://127.0.0.1:8000/health
```

Expected response:

```json
{"status":"healthy"}
```

| Endpoint | Description |
| --- | --- |
| `GET /` | Service status and configured keyword filter |
| `GET /health` | Basic HTTP liveness check |

The health endpoint does not verify RSS availability, Telegram delivery, or background-thread health.

## Project Structure

```text
ptt-ticket-alert-bot/
├── app.py              # Feed ingestion, filtering, notifications, and HTTP endpoints
├── render.yaml         # Render web-service configuration
├── requirements.txt    # pip dependencies
├── pyproject.toml      # Poetry project configuration
├── poetry.lock         # Locked Poetry dependencies
├── .gitignore
└── README.md
```

## Deployment

The repository includes a Render service definition in `render.yaml`.

Connect the repository to Render, configure the required Telegram environment variables, and ensure the build installs the dependencies (for example, with `pip install -r requirements.txt`). The current configuration leaves the build command empty, so verify dependency installation in the deployment environment.

The configured start command is `gunicorn app:app`. Keep the deployment at one worker and one instance with the current in-memory architecture. Automatic deployment is enabled in the service definition.

## Engineering Trade-offs and Limitations

| Current design | Trade-off |
| --- | --- |
| Periodic polling | Simple to operate, but delivery latency depends on polling, feed freshness, and network requests |
| In-memory URL tracking | No external database required, but state is lost on restart and grows over time |
| Background thread in web process | Minimal infrastructure, but monitoring is coupled to web-process lifecycle |
| Substring keyword matching | Easy to configure, but cannot reliably distinguish ticket offers from requests |
| Basic health endpoint | Confirms HTTP responsiveness, not end-to-end pipeline health |

Article retrieval failures currently return empty content, which may cause body-only matches to be missed. Failed Telegram HTTP requests can be retried on subsequent polls while the entry remains in the feed; there is no durable retry queue or exactly-once delivery guarantee.

## Roadmap

- [ ] Persist processed article IDs using Redis or a database.
- [ ] Separate the ingestion worker from the HTTP service.
- [ ] Add unit tests, integration tests, and continuous integration.
- [ ] Improve request timeouts, retry policies, and pipeline health monitoring.
- [ ] Extract structured ticket attributes such as artist, date, venue, quantity, and price.
- [ ] Explore NLP-based post classification and ticket-market analytics.

## Author

Yu-shan Huang
