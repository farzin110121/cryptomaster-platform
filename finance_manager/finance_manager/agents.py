AGENT_ROLES = {
    # Data acquisition agents are isolated by market and retain source provenance.
    "crypto_data": "Collects crypto prices, market depth, on-chain and issuer data with provenance.",
    "iran_equities_data": "Collects Iranian listed-equity prices, disclosures and financial statements.",
    "metals_data": "Collects gold, silver and industrial-metals prices and reference data.",
    "macro_data": "Collects rates, inflation, FX, monetary and economic-release data.",
    "real_estate_data": "Collects property, land and rental comparables when that phase is enabled.",
    # Specialist analysis agents.
    "crypto_analyst": "Analyzes verified crypto market, network, liquidity and fundamental data.",
    "iran_equities_analyst": "Analyzes Iranian listed equities, issuer disclosures and valuation.",
    "metals_analyst": "Analyzes precious and industrial metals, supply-demand and real-rate drivers.",
    "macro_analyst": "Analyzes rates, inflation, currencies and macroeconomic regimes.",
    "real_estate_analyst": "Analyzes property, land, rental yield, liquidity and local comparables.",
    "opportunity_discovery": "Scans markets for cross-asset opportunities and disconfirming evidence.",
    # Portfolio governance and control.
    "portfolio_risk": "Calculates concentration, exposure, liquidity, correlation and scenario risk.",
    "independent_auditor": "Checks provenance, arithmetic, assumptions and unsupported claims.",
    "chief_investment": "Coordinates research, challenges conclusions, resolves conflicts and may abstain.",
}

AGENT_GROUPS = {
    "data_acquisition": (
        "crypto_data", "iran_equities_data", "metals_data",
        "macro_data", "real_estate_data",
    ),
    "market_analysis": (
        "crypto_analyst", "iran_equities_analyst", "metals_analyst",
        "macro_analyst", "real_estate_analyst", "opportunity_discovery",
    ),
    "governance": ("portfolio_risk", "independent_auditor", "chief_investment"),
}


class ModelProvider:
    """Provider-neutral interface; no model is selected until benchmarked and approved."""

    provider_name = "unconfigured"

    async def generate(self, system_prompt: str, user_prompt: str) -> str:
        raise NotImplementedError(
            "No LLM provider configured; model-based conclusions must abstain."
        )
