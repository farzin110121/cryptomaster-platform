import pytest

from finance_manager.orchestration import (
    AgentReport,
    AuditReport,
    Evidence,
    coordinate_research,
)


class StaticAgent:
    def __init__(self, report):
        self.report = report
        self.calls = 0

    async def analyze(self, context):
        self.calls += 1
        return self.report


class PassingAuditor:
    async def review(self, reports, context):
        return AuditReport(True)


class FailingAuditor:
    async def review(self, reports, context):
        return AuditReport(False, ("source quality insufficient",))


def report(agent_id="crypto_analyst"):
    return AgentReport(
        agent_id=agent_id,
        market="crypto",
        status="complete",
        summary="Research only.",
        claims=("A sample factual claim",),
        evidence=(Evidence(
            source="sample source",
            observed_at="2027-01-01T00:00:00Z",
            claim="Supports the sample claim",
            quality="verified_secondary",
        ),),
        confidence=0.6,
    )


@pytest.mark.asyncio
async def test_successful_audit_never_opens_recommendation_gate():
    agent = StaticAgent(report())
    result = await coordinate_research(
        {"crypto_analyst": lambda: agent}, PassingAuditor(), {}
    )
    assert result.decision == "RESEARCH_REVIEW_COMPLETE"
    assert result.recommendation_allowed is False
    assert result.review_rounds == 0


@pytest.mark.asyncio
async def test_failed_audit_fails_closed():
    agent = StaticAgent(report())
    result = await coordinate_research(
        {"crypto_analyst": lambda: agent}, FailingAuditor(), {}, max_revision_rounds=0
    )
    assert result.decision == "NO_ACTION"
    assert result.recommendation_allowed is False


@pytest.mark.asyncio
async def test_agent_exception_becomes_abstention():
    class BrokenAgent:
        async def analyze(self, context):
            raise RuntimeError("offline")

    result = await coordinate_research(
        {"crypto_analyst": BrokenAgent}, PassingAuditor(), {}
    )
    assert result.decision == "NO_ACTION"
    assert result.reports[0].status == "abstain"


@pytest.mark.asyncio
async def test_revision_rounds_are_bounded_and_feedback_is_passed():
    agent = StaticAgent(report())

    class FirstFailThenPassAuditor:
        def __init__(self):
            self.calls = 0

        async def review(self, reports, context):
            self.calls += 1
            if self.calls == 1:
                return AuditReport(False, ("needs revision",), ("recheck timestamp",))
            return AuditReport(True)

    auditor = FirstFailThenPassAuditor()
    result = await coordinate_research(
        {"crypto_analyst": lambda: agent}, auditor, {}, max_revision_rounds=1
    )
    assert result.decision == "RESEARCH_REVIEW_COMPLETE"
    assert result.review_rounds == 1
    assert auditor.calls == 2
    assert agent.calls == 2


@pytest.mark.asyncio
async def test_no_agents_means_no_action():
    result = await coordinate_research({}, PassingAuditor(), {})
    assert result.decision == "NO_ACTION"


def test_revision_limit_cannot_be_unbounded():
    with pytest.raises(ValueError):
        import asyncio
        asyncio.run(coordinate_research({}, PassingAuditor(), {}, max_revision_rounds=99))
