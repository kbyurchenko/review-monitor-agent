"""One-time full scrape of reviews via Apify (compass/google-maps-reviews-scraper).

Budget guard (fail-closed): checks real remaining balance via /users/me/limits
before starting — pattern `apify_budget_guard_2026-07-11`.
"""
import datetime as dt

import requests

import config
import store

API = "https://api.apify.com/v2"


def check_budget(token: str) -> float:
    resp = requests.get(f"{API}/users/me/limits", params={"token": token}, timeout=30)
    resp.raise_for_status()
    data = resp.json()["data"]
    remaining = data["limits"]["maxMonthlyUsageUsd"] - data["current"]["monthlyUsageUsd"]
    if remaining < config.APIFY_MIN_BUDGET_USD:
        raise RuntimeError(f"Apify budget too low: ${remaining:.2f} left — aborting (fail-closed)")
    return remaining


def run_scrape(token: str) -> list[dict]:
    payload = {
        "startUrls": [{"url": config.PLACE_URL}],
        "maxReviews": config.MAX_REVIEWS,
        "reviewsSort": "newest",
        "language": "en",
        "personalData": True,
    }
    resp = requests.post(
        f"{API}/acts/{config.APIFY_ACTOR}/run-sync-get-dataset-items",
        params={"token": token, "timeout": 280, "format": "json"},
        json=payload,
        timeout=300,
    )
    resp.raise_for_status()
    return resp.json()


def normalize(items: list[dict]) -> list[dict]:
    rows = []
    for it in items:
        published = it.get("publishedAtDate") or it.get("publishAt") or ""
        if isinstance(published, str) and len(published) >= 19:
            published = published[:19]
        rows.append({
            "review_key": store.make_key(it.get("reviewId", ""), it.get("name", ""), str(published)),
            "source": "apify",
            "author": it.get("name"),
            "rating": it.get("stars"),
            "text": (it.get("text") or it.get("textTranslated") or "").strip(),
            "published_at": str(published),
        })
    return rows


def main() -> dict:
    token = config.read_key("apify_token")
    remaining = check_budget(token)
    print(f"[scrape] budget ok: ${remaining:.2f} remaining")
    items = run_scrape(token)
    print(f"[scrape] actor returned {len(items)} items")
    rows = normalize(items)
    db = store.connect()
    new = store.upsert(db, rows)
    store.export_csv(db)
    total = db.execute("SELECT COUNT(*) c FROM reviews").fetchone()["c"]
    print(f"[scrape] {new} new, {total} total → {config.CSV_PATH}")
    return {"new": new, "total": total, "fetched": len(items),
            "finished_at": dt.datetime.now().isoformat(timespec="seconds")}


if __name__ == "__main__":
    main()
