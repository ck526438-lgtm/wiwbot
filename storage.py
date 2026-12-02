"""
wiwbot - Storage
Journalisation transactionnelle SQLite + persistance d'état.
"""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from typing import List, Optional, Dict, Any


class BotStorage:
    def __init__(self, db_path: str = "bot_state.db"):
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self._create_tables()

    def _create_tables(self):
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS trade_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp_utc TEXT NOT NULL,
                symbol TEXT NOT NULL,
                direction TEXT NOT NULL,
                volume REAL NOT NULL,
                price REAL NOT NULL,
                sl REAL NOT NULL,
                tp REAL NOT NULL,
                z_score REAL,
                vol_ratio REAL,
                atr REAL,
                mt5_retcode INTEGER,
                status TEXT NOT NULL,
                note TEXT
            )
        """)
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS bot_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp_utc TEXT NOT NULL,
                level TEXT NOT NULL,
                message TEXT NOT NULL
            )
        """)
        self.conn.commit()

    def log_execution(
        self,
        symbol: str,
        direction: str,
        volume: float,
        price: float,
        sl: float,
        tp: float,
        z_score: float,
        vol_ratio: float,
        atr: float,
        retcode: Optional[int],
        status: str,
        note: str = "",
    ):
        self.conn.execute(
            """
            INSERT INTO trade_logs
            (timestamp_utc, symbol, direction, volume, price, sl, tp,
             z_score, vol_ratio, atr, mt5_retcode, status, note)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                datetime.now(timezone.utc).isoformat(),
                symbol,
                direction,
                volume,
                price,
                sl,
                tp,
                z_score,
                vol_ratio,
                atr,
                retcode,
                status,
                note,
            ),
        )
        self.conn.commit()

    def log_event(self, level: str, message: str):
        self.conn.execute(
            "INSERT INTO bot_events (timestamp_utc, level, message) VALUES (?, ?, ?)",
            (datetime.now(timezone.utc).isoformat(), level, message),
        )
        self.conn.commit()

    def get_recent_trades(self, limit: int = 50) -> List[Dict[str, Any]]:
        cur = self.conn.execute(
            "SELECT * FROM trade_logs ORDER BY id DESC LIMIT ?", (limit,)
        )
        return [dict(row) for row in cur.fetchall()]

    def get_recent_events(self, limit: int = 100) -> List[Dict[str, Any]]:
        cur = self.conn.execute(
            "SELECT * FROM bot_events ORDER BY id DESC LIMIT ?", (limit,)
        )
        return [dict(row) for row in cur.fetchall()]

    def close(self):
        self.conn.close()
