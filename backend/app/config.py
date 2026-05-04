"""
config.py

One place for every knob you might need to turn in production.
Everything else in the app imports from here — nothing calls os.getenv() directly.
That way, if an env var name changes, there's exactly one line to update.
"""

import os


# Postgres URL lives in the environment — hardcoding this is how credentials
# end up in git history, so resist the temptation.
DATABASE_URL: str = os.getenv(
    "DATABASE_URL",
    "postgresql://user:password@db:5432/face_detection_db",
)

# Which frontend origins are allowed to call the API.
# In dev this is localhost:3000. In prod, swap it for your real domain.
ALLOWED_ORIGINS: list[str] = os.getenv(
    "ALLOWED_ORIGINS", "http://localhost:3000"
).split(",")

# 10 MB is already generous for a 640×480 JPEG frame — anything bigger
# almost certainly isn't a real webcam frame and we should reject it early.
MAX_FRAME_SIZE_BYTES: int = int(os.getenv("MAX_FRAME_SIZE_BYTES", 10 * 1024 * 1024))

# model_selection=0 is the short-range model, optimised for faces up to ~2 metres away.
# Switch to 1 if you need to detect faces from further back (e.g. a room camera).
MEDIAPIPE_MODEL_SELECTION: int = int(os.getenv("MEDIAPIPE_MODEL_SELECTION", 0))

# Anything below 0.5 tends to be noise — you'll get bounding boxes on lamp shades.
MEDIAPIPE_MIN_CONFIDENCE: float = float(os.getenv("MEDIAPIPE_MIN_CONFIDENCE", 0.5))
