# Architecture

## Control plane
The Chief Investment Agent is the sole user-facing decision coordinator. It assigns research tasks, checks evidence, challenges conclusions, requests revisions, and produces the final portfolio-level recommendation.

## Specialist agents
- Crypto analyst
- Iranian equities analyst
- Precious-metals analyst
- Macro and rates analyst
- Real-estate analyst (later phase)
- Portfolio construction and risk analyst
- Independent evidence/audit reviewer

Each analyst receives normalized, timestamped market data and must return structured findings: thesis, horizon, catalysts, valuation/trend evidence, scenarios, probability ranges where defensible, downside, liquidity, concentration/correlation effects, invalidation triggers, sources, and confidence.

## Data plane
Connectors are separated by market and provider. Every observation records provider, instrument, value, currency/unit, observed_at, retrieved_at, timezone, endpoint/source URL, and quality flags. Raw observations are immutable; normalized records are versioned.

## Chief-agent critique loop
1. Issue a scoped research brief.
2. Collect analyst outputs and evidence.
3. Identify unsupported claims, contradictions, stale observations, missing downside cases, and portfolio blind spots.
4. Send explicit correction tasks to relevant analysts.
5. Re-run affected analysis and compare revisions.
6. Independent reviewer checks source traceability and arithmetic.
7. Chief agent synthesizes portfolio-wide action, sizing constraints, and no-action conditions.
8. Persist the full decision record for later evaluation.

Bounded retries prevent endless agent loops. The Chief Agent cannot silently override failed data checks.

## Cadence
- Daily: data quality, material news, portfolio risk and watchlist changes.
- Weekly: cross-market opportunity ranking and portfolio allocation review.
- Monthly/quarterly: performance attribution, assumptions, strategy and risk-budget review.
- Event-driven: material market, policy, credit, or geopolitical events.

## Deployment target
A private web application with Persian RTL UI, authenticated user access, encrypted secrets, a relational database, background scheduler, and auditable reports. Model/provider adapters must be swappable and benchmarked before selection.
