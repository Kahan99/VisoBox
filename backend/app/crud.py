"""
crud.py

All reads and writes to the roi_data table live here.
Endpoints call these functions — they never touch the ORM directly.
That makes it easy to swap the DB layer or mock it in tests.
"""

from sqlalchemy.orm import Session

from . import models


def save_detections(db: Session, frame_number: int, detections: list[dict]) -> None:
    """
    Writes one row per detected face, then commits the whole batch at once.
    If there are zero detections (no face in frame) this is a no-op — that's fine,
    we still want to send the unmodified frame back to the browser.
    """
    for det in detections:
        row = models.ROI(
            frame_number=frame_number,
            x=det["x"],
            y=det["y"],
            width=det["width"],
            height=det["height"],
            confidence=det["confidence"],
        )
        db.add(row)
    db.commit()


def get_roi_records(db: Session, skip: int = 0, limit: int = 100) -> list[models.ROI]:
    """
    Returns a newest-first page of ROI rows.
    Sorted by detected_at desc so the dashboard always shows the most recent detections first.
    skip/limit mirror the query params on GET /roi/data.
    """
    return (
        db.query(models.ROI)
        .order_by(models.ROI.detected_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )
