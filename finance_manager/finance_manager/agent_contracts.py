from datetime import datetime
from typing import Literal
from urllib.parse import urlparse

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


AgentRole = Literal[
    "crypto_analyst",
    "iran_equities_analyst",
    "metals_analyst",
    "macro_analyst",
    "real_estate_analyst",
    "opportunity_discovery",
    "portfolio_risk",
]

EvidenceQuality = Literal[
    "primary_source",
    "verified_independent",
    "aggregator_unverified",
    "secondary_unverified",
]


class EvidenceItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    evidence_id: str = Field(min_length=1, max_length=100)
    provider: str = Field(min_length=1, max_length=100)
    source_url: str = Field(min_length=8, max_length=2048)
    metric: str = Field(min_length=1, max_length=200)
    value: str | float | int
    unit: str | None = Field(default=None, max_length=40)
    observed_at: datetime
    retrieved_at: datetime
    quality: EvidenceQuality

    @field_validator("source_url")
    @classmethod
    def require_http_source(cls, value: str) -> str:
        parsed = urlparse(value)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValueError("Evidence source must be an absolute HTTP(S) URL")
        return value

    @model_validator(mode="after")
    def require_timezone_aware_timestamps(self):
        for field_name in ("observed_at", "retrieved_at"):
            value = getattr(self, field_name)
            if value.tzinfo is None or value.utcoffset() is None:
                raise ValueError(f"{field_name} must include a timezone")
        if self.observed_at > self.retrieved_at:
            raise ValueError("observed_at cannot be later than retrieved_at")
        return self


class Scenario(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=80)
    probability: float | None = Field(default=None, ge=0, le=1)
    assumptions: list[str] = Field(default_factory=list, max_length=12)
    portfolio_impact: str = Field(min_length=1, max_length=1000)


class AnalystReport(BaseModel):
    model_config = ConfigDict(extra="forbid")

    agent_role: AgentRole
    market: str = Field(min_length=2, max_length=80)
    as_of: datetime
    horizon: str = Field(min_length=2, max_length=80)
    thesis: str = Field(min_length=1, max_length=3000)
    action_bias: Literal["positive", "neutral", "negative", "no_view"]
    evidence: list[EvidenceItem] = Field(min_length=1, max_length=100)
    scenarios: list[Scenario] = Field(min_length=3, max_length=3)
    key_risks: list[str] = Field(min_length=1, max_length=20)
    invalidation_triggers: list[str] = Field(min_length=1, max_length=20)
    confidence: float = Field(ge=0, le=1)
    limitations: list[str] = Field(default_factory=list, max_length=20)

    @field_validator("as_of")
    @classmethod
    def require_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("as_of must include a timezone")
        return value


class AuditResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    passed: bool
    reviewed_report_roles: list[str] = Field(default_factory=list)
    verified_evidence_ids: list[str] = Field(default_factory=list)
    unresolved_findings: list[str] = Field(default_factory=list)
    arithmetic_checked: bool = False
    provenance_checked: bool = False


REQUIRED_REVIEW_ROLES = {
    "crypto_analyst",
    "iran_equities_analyst",
    "metals_analyst",
    "macro_analyst",
    "opportunity_discovery",
    "portfolio_risk",
}


def build_review_packet(
    reports: list[AnalystReport],
    audit: AuditResult | None,
) -> dict:
    """Fail-closed gate for the chief agent; this function never issues a trade signal."""
    by_role = {report.agent_role: report for report in reports}
    missing_roles = sorted(REQUIRED_REVIEW_ROLES - set(by_role))
    if missing_roles:
        return {
            "status": "ABSTAIN",
            "reason": "Required specialist reports are missing",
            "missing_roles": missing_roles,
            "recommendation_allowed": False,
        }

    if audit is None or not audit.passed:
        return {
            "status": "ABSTAIN",
            "reason": "Independent audit has not passed",
            "recommendation_allowed": False,
        }

    if audit.unresolved_findings or not audit.arithmetic_checked or not audit.provenance_checked:
        return {
            "status": "ABSTAIN",
            "reason": "Audit has unresolved findings or incomplete checks",
            "recommendation_allowed": False,
        }

    all_evidence = {
        item.evidence_id
        for report in reports
        for item in report.evidence
    }
    if not all_evidence.issubset(set(audit.verified_evidence_ids)):
        return {
            "status": "ABSTAIN",
            "reason": "One or more evidence items were not verified by the auditor",
            "recommendation_allowed": False,
        }

    return {
        "status": "REVIEW_REQUIRED",
        "reason": "Evidence packet passed structural and audit gates; chief-agent reasoning is not connected",
        "included_roles": sorted(by_role),
        "recommendation_allowed": False,
    }
