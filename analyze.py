"""Analyze all stored reviews with Cerebras gpt-oss-120b and send the owner a
plain-Russian report: what to IMPROVE / what is OK / what is EXCELLENT.
"""
import json

import requests

import config
import notify
import store

CEREBRAS_URL = "https://api.cerebras.ai/v1/chat/completions"
MODEL = "gpt-oss-120b"

SYSTEM = (
    "Ты — консультант по гостиничному бизнесу. Тебе дают полный список отзывов "
    "гостевого дома. Ответь ПО-РУССКИ, простым человеческим языком, без жаргона. "
    "Структура ответа строго:\n"
    "🔧 ЧТО УЛУЧШИТЬ — конкретные повторяющиеся жалобы/пожелания гостей (если есть)\n"
    "👍 ЧТО ОКЕЙ — что работает нормально, но не вызывает восторга\n"
    "✨ ЧТО ПРЕКРАСНО — за что гости хвалят чаще всего (топ-5 с примерами)\n"
    "В конце — 3 коротких практических совета владельцу. Опирайся ТОЛЬКО на текст "
    "отзывов, не выдумывай. Указывай, сколько гостей упомянули каждую тему."
)


def build_prompt(rows) -> str:
    lines = []
    for r in rows:
        text = (r["text"] or "").replace("\n", " ").strip()
        if text:
            lines.append(f"[{r['published_at'][:10]}] {r['rating']}★ {r['author']}: {text}")
        else:
            lines.append(f"[{r['published_at'][:10]}] {r['rating']}★ {r['author']}: (без текста)")
    header = (f"Гостевой дом: {config.PLACE_NAME}. "
              f"Всего отзывов: {len(rows)}.\n\n")
    return header + "\n".join(lines)


def call_llm(prompt: str) -> str:
    key = config.read_key("cerebras_key")
    resp = requests.post(CEREBRAS_URL, timeout=180,
                         headers={"Authorization": f"Bearer {key}"},
                         json={"model": MODEL, "temperature": 0.3,
                               "messages": [{"role": "system", "content": SYSTEM},
                                            {"role": "user", "content": prompt}]})
    resp.raise_for_status()
    msg = resp.json()["choices"][0]["message"]
    content = (msg.get("content") or "").strip()
    if not content:
        raise RuntimeError(f"empty LLM answer: {json.dumps(msg)[:200]}")
    return content


def main() -> str:
    db = store.connect()
    rows = store.all_reviews(db)
    if not rows:
        raise RuntimeError("no reviews stored yet — run scrape first")
    stats_row = db.execute(
        "SELECT COUNT(*) c, AVG(rating) avg, SUM(text != '') with_text FROM reviews").fetchone()
    report = call_llm(build_prompt(rows))
    header = (f"📊 Анализ отзывов — {config.PLACE_NAME}\n"
              f"Всего: {stats_row['c']} · средняя {stats_row['avg']:.2f}★ · "
              f"с текстом: {stats_row['with_text']}\n\n")
    notify.send(header + report)
    print(f"[analyze] report sent ({len(report)} chars)")
    return report


if __name__ == "__main__":
    main()
