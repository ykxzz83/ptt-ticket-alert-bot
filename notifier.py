import logging
import requests
from ticket_parser import extract_details

def format_message(title, content, link):
    details = extract_details(content)
    labels = {"date": "日期", "price": "票價（原文數值）", "quantity": "張數"}
    fields = "\n".join(f"{labels[key]}：{value}" for key, value in details.items())
    preview = content[:200] + ("..." if len(content) > 200 else "")
    return f"📌 {title[:500]}\n\n{fields}\n\n📝 {preview}\n\n🔗 {link}"

def send_message(token, chat_id, message):
    if not token or not chat_id:
        return False
    try:
        response = requests.post(f"https://api.telegram.org/bot{token}/sendMessage",
                                 json={"chat_id": chat_id, "text": message}, timeout=(5, 10))
        response.raise_for_status()
        return response.json().get("ok") is True
    except (requests.RequestException, ValueError):
        # Never log the exception URL: it contains the bot token.
        logging.warning("Telegram request failed; retry on a later poll")
        return False
