import asyncio
from datetime import datetime, timezone

from finance_manager.agent_contracts import AnalystReport, AuditResult, REQUIRED_REVIEW_ROLES
from finance_manager.orchestrator import run_review_cycle


NOW = datetime.now(timezone.utc)


def make_report(role):
    return AnalystReport(
        agent_role=role,
        market=role,
        as_of=NOW,
        horizon="1-3 months",
        thesis="Evidence-grounded test thesis",
        action_bias="neutral",
        evidence=[{
            "evidence_id": role,
            "provider": "test-provider",
            "source_url": "https://example.com/evidence",
            "metric": "test_metric",
            "value": 1,
            "observed_at": NOW,
            "retrieved_at": NOW,
            "quality": "primary_source",
        }],
        scenarios=[
            {"name": "base", "probability": 0.6, "portfolio_impact": "Neutral"},
            {"name": "upside", "probability": 0.2, "portfolio_impact": "Positive"},
            {"name": "downside", "probability": 0.2, "portfolio_impact": "Negative"},
        ],
        key_risks=["Test risk"],
        invalidation_triggers=["Evidence invalidated"],
        confidence=0.5,
    )


def configured_agents():
    agents = {}
    for role in REQUIRED_REVIEW_ROLES:
        async def run(context, previous, critique, selected_role=role):
            return make_report(selected_role)
        agents[role] = run
    return agents


def audit_for(reports, *, passed=True, unresolved=None):
    return AuditResult(
        passed=passed,
        reviewed_report_roles=[r.agent_role for r in reports],
        verified_evidence_ids=[
            item.evidence_id for report in reports for item in report.evidence
        ],
        unresolved_findings=unresolved or [],
        arithmetic_checked=True,
        provenance_checked=True,
    )


def test_orchestrator_passes_packet_without_issuing_recommendation():
    async def auditor(reports):
        return audit_for(reports), {}

    result = asyncio.run(run_review_cycle(
        agents=configured_agents(),
        auditor=auditor,
        context={"mode": "test"},
    ))
    assert result.status == "REVIEW_REQUIRED"
    assert result.recommendation_allowed is False
    assert len(result.rounds) == 1


def test_orchestrator_runs_bounded_critique_and_revision():
    calls = {role: 0 for role in REQUIRED_REVIEW_ROLES}

    agents = {}
    for role in REQUIRED_REVIEW_ROLES:
        async def run(context, previous, critique, selected_role=role):
            calls[selected_role] += 1
            assert calls[selected_role] == 1 or critique == "Recheck source and assumptions"
            return make_report(selected_role)
        agents[role] = run

    audit_calls = 0

    async def auditor(reports):
        nonlocal audit_calls
        audit_calls += 1
        if audit_calls == 1:
            return (
                audit_for(reports, passed=False, unresolved=["Source timestamp needs review"]),
                {role: "Recheck source and assumptions" for role in REQUIRED_REVIEW_ROLES},
            )
        return audit_for(reports), {}

    result = asyncio.run(run_review_cycle(
        agents=agents,
        auditor=auditor,
        context={},
        max_revision_rounds=1,
    ))
    assert result.status == "REVIEW_REQUIRED"
    assert result.recommendation_allowed is False
    assert len(result.rounds) == 2
    assert all(value == 2 for value in calls.values())


def test_orchestrator_abstains_when_required_agent_missing():
    agents = configured_agents()
    agents.pop(next(iter(REQUIRED_REVIEW_ROLES)))

    async def auditor(reports):
        return audit_for(reports), {}

    result = asyncio.run(run_review_cycle(agents=agents, auditor=auditor, context={}))
    assert result.status == "ABSTAIN"
    assert result.recommendation_allowed is False
    assert result.rounds == []


def test_orchestrator_abstains_when_audit_does_not_pass():
    async def auditor(reports):
        return audit_for(reports, passed=False), {}

    result = asyncio.run(run_review_cycle(
        agents=configured_agents(),
        auditor=auditor,
        context={},
        max_revision_rounds=0,
    ))
    assert result.status == "ABSTAIN"
    assert result.recommendation_allowed is False


def test_orchestrator_rejects_unbounded_revision_configuration():
    async def auditor(reports):
        return audit_for(reports), {}

    try:
        asyncio.run(run_review_cycle(
            agents=configured_agents(),
            auditor=auditor,
            context={},
            max_revision_rounds=99,
        ))
    except ValueError as exc:
        assert "between 0 and 2" in str(exc)
    else:
        raise AssertionError("Expected bounded revision validation")
