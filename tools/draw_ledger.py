#!/usr/bin/env python3
"""Monthly draw ledger (issue #52).

A small SQLite record of every photo the rotating draw has shown, so a
rotation never repeats a photo across months while the pool allows it.
tools/draw.py consults the ledger when picking and records each new
batch after a successful rotation; the seed (the December 2026 draw)
was loaded from draw.json when the ledger was created.

This module imports nothing beyond the standard library — in
particular no Pillow — so it can be imported and tested anywhere:

    python3 tools/test_draw_ledger.py
"""
import os
import sqlite3

LEDGER_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "draw_ledger.sqlite"
)

SCHEMA = (
    "CREATE TABLE IF NOT EXISTS shown_photos ("
    " photo_key TEXT PRIMARY KEY,"
    " file TEXT,"
    " post TEXT,"
    " month TEXT"
    ")"
)


def connect(path=LEDGER_PATH):
    conn = sqlite3.connect(path)
    init_db(conn)
    return conn


def init_db(conn):
    conn.execute(SCHEMA)
    conn.commit()


def shown_keys(conn):
    """Every photo key the draw has ever shown, across all months."""
    return {row[0] for row in conn.execute("SELECT photo_key FROM shown_photos")}


def record_shown(conn, frames, month):
    """Record one batch of drawn frames under its month label.
    Idempotent: a key already in the ledger keeps its first month."""
    conn.executemany(
        "INSERT OR IGNORE INTO shown_photos (photo_key, file, post, month)"
        " VALUES (?, ?, ?, ?)",
        [
            (f["key"], f.get("file"), f.get("post"), month)
            for f in frames
            if f.get("key")
        ],
    )
    conn.commit()
