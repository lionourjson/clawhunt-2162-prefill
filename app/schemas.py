from typing import Literal
from pydantic import BaseModel, Field, field_validator

class PrefillRequest(BaseModel):
    text: str = Field(min_length=10, max_length=200)
    @field_validator("text")
    @classmethod
    def count_characters(cls, value: str) -> str:
        if not 10 <= len(value.strip()) <= 200:
            raise ValueError("text must contain 10 to 200 characters")
        return value.strip()

class Draft(BaseModel):
    type: str
    category: str
    title: str
    description: str
    industry_tags: list[str]
    expire_days: int

class PrefillResponse(BaseModel):
    draft: Draft
    confidence: float
    missing_fields: list[str]
    degraded: bool
    prefill_log_id: str

class ErrorResponse(BaseModel):
    detail: Literal["CONTACT_NOT_ALLOWED", "CONTENT_RISKY"]
