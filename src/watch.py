"""새 공고만 골라 알린다. 사용법: python -m src.watch [--dry-run]"""
import json
import sys
from pathlib import Path

from src import notify
from src.sources import us_commerce

STATE = Path(__file__).resolve().parent.parent / "state" / "seen.json"
SOURCES = [us_commerce.fetch]
MAX_SEEN = 2000  # 상태 파일이 무한정 커지지 않도록 최근 N개만 유지


def load_seen():
    return json.loads(STATE.read_text()) if STATE.exists() else None


def main():
    dry_run = "--dry-run" in sys.argv
    seen = load_seen()
    first_run = seen is None
    seen = seen or []
    seen_set = set(seen)

    items = []
    for fetch in SOURCES:
        items.extend(fetch())

    new = [i for i in items if i["id"] not in seen_set]
    if first_run:
        # 최초 실행: 과거 공고가 한꺼번에 쏟아지지 않도록 기록만 한다.
        print(f"first run: seeding {len(new)} items without notifying")
    else:
        for item in sorted(new, key=lambda i: i["date"]):
            notify.send(item, dry_run=dry_run)
        print(f"{len(new)} new item(s)")

    if not dry_run:
        merged = [i["id"] for i in new] + seen
        STATE.write_text(json.dumps(merged[:MAX_SEEN], indent=2) + "\n")


if __name__ == "__main__":
    main()
