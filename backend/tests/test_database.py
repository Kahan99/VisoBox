"""
test_database.py

Checks that the DB layer actually works — session opens, table exists,
rows go in and come back out correctly. Nothing fancy, just the basics.
These run against SQLite (via conftest.py) so no Postgres container needed.
"""

from app import models
from app.database import get_db


class TestDatabaseConnection:

    def test_session_opens_and_closes(self, db_session):
        # if this fails, the engine config in conftest is broken
        assert db_session is not None

    def test_roi_table_exists(self, db_session):
        # table missing → every other test in the suite is pointless, so check early
        from sqlalchemy import inspect
        tables = inspect(db_session.bind).get_table_names()
        assert "roi_data" in tables, f"roi_data table not found — got: {tables}"

    def test_get_db_dependency_is_a_generator(self):
        # get_db uses yield, so it must be a generator function
        import inspect
        assert inspect.isgeneratorfunction(get_db)


class TestROITableOperations:

    def test_can_insert_roi_record(self, db_session):
        row = models.ROI(frame_number=1, x=10.0, y=20.0, width=50.0, height=60.0, confidence=0.95)
        db_session.add(row)
        db_session.commit()
        db_session.refresh(row)
        assert row.id is not None   # postgres assigned a real PK

    def test_can_retrieve_inserted_record(self, db_session):
        # what goes in should come back out unchanged
        row = models.ROI(frame_number=7, x=111.0, y=222.0, width=33.0, height=44.0, confidence=0.77)
        db_session.add(row)
        db_session.commit()

        fetched = db_session.query(models.ROI).filter_by(frame_number=7).first()
        assert fetched is not None
        assert fetched.x          == 111.0
        assert fetched.confidence == 0.77

    def test_timestamp_is_auto_populated(self, db_session):
        # detected_at has server_default=func.now() — it should never be null
        row = models.ROI(frame_number=0, x=0.0, y=0.0, width=1.0, height=1.0, confidence=0.5)
        db_session.add(row)
        db_session.commit()
        db_session.refresh(row)
        assert row.detected_at is not None

    def test_multiple_rows_can_coexist(self, db_session):
        rows = [
            models.ROI(frame_number=i, x=float(i), y=float(i),
                       width=10.0, height=10.0, confidence=0.9)
            for i in range(5)
        ]
        db_session.add_all(rows)
        db_session.commit()
        assert db_session.query(models.ROI).count() == 5

    def test_records_can_be_deleted(self, db_session):
        # sanity check that deletes actually work — important if we ever add a cleanup job
        row = models.ROI(frame_number=99, x=1.0, y=1.0, width=1.0, height=1.0, confidence=0.9)
        db_session.add(row)
        db_session.commit()
        db_session.delete(row)
        db_session.commit()
        assert db_session.query(models.ROI).filter_by(frame_number=99).first() is None
