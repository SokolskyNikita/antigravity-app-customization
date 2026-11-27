#!/usr/bin/env python3
"""Move records nobody outside Google can use from docs/reference/data/ to data-inaccessible/.

A record moves when it is Google-internal only, or when no code in the app or CLI reads it.
The generated pages are built from data/ alone, so moved records leave them. Run this after
adding records to data/ (feature-flags.json or a file in data/settings/), then rerun flags_md.py
and settings_md.py. Running it again is safe:
records already moved stay where they are.
"""
import json
import os
import re

from json_tree import flatten, nest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA = os.path.join(ROOT, "docs", "reference", "data")
GONE = os.path.join(ROOT, "docs", "reference", "data-inaccessible")

INTERNAL = re.compile(r"google-internal|internal[- ]only|internal and unread", re.I)
UNREAD = re.compile(
    r"\bunread\b|nothing (in [^.]*)?reads it|no reader|not read by any|read by nothing|dead copy"
    r"|dead field|has no reader|no code reads|not read from|never read", re.I)


def inaccessible(*texts):
    text = " ".join(str(t or "") for t in texts)
    return bool(INTERNAL.search(text) or UNREAD.search(text))


def load(path, default):
    return json.load(open(path)) if os.path.exists(path) else default


def dump(path, data):
    with open(path, "w") as f:
        f.write(json.dumps(data, indent=1, ensure_ascii=False) + "\n")


def flags():
    src, dst = os.path.join(DATA, "feature-flags.json"), os.path.join(GONE, "feature-flags.json")
    keep, moved = [], load(dst, [])
    for r in json.load(open(src)):
        gone = r["read_by"].startswith("not read") or inaccessible(r["reason"], r["meaning"])
        (moved if gone else keep).append(r)
    dump(src, keep)
    dump(dst, sorted(moved, key=lambda r: r["flag"]))
    return len(keep), len(moved)


def settings():
    data, gone_dir = os.path.join(DATA, "settings"), os.path.join(GONE, "settings")
    os.makedirs(gone_dir, exist_ok=True)
    index = json.load(open(os.path.join(data, "index.json")))
    kept = moved = 0
    for entry in index["files"]:
        src, dst = os.path.join(data, entry["file"]), os.path.join(gone_dir, entry["file"])
        f = json.load(open(src))
        keep, gone = [], []
        for key, fields in flatten(f["keys"]):
            row = dict(fields, key=key)
            (gone if inaccessible(fields.get("reason"), fields.get("effect")) else keep).append(row)
        f["keys"] = nest(keep)
        dump(src, f)
        kept += len(keep)
        old = load(dst, None)
        if gone or old:
            old = old or {
                "path": f["path"],
                "about": "Keys of this settings file that are Google-internal only or read by no code in app 2.36.0 and agy 1.5.18. Same record shape as ../../data/settings/%s." % entry["file"],
                "keys": {},
            }
            old["keys"] = nest([dict(v, key=k) for k, v in flatten(old["keys"])] + gone)
            dump(dst, old)
            moved += len(list(flatten(old["keys"])))
    return kept, moved


if __name__ == "__main__":
    os.makedirs(GONE, exist_ok=True)
    print("flags: kept %d, inaccessible %d" % flags())
    print("settings: kept %d, inaccessible %d" % settings())
