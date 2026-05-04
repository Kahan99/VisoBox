"""
test_endpoints_ws.py

WebSocket tests — connect, send a frame, check the response shape.
Uses FastAPI's built-in TestClient WebSocket support (synchronous, no asyncio needed).
These catch the most common failure modes: bad base64, data-URL prefix, multi-frame sessions.
"""

import base64
import io

import pytest
from PIL import Image


class TestWebSocketConnection:

    def test_websocket_connects_successfully(self, client):
        # basic smoke test — if this fails, the route isn't registered at all
        with client.websocket_connect("/ws/stream") as ws:
            assert ws is not None

    def test_websocket_accepts_connection(self, client):
        # no exception on connect → handshake completed
        try:
            with client.websocket_connect("/ws/stream"):
                pass
        except Exception as exc:
            pytest.fail(f"connection raised unexpectedly: {exc}")


class TestWebSocketFrameProcessing:
    """Send a real frame and verify the server sends back a complete response."""

    def test_send_frame_returns_json(self, client, sample_jpeg_dataurl):
        with client.websocket_connect("/ws/stream") as ws:
            ws.send_text(sample_jpeg_dataurl)
            data = ws.receive_json()
        assert isinstance(data, dict)

    def test_response_has_image_key(self, client, sample_jpeg_dataurl):
        with client.websocket_connect("/ws/stream") as ws:
            ws.send_text(sample_jpeg_dataurl)
            data = ws.receive_json()
        assert "image" in data

    def test_response_has_detections_key(self, client, sample_jpeg_dataurl):
        with client.websocket_connect("/ws/stream") as ws:
            ws.send_text(sample_jpeg_dataurl)
            data = ws.receive_json()
        assert "detections" in data

    def test_image_field_is_data_url(self, client, sample_jpeg_dataurl):
        # frontend expects "data:image/jpeg;base64,..." — anything else breaks the <img> tag
        with client.websocket_connect("/ws/stream") as ws:
            ws.send_text(sample_jpeg_dataurl)
            data = ws.receive_json()
        assert data["image"].startswith("data:image/jpeg;base64,")

    def test_detections_field_is_list(self, client, sample_jpeg_dataurl):
        with client.websocket_connect("/ws/stream") as ws:
            ws.send_text(sample_jpeg_dataurl)
            data = ws.receive_json()
        assert isinstance(data["detections"], list)

    def test_blank_image_returns_empty_detections(self, client, sample_jpeg_dataurl):
        # white image, no face → detections must be [] not None
        with client.websocket_connect("/ws/stream") as ws:
            ws.send_text(sample_jpeg_dataurl)
            data = ws.receive_json()
        assert data["detections"] == []

    def test_returned_image_is_valid_jpeg(self, client, sample_jpeg_dataurl):
        # the base64 blob must decode to a real image — not just random bytes
        with client.websocket_connect("/ws/stream") as ws:
            ws.send_text(sample_jpeg_dataurl)
            data = ws.receive_json()
        raw = base64.b64decode(data["image"].split(",")[1])
        assert Image.open(io.BytesIO(raw)).format == "JPEG"


class TestWebSocketDataURLHandling:
    """The server must accept frames both with and without the data URL prefix."""

    def test_frame_with_prefix_accepted(self, client, sample_jpeg_dataurl):
        # browsers always include the prefix — this is the normal case
        with client.websocket_connect("/ws/stream") as ws:
            ws.send_text(sample_jpeg_dataurl)
            assert "image" in ws.receive_json()

    def test_frame_without_prefix_accepted(self, client, sample_jpeg_base64):
        # plain base64 without the header — some clients send it this way
        with client.websocket_connect("/ws/stream") as ws:
            ws.send_text(sample_jpeg_base64)
            assert "image" in ws.receive_json()


class TestWebSocketMultipleFrames:
    """The connection should stay alive across multiple frames — not close after the first."""

    def test_multiple_frames_in_single_connection(self, client, sample_jpeg_dataurl):
        with client.websocket_connect("/ws/stream") as ws:
            for i in range(3):
                ws.send_text(sample_jpeg_dataurl)
                data = ws.receive_json()
                assert "image" in data, f"frame {i+1} missing image"
                assert "detections" in data, f"frame {i+1} missing detections"

    def test_five_frames_no_crash(self, client, sample_jpeg_dataurl):
        # if the server crashes mid-stream this will raise an exception
        with client.websocket_connect("/ws/stream") as ws:
            for _ in range(5):
                ws.send_text(sample_jpeg_dataurl)
                ws.receive_json()


class TestWebSocketDBPersistence:

    def test_no_phantom_rows_for_no_face_frame(self, client, db_session, sample_jpeg_dataurl):
        # blank image → no detection → no new DB rows. DB count should not change.
        from app import models
        before = db_session.query(models.ROI).count()
        with client.websocket_connect("/ws/stream") as ws:
            ws.send_text(sample_jpeg_dataurl)
            ws.receive_json()
        after = db_session.query(models.ROI).count()
        assert after == before
