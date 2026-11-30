#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate data.json (and refresh #fallback-data in index.html) from the local questions mirror."""
from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

DIR = Path(__file__).resolve().parent
SOURCE = DIR / "questions-source.json"
DATA = DIR / "data.json"
INDEX = DIR / "index.html"
TZ = ZoneInfo("Asia/Shanghai")

OPEN_FIELDS = ("n", "g", "q", "why", "src", "ifNo", "default")
CONFIRMED_FIELDS = ("n", "g", "q", "a", "on", "by", "note")


def now_iso() -> str:
    return datetime.now(TZ).isoformat(timespec="seconds")


def group_label(groups: dict, key: str) -> str:
    return groups.get(key, key)


def pick(item: dict, fields: tuple[str, ...], groups: dict) -> dict:
    out = {}
    for f in fields:
        if f == "g":
            out["g"] = group_label(groups, item.get("g", ""))
            continue
        if f in item and item[f] not in (None, ""):
            out[f] = item[f]
    return out


def build(source: dict) -> dict:
    groups = source.get("groups") or {}
    open_ns = [int(n) for n in source["open"]]
    open_set = set(open_ns)
    questions = source["questions"]
    by_n = {int(q["n"]): q for q in questions}
    missing = [n for n in open_ns if n not in by_n]
    if missing:
        raise SystemExit(f"open question missing from source: {missing}")
    open_items = [pick(by_n[n], OPEN_FIELDS, groups) for n in open_ns]
    confirmed = []
    for q in questions:
        n = int(q["n"])
        if n in open_set:
            continue
        confirmed.append(pick(q, CONFIRMED_FIELDS, groups))
    confirmed.sort(key=lambda x: (-int(str(x.get("on") or "0000-00-00").replace("-", "") or 0), -int(x["n"])))
    return {
        "updated_at": now_iso(),
        "open": open_items,
        "confirmed": confirmed,
    }


def content_equal(a: dict, b: dict) -> bool:
    aa = {k: v for k, v in a.items() if k != "updated_at"}
    bb = {k: v for k, v in b.items() if k != "updated_at"}
    return aa == bb


def write_json(path: Path, data: dict) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def update_fallback(data: dict) -> None:
    if not INDEX.exists():
        return
    html = INDEX.read_text(encoding="utf-8")
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c")
    start = '<script type="application/json" id="fallback-data">'
    end = "</script>"
    i = html.find(start)
    if i < 0:
        raise SystemExit("index.html is missing #fallback-data")
    j = html.find(end, i + len(start))
    if j < 0:
        raise SystemExit("index.html is missing #fallback-data close tag")
    new_html = html[: i + len(start)] + payload + html[j:]
    if new_html != html:
        INDEX.write_text(new_html, encoding="utf-8")



def main() -> int:
    if not SOURCE.exists():
        print(f"skip export: no {SOURCE.name}", file=sys.stderr)
        return 0
    source = json.loads(SOURCE.read_text(encoding="utf-8"))
    data = build(source)
    if DATA.exists():
        old = json.loads(DATA.read_text(encoding="utf-8"))
        if content_equal(old, data):
            data = old
    write_json(DATA, data)
    update_fallback(data)
    print(f"data.json open={len(data['open'])} confirmed={len(data['confirmed'])} updated_at={data['updated_at']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
