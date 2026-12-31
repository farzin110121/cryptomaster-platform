AGENT_ROLES = {
    "chief_investment": "Coordinates research, challenges evidence, resolves conflicts and may abstain.",
    "crypto_analyst": "Analyzes verified crypto market and fundamental data.",
    "iran_equities_analyst": "Analyzes Iranian listed equities and issuer disclosures.",
    "metals_analyst": "Analyzes gold and industrial precious metals.",
    "macro_analyst": "Analyzes rates, inflation, currencies and macroeconomic regimes.",
    "portfolio_risk": "Calculates concentration, exposure, liquidity and scenario risk.",
    "independent_auditor": "Checks provenance, arithmetic, assumptions and unsupported claims."
}

class ModelProvider:
    """Provider-neutral interface. No model is selected or called until independently evaluated."""
    provider_name = "unconfigured"

    async def generate(self, system_prompt: str, user_prompt: str) -> str:
        raise NotImplementedError("No LLM provider configured; research must abstain from model-based conclusions.")
