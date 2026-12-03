"""SQLite usage log. Export to CSV and open it in Power BI for the analytics dashboard."""
from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

DB_PATH = Path("data/usage.db")


def _conn() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        """CREATE TABLE IF NOT EXISTS usage (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts TEXT, feature TEXT, query TEXT,
            top_score REAL, found INTEGER, latency_ms REAL, feedback INTEGER
        )"""
    )
    return conn


def log_query(feature: str, query: str, top_score: float, found: bool, latency_ms: float) -> int:
    with _conn() as c:
        cur = c.execute(
            "INSERT INTO usage (ts, feature, query, top_score, found, latency_ms) VALUES (?,?,?,?,?,?)",
            (datetime.now(timezone.utc).isoformat(), feature, query[:300], top_score, int(found), latency_ms),
        )
        return cur.lastrowid


def set_feedback(row_id: int, thumbs_up: bool) -> None:
    with _conn() as c:
        c.execute("UPDATE usage SET feedback=? WHERE id=?", (int(thumbs_up), row_id))


def read_log() -> pd.DataFrame:
    with _conn() as c:
        return pd.read_sql_query("SELECT * FROM usage ORDER BY id DESC", c)


def export_csv(path: str = "data/usage_log.csv") -> str:
    read_log().to_csv(path, index=False)
    return path
