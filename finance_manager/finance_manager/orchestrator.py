"""Bounded multi-agent review orchestration.

This module coordinates injected specialist and auditor implementations. It does
not call an LLM, invent evidence, or issue investment recommendations.
"""
from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass, field
from typing import Any

from .agent_contracts import (
    AnalystReport,
    AuditResult,
    REQUIRED_REVIEW_ROLES,
    build_review_packet,
)


AnalystCallable = Callable[
    [dict[str, Any], AnalystReport | None, str | None],
    Awaitable[AnalystReport],
]
AuditorCallable = Callable[
    [list[AnalystReport]],
    Awaitable[tuple[AuditResult, dict[str, str]]],
]


@dataclass
class ReviewRound:
    number: int
    reports: dict[str, AnalystReport] = field(default_factory=dict)
    failures: dict[str, str] = field(default_factory=dict)
    audit: AuditResult | None = None
    critiques: dict[str, str] = field(default_factory=dict)


@dataclass
class OrchestrationResult:
    status: str
    recommendation_allowed: bool
    rounds: list[ReviewRound]
    reason: str
    review_packet: dict[str, Any] | None = None


async def _run_one(
    role: str,
    agent: AnalystCallable,
    context: dict[str, Any],
    previous: AnalystReport | None,
    critique: str | None,
    timeout_seconds: float,
) -> tuple[str, AnalystReport | Exception]:
    try:
        report = await asyncio.wait_for(
            agent(context, previous, critique), timeout=timeout_seconds
        )
        if report.agent_role != role:
            raise ValueError("Agent returned a report for a different role")
        return role, report
    except Exception as exc:
        return role, exc


async def run_review_cycle(
    *,
    agents: Mapping[str, AnalystCallable],
    auditor: AuditorCallable,
    context: dict[str, Any],
    max_revision_rounds: int = 2,
    timeout_seconds: float = 45.0,
) -> OrchestrationResult:
    """Run specialists, bounded critique/revision and independent audit.

    REVIEW_REQUIRED means only that the packet passed structural/audit checks.
    It is deliberately not a buy/sell/hold recommendation.
    """
    if not 0 <= max_revision_rounds <= 2:
        raise ValueError("max_revision_rounds must be between 0 and 2")
    if not 1 <= timeout_seconds <= 180:
        raise ValueError("timeout_seconds must be between 1 and 180")

    missing = sorted(REQUIRED_REVIEW_ROLES - set(agents))
    if missing:
        return OrchestrationResult(
            status="ABSTAIN",
            recommendation_allowed=False,
            rounds=[],
            reason="Required specialist agents are not configured: " + ", ".join(missing),
        )

    reports: dict[str, AnalystReport] = {}
    critiques: dict[str, str] = {}
    rounds: list[ReviewRound] = []

    for round_number in range(max_revision_rounds + 1):
        outcomes = await asyncio.gather(*[
            _run_one(
                role,
                agents[role],
                context,
                reports.get(role),
                critiques.get(role),
                timeout_seconds,
            )
            for role in sorted(REQUIRED_REVIEW_ROLES)
        ])
        current = ReviewRound(number=round_number + 1)
        for role, outcome in outcomes:
            if isinstance(outcome, Exception):
                current.failures[role] = type(outcome).__name__ + ": " + str(outcome)[:300]
            else:
                current.reports[role] = outcome

        if current.failures:
            rounds.append(current)
            return OrchestrationResult(
                status="ABSTAIN",
                recommendation_allowed=False,
                rounds=rounds,
                reason="One or more specialist agents failed: " + ", ".join(sorted(current.failures)),
            )

        reports = current.reports
        try:
            audit_result, next_critiques = await asyncio.wait_for(
                auditor([reports[role] for role in sorted(reports)]),
                timeout=timeout_seconds,
            )
        except Exception as exc:
            current.failures["independent_auditor"] = (
                type(exc).__name__ + ": " + str(exc)[:300]
            )
            rounds.append(current)
            return OrchestrationResult(
                status="ABSTAIN",
                recommendation_allowed=False,
                rounds=rounds,
                reason="Independent auditor failed",
            )

        current.audit = audit_result
        current.critiques = dict(next_critiques or {})
        rounds.append(current)

        packet = build_review_packet(list(reports.values()), audit_result)
        if packet["status"] == "REVIEW_REQUIRED":
            return OrchestrationResult(
                status="REVIEW_REQUIRED",
                recommendation_allowed=False,
                rounds=rounds,
                reason="Specialist reports passed the independent review gate; Chief Investment synthesis is not connected.",
                review_packet=packet,
            )

        valid_critiques = {
            role: message.strip()
            for role, message in current.critiques.items()
            if role in REQUIRED_REVIEW_ROLES and isinstance(message, str) and message.strip()
        }
        if round_number >= max_revision_rounds or not valid_critiques:
            return OrchestrationResult(
                status="ABSTAIN",
                recommendation_allowed=False,
                rounds=rounds,
                reason=packet.get("reason", "Independent review did not pass and no further valid revision is available"),
                review_packet=packet,
            )
        critiques = valid_critiques

    return OrchestrationResult(
        status="ABSTAIN",
        recommendation_allowed=False,
        rounds=rounds,
        reason="Bounded review rounds exhausted",
    )
