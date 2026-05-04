"""
models.py

SQLAlchemy table definitions — just the schema, nothing else.
If you find yourself writing a method that queries the DB here,
move it to crud.py instead.
"""

from sqlalchemy import Column, Float, Index, Integer, DateTime, func

from .database import Base


class ROI(Base):
    """
    One row per detected face per frame.
    Coordinates are in pixels, already scaled from MediaPipe's normalised 0–1 range.
    """

    __tablename__ = "roi_data"

    id           = Column(Integer, primary_key=True, index=True)
    frame_number = Column(Integer, nullable=False)
    x            = Column(Float, nullable=False)    # left edge of the bounding box
    y            = Column(Float, nullable=False)    # top edge of the bounding box
    width        = Column(Float, nullable=False)    # box width in pixels
    height       = Column(Float, nullable=False)    # box height in pixels
    confidence   = Column(Float, nullable=False)    # mediapipe score, 0.0 – 1.0
    detected_at  = Column(DateTime(timezone=True), server_default=func.now())


# Dashboard queries almost always filter by time ("show me the last 60 seconds"),
# so this index pays for itself immediately.
Index("idx_roi_detected_at",  ROI.detected_at)

# Useful if you ever want to replay or re-analyse a specific frame.
Index("idx_roi_frame_number", ROI.frame_number)
