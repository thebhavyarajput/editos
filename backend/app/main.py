"""FrameAI — Main FastAPI application."""
import logging
import subprocess
from contextlib import asynccontextmanager
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.routers import upload, project, export, connectors
from app.workers.tasks import job_store
import app.services.adapters  # triggers connector registration
from app.services.adapters.registry import adapter_registry

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s"
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events."""
    # Startup
    settings.ensure_dirs()
    logger.info("FrameAI backend starting...")

    # Verify FFmpeg
    try:
        result = subprocess.run(
            [settings.FFMPEG_PATH, "-version"],
            capture_output=True, text=True, timeout=5)
        version = result.stdout.split("\n")[0] if result.stdout else "unknown"
        logger.info(f"FFmpeg found: {version}")
    except Exception:
        logger.warning("FFmpeg not found! Rendering will fail.")

    # Probe all connectors
    adapter_registry.probe_all()

    logger.info("FrameAI backend ready.")
    yield
    # Shutdown
    logger.info("FrameAI backend shutting down.")


app = FastAPI(
    title="FrameAI",
    description="AI-powered autonomous video editing platform",
    version="0.1.0",
    lifespan=lifespan
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount routers
app.include_router(upload.router)
app.include_router(project.router)
app.include_router(export.router)
app.include_router(connectors.router)


# ─── WebSocket for render progress ──────────────────────

@app.websocket("/ws/render/{job_id}")
async def render_progress_ws(websocket: WebSocket, job_id: str):
    """WebSocket endpoint for real-time render progress."""
    await websocket.accept()
    logger.info(f"WebSocket connected: job={job_id}")

    try:
        import asyncio
        last_progress = -1.0

        while True:
            job = job_store.get(job_id)
            if not job:
                await websocket.send_json({
                    "job_id": job_id, "status": "not_found",
                    "progress": 0, "message": "Job not found"
                })
                break

            current_progress = job.get("progress", 0)
            if current_progress != last_progress:
                await websocket.send_json({
                    "job_id": job_id,
                    "status": job["status"],
                    "progress": current_progress,
                    "message": job.get("message", ""),
                    "step": job.get("message", "")
                })
                last_progress = current_progress

            if job["status"] in ("complete", "error"):
                break

            await asyncio.sleep(0.5)

    except WebSocketDisconnect:
        logger.info(f"WebSocket disconnected: job={job_id}")
    except Exception as e:
        logger.error(f"WebSocket error: {e}")


# ─── Health check ────────────────────────────────────────

@app.get("/api/health")
async def health_check():
    return {
        "status": "ok",
        "service": "FrameAI",
        "version": "0.1.0"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host=settings.HOST,
                port=settings.PORT, reload=settings.DEBUG)
