"""SQLite persistence layer for assessments and saved properties."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional


DEFAULT_DB_PATH = Path(__file__).resolve().parent / "real_estate_expert.db"


class AssessmentDatabase:
    """Lightweight SQLite store for saving assessments and property comparison profiles."""

    def __init__(self, db_path: Optional[Path] = None) -> None:
        self.db_path = Path(db_path) if db_path else DEFAULT_DB_PATH
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS assessments (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    goal TEXT NOT NULL,
                    country TEXT,
                    city TEXT,
                    property_category TEXT,
                    property_subtype TEXT,
                    suitability_score REAL,
                    recommendation TEXT,
                    confidence_level TEXT,
                    inputs_json TEXT NOT NULL,
                    results_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.commit()

    def save_assessment(
        self,
        title: str,
        inputs: Dict[str, Any],
        results: Dict[str, Any],
    ) -> int:
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO assessments (
                    title, goal, country, city, property_category, property_subtype,
                    suitability_score, recommendation, confidence_level,
                    inputs_json, results_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    title.strip() or "Untitled Assessment",
                    str(inputs.get("goal", "General Consultation")),
                    str(inputs.get("country", "")),
                    str(inputs.get("city", "")),
                    str(inputs.get("property_category", "")),
                    str(inputs.get("property_subtype", "")),
                    results.get("suitability_score"),
                    str(results.get("recommendation", "")),
                    str(results.get("confidence_level", "")),
                    json.dumps(inputs, default=str),
                    json.dumps(results, default=str),
                    now,
                ),
            )
            conn.commit()
            return int(cur.lastrowid)

    def list_assessments(self, limit: int = 50) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT id, title, goal, country, city, property_category, property_subtype,
                       suitability_score, recommendation, confidence_level, created_at
                FROM assessments
                ORDER BY id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
            return [dict(r) for r in rows]

    def get_assessment(self, assessment_id: int) -> Optional[Dict[str, Any]]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM assessments WHERE id = ?",
                (assessment_id,),
            ).fetchone()
            if not row:
                return None
            data = dict(row)
            data["inputs"] = json.loads(data.pop("inputs_json"))
            data["results"] = json.loads(data.pop("results_json"))
            return data

    def delete_assessment(self, assessment_id: int) -> bool:
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM assessments WHERE id = ?", (assessment_id,))
            conn.commit()
            return cur.rowcount > 0
