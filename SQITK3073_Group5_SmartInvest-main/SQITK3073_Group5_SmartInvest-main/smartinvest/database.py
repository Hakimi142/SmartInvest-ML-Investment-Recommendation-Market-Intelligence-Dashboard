import sqlite3
import pandas as pd
from datetime import datetime
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "SmartInvest.db")


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create all tables if they don't exist."""
    conn = get_conn()
    c = conn.cursor()

    # Price history table
    c.execute("""
    CREATE TABLE IF NOT EXISTS price_history (
        id        INTEGER PRIMARY KEY AUTOINCREMENT,
        ticker    TEXT NOT NULL,
        date      TEXT NOT NULL,
        open      REAL,
        high      REAL,
        low       REAL,
        close     REAL,
        volume    REAL,
        rsi       REAL,
        sma_20    REAL,
        sma_50    REAL,
        macd      REAL,
        created_at TEXT DEFAULT (datetime('now')),
        UNIQUE(ticker, date)
    )
    """)

    # Predictions table
    c.execute("""
    CREATE TABLE IF NOT EXISTS predictions (
        id             INTEGER PRIMARY KEY AUTOINCREMENT,
        ticker         TEXT NOT NULL,
        prediction_date TEXT NOT NULL,
        current_price  REAL,
        predicted_price REAL,
        predicted_pct  REAL,
        recommendation TEXT,
        mae            REAL,
        r2             REAL,
        mape           REAL,
        created_at     TEXT DEFAULT (datetime('now'))
    )
    """)

    # News / scraped articles table
    c.execute("""
    CREATE TABLE IF NOT EXISTS news_articles (
        id         INTEGER PRIMARY KEY AUTOINCREMENT,
        source     TEXT,
        title      TEXT NOT NULL,
        url        TEXT,
        summary    TEXT,
        scraped_at TEXT DEFAULT (datetime('now')),
        UNIQUE(title)
    )
    """)

    # Portfolio watchlist table
    c.execute("""
    CREATE TABLE IF NOT EXISTS watchlist (
        id        INTEGER PRIMARY KEY AUTOINCREMENT,
        ticker    TEXT NOT NULL UNIQUE,
        label     TEXT,
        currency  TEXT,
        added_at  TEXT DEFAULT (datetime('now'))
    )
    """)

    # Seed default watchlist
    defaults = [
        ("GC=F",    "Gold (XAU/USD)",        "USD"),
        ("1155.KL", "Maybank",               "MYR"),
        ("1295.KL", "Public Bank",           "MYR"),
        ("1023.KL", "CIMB Group",            "MYR"),
        ("6033.KL", "Petronas Gas",          "MYR"),
        ("5225.KL", "IHH Healthcare",        "MYR"),
        ("6888.KL", "Axiata",                "MYR"),
        ("5347.KL", "Tenaga Nasional",       "MYR"),
        ("4197.KL", "Sime Darby",            "MYR"),
    ]
    c.executemany(
        "INSERT OR IGNORE INTO watchlist (ticker, label, currency) VALUES (?,?,?)",
        defaults,
    )

    conn.commit()
    conn.close()


def save_price_history(ticker: str, df: pd.DataFrame):
    """Insert/update price rows from a DataFrame into price_history."""
    conn = get_conn()
    rows = []
    for date, row in df.iterrows():
        rows.append((
            ticker,
            str(date.date()),
            float(row.get("Open",  0) or 0),
            float(row.get("High",  0) or 0),
            float(row.get("Low",   0) or 0),
            float(row.get("Close", 0) or 0),
            float(row.get("Volume",0) or 0),
            float(row.get("RSI",   0) or 0),
            float(row.get("SMA_20",0) or 0),
            float(row.get("SMA_50",0) or 0),
            float(row.get("MACD",  0) or 0),
        ))
    conn.executemany("""
        INSERT OR REPLACE INTO price_history
        (ticker, date, open, high, low, close, volume, rsi, sma_20, sma_50, macd)
        VALUES (?,?,?,?,?,?,?,?,?,?,?)
    """, rows)
    conn.commit()
    conn.close()


def save_prediction(ticker, current, predicted, pct, rec, mae, r2, mape):
    conn = get_conn()
    conn.execute("""
        INSERT INTO predictions
        (ticker, prediction_date, current_price, predicted_price, predicted_pct,
         recommendation, mae, r2, mape)
        VALUES (?,?,?,?,?,?,?,?,?)
    """, (ticker, datetime.now().strftime("%Y-%m-%d %H:%M"), current, predicted, pct, rec, mae, r2, mape))
    conn.commit()
    conn.close()


def save_news(articles: list):
    """articles = list of dicts with keys: source, title, url, summary"""
    conn = get_conn()
    for a in articles:
        try:
            conn.execute("""
                INSERT OR IGNORE INTO news_articles (source, title, url, summary)
                VALUES (?,?,?,?)
            """, (a.get("source",""), a.get("title",""), a.get("url",""), a.get("summary","")))
        except Exception:
            pass
    conn.commit()
    conn.close()


def get_prediction_history(ticker: str, limit: int = 20) -> pd.DataFrame:
    conn = get_conn()
    df = pd.read_sql_query("""
        SELECT prediction_date, current_price, predicted_price, predicted_pct,
               recommendation, mae, r2, mape
        FROM predictions
        WHERE ticker = ?
        ORDER BY id DESC LIMIT ?
    """, conn, params=(ticker, limit))
    conn.close()
    return df


def get_price_history_db(ticker: str, limit: int = 90) -> pd.DataFrame:
    conn = get_conn()
    df = pd.read_sql_query("""
        SELECT date, open, high, low, close, volume, rsi, sma_20, sma_50, macd
        FROM price_history
        WHERE ticker = ?
        ORDER BY date DESC LIMIT ?
    """, conn, params=(ticker, limit))
    conn.close()
    return df


def get_recent_news(limit: int = 10) -> pd.DataFrame:
    conn = get_conn()
    df = pd.read_sql_query("""
        SELECT source, title, url, summary, scraped_at
        FROM news_articles
        ORDER BY id DESC LIMIT ?
    """, conn, params=(limit,))
    conn.close()
    return df


def get_all_predictions_summary() -> pd.DataFrame:
    conn = get_conn()
    df = pd.read_sql_query("""
        SELECT ticker, recommendation,
               round(avg(predicted_pct),2) as avg_pred_pct,
               round(avg(r2),4)            as avg_r2,
               round(avg(mae),4)           as avg_mae,
               count(*)                    as total_predictions,
               max(prediction_date)        as last_run
        FROM predictions
        GROUP BY ticker
        ORDER BY last_run DESC
    """, conn)
    conn.close()
    return df


def get_watchlist() -> list:
    conn = get_conn()
    rows = conn.execute("SELECT ticker, label, currency FROM watchlist").fetchall()
    conn.close()
    return [dict(r) for r in rows]
