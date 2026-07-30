"""Ongoing monitor (cron-friendly, single pass): official Google Places LEGACY
Details API with reviews_sort=newest → 5 newest reviews → dedupe → notify Telegram.
"""
import datetime as dt

import requests

import config
import notify
import store

PLACES_URL = "https://maps.googleapis.com/maps/api/place/details/json"


def fetch_newest(key: str) -> list[dict]:
    resp = requests.get(PLACES_URL, params={
        "place_id": config.PLACE_ID,
        "fields": "reviews,rating,user_ratings_total",
        "reviews_sort": "newest",
        "key": key,
    }, timeout=30)
    resp.raise_for_status()
    data = resp.json()
    if data.get("status") != "OK":
        raise RuntimeError(f"Places API error: {data.get('status')} {data.get('error_message','')}")
    return data.get("result", {}).get("reviews", [])


def normalize(reviews: list[dict]) -> list[dict]:
    rows = []
    for r in reviews:
        # explicit UTC: Apify dates are UTC — cross-source author+date dedupe must agree
        published = dt.datetime.fromtimestamp(
            r.get("time", 0), tz=dt.timezone.utc).replace(tzinfo=None).isoformat(timespec="seconds")
        rows.append({
            "review_key": store.make_key("", r.get("author_name", ""), published),
            "source": "places_api",
            "author": r.get("author_name"),
            "rating": r.get("rating"),
            "text": (r.get("text") or "").strip(),
            "published_at": published,
        })
    return rows


def main() -> dict:
    key = config.read_key("google_places_key")
    rows = normalize(fetch_newest(key))
    db = store.connect()
    new_rows = [r for r in rows if not db.execute(
        "SELECT 1 FROM reviews WHERE review_key=?", (r["review_key"],)).fetchone()]
    # Apify rows have no stable id — match author+date to avoid double-count across sources
    new_rows = [r for r in new_rows if not db.execute(
        "SELECT 1 FROM reviews WHERE author=? AND substr(published_at,1,10)=substr(?,1,10)",
        (r["author"], r["published_at"])).fetchone()]
    added = store.upsert(db, new_rows)
    if added:
        store.export_csv(db)
        lines = [f"⭐️{r['rating']} {r['author']}: {(r['text'] or '(без текста)')[:200]}"
                 for r in new_rows]
        notify.send(f"🆕 Новые отзывы — {config.PLACE_NAME} ({added}):\n\n" + "\n\n".join(lines))
    print(f"[watch] fetched {len(rows)}, new {added}")
    return {"fetched": len(rows), "new": added}


if __name__ == "__main__":
    main()
