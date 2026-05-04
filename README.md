# VisoBox 🎯

> **Real-Time Face Detection & Video Streaming System**  
> Containerized AI pipeline that captures webcam video, detects faces using Google MediaPipe, draws live bounding boxes, and persists every detection to PostgreSQL — all without OpenCV.

[![Docker](https://img.shields.io/badge/Docker-Compose-blue?logo=docker)](https://www.docker.com/)
[![Python](https://img.shields.io/badge/Python-3.10-green?logo=python)](https://python.org)
[![React](https://img.shields.io/badge/React-18.2.0-61DAFB?logo=react)](https://reactjs.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-Latest-009688?logo=fastapi)](https://fastapi.tiangolo.com)
[![MediaPipe](https://img.shields.io/badge/MediaPipe-0.10.9-FF6F00?logo=google)](https://mediapipe.dev)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-15-336791?logo=postgresql)](https://postgresql.org)

---

## 📌 Table of Contents

- [About The Project](#-about-the-project)
- [Architecture](#-architecture)
- [Tech Stack](#-tech-stack)
- [Project Structure](#-project-structure)
- [Getting Started](#-getting-started)
- [API Documentation](#-api-documentation)
- [Database Schema](#-database-schema)
- [How Face Detection Works](#-how-face-detection-works)
- [Environment Variables](#-environment-variables)
- [Running Tests](#-running-tests)
- [AI Tools Used](#-ai-tools-used)
- [License](#-license)

---

## 🧠 About The Project

**VisoBox** is a fully containerized, real-time face detection and video streaming system. The browser captures your webcam feed frame-by-frame and streams it over a WebSocket connection to a FastAPI backend. The backend runs **Google MediaPipe** to detect faces in each frame, draws a **lime-green bounding box** using Pillow (PIL) — with zero OpenCV dependency — and persists the region-of-interest (ROI) coordinates to a PostgreSQL database. The annotated frame is then sent back to the React frontend for live display alongside a real-time data table showing coordinates and detection confidence scores.

---

## 🏗️ Architecture

![VisoBox Architecture Diagram](docs/architecture.png)

### System Data Flow

```
Browser (React)
    │
    │  1. getUserMedia() → webcam stream active
    │  2. canvas.toDataURL('image/jpeg') → base64 JPEG frame
    │
    ▼  WebSocket ws://localhost:8000/ws/stream
FastAPI Backend (Python 3.10)
    │
    │  3. base64.b64decode() → raw JPEG bytes
    │  4. PIL Image.open() → convert to NumPy array
    │  5. MediaPipe FaceDetection.process() → detect faces
    │  6. PIL ImageDraw.rectangle() → draw lime bounding box
    │  7. INSERT INTO roi_data (x, y, width, height, confidence)
    │
    ▼  JSON { image: "data:image/jpeg;base64,...", detections: [...] }
Browser (React)
    │
    │  8. setProcessedImage() → <img> tag renders annotated frame
    │  9. setDetections() → live table updates with ROI data
```

### How Docker Ties Everything Together

Three services are defined in `docker-compose.yml` and communicate over Docker's internal network:

| Container | Image | Port | Role |
|-----------|-------|------|------|
| `visobox_db` | `postgres:15-alpine` | `5432` | PostgreSQL database |
| `visobox_backend` | Custom `python:3.10-slim` | `8000` | FastAPI + MediaPipe |
| `visobox_frontend` | Custom `node:18-alpine` | `3000` | React dashboard |

The backend connects to the database using the internal hostname `db:5432` (not `localhost`). The frontend accesses the backend via `ws://localhost:8000` from the browser (outside Docker). The `visobox_backend` service has a `depends_on: db` to ensure Postgres starts first.

---

## ⚙️ Tech Stack

### Backend

| Technology | Purpose | Version |
|---|---|---|
| Python | Core language | 3.10 |
| FastAPI | API framework | latest |
| Uvicorn | ASGI server | latest (standard) |
| MediaPipe | AI face detection (no OpenCV) | 0.10.9 |
| Pillow (PIL) | Drawing bounding boxes on frames | latest |
| NumPy | Image array conversion for MediaPipe | latest |
| SQLAlchemy | Database ORM | latest |
| psycopg2-binary | PostgreSQL driver | latest |
| Pydantic | Data validation & schemas | latest (v2) |
| pydantic-settings | Environment variable management | latest |
| python-multipart | File upload support | latest |
| PostgreSQL | Relational database | 15-alpine |

### Frontend

| Technology | Purpose | Version |
|---|---|---|
| React.js | UI framework | 18.2.0 |
| react-dom | DOM rendering | 18.2.0 |
| react-scripts | CRA build toolchain | 5.0.1 |
| Browser WebSocket API | Real-time video streaming | Native |
| HTML5 Canvas API | Capturing webcam frames | Native |
| HTML5 getUserMedia API | Webcam access | Native |

### Infrastructure

| Technology | Purpose |
|---|---|
| Docker | Container runtime |
| Docker Compose | Multi-service orchestration |
| `python:3.10-slim` | Lightweight backend base image |
| `node:18-alpine` | Lightweight frontend base image |
| `postgres:15-alpine` | Lightweight database image |

---

## 📁 Project Structure

```
MEGA AI/                          ← Project root
│
├── docker-compose.yml            ← Defines all 3 services & network
├── pyrightconfig.json            ← IDE config (suppresses Docker-only import warnings)
├── .gitignore
│
├── backend/                      ← FastAPI Python application
│   ├── Dockerfile                ← python:3.10-slim + system libs + pip install
│   ├── requirements.txt          ← All Python dependencies
│   └── app/
│       ├── __init__.py
│       ├── main.py               ← FastAPI app, CORS middleware, root/health routes
│       ├── database.py           ← SQLAlchemy engine, session factory, get_db()
│       ├── models.py             ← SQLAlchemy ORM model → roi_data table
│       ├── schemas.py            ← Pydantic schemas (ROICreate, ROI)
│       ├── face_detector.py      ← MediaPipe + Pillow detection engine
│       └── api/
│           ├── __init__.py
│           └── endpoints.py      ← WebSocket /ws/stream + REST /roi/data
│
├── frontend/                     ← React application
│   ├── Dockerfile                ← node:18-alpine + npm install + npm start
│   ├── package.json              ← React 18 dependencies
│   ├── public/
│   │   └── index.html
│   └── src/
│       ├── index.js              ← React DOM entry point
│       ├── App.js                ← Main component: webcam, WebSocket, UI
│       └── App.css               ← Dark premium UI styles
│
└── database/
    └── init.sql                  ← Creates roi_data table + index on startup
```

---

## 🚀 Getting Started

### Prerequisites

- [Docker Desktop](https://www.docker.com/products/docker-desktop/) installed and running
- A webcam connected to your machine
- Browser with WebSocket + getUserMedia support (Chrome / Edge recommended)

### Quick Start (3 commands)

```bash
# 1. Clone the repository
git clone https://github.com/Kahan99/VisoBox.git
cd VisoBox

# 2. Build all containers (first run takes ~2 minutes)
docker-compose build

# 3. Start all services
docker-compose up -d
```

Then open your browser at **http://localhost:3000** and click **Start VisoBox**.

### Stopping the System

```bash
docker-compose down
```

### Rebuilding After Code Changes

```bash
# Backend code change
docker-compose build backend && docker-compose up -d backend

# Frontend code change (hot-reload usually automatic)
docker-compose restart frontend
```

---

## 📡 API Documentation

### WebSocket — Real-Time Streaming

| Property | Value |
|----------|-------|
| Protocol | `ws://` |
| URL | `ws://localhost:8000/ws/stream` |
| Direction | **Full-duplex** (browser ↔ backend) |

**Client → Server (send):**
```
data:image/jpeg;base64,/9j/4AAQSkZJRgABAQAA...
```
A base64-encoded JPEG frame captured from the browser's webcam canvas.

**Server → Client (receive):**
```json
{
  "image": "data:image/jpeg;base64,/9j/4AAQSkZJRgABAQAA...",
  "detections": [
    {
      "x": 264,
      "y": 182,
      "width": 141,
      "height": 141,
      "confidence": 0.933
    }
  ]
}
```
The `image` is the same frame with a **lime-green bounding box** drawn over each detected face. The `detections` array contains pixel coordinates (already scaled from MediaPipe's 0–1 relative values).

---

### REST — Historical ROI Data

#### `GET /roi/data`

Returns the last 100 face detection records stored in PostgreSQL.

**Query Parameters:**

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `skip` | `int` | `0` | Number of records to skip (pagination) |
| `limit` | `int` | `100` | Maximum records to return |

**Example Request:**
```bash
curl http://localhost:8000/roi/data?limit=5
```

**Example Response:**
```json
[
  {
    "id": 1,
    "frame_number": 42,
    "x": 264.0,
    "y": 182.0,
    "width": 141.0,
    "height": 141.0,
    "confidence": 0.933,
    "detected_at": "2024-05-04T09:00:00Z"
  }
]
```

---

#### `GET /`

Health check. Confirms the backend is running.

```bash
curl http://localhost:8000/
# {"message": "Welcome to the Face Detection API! The backend is running."}
```

#### `GET /health`

```bash
curl http://localhost:8000/health
# {"status": "healthy"}
```

---

## 🗄️ Database Schema

![Database Schema](docs/db_schema.png)

### Table: `roi_data`

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | `SERIAL` | `PRIMARY KEY` | Auto-incrementing record ID |
| `frame_number` | `INTEGER` | `NOT NULL` | Which webcam frame this detection came from |
| `x` | `FLOAT` | `NOT NULL` | Left edge of bounding box (pixels) |
| `y` | `FLOAT` | `NOT NULL` | Top edge of bounding box (pixels) |
| `width` | `FLOAT` | `NOT NULL` | Width of bounding box (pixels) |
| `height` | `FLOAT` | `NOT NULL` | Height of bounding box (pixels) |
| `confidence` | `FLOAT` | `NOT NULL` | Detection confidence score (0.0 – 1.0) |
| `detected_at` | `TIMESTAMP` | `DEFAULT CURRENT_TIMESTAMP` | Server timestamp of detection |

**Index:** `idx_detected_at ON roi_data(detected_at)` — optimizes time-based queries.

**Initialised automatically** via `database/init.sql` on first container startup.

---

## 🤖 How Face Detection Works

![API Flow Diagram](docs/api_flow.png)

VisoBox deliberately avoids OpenCV. Here is the exact pipeline inside `backend/app/face_detector.py`:

### Step-by-Step

```python
# 1. Raw JPEG bytes arrive from the browser via WebSocket
image = Image.open(io.BytesIO(image_bytes)).convert("RGB")   # PIL opens bytes
width, height = image.size

# 2. MediaPipe needs a NumPy array, not a PIL Image
image_np = np.array(image)

# 3. Run the AI model (model_selection=0 = short-range, <2m)
results = face_detection.process(image_np)

# 4. For each detected face...
for detection in results.detections:
    bbox = detection.location_data.relative_bounding_box
    
    # MediaPipe returns 0.0–1.0 fractions → convert to actual pixels
    x = int(bbox.xmin * width)
    y = int(bbox.ymin * height)
    w = int(bbox.width * width)
    h = int(bbox.height * height)
    
    # 5. Draw bounding box using Pillow (NOT OpenCV)
    draw = ImageDraw.Draw(image)
    draw.rectangle([x, y, x+w, y+h], outline="lime", width=5)

# 6. Encode annotated image back to JPEG bytes for WebSocket
img_byte_arr = io.BytesIO()
image.save(img_byte_arr, format='JPEG')
```

### Why No OpenCV?

OpenCV's GUI components (`libxcb`, `libGL`, display drivers) are problematic in headless Docker containers. VisoBox uses:
- **MediaPipe** only for inference (it ships its own C++ runtime)
- **Pillow** for image drawing (pure Python, no native GUI deps)
- **NumPy** as the bridge between PIL and MediaPipe

---

## 🔑 Environment Variables

| Variable | Service | Default | Description |
|----------|---------|---------|-------------|
| `DATABASE_URL` | Backend | `postgresql://user:password@db:5432/face_detection_db` | PostgreSQL connection string |
| `POSTGRES_USER` | Database | `user` | Postgres superuser name |
| `POSTGRES_PASSWORD` | Database | `password` | Postgres superuser password |
| `POSTGRES_DB` | Database | `face_detection_db` | Database name |
| `WDS_SOCKET_PORT` | Frontend | `0` | Disables CRA WebSocket dev-server conflict |

> ⚠️ **Production Note:** Change `POSTGRES_USER`, `POSTGRES_PASSWORD`, and restrict `allow_origins` in `main.py` before deploying publicly.

---

## 🧪 Running Tests

Unit tests are not yet implemented. Planned test coverage:

```bash
# Install test dependencies (inside backend container)
docker-compose exec backend pip install pytest httpx pytest-asyncio

# Run all tests
docker-compose exec backend pytest tests/ -v
```

**Planned test files:**
- `tests/test_face_detector.py` — Unit test `detect_faces()` with sample JPEG bytes
- `tests/test_endpoints.py` — Test `GET /roi/data` with TestClient
- `tests/test_websocket.py` — Test WebSocket frame send/receive with `pytest-asyncio`

---

## 🤖 AI Tools Used

| Tool | How it was used |
|------|----------------|
| **Google MediaPipe 0.10.9** | Real-time face detection AI model (`FaceDetection`, `model_selection=0`) |
| **Antigravity (AI Coding Assistant)** | Assisted with project scaffolding, debugging MediaPipe import errors on `python:3.10-slim`, fixing WebSocket disconnect handling, and generating this documentation |

---

## 📄 License

This project is licensed under the **MIT License** — you are free to use, modify, and distribute it.

---

<p align="center">
  Built with ❤️ by <a href="https://github.com/Kahan99">Kahan99</a> · Powered by MediaPipe, FastAPI & React
</p>
