import asyncio
import json
import sqlite3
from datetime import datetime, timezone

import pytest

from finance_manager.agent_contracts import AuditResult, REQUIRED_REVIEW_ROLES
from finance_manager.orchestrator import OrchestrationResult, run_review_cycle
from finance_manager.review_store import get_review_run, persist_review_result
from test_orchestrator import audit_for, configured_agents


def test_persists_review_and_round_history_atomically(tmp_path):
    async def auditor(reports):
        return audit_for(reports), {}

    result = asyncio.run(run_review_cycle(
        agents=configured_agents(), auditor=auditor, context={}
    ))
    path = tmp_path / "reviews.sqlite3"
    run_id = persist_review_result(
        result,
        context_fingerprint="sha256:example-fingerprint",
        created_at=datetime(2027, 1, 1, tzinfo=timezone.utc),
        database_path=path,
    )

    stored = get_review_run(run_id, database_path=path)
    assert stored is not None
    assert stored["status"] == "REVIEW_REQUIRED"
    assert stored["recommendation_allowed"] == 0
    assert stored["context_fingerprint"] == "sha256:example-fingerprint"
    assert len(stored["rounds"]) == 1
    assert set(stored["rounds"][0]["reports"]) == REQUIRED_REVIEW_ROLES
    assert stored["rounds"][0]["audit"]["passed"] is True


def test_persists_abstention_without_rounds(tmp_path):
    result = OrchestrationResult(
        status="ABSTAIN",
        recommendation_allowed=False,
        rounds=[],
        reason="Required agents are unavailable",
    )
    path = tmp_path / "reviews.sqlite3"
    run_id = persist_review_result(result, database_path=path)
    stored = get_review_run(run_id, database_path=path)
    assert stored["status"] == "ABSTAIN"
    assert stored["rounds"] == []


def test_rejects_naive_timestamp_and_invalid_fingerprint(tmp_path):
    result = OrchestrationResult("ABSTAIN", False, [], "not ready")
    with pytest.raises(ValueError, match="timezone-aware"):
        persist_review_result(
            result,
            created_at=datetime(2027, 1, 1),
            database_path=tmp_path / "reviews.sqlite3",
        )
    with pytest.raises(ValueError, match="context_fingerprint"):
        persist_review_result(
            result,
            context_fingerprint="",
            database_path=tmp_path / "reviews.sqlite3",
        )


def test_does_not_store_raw_context_or_prompt(tmp_path):
    result = OrchestrationResult("ABSTAIN", False, [], "safe abstention")
    path = tmp_path / "reviews.sqlite3"
    persist_review_result(result, database_path=path)
    with sqlite3.connect(path) as conn:
        stored = " ".join(
            str(value)
            for table in ("review_runs", "review_rounds")
            for row in conn.execute(f"SELECT * FROM {table}")
            for value in row
        )
    assert "raw_context" not in stored
    assert "secret_prompt" not in stored


def test_run_and_persist_wrapper_journals_execution(tmp_path):
    from finance_manager.review_store import run_and_persist_review_cycle

    async def auditor(reports):
        return audit_for(reports), {}

    result, run_id = asyncio.run(run_and_persist_review_cycle(
        agents=configured_agents(),
        auditor=auditor,
        context={"non_persisted": "secret_prompt"},
        database_path=tmp_path / "wrapped.sqlite3",
    ))
    stored = get_review_run(run_id, database_path=tmp_path / "wrapped.sqlite3")
    assert result.status == "REVIEW_REQUIRED"
    assert stored["status"] == result.status
    assert "secret_prompt" not in json.dumps(stored)
