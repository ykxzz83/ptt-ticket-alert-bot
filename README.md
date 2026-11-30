# PTT Ticket Alert Bot

[English](#ptt-ticket-alert-bot) | [繁體中文](#繁體中文版)

![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-Web%20Service-000000?logo=flask)
![Telegram](https://img.shields.io/badge/Telegram-Bot%20API-26A5E4?logo=telegram&logoColor=white)
![Render](https://img.shields.io/badge/Render-Deployment%20Config-46E3B7?logo=render)

A lightweight, near-real-time data ingestion and notification service that monitors Taiwan's PTT Drama-Ticket board and delivers relevant ticket listings to Telegram.

## RSS fallback and access limitations

If article retrieval fails, alerts use the RSS title, link and available summary, explicitly labeled as incomplete. HTTP 403 pauses article requests for one hour; RSS polling continues. Keywords found only in unavailable article bodies may be missed. The `/health` endpoint reports article status and latest poll counts. Article GETs retain bounded retries; RSS uses feedparser's default transport.

## V2 implementation notes

The database-free V2 uses a bounded in-memory TTL cache (10,000 URLs, seven days), modular collection/filtering/notification code, HTTP timeouts and bounded GET retries with exponential backoff, and conservative regex extraction of labeled dates, prices and quantities. Telegram failures are retried on later polls rather than immediately to reduce duplicate delivery risk. Gunicorn starts the monitor after worker initialization; use one worker and one instance. Run tests with `python -m pytest -q` after installing pytest. GitHub Actions runs the test suite. Restart-related duplicates remain possible. The example notification is illustrative, not a verified screenshot.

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
📌 [讓票] 周杰倫演唱會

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
export KEYWORDS="周杰倫,Jay Chou"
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

- [ ] Evaluate restart-related duplicates without introducing a database.
- [ ] Separate the ingestion worker from the HTTP service.
- [x] Add initial unit tests and continuous integration configuration.
- [ ] Expand integration tests.
- [ ] Improve request timeouts, retry policies, and pipeline health monitoring.
- [ ] Extract structured ticket attributes such as artist, date, venue, quantity, and price.
- [ ] Explore NLP-based post classification and ticket-market analytics.

## Author

Yu-shan Huang

---

# 繁體中文版

## PTT 票券即時通知機器人

輕量化的近即時資料擷取與自動通知服務，持續監控台灣 PTT Drama-Ticket 票券交易板，並將符合條件的文章推送至 Telegram。

## V2 實作說明

維持無資料庫架構，使用最多 10,000 筆、七天有效期的記憶體快取，拆分擷取、篩選及通知模組，加入 HTTP 逾時與 GET 指數退避重試，並以 Regex 擷取有明確標籤的日期、票價與張數。Telegram 失敗於後續輪詢重試。Gunicorn 在 Worker 初始化後啟動監控，請維持單一 Worker 與單一實例。安裝 pytest 後可執行 `python -m pytest -q`，GitHub Actions 亦會執行測試。重啟仍可能重複通知，通知範例並非實際截圖。

## 專案介紹

票券交易文章更新速度快，人工反覆查看看板的效率較低。本專案結合 RSS 資料擷取、HTML 解析、可設定的關鍵字篩選，以及定期輪詢觸發的自動通知，降低人工搜尋票券的成本。

本專案展示 Python 自動化、外部 API 整合、資料處理及雲端部署設定等工程能力。

## 主要功能

- **自動資料擷取：** 預設每 30 秒輪詢 PTT Drama-Ticket Atom Feed。
- **文章內容解析：** 使用 Requests 與 BeautifulSoup 擷取文章內文。
- **關鍵字篩選：** 比對標題與內文，符合任一關鍵字即可通過，不區分英文大小寫。
- **去重機制：** 在目前程序的生命週期內，以記憶體記錄已處理的文章 URL。
- **Telegram 通知：** 推送文章標題、前 200 字內容摘要及原始連結。
- **運行監控：** 提供 HTTP 狀態端點及應用程式日誌。
- **部署設定：** 使用 Flask、Gunicorn 與 Render 服務設定。

## 系統架構

```mermaid
flowchart TD
    A[PTT Drama-Ticket Atom Feed] --> B[定期擷取 RSS 資料]
    B --> C{URL 是否已處理}
    C -->|是| D[略過]
    C -->|否| E[擷取並解析文章]
    E --> F{是否符合關鍵字}
    F -->|否| G[記錄已處理 URL]
    F -->|是| H[組合通知內容]
    H --> I[Telegram Bot API]
    I -->|HTTP 成功| G
    I -->|請求失敗| J[文章仍在 Feed 時於後續輪詢重試]
```

監控程式以 daemon thread 的方式在 Flask 應用程式程序中執行。每次輪詢處理 Feed 中可取得的文章，通知請求成功或文章不符合篩選條件時，會記錄其 URL。

## 技術架構

| 類別 | 技術 |
| --- | --- |
| 程式語言 | Python 3.11 |
| Feed 資料擷取 | Feedparser |
| HTTP 請求 | Requests |
| HTML 解析 | BeautifulSoup4 |
| Web 服務 | Flask、Gunicorn |
| 通知服務 | Telegram Bot API |
| 雲端部署 | Render |
| 套件管理 | pip、Poetry |

## 通知範例

以下為示意內容，並非真實票券文章：

```text
📌 [讓票] 周杰倫演唱會

📝 票券相關資訊與文章內容摘要……

🔗 https://www.ptt.cc/bbs/Drama-Ticket/...
```

## 快速開始

### 1. 安裝相依套件

需要 Python 3.11。以下指令適用於 POSIX shell。

```bash
git clone https://github.com/ykxzz83/ptt-ticket-alert-bot.git
cd ptt-ticket-alert-bot
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. 設定 Telegram 與關鍵字

透過 [BotFather](https://t.me/BotFather) 建立 Telegram Bot，開啟與 Bot 的對話，並取得接收通知的 Chat ID。

```bash
export TELEGRAM_BOT_TOKEN="your-bot-token"
export TELEGRAM_CHAT_ID="your-chat-id"
export KEYWORDS="周杰倫,Jay Chou"
export POLL_INTERVAL=30
```

| 環境變數 | 必填 | 預設值／用途 |
| --- | --- | --- |
| `TELEGRAM_BOT_TOKEN` | 是 | Telegram Bot 憑證 |
| `TELEGRAM_CHAT_ID` | 是 | 接收通知的聊天室識別碼 |
| `KEYWORDS` | 否 | 預設空白，通知所有文章；以逗號分隔，採 OR 比對 |
| `POLL_INTERVAL` | 否 | `30` 秒，每次處理週期之間的等待時間 |
| `PTT_RSS_URL` | 否 | `https://www.ptt.cc/atom/Drama-Ticket.xml` |

請勿將憑證提交至版本控制系統。程式直接讀取環境變數，不會自動載入本機 .env 檔案。

### 3. 啟動服務

```bash
gunicorn --workers 1 --bind 127.0.0.1:8000 app:app
```

請使用單一 Worker，避免重複啟動監控迴圈。服務啟動時，Feed 中既有且符合條件的文章也可能觸發通知。

### 4. 檢查服務狀態

```bash
curl http://127.0.0.1:8000/health
```

預期回應：

```json
{"status":"healthy"}
```

| API 端點 | 說明 |
| --- | --- |
| `GET /` | 服務狀態與目前設定的關鍵字 |
| `GET /health` | 基本 HTTP 存活檢查 |

健康檢查端點不會驗證 RSS 可用性、Telegram 通知是否成功或背景執行緒是否正常。

## 專案目錄結構

```text
ptt-ticket-alert-bot/
├── app.py              # Feed 擷取、篩選、通知及 HTTP 端點
├── render.yaml         # Render Web 服務部署設定
├── requirements.txt    # pip 相依套件
├── pyproject.toml      # Poetry 專案設定
├── poetry.lock         # Poetry 套件版本鎖定
├── .gitignore
└── README.md
```

## 雲端部署

專案包含 Render 服務設定檔 `render.yaml`。

將 GitHub Repository 連接至 Render，設定必要的 Telegram 環境變數，並確認建置流程會安裝相依套件（例如執行 `pip install -r requirements.txt`）。目前設定檔的建置指令為空白，需確認部署環境的套件安裝流程。

目前設定的啟動指令為 `gunicorn app:app`。由於採用記憶體去重架構，建議維持單一 Worker 與單一服務實例。服務設定已啟用自動部署。

## 工程設計取捨與目前限制

| 目前設計 | 技術取捨 |
| --- | --- |
| 定期輪詢 | 架構簡單，但通知延遲受輪詢週期、Feed 更新速度及網路請求影響 |
| 記憶體 URL 去重 | 不需要外部資料庫，但重啟後紀錄會消失，且記憶體使用量會隨時間增加 |
| Web 程序內的背景執行緒 | 降低基礎設施複雜度，但監控功能與 Web 程序生命週期耦合 |
| 字串關鍵字比對 | 容易設定，但無法可靠區分讓票與徵票文章 |
| 基本健康檢查 | 可確認 HTTP 服務是否回應，但無法確認端到端資料流程健康狀態 |

文章擷取失敗時目前會回傳空白內容，可能漏掉僅出現在內文的關鍵字。Telegram HTTP 請求失敗時，若文章仍存在於 Feed，後續輪詢可再次嘗試通知。目前沒有持久化重試佇列，也不保證恰好一次（exactly-once）傳遞。

## 未來開發方向

- [ ] 在不引入資料庫的前提下評估重啟造成的重複通知。
- [ ] 將資料擷取 Worker 與 HTTP Web 服務分離。
- [x] 新增初步單元測試與 CI 設定。
- [ ] 擴充整合測試。
- [ ] 改善請求逾時、重試策略及資料流程健康監控。
- [ ] 擷取藝人、日期、場地、票券數量及價格等結構化欄位。
- [ ] 探索 NLP 文章分類及票券市場資料分析。

## 作者

Yu-shan Huang


### RSS 降級機制與限制

文章擷取失敗時，改用 RSS 標題、連結及可用摘要發送通知，並標示內文不完整。遇到 HTTP 403 時暫停文章請求一小時，RSS 輪詢繼續。若關鍵字只出現在無法取得的內文，可能漏掉通知。`/health` 提供文章狀態與最近輪詢統計。文章 GET 保留逾時與有限重試，RSS 使用 feedparser 預設傳輸方式。
