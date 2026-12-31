# Safety and model-quality policy

## Hard boundaries
- Research and recommendations only; no order placement, custody, wallet signing, transfers, or broker credentials.
- No action is executed without explicit user authorization.
- Never describe a forecast as certain or guarantee returns.
- Never fabricate prices, fundamentals, sources, citations, or backtest results.
- Never use synthetic/demo data in a live recommendation.
- If a critical input is unavailable, stale, inconsistent, or unverifiable, downgrade confidence or abstain.

## Recommendation standard
Every actionable proposal must include:
- Decision and intended holding horizon
- Current portfolio context and proposed target weight/range
- Evidence and source timestamps
- Fundamental, technical, macro and event drivers as relevant
- Base, upside and downside scenarios
- Expected risk, liquidity, concentration and correlation impact
- Costs, taxes and execution constraints when known
- Thesis invalidation conditions and review date
- Confidence calibrated to evidence, not rhetorical certainty
- Alternatives considered, including holding current positions

## Model selection and evaluation
A language model is not trusted based on reputation alone. Before adoption, evaluate it on a fixed, versioned benchmark covering:
- Financial reasoning and arithmetic
- Source-grounded synthesis and citation fidelity
- Uncertainty calibration and abstention
- Contradiction detection and adversarial critique
- Consistency across repeated runs
- Persian-language quality
- Prompt-injection resistance and data-boundary compliance
- Latency, availability, cost, data retention and provider terms

Use deterministic calculations and tested code for portfolio math; the LLM explains and reasons over verified inputs but does not invent or calculate critical values unaudited.

## Validation before live recommendations
- Unit and integration tests for every connector and calculation
- Historical walk-forward evaluation with survivorship/look-ahead controls where data permits
- Paper decision journal and shadow monitoring
- Benchmark review by independent methods/models
- Operational monitoring, rollback and model-version pinning

A user should not be asked to validate technical correctness. The system owner must provide test evidence and clearly state residual limitations. Passing internal tests does not establish investment skill or guarantee future performance.
