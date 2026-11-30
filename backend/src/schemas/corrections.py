from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class CorrectionInput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    observation_id: str = Field(min_length=1, max_length=48, pattern=r"^[A-Za-z0-9._-]+$")
    density: float = Field(ge=0, le=5)


class CorrectionsInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    corrections: list[CorrectionInput] = Field(min_length=1, max_length=500)


class CorrectionItem(BaseModel):
    seq: int
    observation_id: str
    density: float
    created_at: datetime
