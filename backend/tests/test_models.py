"""
test_models.py

Tests the ORM model and Pydantic schemas independently.
No HTTP, no WebSocket — just raw SQLAlchemy sessions and schema instantiation.
"""

import pytest
from datetime import datetime
from pydantic import ValidationError

from app import models
from app.schemas import ROICreate, ROI as ROISchema


class TestROISQLAlchemyModel:

    def test_can_create_roi_row(self, db_session):
        row = models.ROI(frame_number=1, x=100.0, y=200.0, width=50.0, height=60.0, confidence=0.95)
        db_session.add(row)
        db_session.commit()
        db_session.refresh(row)
        assert row.id is not None   # DB assigned a real PK

    def test_roi_id_auto_increments(self, db_session):
        r1 = models.ROI(frame_number=1, x=1.0, y=1.0, width=1.0, height=1.0, confidence=0.9)
        r2 = models.ROI(frame_number=2, x=2.0, y=2.0, width=2.0, height=2.0, confidence=0.8)
        db_session.add_all([r1, r2])
        db_session.commit()
        db_session.refresh(r1)
        db_session.refresh(r2)
        assert r2.id > r1.id    # second insert gets a higher ID

    def test_roi_detected_at_is_set_automatically(self, db_session):
        # server_default=func.now() — we never have to set this manually
        row = models.ROI(frame_number=0, x=0.0, y=0.0, width=10.0, height=10.0, confidence=0.5)
        db_session.add(row)
        db_session.commit()
        db_session.refresh(row)
        assert row.detected_at is not None

    def test_roi_stores_correct_values(self, db_session):
        # real detection values captured during development
        row = models.ROI(frame_number=42, x=264.0, y=182.0, width=141.0, height=141.0, confidence=0.933)
        db_session.add(row)
        db_session.commit()
        db_session.refresh(row)
        assert row.frame_number == 42
        assert row.x == 264.0
        assert abs(row.confidence - 0.933) < 0.001   # float comparison needs a small tolerance

    def test_can_query_all_rows(self, db_session):
        db_session.add_all([
            models.ROI(frame_number=i, x=float(i), y=float(i),
                       width=10.0, height=10.0, confidence=0.9)
            for i in range(5)
        ])
        db_session.commit()
        assert db_session.query(models.ROI).count() == 5

    def test_table_name_is_roi_data(self):
        # if this changes, init.sql and the ORM diverge — catch it early
        assert models.ROI.__tablename__ == "roi_data"


class TestROICreateSchema:
    """Input validation — what Pydantic accepts and rejects for writes."""

    def test_valid_data_passes(self):
        roi = ROICreate(frame_number=1, x=10.0, y=20.0, width=50.0, height=60.0, confidence=0.95)
        assert roi.frame_number == 1
        assert roi.confidence   == 0.95

    def test_missing_field_raises_error(self):
        # width, height, confidence are required — missing them should fail fast
        with pytest.raises(ValidationError):
            ROICreate(frame_number=1, x=10.0, y=20.0)

    def test_wrong_type_raises_error(self):
        # frame_number must be an int — "hello" should not be coerced silently
        with pytest.raises(ValidationError):
            ROICreate(frame_number="hello", x=10.0, y=20.0, width=50.0, height=60.0, confidence=0.95)

    def test_float_fields_accept_integers(self):
        # Pydantic v2 coerces int → float for float-typed fields — that's expected behaviour
        roi = ROICreate(frame_number=1, x=10, y=20, width=50, height=60, confidence=1)
        assert isinstance(roi.x, float)
        assert isinstance(roi.confidence, float)

    def test_zero_confidence_is_valid(self):
        roi = ROICreate(frame_number=0, x=0.0, y=0.0, width=1.0, height=1.0, confidence=0.0)
        assert roi.confidence == 0.0

    def test_full_confidence_is_valid(self):
        roi = ROICreate(frame_number=0, x=0.0, y=0.0, width=1.0, height=1.0, confidence=1.0)
        assert roi.confidence == 1.0


class TestROIReadSchema:
    """Output validation — what the API returns when reading stored detections."""

    def test_valid_read_schema(self):
        roi = ROISchema(
            id=1, frame_number=5, x=100.0, y=200.0,
            width=50.0, height=60.0, confidence=0.88,
            detected_at=datetime.utcnow(),
        )
        assert roi.id == 1

    def test_missing_id_raises_error(self):
        # id is DB-generated — but the read schema requires it to be present in the response
        with pytest.raises(ValidationError):
            ROISchema(
                frame_number=1, x=1.0, y=1.0, width=1.0, height=1.0,
                confidence=0.5, detected_at=datetime.utcnow(),
            )

    def test_missing_detected_at_raises_error(self):
        with pytest.raises(ValidationError):
            ROISchema(id=1, frame_number=1, x=1.0, y=1.0, width=1.0, height=1.0, confidence=0.5)

    def test_orm_mode_enabled(self):
        # from_attributes=True lets Pydantic read directly off SQLAlchemy row objects
        assert ROISchema.model_config.get("from_attributes") is True
