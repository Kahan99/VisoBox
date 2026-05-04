"""
test_face_detector.py

Unit tests for the core detection pipeline — no web server, no database,
just bytes in and bytes out. If these break, the whole system is broken.
"""

import io

import pytest
from PIL import Image

from app.face_detector import detect_faces


class TestDetectFacesReturnTypes:
    """The contract: always a 2-tuple of (bytes, list). Never None, never a dict."""

    def test_returns_tuple(self, sample_jpeg_bytes):
        assert isinstance(detect_faces(sample_jpeg_bytes), tuple)

    def test_returns_two_items(self, sample_jpeg_bytes):
        assert len(detect_faces(sample_jpeg_bytes)) == 2

    def test_first_item_is_bytes(self, sample_jpeg_bytes):
        processed, _ = detect_faces(sample_jpeg_bytes)
        assert isinstance(processed, bytes)

    def test_second_item_is_list(self, sample_jpeg_bytes):
        _, detections = detect_faces(sample_jpeg_bytes)
        assert isinstance(detections, list)


class TestDetectFacesOutputImage:
    """The returned image should be a valid JPEG of the same size as the input."""

    def test_output_is_valid_jpeg(self, sample_jpeg_bytes):
        processed, _ = detect_faces(sample_jpeg_bytes)
        assert Image.open(io.BytesIO(processed)).format == "JPEG"

    def test_output_image_is_rgb(self, sample_jpeg_bytes):
        processed, _ = detect_faces(sample_jpeg_bytes)
        assert Image.open(io.BytesIO(processed)).mode == "RGB"

    def test_output_image_has_positive_dimensions(self, sample_jpeg_bytes):
        processed, _ = detect_faces(sample_jpeg_bytes)
        w, h = Image.open(io.BytesIO(processed)).size
        assert w > 0 and h > 0

    def test_output_size_matches_input_size(self, sample_jpeg_bytes):
        # detect_faces must not crop or resize — same pixels, different drawings on top
        in_size  = Image.open(io.BytesIO(sample_jpeg_bytes)).size
        out_size = Image.open(io.BytesIO(detect_faces(sample_jpeg_bytes)[0])).size
        assert in_size == out_size


class TestDetectFacesNoFace:
    """Blank white image → zero detections. The frame still comes back, just without boxes."""

    def test_blank_image_returns_empty_detections(self, sample_jpeg_bytes):
        _, detections = detect_faces(sample_jpeg_bytes)
        assert detections == []

    def test_blank_image_still_returns_image_bytes(self, sample_jpeg_bytes):
        # zero detections doesn't mean zero output — we still send the frame back
        processed, _ = detect_faces(sample_jpeg_bytes)
        assert len(processed) > 0


class TestDetectionDictStructure:
    """
    When a face IS detected, the dict must have exactly these keys with sane values.
    These tests self-skip if the sample image has no face — they need a real face photo.
    """

    def test_detection_keys_present(self, sample_jpeg_bytes):
        _, detections = detect_faces(sample_jpeg_bytes)
        if not detections:
            pytest.skip("no face in sample image — skipping structure check")
        for det in detections:
            assert {"x", "y", "width", "height", "confidence"}.issubset(det.keys())

    def test_detection_confidence_range(self, sample_jpeg_bytes):
        _, detections = detect_faces(sample_jpeg_bytes)
        if not detections:
            pytest.skip("no face in sample image")
        for det in detections:
            assert 0.0 <= det["confidence"] <= 1.0

    def test_detection_coordinates_are_non_negative(self, sample_jpeg_bytes):
        _, detections = detect_faces(sample_jpeg_bytes)
        if not detections:
            pytest.skip("no face in sample image")
        for det in detections:
            assert det["x"] >= 0 and det["y"] >= 0
            assert det["width"] > 0 and det["height"] > 0

    def test_detection_values_are_numeric(self, sample_jpeg_bytes):
        _, detections = detect_faces(sample_jpeg_bytes)
        if not detections:
            pytest.skip("no face in sample image")
        for det in detections:
            for k in ("x", "y", "width", "height", "confidence"):
                assert isinstance(det[k], (int, float))


class TestDetectFacesEdgeCases:

    def test_different_image_sizes(self):
        # mediapipe should handle any reasonable resolution without crashing
        for w, h in [(32, 32), (320, 240), (640, 480), (1280, 720)]:
            img = Image.new("RGB", (w, h), color=(200, 200, 200))
            buf = io.BytesIO()
            img.save(buf, format="JPEG")
            result_bytes, detections = detect_faces(buf.getvalue())
            assert isinstance(result_bytes, bytes)
            assert isinstance(detections, list)

    def test_coloured_image_does_not_crash(self):
        # non-white images shouldn't confuse the model
        img = Image.new("RGB", (100, 100), color=(30, 100, 200))
        buf = io.BytesIO()
        img.save(buf, format="JPEG")
        result_bytes, _ = detect_faces(buf.getvalue())
        assert len(result_bytes) > 0
