"""Bounded multi-agent research orchestration.

This module coordinates research only. It never places orders or emits an executable
trade instruction. Missing agents, weak evidence, failed audits, and exhausted review
rounds all fail closed to NO_ACTION.
"""
from __future__ import annotations

import asyncio
from dataclasses import asdict, dataclass, field
from typing import Awaitable, Callable, Mapping, Protocol, Sequence


@dataclass(frozen=True)
class Evidence:
    source: str
    observed_at: str
    claim: str
    quality: str
    url: str | None = None


@dataclass(frozen=True)
class AgentReport:
    agent_id: str
    market: str
    status: str
    summary: str
    claims: tuple[str, ...] = ()
    evidence: tuple[Evidence, ...] = ()
    limitations: tuple[str, ...] = ()
    confidence: float = 0.0
    revision: int = 0


@dataclass(frozen=True)
class AuditReport:
    passed: bool
    issues: tuple[str, ...] = ()
    required_corrections: tuple[str, ...] = ()


@dataclass(frozen=True)
class ChiefDecision:
    decision: str
    rationale: tuple[str, ...]
    reports: tuple[AgentReport, ...]
    audit: AuditReport
    review_rounds: int
    recommendation_allowed: bool = False


class ResearchAgent(Protocol):
    async def analyze(self, context: Mapping[str, object]) -> AgentReport: ...


class Auditor(Protocol):
    async def review(
        self, reports: Sequence[AgentReport], context: Mapping[str, object]
    ) -> AuditReport: ...


AgentFactory = Callable[[], ResearchAgent]


def _valid_report(report: AgentReport, expected_id: str) -> bool:
    if report.agent_id != expected_id or report.status not in {"complete", "abstain"}:
        return False
    if not 0.0 <= report.confidence <= 1.0:
        return False
    if report.status == "complete" and not report.evidence:
        return False
    for item in report.evidence:
        if not item.source.strip() or not item.observed_at.strip() or not item.claim.strip():
            return False
        if item.quality not in {"verified_primary", "verified_secondary", "aggregator_unverified"}:
            return False
    return True


async def _run_one(agent_id: str, factory: AgentFactory, context: Mapping[str, object]) -> AgentReport:
    try:
        report = await factory().analyze(context)
        if not _valid_report(report, agent_id):
            return AgentReport(
                agent_id=agent_id,
                market="unknown",
                status="abstain",
                summary="Agent output failed schema or evidence validation.",
                limitations=("invalid_agent_report",),
            )
        return report
    except Exception as exc:
        return AgentReport(
            agent_id=agent_id,
            market="unknown",
            status="abstain",
            summary="Agent execution failed; no conclusion produced.",
            limitations=(f"agent_error:{type(exc).__name__}",),
        )


async def coordinate_research(
    agents: Mapping[str, AgentFactory],
    auditor: Auditor,
    context: Mapping[str, object],
    *,
    max_revision_rounds: int = 1,
) -> ChiefDecision:
    """Run all supplied analysts, request bounded revisions, then fail closed."""
    if max_revision_rounds < 0 or max_revision_rounds > 2:
        raise ValueError("max_revision_rounds must be between 0 and 2")
    if not agents:
        empty_audit = AuditReport(False, ("no_research_agents_configured",))
        return ChiefDecision("NO_ACTION", ("No research agents are configured.",), (), empty_audit, 0)

    reports = await asyncio.gather(
        *(_run_one(agent_id, factory, context) for agent_id, factory in agents.items())
    )
    rounds = 0
    audit_result = AuditReport(False, ("audit_not_run",))

    while True:
        try:
            audit_result = await auditor.review(tuple(reports), context)
        except Exception as exc:
            audit_result = AuditReport(False, (f"auditor_error:{type(exc).__name__}",))
        if audit_result.passed:
            break
        if rounds >= max_revision_rounds or not audit_result.required_corrections:
            break

        rounds += 1
        revision_context = dict(context)
        revision_context["audit_feedback"] = audit_result.required_corrections
        revised = []
        for previous in reports:
            factory = agents.get(previous.agent_id)
            if factory is None or previous.status == "abstain":
                revised.append(previous)
                continue
            revised.append(await _run_one(previous.agent_id, factory, revision_context))
        reports = revised

    usable = [r for r in reports if r.status == "complete"]
    abstained = [r for r in reports if r.status != "complete"]
    reasons = []
    if abstained:
        reasons.append(f"{len(abstained)} analyst(s) abstained or failed validation.")
    if not audit_result.passed:
        reasons.extend(audit_result.issues or ("Independent audit did not pass.",))
    if not usable:
        reasons.append("No usable analyst report is available.")
    if not audit_result.passed or not usable or abstained:
        return ChiefDecision("NO_ACTION", tuple(reasons), tuple(reports), audit_result, rounds)

    # A passed research review is not an investment recommendation. Portfolio risk,
    # suitability, current holdings, and a separate recommendation gate remain required.
    return ChiefDecision(
        "RESEARCH_REVIEW_COMPLETE",
        ("Research reports passed the independent audit; portfolio decision gate remains closed.",),
        tuple(reports),
        audit_result,
        rounds,
        recommendation_allowed=False,
    )


def decision_to_dict(decision: ChiefDecision) -> dict[str, object]:
    return asdict(decision)
