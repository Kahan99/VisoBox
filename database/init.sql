-- Runs automatically when the postgres container first starts.
-- Safe to run multiple times — all statements are idempotent.

CREATE TABLE IF NOT EXISTS roi_data (
    id           SERIAL  PRIMARY KEY,
    frame_number INTEGER NOT NULL,
    x            FLOAT   NOT NULL,
    y            FLOAT   NOT NULL,
    width        FLOAT   NOT NULL,
    height       FLOAT   NOT NULL,
    confidence   FLOAT   NOT NULL,
    detected_at  TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Speed up "show me the last N detections" queries on the dashboard.
CREATE INDEX IF NOT EXISTS idx_roi_detected_at   ON roi_data (detected_at DESC);

-- Speed up "show me all detections from frame X" lookups.
CREATE INDEX IF NOT EXISTS idx_roi_frame_number  ON roi_data (frame_number);
