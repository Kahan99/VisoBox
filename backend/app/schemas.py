"""
schemas.py

Pydantic shapes for what goes in and out of the API.
Keeping these separate from models.py means the DB schema and the API
contract can evolve independently — they don't have to stay in sync forever.
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ROICreate(BaseModel):
    """What the caller must supply when saving a detection — all fields required."""

    frame_number: int
    x:            float
    y:            float
    width:        float
    height:       float
    confidence:   float


class ROI(ROICreate):
    """
    What the API returns when reading a stored detection.
    Extends ROICreate with the two fields Postgres fills in automatically.
    from_attributes=True lets Pydantic read straight off a SQLAlchemy row object
    without needing a manual .dict() conversion.
    """

    id:          int
    detected_at: datetime

    model_config = ConfigDict(from_attributes=True)
