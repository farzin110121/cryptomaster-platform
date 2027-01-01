# Finance Manager

Private, read-only wealth research foundation. This is **not yet a production-ready investment adviser**.

## Implemented foundation
- FastAPI service, SQLite persistence, portfolio position ledger and audit log.
- Two crypto reference-price adapters: CoinPaprika and CoinLore. Both are explicitly classified as aggregators, not independent primary-market sources.
- Freshness-aware price consensus: conflicting observations are excluded; agreeing aggregators are labeled as non-independent corroboration.
- Portfolio valuation keeps non-USD holdings unvalued until a valid FX conversion exists; missing prices and provider provenance remain visible.
- Bounded multi-agent orchestration contracts with independent-audit stage, revision limit, and fail-closed NO_ACTION behavior.
- Role registry for data acquisition, market analysis, portfolio risk, independent audit and chief investment coordination.
- Bearer-token protection for private API endpoints; no trading, wallet, broker or transfer functions.

## Run locally
Python 3.11+:
```bash
cd finance_manager
python -m venv .venv
pip install -e '.[dev]'
```
Set `FM_API_TOKEN` to a long random secret and optionally `FM_DATABASE_PATH`, then:
```bash
uvicorn finance_manager.main:app --host 127.0.0.1 --port 8000
pytest -q
```
Open `http://127.0.0.1:8000`. Private endpoints require `Authorization: Bearer <FM_API_TOKEN>`.

## Not yet implemented or production-verified
- Live direct-exchange crypto feeds and repeated deployment-region health checks.
- Iranian equities/TSETMC and Codal connectors, metals, local gold/coin pricing, macro and FX ingestion.
- Concrete specialist analysts for each market, live independent auditor, and a model-backed Chief Investment Agent. The current orchestration module is a tested coordination framework, not a complete autonomous analyst team.
- Historical research pipeline, walk-forward evaluation, portfolio risk engine beyond basic valuation, and shadow monitoring.
- Personal financial import, full Persian dashboard, private production deployment, encrypted secret management, backup/restore and security review.
- Model-provider selection and benchmark. No paid account, key or subscription has been created.

Until these gaps are completed and independently evaluated, the system must not generate buy/sell/hold advice or be used to direct real-money decisions. Test fixtures are not production market data.
