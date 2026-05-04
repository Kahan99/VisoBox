"""
main.py

Entry point — routing and middleware only.
If you find yourself writing business logic here, it belongs somewhere else:
  - face detection → face_detector.py
  - DB reads/writes → crud.py
  - config values   → config.py
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .api.endpoints import router as api_router
from .config import ALLOWED_ORIGINS
from .database import init_db

logging.basicConfig(level=logging.INFO, format="%(levelname)s  %(name)s  %(message)s")
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Runs once on startup, before the server starts accepting requests.
    Good place for one-time setup that's too heavy to do per-request.
    The yield separates startup (above) from shutdown logic (below).
    """
    init_db()
    logger.info("tables ready.")
    yield
    # nothing to clean up — SQLAlchemy closes the pool automatically on exit


app = FastAPI(
    title="VisoBox Face Detection API",
    description="Real-time face detection over WebSocket, with ROI history via REST. /docs has the full spec.",
    version="1.0.0",
    lifespan=lifespan,
)

# Allow the React dev server to call the API without CORS errors.
# ALLOWED_ORIGINS comes from the env — in prod, set it to your actual domain.
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)


@app.get("/", summary="Welcome", tags=["Health"])
async def root():
    """Quick sanity check that the API is reachable — nothing more."""
    return {"message": "VisoBox API is running. Visit /docs for the full API reference."}


@app.get("/health", summary="Health check", tags=["Health"])
async def health_check():
    """Liveness probe — Docker and load balancers ping this to know the container is up."""
    return {"status": "healthy"}
