-- Create the ROI Data table
CREATE TABLE IF NOT EXISTS roi_data (
    id SERIAL PRIMARY KEY,
    frame_number INTEGER NOT NULL,
    x FLOAT NOT NULL,
    y FLOAT NOT NULL,
    width FLOAT NOT NULL,
    height FLOAT NOT NULL,
    confidence FLOAT NOT NULL,
    detected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Index for faster searching by timestamp
CREATE INDEX idx_detected_at ON roi_data(detected_at);
