"""
endpoints.py

HTTP and WebSocket route handlers.
This file should stay thin — it receives the request, calls the right
function, and sends the response. The interesting stuff is in face_detector.py and crud.py.
"""

import base64
import logging
from typing import List

from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect
from sqlalchemy.orm import Session

from .. import crud, face_detector, schemas
from ..config import MAX_FRAME_SIZE_BYTES
from ..database import get_db

logger = logging.getLogger(__name__)
router = APIRouter()

# base64 inflates by ~33%, so a 10 MB raw cap means roughly 13.7 MB of base64 text.
# Anything larger than that isn't a real 640×480 webcam frame.
_MAX_B64_LEN = int(MAX_FRAME_SIZE_BYTES * 1.4)


@router.websocket("/ws/stream")
async def websocket_stream(websocket: WebSocket, db: Session = Depends(get_db)):
    """
    Main streaming endpoint — client sends base64 JPEG frames, we send back
    the annotated image plus raw bounding-box data.

    Error handling strategy:
      - bad base64 or corrupt image → send a 400-style JSON error and keep going
      - client disconnects → log and exit cleanly, don't crash
      - anything else unexpected → log, close the socket, don't crash the worker
    """
    await websocket.accept()
    frame_count = 0
    logger.info("client connected")

    try:
        while True:
            raw = await websocket.receive_text()

            # browsers prefix frames with "data:image/jpeg;base64," — strip that part
            payload = raw.split(",", 1)[1] if "," in raw else raw

            # reject oversized payloads before spending CPU decoding them
            if len(payload) > _MAX_B64_LEN:
                await websocket.send_json({"error": "frame too large (max 10 MB)", "code": 400})
                continue

            try:
                image_bytes = base64.b64decode(payload)
            except Exception:
                await websocket.send_json({"error": "invalid base64 payload", "code": 400})
                continue

            try:
                processed_bytes, detections = face_detector.detect_faces(image_bytes)
            except ValueError as exc:
                # corrupted or unreadable frame — log and skip, don't drop the connection
                logger.warning("skipping bad frame: %s", exc)
                await websocket.send_json({"error": str(exc), "code": 400})
                continue

            # save before sending — if the send fails, at least the data is in Postgres
            crud.save_detections(db, frame_count, detections)
            frame_count += 1

            processed_b64 = base64.b64encode(processed_bytes).decode("utf-8")
            await websocket.send_json({
                "image":      f"data:image/jpeg;base64,{processed_b64}",
                "detections": detections,
            })

    except WebSocketDisconnect:
        logger.info("client disconnected after %d frames", frame_count)
    except Exception as exc:
        logger.exception("unexpected error in stream: %s", exc)
        try:
            await websocket.close()
        except Exception:
            pass  # already closed or in a bad state — nothing we can do


@router.get(
    "/roi/data",
    response_model=List[schemas.ROI],
    summary="Get stored face detections",
    description="Paginated list of ROI records from the database, newest first.",
)
def get_roi_data(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """
    Returns up to `limit` ROI rows, skipping the first `skip`.
    If the database is down, returns 500 with a human-readable message
    rather than leaking an internal stack trace.
    """
    try:
        return crud.get_roi_records(db, skip=skip, limit=limit)
    except Exception as exc:
        logger.exception("db read failed: %s", exc)
        raise HTTPException(status_code=500, detail="database unavailable — try again shortly.")
