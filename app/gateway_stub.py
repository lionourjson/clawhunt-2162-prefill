import os
from dataclasses import dataclass

MODEL_NAME = os.getenv("PREFILL_MODEL_NAME", "prefill-stub-v1")

@dataclass
class GatewayResult:
    draft: dict
    confidence: float
    missing_fields: list[str]
    token_count: int

class ModelGateway:
    def prefill(self, text: str, timeout_seconds: float = 8.0) -> GatewayResult:
        """Deterministic local stand-in; replace with the platform gateway client."""
        if "[gateway-error]" in text:
            raise RuntimeError("simulated gateway error")
        title = text[:48].strip()
        return GatewayResult(
            draft={"type": "需求", "category": "待分类", "title": title,
                   "description": text, "industry_tags": [], "expire_days": 30},
            confidence=0.5, missing_fields=["industry_tags"], token_count=max(1, len(text) // 2),
        )

class FailingGateway(ModelGateway):
    def prefill(self, text: str, timeout_seconds: float = 8.0) -> GatewayResult:
        raise TimeoutError("simulated gateway timeout")

def fallback_draft(text: str) -> dict:
    return {"draft": {"type": "待补充", "category": "待补充", "title": text[:48],
            "description": text, "industry_tags": [], "expire_days": 30},
            "confidence": 0.0, "missing_fields": ["type", "category", "industry_tags"]}
