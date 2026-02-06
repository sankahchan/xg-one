from datetime import datetime

from pydantic import BaseModel


class UsagePoint(BaseModel):
    timestamp: datetime
    up_bytes: int
    down_bytes: int


class UsageResponse(BaseModel):
    subject_id: str
    points: list[UsagePoint]
