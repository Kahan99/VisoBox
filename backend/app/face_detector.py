"""
face_detector.py

The actual AI bit. Everything else in the backend is plumbing —
this is the function that does the real work.

Pipeline: JPEG bytes → PIL image → NumPy array → MediaPipe → Pillow box → JPEG bytes.
PIL instead of OpenCV means we don't need a display server in the container.
"""

import io
import logging

import mediapipe as mp
import numpy as np
from PIL import Image, ImageDraw

from .config import MEDIAPIPE_MIN_CONFIDENCE, MEDIAPIPE_MODEL_SELECTION

logger = logging.getLogger(__name__)

# Spin MediaPipe up once when the module loads, not on every frame.
# Loading the model takes ~200ms — doing it per-frame would cap us at 5 fps.
_mp_face   = mp.solutions.face_detection
_detector  = _mp_face.FaceDetection(
    model_selection=MEDIAPIPE_MODEL_SELECTION,
    min_detection_confidence=MEDIAPIPE_MIN_CONFIDENCE,
)


def detect_faces(image_bytes: bytes) -> tuple[bytes, list[dict]]:
    """
    Runs face detection on a single JPEG frame and draws lime-green boxes around every face.

    Returns:
        - annotated JPEG as raw bytes (ready to base64-encode and send over WebSocket)
        - list of dicts, one per face: {x, y, width, height, confidence}

    Raises ValueError if the bytes can't be decoded — lets the caller decide
    whether to 400 the client or just log and skip.
    Confidence below MEDIAPIPE_MIN_CONFIDENCE (default 0.5) is filtered out
    by MediaPipe before we ever see it.
    """
    try:
        image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    except Exception as exc:
        raise ValueError(f"couldn't decode frame — corrupt or empty data: {exc}") from exc

    width, height = image.size

    # MediaPipe wants a NumPy array — PIL Image doesn't work directly
    image_np = np.array(image)
    results  = _detector.process(image_np)

    detections: list[dict] = []

    if results.detections:
        draw = ImageDraw.Draw(image)

        for detection in results.detections:
            bbox = detection.location_data.relative_bounding_box

            # MediaPipe gives us fractions (0.0–1.0), not pixels.
            # Multiply by the actual image size to get real pixel coords.
            x = int(bbox.xmin  * width)
            y = int(bbox.ymin  * height)
            w = int(bbox.width  * width)
            h = int(bbox.height * height)

            detections.append({
                "x": x, "y": y, "width": w, "height": h,
                "confidence": float(detection.score[0]),
            })

            # PIL draws the rectangle — no cv2.rectangle needed here
            draw.rectangle([x, y, x + w, y + h], outline="lime", width=5)

    # Encode back to JPEG so it's safe to shove through a WebSocket
    buf = io.BytesIO()
    image.save(buf, format="JPEG")
    return buf.getvalue(), detections
