"""Telegram delivery via your own bot. Personal chat_id is resolved once from
getUpdates (user must have pressed Start) and cached in data/chat_id.
"""
import requests

import config

API = "https://api.telegram.org/bot{token}/{method}"
CHAT_ID_CACHE = config.DATA_DIR / "chat_id"


def _resolve_chat_id(token: str) -> str:
    if config.TELEGRAM_CHAT_ID:
        return config.TELEGRAM_CHAT_ID
    if CHAT_ID_CACHE.exists():
        return CHAT_ID_CACHE.read_text().strip()
    resp = requests.get(API.format(token=token, method="getUpdates"), timeout=30)
    resp.raise_for_status()
    for upd in resp.json().get("result", []):
        chat = (upd.get("message") or {}).get("chat", {})
        if chat.get("type") == "private":
            chat_id = str(chat["id"])
            config.DATA_DIR.mkdir(parents=True, exist_ok=True)
            CHAT_ID_CACHE.write_text(chat_id)
            return chat_id
    raise RuntimeError(
        "personal chat_id unknown — open your bot in Telegram and press Start")


def send(text: str) -> None:
    token = config.read_key("telegram_bot_token")
    chat_id = _resolve_chat_id(token)
    # Telegram hard limit 4096 chars per message — split on paragraph edges
    chunks: list[str] = []
    while text:
        if len(text) <= 4000:
            chunks.append(text)
            break
        cut = text.rfind("\n", 0, 4000)
        cut = cut if cut > 0 else 4000
        chunks.append(text[:cut])
        text = text[cut:].lstrip("\n")
    for chunk in chunks:
        resp = requests.post(API.format(token=token, method="sendMessage"),
                             json={"chat_id": chat_id, "text": chunk}, timeout=30)
        resp.raise_for_status()
