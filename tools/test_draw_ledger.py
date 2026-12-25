#!/usr/bin/env python3
"""Self-test for tools/draw_ledger.py (issue #52).

Exercises the ledger against a throwaway database in a temp directory:
seed a batch, read the exclusion set back, record a second batch, and
confirm re-recording is idempotent. Pure standard library — no Pillow,
no network. Run from anywhere:

    python3 tools/test_draw_ledger.py
"""
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import draw_ledger


def frame(key):
    return {"key": key, "file": key.split("/")[-1], "post": "https://example.test/post"}


def main():
    tmp = tempfile.mkdtemp(prefix="draw-ledger-test-")
    conn = draw_ledger.connect(os.path.join(tmp, "test.sqlite"))

    dec = [frame("hash/aaa-1"), frame("hash/bbb-2"), frame("hash/ccc-3")]
    draw_ledger.record_shown(conn, dec, "December 2026")
    keys = draw_ledger.shown_keys(conn)
    assert keys == {"hash/aaa-1", "hash/bbb-2", "hash/ccc-3"}, keys
    print("seed: 3 December frames recorded; shown_keys returns all 3")

    pool = ["hash/aaa-1", "hash/bbb-2", "hash/ccc-3", "hash/ddd-4", "hash/eee-5"]
    fresh = [k for k in pool if k not in keys]
    assert fresh == ["hash/ddd-4", "hash/eee-5"], fresh
    print("exclude: a January pick from the pool drops every December key")

    draw_ledger.record_shown(conn, [frame(k) for k in fresh], "January 2027")
    keys = draw_ledger.shown_keys(conn)
    assert len(keys) == 5, keys
    print("insert: January batch recorded; ledger now holds 5 keys")

    draw_ledger.record_shown(conn, dec, "December 2026")
    rows = conn.execute("SELECT COUNT(*) FROM shown_photos").fetchone()[0]
    assert rows == 5, rows
    print("re-exclude: re-recording the December batch adds no duplicates")

    months = dict(conn.execute("SELECT photo_key, month FROM shown_photos"))
    assert months["hash/aaa-1"] == "December 2026", months
    assert months["hash/ddd-4"] == "January 2027", months
    print("months: each key keeps the month it was first shown")

    print("LEDGER SELF-TEST PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
