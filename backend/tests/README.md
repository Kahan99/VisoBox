# VisoBox Test Suite

This directory contains the full pytest test suite for the VisoBox backend.

## Running Tests

```bash
# Inside the backend container
docker-compose exec backend pytest tests/ -v

# With coverage report
docker-compose exec backend pytest tests/ -v --cov=app --cov-report=term-missing
```

## Test Files

| File | What it tests |
|------|---------------|
| `conftest.py` | Shared fixtures (DB, test client, sample image) |
| `test_face_detector.py` | Unit tests for MediaPipe detection + Pillow drawing |
| `test_endpoints_rest.py` | REST API: GET /, GET /health, GET /roi/data |
| `test_endpoints_ws.py` | WebSocket: /ws/stream frame send/receive |
| `test_models.py` | SQLAlchemy model and schema validation |
