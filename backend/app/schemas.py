from pydantic import BaseModel
from datetime import datetime
from typing import Optional

# This schema is used when we are SENDING data to the database
class ROICreate(BaseModel):
    frame_number: int
    x: float
    y: float
    width: float
    height: float
    confidence: float

# This schema is used when we are READING data back from the database
class ROI(ROICreate):
    id: int
    detected_at: datetime

    class Config:
        # This allows Pydantic to read data from SQLAlchemy models
        from_attributes = True
