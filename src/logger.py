"""SQLite usage log (kept in the background, no UI tab). It stores only the feature name, a short
skill/label text, a score and a timing, never resume text. Export to CSV for Power BI:
    python -m src.logger"""
from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

DB_PATH = Path("data/usage.db")
MAX_QUERY_CHARS = 120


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
    conn = _conn()
    try:
        with conn:
            cur = conn.execute(
                "INSERT INTO usage (ts, feature, query, top_score, found, latency_ms) VALUES (?,?,?,?,?,?)",
                (datetime.now(timezone.utc).isoformat(), feature, query[:MAX_QUERY_CHARS],
                 float(top_score), int(found), float(latency_ms)),
            )
            return cur.lastrowid
    finally:
        conn.close()


def read_log() -> pd.DataFrame:
    conn = _conn()
    try:
        return pd.read_sql_query("SELECT * FROM usage ORDER BY id DESC", conn)
    finally:
        conn.close()


def export_csv(path: str = "data/usage_log.csv") -> str:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    read_log().to_csv(path, index=False)
    return path


def clear_log() -> None:
    """Delete the whole usage log (used by the 'Delete my data' button)."""
    DB_PATH.unlink(missing_ok=True)


if __name__ == "__main__":
    print("Saved:", export_csv())
