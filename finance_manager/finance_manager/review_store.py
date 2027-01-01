"""Durable, privacy-minimizing persistence for multi-agent review cycles.

Only structured review outputs and a caller-supplied opaque context fingerprint are
stored. Raw prompts, portfolio data, credentials and provider payloads are not.
"""
from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .config import settings
from .orchestrator import OrchestrationResult


REVIEW_SCHEMA = """
CREATE TABLE IF NOT EXISTS review_runs (
    run_id TEXT PRIMARY KEY,
    created_at TEXT NOT NULL,
    status TEXT NOT NULL,
    recommendation_allowed INTEGER NOT NULL CHECK (recommendation_allowed IN (0, 1)),
    reason TEXT NOT NULL,
    context_fingerprint TEXT
);
CREATE TABLE IF NOT EXISTS review_rounds (
    run_id TEXT NOT NULL REFERENCES review_runs(run_id) ON DELETE CASCADE,
    round_number INTEGER NOT NULL,
    reports_json TEXT NOT NULL,
    failures_json TEXT NOT NULL,
    audit_json TEXT,
    critiques_json TEXT NOT NULL,
    PRIMARY KEY (run_id, round_number)
);
CREATE INDEX IF NOT EXISTS idx_review_runs_created ON review_runs(created_at);
CREATE INDEX IF NOT EXISTS idx_review_runs_status ON review_runs(status);
"""


def persist_review_result(
    result: OrchestrationResult,
    *,
    context_fingerprint: str | None = None,
    created_at: datetime | None = None,
    database_path: str | Path | None = None,
) -> str:
    """Atomically persist a completed review; returns its durable run identifier."""
    if context_fingerprint is not None and (
        not isinstance(context_fingerprint, str)
        or not 1 <= len(context_fingerprint) <= 128
    ):
        raise ValueError("context_fingerprint must contain 1 to 128 characters")
    timestamp = created_at or datetime.now(timezone.utc)
    if timestamp.tzinfo is None or timestamp.utcoffset() is None:
        raise ValueError("created_at must be timezone-aware")

    path = Path(database_path or settings.database_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    run_id = str(uuid.uuid4())

    with sqlite3.connect(path) as conn:
        conn.execute("PRAGMA foreign_keys=ON")
        conn.executescript(REVIEW_SCHEMA)
        conn.execute(
            """INSERT INTO review_runs
            (run_id, created_at, status, recommendation_allowed, reason, context_fingerprint)
            VALUES (?, ?, ?, ?, ?, ?)""",
            (
                run_id,
                timestamp.isoformat(),
                result.status,
                int(result.recommendation_allowed),
                result.reason[:2000],
                context_fingerprint,
            ),
        )
        for review_round in result.rounds:
            reports = {
                role: report.model_dump(mode="json")
                for role, report in review_round.reports.items()
            }
            audit: dict[str, Any] | None = (
                review_round.audit.model_dump(mode="json")
                if review_round.audit is not None
                else None
            )
            conn.execute(
                """INSERT INTO review_rounds
                (run_id, round_number, reports_json, failures_json, audit_json, critiques_json)
                VALUES (?, ?, ?, ?, ?, ?)""",
                (
                    run_id,
                    review_round.number,
                    json.dumps(reports, ensure_ascii=False, allow_nan=False),
                    json.dumps(review_round.failures, ensure_ascii=False, allow_nan=False),
                    json.dumps(audit, ensure_ascii=False, allow_nan=False),
                    json.dumps(review_round.critiques, ensure_ascii=False, allow_nan=False),
                ),
            )
    return run_id


def get_review_run(run_id: str, *, database_path: str | Path | None = None) -> dict[str, Any] | None:
    """Read one persisted review and its bounded round history."""
    path = Path(database_path or settings.database_path)
    if not path.exists():
        return None
    with sqlite3.connect(path) as conn:
        conn.row_factory = sqlite3.Row
        run = conn.execute(
            "SELECT * FROM review_runs WHERE run_id = ?", (run_id,)
        ).fetchone()
        if run is None:
            return None
        rounds = conn.execute(
            """SELECT round_number, reports_json, failures_json, audit_json, critiques_json
            FROM review_rounds WHERE run_id = ? ORDER BY round_number""",
            (run_id,),
        ).fetchall()
    return {
        **dict(run),
        "rounds": [
            {
                "round_number": row["round_number"],
                "reports": json.loads(row["reports_json"]),
                "failures": json.loads(row["failures_json"]),
                "audit": json.loads(row["audit_json"]) if row["audit_json"] else None,
                "critiques": json.loads(row["critiques_json"]),
            }
            for row in rounds
        ],
    }


async def run_and_persist_review_cycle(
    *,
    agents,
    auditor,
    context: dict[str, Any],
    max_revision_rounds: int = 2,
    timeout_seconds: float = 45.0,
    context_fingerprint: str | None = None,
    database_path: str | Path | None = None,
) -> tuple[OrchestrationResult, str]:
    """Execute the bounded review and persist its result before returning it."""
    from .orchestrator import run_review_cycle

    result = await run_review_cycle(
        agents=agents,
        auditor=auditor,
        context=context,
        max_revision_rounds=max_revision_rounds,
        timeout_seconds=timeout_seconds,
    )
    run_id = persist_review_result(
        result,
        context_fingerprint=context_fingerprint,
        database_path=database_path,
    )
    return result, run_id
