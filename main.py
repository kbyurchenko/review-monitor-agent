"""Reviews agent CLI: scrape (one-time Apify) | watch (Places API cron) | analyze (LLM report)."""
import sys

USAGE = "usage: main.py scrape|watch|analyze"


def main() -> None:
    if len(sys.argv) != 2 or sys.argv[1] not in ("scrape", "watch", "analyze"):
        sys.exit(USAGE)
    cmd = sys.argv[1]
    if cmd == "scrape":
        import scrape
        scrape.main()
    elif cmd == "watch":
        import watch
        watch.main()
    else:
        import analyze
        analyze.main()


if __name__ == "__main__":
    main()
