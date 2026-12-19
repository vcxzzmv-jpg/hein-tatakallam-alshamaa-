
# -*- coding: utf-8 -*-
"""
قاعدة بيانات منصة حين تتكلم الشمعة
حفظ المفضلة وخطط التداول وسجل التنبيهات
"""

import sqlite3
import os
from datetime import datetime

DB_PATH = os.path.join(
    os.path.dirname(__file__),
    "candle_platform.db"
)


def get_connection():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def init_db():
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS favorites (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                symbol TEXT UNIQUE NOT NULL,
                created_at TEXT NOT NULL
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS alerts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                symbol TEXT NOT NULL,
                timeframe TEXT,
                level TEXT,
                score REAL,
                message TEXT,
                created_at TEXT NOT NULL
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS trading_plans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                symbol TEXT NOT NULL,
                entry_price REAL,
                stop_loss REAL,
                target_1 REAL,
                target_2 REAL,
                notes TEXT,
                created_at TEXT NOT NULL
            )
        """)


def add_favorite(symbol):
    symbol = symbol.strip().upper()

    with get_connection() as conn:
        conn.execute("""
            INSERT OR IGNORE INTO favorites (symbol, created_at)
            VALUES (?, ?)
        """, (symbol, datetime.now().isoformat()))


def get_favorites():
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT symbol, created_at
            FROM favorites
            ORDER BY id DESC
        """).fetchall()

    return [dict(row) for row in rows]


def remove_favorite(symbol):
    with get_connection() as conn:
        conn.execute(
            "DELETE FROM favorites WHERE symbol = ?",
            (symbol.strip().upper(),)
        )


def save_alert(alert):
    with get_connection() as conn:
        conn.execute("""
            INSERT INTO alerts
            (symbol, timeframe, level, score, message, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            alert.get("symbol", ""),
            alert.get("timeframe", ""),
            alert.get("level", ""),
            alert.get("score", 0),
            alert.get("message", ""),
            datetime.now().isoformat()
        ))


def get_alerts(limit=100):
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT *
            FROM alerts
            ORDER BY id DESC
            LIMIT ?
        """, (int(limit),)).fetchall()

    return [dict(row) for row in rows]


def save_trading_plan(
    symbol,
    entry_price=None,
    stop_loss=None,
    target_1=None,
    target_2=None,
    notes=""
):
    with get_connection() as conn:
        conn.execute("""
            INSERT INTO trading_plans
            (symbol, entry_price, stop_loss, target_1,
             target_2, notes, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            symbol.strip().upper(),
            entry_price,
            stop_loss,
            target_1,
            target_2,
            notes,
            datetime.now().isoformat()
        ))


def get_trading_plans(symbol=None):
    with get_connection() as conn:
        if symbol:
            rows = conn.execute("""
                SELECT *
                FROM trading_plans
                WHERE symbol = ?
                ORDER BY id DESC
            """, (symbol.strip().upper(),)).fetchall()
        else:
            rows = conn.execute("""
                SELECT *
                FROM trading_plans
                ORDER BY id DESC
            """).fetchall()

    return [dict(row) for row in rows]


# إنشاء الجداول عند استيراد الملف
init_db()
