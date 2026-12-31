import json
import sqlite3
from pathlib import Path
from typing import Any
from .config import settings

SCHEMA = """
CREATE TABLE IF NOT EXISTS observations (
 id INTEGER PRIMARY KEY AUTOINCREMENT, asset TEXT NOT NULL, provider TEXT NOT NULL,
 price_usd REAL NOT NULL, currency TEXT NOT NULL, observed_at TEXT NOT NULL,
 received_at TEXT NOT NULL, quality TEXT NOT NULL, raw_json TEXT NOT NULL,
 UNIQUE(asset, provider, observed_at)
);
CREATE INDEX IF NOT EXISTS idx_observations_asset_time ON observations(asset, observed_at);
CREATE TABLE IF NOT EXISTS portfolio_positions (
 id INTEGER PRIMARY KEY AUTOINCREMENT, asset TEXT NOT NULL, quantity REAL NOT NULL,
 cost_basis REAL, currency TEXT NOT NULL DEFAULT 'USD', updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS audit_log (
 id INTEGER PRIMARY KEY AUTOINCREMENT, event_type TEXT NOT NULL,
 details_json TEXT NOT NULL, created_at TEXT NOT NULL
);
"""

def connect():
    path = Path(settings.database_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    return conn

def init_db():
    with connect() as conn:
        conn.executescript(SCHEMA)

def audit(event_type: str, details: dict[str, Any], created_at: str):
    with connect() as conn:
        conn.execute("INSERT INTO audit_log(event_type, details_json, created_at) VALUES(?,?,?)",
                     (event_type, json.dumps(details, ensure_ascii=False), created_at))
