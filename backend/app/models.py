from sqlalchemy import Column, Integer, Float, DateTime, func
from .database import Base

class ROI(Base):
    # This must match the table name we used in init.sql
    __tablename__ = "roi_data"

    id = Column(Integer, primary_key=True, index=True)
    frame_number = Column(Integer, nullable=False)
    x = Column(Float, nullable=False)
    y = Column(Float, nullable=False)
    width = Column(Float, nullable=False)
    height = Column(Float, nullable=False)
    confidence = Column(Float, nullable=False)
    detected_at = Column(DateTime(timezone=True), server_default=func.now())
