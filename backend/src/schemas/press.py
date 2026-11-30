from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class PressStartInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    run_id: UUID


class PressStartItem(BaseModel):
    seq: int
    dataset_id: UUID
    run_id: UUID
    channels: list[str]
    holdout_density_mae: float
    correction_seq: int
    created_at: datetime
