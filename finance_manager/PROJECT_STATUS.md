# Finance Manager — Engineering Status

Last updated: 2027-01-02 (crypto direct-exchange collector repair and regression coverage)

This file is the durable handoff record for continued implementation. It is not a claim that the application is production-ready.

## Current verified implementation

- FastAPI read-only API, SQLite persistence, position ledger and audit log.
- Bearer-token protection for private endpoints.
- Crypto spot-price adapters for CoinPaprika and CoinLore (both aggregators).\n- Direct-exchange crypto acquisition module for Kraken and Coinbase USD spot tickers, with strict positive finite price validation, HTTPS provenance validation, timezone-aware retrieval/observation timestamps, venue-specific Kraken instrument aliases, explicit partial-failure reporting, and no synthetic cross-venue consensus.\n- A malformed literal newline in the collector introduced a syntax error caught by GitHub Actions run 48; the collector was rewritten and timestamp validation corrected to return the validated model. Regression tests now cover normalization, invalid values, timeout bounds, partial venue failure, naive/future timestamps, non-HTTPS provenance, and Kraken aliases. Run 50 for commit `8d841394a684eda43ab8cb973388f9d4f84323f7` was observed in progress at this status update; the collector is not yet CI-verified or live-region verified. Retrieval time is used as observation time because the endpoints do not expose trade timestamps.
- Per-provider latest-observation selection, freshness checks, cross-provider spread checks and indicative median pricing.
- Aggregator agreement is explicitly not classified as independent primary-source verification.
- Portfolio valuation refuses unsupported currency conversion and keeps the same ticker in different currencies separate.
- Agent role registry covering data acquisition, specialist analysis, portfolio risk, independent audit, opportunity discovery and chief investment coordination.
- Structured evidence/report/audit contracts and a fail-closed review-packet gate.
- Bounded asynchronous orchestration runtime: specialist agents run concurrently, timeouts and role mismatches fail closed, auditor feedback triggers up to two revision rounds, and unresolved/failed audits produce ABSTAIN. A passed packet is only REVIEW_REQUIRED; it cannot issue recommendations.
- Unit/integration coverage for orchestration pass, missing-agent abstention, audit veto and bounded revision.\n- Durable review journal: SQLite tables persist run status, bounded round reports, audit results, failures and critiques; `run_and_persist_review_cycle` executes and stores a review before returning.\n- Persistence is privacy-minimizing: raw context/prompts, portfolio payloads and credentials are not stored; only an optional caller-supplied opaque fingerprint is retained.\n- Added tests for persisted pass/abstention results, round history, timestamp/fingerprint validation and non-persistence of raw context. These new tests have been committed but their latest GitHub Actions run has not yet been observed; do not treat them as CI-verified.
- No trading, broker, wallet, signing or transfer functions.

## Verification

- GitHub Actions run 35 on commit `8946b902a5c088e3736df846fc0a39cc7212aa42`: completed successfully.
- GitHub Actions run 36 on commit `048f419850742f0f44a235e6061b7d4b04c86579`: completed successfully.
- GitHub Actions run 37 on commit `25456fef957d0ad9fa7999dee49db72bb2c5bfdd`: completed successfully; install and pytest steps succeeded.
- Previous CI failures were investigated from job logs and corrected; do not treat failed historical runs as current failures.

## Not implemented — release blockers

1. Operational multi-agent runtime: actual model-backed data agents, analysts, critique/revision cycles, chief-agent synthesis and independent auditor execution.
2. Model/provider selection: compare access, quality, cost, data handling and geographic availability; no API account or paid plan may be created without explicit owner approval.
3. Independently verified direct-market data sources and live health checks from the deployment region.
4. Iranian equities/Codal/TSETMC ingestion; metals/local gold data; macro/FX data; real-estate ingestion.
5. Historical datasets, walk-forward evaluation, bias controls, paper/shadow monitoring and performance attribution.
6. Full risk engine: concentration, liquidity, correlations, stress scenarios, exposure limits and portfolio-wide sizing.
7. User-facing private Persian RTL dashboard, authentication hardening, secrets management, database migrations, backup/restore and deployment.
8. Personal asset/liability/income/expense import and verified net-worth calculations.
9. Scheduled daily/weekly reports and durable decision journal.
10. Independent security and operational review.

## Non-negotiable release gates

- No live investment recommendations until the data and model paths are independently validated.
- Aggregators are not independent exchange sources.
- Missing, stale, conflicting or untraceable evidence means ABSTAIN.
- No synthetic fixtures in live analysis.
- No trades or asset transfers.
- Every release candidate must pass automated tests, historical evaluation, shadow monitoring, recovery checks and security review.

## Next engineering sequence

1. Connect the durable review journal to actual model-backed agents and Chief Investment synthesis after provider selection. The persistence layer is implemented; actual model agents remain absent.
2. Add provider-level historical observations, source timestamps and data-quality dashboards.
3. Benchmark feasible model providers without creating accounts or incurring charges.
4. Implement and validate one additional market source at a time; do not activate unverified adapters.
5. Build market-specific analysts and risk calculations only after the relevant data contracts are populated.
6. Complete persistence, UI, scheduling, deployment, backups and release validation.

## Repository isolation

All work remains under `finance_manager/` on branch `finance-manager/initial-foundation`. Do not modify unrelated files or legacy project paths.
