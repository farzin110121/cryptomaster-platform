# Finance Manager

A research-first, multi-agent wealth-management platform for medium- and long-term portfolio decisions.

## Status
Foundation stage. This repository folder is an isolated project area on the `finance-manager/initial-foundation` branch. It is not production-ready and must not be used to make live investment decisions.

## Product objective
One Persian-language Chief Investment Agent coordinates specialist research agents, challenges their reasoning, requests corrections, and produces evidence-backed portfolio recommendations across:
- Crypto assets
- Iranian equities
- Precious metals
- Macro-economic conditions
- Real estate and other asset classes (later phases)

## Operating principles
- No trading, transfers, wallet access, or broker execution.
- No recommendation without source provenance, timestamps, uncertainty, downside analysis, and an explicit invalidation condition.
- Missing, stale, contradictory, or simulated data must never be presented as live evidence.
- The Chief Agent owns the final synthesis and may return **NO ACTION** when evidence is insufficient.
- User approval is required for any real-world financial action.
- No live-capital validation is used as a substitute for independent testing.

## Planned components
1. Data connectors and source-quality registry
2. Market-specific research agents
3. Portfolio/risk and macro oversight agents
4. Chief Investment Agent with critique-and-revision loops
5. Evaluation, audit trail, and decision journal
6. Persian web interface and scheduled reports

See [architecture](docs/ARCHITECTURE.md) and [safety policy](docs/SAFETY.md).
