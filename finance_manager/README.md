# Finance Manager

Private, read-only wealth research foundation. This is **not yet a production-ready investment adviser**.

## Current implementation
- FastAPI service, SQLite persistence, portfolio position ledger and audit log.
- Crypto market refresh adapter for CoinPaprika (one aggregator; data is explicitly unverified).
- Freshness/validity checks and a fail-closed recommendation gate.
- Provider-neutral agent/model interface; no LLM provider has been selected or connected.
- Bearer-token protection for private API endpoints; no trading, wallet, broker or transfer functions.
- Automated tests and GitHub Actions workflow.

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

## Important limitations
No live multi-source corroboration, Iranian equities, metals, macro data, LLM orchestration, personal financial import, deployment, backup/restore or production security review is implemented. Until these are completed and independently evaluated, the system must not generate buy/sell/hold advice or be used to direct real-money decisions. Test fixtures are not production market data.
