"""
test_endpoints_rest.py

REST endpoint tests — GET /, GET /health, GET /roi/data.
Covers empty DB, seeded data, pagination, and response field types.
If any of these break after a refactor, something went wrong with the API contract.
"""

import pytest
from app import models


class TestRootEndpoint:
    """/ should always be reachable and return a friendly message."""

    def test_root_returns_200(self, client):
        assert client.get("/").status_code == 200

    def test_root_returns_json(self, client):
        assert client.get("/").headers["content-type"].startswith("application/json")

    def test_root_contains_message_key(self, client):
        data = client.get("/").json()
        assert "message" in data

    def test_root_message_is_string(self, client):
        assert isinstance(client.get("/").json()["message"], str)


class TestHealthEndpoint:
    """/health is what Docker and load balancers hit — it must be fast and predictable."""

    def test_health_returns_200(self, client):
        assert client.get("/health").status_code == 200

    def test_health_returns_healthy_status(self, client):
        # exact shape matters here — monitoring tools parse this
        assert client.get("/health").json() == {"status": "healthy"}

    def test_health_returns_json(self, client):
        assert client.get("/health").headers["content-type"].startswith("application/json")


class TestROIDataEndpointEmpty:
    """Empty DB should return 200 with [] — not a 404 or 500."""

    def test_empty_db_returns_200(self, client):
        assert client.get("/roi/data").status_code == 200

    def test_empty_db_returns_empty_list(self, client):
        assert client.get("/roi/data").json() == []

    def test_response_is_list_type(self, client):
        assert isinstance(client.get("/roi/data").json(), list)


class TestROIDataEndpointWithData:
    """Once we've got rows in the DB, the endpoint should return them correctly."""

    @pytest.fixture(autouse=True)
    def seed_db(self, db_session):
        # three rows with distinct values so we can verify they all come back
        db_session.add_all([
            models.ROI(frame_number=1, x=10.0, y=20.0, width=50.0, height=60.0, confidence=0.95),
            models.ROI(frame_number=2, x=30.0, y=40.0, width=70.0, height=80.0, confidence=0.88),
            models.ROI(frame_number=3, x=50.0, y=60.0, width=90.0, height=100.0, confidence=0.72),
        ])
        db_session.commit()

    def test_returns_seeded_records(self, client):
        data = client.get("/roi/data").json()
        assert len(data) == 3

    def test_record_has_all_fields(self, client):
        record = client.get("/roi/data").json()[0]
        expected = {"id", "frame_number", "x", "y", "width", "height", "confidence", "detected_at"}
        assert expected.issubset(record.keys()), f"missing: {expected - set(record.keys())}"

    def test_confidence_value_correct(self, client):
        confidences = {round(r["confidence"], 2) for r in client.get("/roi/data").json()}
        assert confidences == {0.95, 0.88, 0.72}

    def test_frame_numbers_correct(self, client):
        frame_nums = {r["frame_number"] for r in client.get("/roi/data").json()}
        assert frame_nums == {1, 2, 3}

    def test_x_y_values_correct(self, client):
        xs = {r["x"] for r in client.get("/roi/data").json()}
        assert xs == {10.0, 30.0, 50.0}


class TestROIDataPagination:
    """skip and limit should work like standard offset/limit pagination."""

    @pytest.fixture(autouse=True)
    def seed_10_rows(self, db_session):
        db_session.add_all([
            models.ROI(frame_number=i, x=float(i), y=float(i),
                       width=10.0, height=10.0, confidence=0.9)
            for i in range(10)
        ])
        db_session.commit()

    def test_limit_param_works(self, client):
        assert len(client.get("/roi/data?limit=3").json()) == 3

    def test_skip_param_works(self, client):
        # 10 rows total, skip 5 → 5 remaining
        assert len(client.get("/roi/data?skip=5&limit=10").json()) == 5

    def test_skip_and_limit_combined(self, client):
        assert len(client.get("/roi/data?skip=2&limit=3").json()) == 3

    def test_skip_beyond_total_returns_empty(self, client):
        # skip past the end of the table → empty list, not an error
        assert client.get("/roi/data?skip=999").json() == []

    def test_limit_zero_returns_empty(self, client):
        assert client.get("/roi/data?limit=0").json() == []


class TestROIDataResponseSchema:
    """Check that each field serialises to the right JSON type."""

    @pytest.fixture(autouse=True)
    def seed_one_row(self, db_session):
        # real-world values from an actual detection — 93.3% confidence
        db_session.add(models.ROI(
            frame_number=99, x=264.0, y=182.0,
            width=141.0, height=141.0, confidence=0.933
        ))
        db_session.commit()

    def test_id_is_integer(self, client):
        assert isinstance(client.get("/roi/data").json()[0]["id"], int)

    def test_frame_number_is_integer(self, client):
        assert isinstance(client.get("/roi/data").json()[0]["frame_number"], int)

    def test_coordinates_are_floats(self, client):
        record = client.get("/roi/data").json()[0]
        for field in ("x", "y", "width", "height", "confidence"):
            assert isinstance(record[field], float), f"'{field}' should be float, got {type(record[field])}"

    def test_detected_at_is_string_timestamp(self, client):
        # Pydantic serialises datetime as an ISO 8601 string over JSON
        assert isinstance(client.get("/roi/data").json()[0]["detected_at"], str)
