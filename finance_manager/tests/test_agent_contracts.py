from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from finance_manager.agent_contracts import (
    AnalystReport,
    AuditResult,
    EvidenceItem,
    build_review_packet,
)
from finance_manager.agents import AGENT_GROUPS, AGENT_ROLES


NOW = datetime.now(timezone.utc)


def evidence(evidence_id="ev-1"):
    return EvidenceItem(
        evidence_id=evidence_id,
        provider="test-primary",
        source_url="https://example.com/data",
        metric="reference_price",
        value=100,
        unit="USD",
        observed_at=NOW,
        retrieved_at=NOW,
        quality="primary_source",
    )


def report(role):
    return AnalystReport(
        agent_role=role,
        market=role.removesuffix("_analyst"),
        as_of=NOW,
        horizon="1-3 months",
        thesis="Evidence-led test report",
        action_bias="neutral",
        evidence=[evidence(role)],
        scenarios=[
            {"name": "base", "probability": 0.6, "portfolio_impact": "Neutral"},
            {"name": "upside", "probability": 0.2, "portfolio_impact": "Positive"},
            {"name": "downside", "probability": 0.2, "portfolio_impact": "Negative"},
        ],
        key_risks=["Liquidity risk"],
        invalidation_triggers=["Source data invalidated"],
        confidence=0.5,
    )


def complete_reports():
    roles = [
        "crypto_analyst",
        "iran_equities_analyst",
        "metals_analyst",
        "macro_analyst",
        "opportunity_discovery",
        "portfolio_risk",
    ]
    return [report(role) for role in roles]


def passed_audit(reports):
    ids = [item.evidence[0].evidence_id for item in reports]
    return AuditResult(
        passed=True,
        reviewed_report_roles=[item.agent_role for item in reports],
        verified_evidence_ids=ids,
        arithmetic_checked=True,
        provenance_checked=True,
    )


def test_agent_registry_covers_all_required_groups():
    assert "crypto_data" in AGENT_GROUPS["data_acquisition"]
    assert "iran_equities_analyst" in AGENT_GROUPS["market_analysis"]
    assert "chief_investment" in AGENT_GROUPS["governance"]
    assert "independent_auditor" in AGENT_ROLES


def test_evidence_requires_timezone_and_http_source():
    with pytest.raises(ValidationError):
        EvidenceItem(
            evidence_id="bad",
            provider="source",
            source_url="not-a-url",
            metric="price",
            value=1,
            observed_at=datetime(2026, 1, 1),
            retrieved_at=NOW,
            quality="primary_source",
        )


def test_chief_review_gate_abstains_when_specialist_missing():
    reports = complete_reports()[:-1]
    result = build_review_packet(reports, passed_audit(reports))
    assert result["status"] == "ABSTAIN"
    assert result["recommendation_allowed"] is False
    assert "portfolio_risk" in result["missing_roles"]


def test_chief_review_gate_abstains_when_audit_fails():
    reports = complete_reports()
    audit = passed_audit(reports).model_copy(update={"passed": False})
    result = build_review_packet(reports, audit)
    assert result["status"] == "ABSTAIN"
    assert result["recommendation_allowed"] is False


def test_chief_review_gate_never_issues_recommendation():
    reports = complete_reports()
    result = build_review_packet(reports, passed_audit(reports))
    assert result["status"] == "REVIEW_REQUIRED"
    assert result["recommendation_allowed"] is False


def test_unverified_evidence_blocks_review():
    reports = complete_reports()
    audit = passed_audit(reports).model_copy(update={"verified_evidence_ids": []})
    result = build_review_packet(reports, audit)
    assert result["status"] == "ABSTAIN"
    assert result["recommendation_allowed"] is False
