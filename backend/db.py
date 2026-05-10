import os
import json
import sqlite3
from typing import Any, Dict, Optional


def get_db_path() -> str:
    base_dir = os.path.dirname(__file__)
    return os.path.join(base_dir, "clearflow.db")


def init_db() -> None:
    db_path = get_db_path()
    conn = sqlite3.connect(db_path)
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS submissions (
                id TEXT PRIMARY KEY,
                created_at TEXT NOT NULL,
                country TEXT NOT NULL,
                filename TEXT,
                extracted_json TEXT NOT NULL,
                anomalies_json TEXT NOT NULL
            )
            """
        )
        conn.commit()
    finally:
        conn.close()


def insert_submission(
    submission_id: str,
    created_at: str,
    country: str,
    filename: str,
    extracted: Dict[str, Any],
    anomalies: Any,
) -> None:
    db_path = get_db_path()
    conn = sqlite3.connect(db_path)
    try:
        conn.execute(
            """
            INSERT INTO submissions (id, created_at, country, filename, extracted_json, anomalies_json)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                submission_id,
                created_at,
                country,
                filename,
                json.dumps(extracted, ensure_ascii=False),
                json.dumps(anomalies, ensure_ascii=False),
            ),
        )
        conn.commit()
    finally:
        conn.close()

