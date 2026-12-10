"""Assemble tools/snapshot.json from what the admin page's database returned.

tools/db/settings.json   the data object of site/settings (exactly as db_get returned it)
tools/db/<name>.jsonl    one document per line, as db_list returned them: {"data":{...},"id":"...",...}
for name in timings, events, sevas, gallery, deities, announcements.
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "db")
COLS = ["timings", "events", "sevas", "gallery", "deities", "announcements"]


def main():
    settings = json.load(open(os.path.join(DB, "settings.json")))
    if not isinstance(settings, dict) or "name" not in settings:
        sys.exit("make_snapshot: settings.json does not look like the site/settings document")
    snap = {"docs": {"site/settings": settings}, "cols": {}}
    for c in COLS:
        p = os.path.join(DB, c + ".jsonl")
        if not os.path.exists(p):
            sys.exit(f"make_snapshot: missing {p}")
        rows = []
        for line in open(p, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            d = json.loads(line)
            if "data" not in d or "id" not in d:
                sys.exit(f"make_snapshot: a line in {c}.jsonl has no id or data")
            rows.append({"id": d["id"], "data": d["data"]})
        snap["cols"][c] = rows
    old = os.path.join(HERE, "snapshot.json")
    prev = json.load(open(old)) if os.path.exists(old) else None
    json.dump(snap, open(old, "w"), ensure_ascii=False, indent=1)
    print("changed" if prev != snap else "unchanged")


if __name__ == "__main__":
    main()
