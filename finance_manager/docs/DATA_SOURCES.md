# Market Data Source Register

This register distinguishes the publisher of a feed from the underlying market venue. Two aggregators are not two independent primary sources.

## Crypto

| Provider | Data | Access | Classification | Use policy |
|---|---|---|---|---|
| CoinPaprika | Spot reference prices and market statistics | Public API, no key for basic endpoints | Third-party aggregator | Store as aggregator_unverified; never counts as independent primary confirmation |
| CoinLore | Spot reference prices, OHLCV, market, technical and liquidity metadata | Public API, no key | Third-party aggregator | Store as aggregator_unverified; cross-check against CoinPaprika but do not call the pair independent sources |
| Direct exchange adapters (Kraken/Coinbase/OKX etc.) | Venue-specific tickers and candles | Public endpoints where reachable | Primary venue data | Not enabled until endpoint, geographic access, instrument mapping, timestamp and uptime are tested |

References:
- https://dev.coinlore.com/cryptocurrency-data-api
- https://api.coinpaprika.com/

## Iran equities and issuer disclosures

| Provider | Data | Classification | Use policy |
|---|---|---|---|
| TSETMC (cdn.tsetmc.com) | Exchange instruments, prices, daily history and market status | Exchange-operated data host; endpoints are not treated as a guaranteed stable public API | Use only after endpoint health, symbol/InsCode mapping, market status and timestamps are tested |
| Codal | Issuer disclosures, financial statements and announcements | Official disclosure platform | Fundamental analysis must cite the exact filing and reporting period |
| Iran market community feeds | Prices for currency, gold, coins and indices | Third-party/community aggregation | Indicative cross-check only; not a substitute for official exchange or executable quotes |

References:
- https://cdn.tsetmc.com/
- https://codal.ir/
- https://github.com/BabakEslami/tse-market-data
- https://github.com/margani/pricedb
- https://iran-market.github.io/docs/

## Metals

| Provider | Data | Classification | Use policy |
|---|---|---|---|
| MetalCharts | Gold and other metal reference prices; optional historical data | Third-party price publisher/aggregator | Preserve unit, currency, timestamp, stale flag and attribution; free tier requires attribution and is quota-limited |
| Iran local price feeds | Domestic gold/coin quotes | Third-party/community aggregation | Keep separate from international spot; include local premium, FX and timestamp where available |

References:
- https://api.metalcharts.org/docs
- https://metalcharts.org/metals-api

## Macro and FX

| Provider | Data | Classification | Use policy |
|---|---|---|---|
| IMF Data APIs | Official macro and exchange-rate datasets | International institution | Record dataset, frequency, period, release date and revision status |
| World Bank indicators | Long-horizon country indicators | International institution | Structural context; not a substitute for current market prices |
| FRED | US macro and rates | Official US Federal Reserve Bank of St. Louis data service | API access and key requirements must be checked before activation |

References:
- https://data.imf.org/en/Resource-Pages/IMF-API
- https://data.imf.org/en/datasets/IMF.STA%3AER
- https://fred.stlouisfed.org/docs/api/fred/

## Operational rules

1. Every observation must preserve provider, asset identifier, quote currency, unit, observed timestamp, received timestamp, raw payload reference and quality classification.
2. Aggregator-to-aggregator agreement is corroboration, not independent primary-source verification.
3. No provider is considered available until automated live health checks succeed from the deployment region over repeated runs.
4. A stale response, fallback cache, missing timestamp, unknown unit, unsupported symbol mapping or unexpected payload shape must be surfaced and excluded from high-confidence analysis.
5. No conversion between IRR, USD, EUR or commodity units is allowed without a separately timestamped, source-attributed conversion observation.
6. Free-tier terms, rate limits, geographic availability and attribution requirements must be rechecked before production use.
7. No API key, account, subscription or payment is created without the owner's explicit approval.
