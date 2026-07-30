"""Configuration for the reviews agent. Keys are read from a local keys directory
(see KEYS_DIR env var / README setup instructions)."""
import os
from pathlib import Path

KEYS_DIR = Path(os.environ.get("KEYS_DIR", str(Path.home() / ".keys")))
DATA_DIR = Path(os.environ.get("DATA_DIR", str(Path(__file__).parent / "data")))

# Replace with your own Google Places "place_id" and Maps listing URL.
# Find your place_id: https://developers.google.com/maps/documentation/places/web-service/place-id
PLACE_ID = os.environ.get("PLACE_ID", "PLACE_ID_PLACEHOLDER")
PLACE_NAME = os.environ.get("PLACE_NAME", "Example Guesthouse")
PLACE_URL = os.environ.get(
    "PLACE_URL",
    "https://www.google.com/maps/place/Example+Guesthouse/",
)

MAX_REVIEWS = 118
APIFY_ACTOR = "compass~google-maps-reviews-scraper"
APIFY_MIN_BUDGET_USD = 0.05  # fail-closed guard: do not start if less remains

DB_PATH = DATA_DIR / "reviews.db"
CSV_PATH = DATA_DIR / "reviews.csv"

TELEGRAM_CHAT_ID = os.environ.get("REVIEWS_TG_CHAT_ID", "")  # personal chat, set once known


def read_key(name: str) -> str:
    path = KEYS_DIR / name
    value = os.environ.get(name.upper(), "")
    if not value and path.exists():
        value = path.read_text().strip()
    if not value:
        raise RuntimeError(f"missing key: {name} (env {name.upper()} or {path})")
    return value
