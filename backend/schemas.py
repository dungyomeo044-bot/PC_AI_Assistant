from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1)


class BuildRequest(BaseModel):
    budget_vnd: int = Field(..., gt=0, example=15000000)
    purpose: str = Field(default="gaming", example="gaming")
    use_llm: bool = Field(default=True)


class CompatibilityRequest(BaseModel):
    cpu: str | None = Field(default=None, example="CPU-02")
    motherboard: str | None = Field(default=None, example="MB-01")
    ram: str | None = Field(default=None, example="RAM-01")
    gpu: str | None = Field(default=None, example="GPU-02")
    case: str | None = Field(default=None, example="CASE-01")
    cooler: str | None = Field(default=None, example="COOLER-01")
    psu: str | None = Field(default=None, example="PSU-01")
    use_llm: bool = Field(default=True)


class TroubleshootRequest(BaseModel):
    symptom_code: str = Field(..., example="NO_DISPLAY")
    use_llm: bool = Field(default=True)