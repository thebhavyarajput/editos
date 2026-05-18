"""FrameAI — Export and download endpoints."""
import logging
from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from app.services.storage import storage
from app.workers.tasks import job_store

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/export", tags=["export"])


@router.get("/{job_id}")
async def stream_video(job_id: str):
    """Stream rendered video for in-browser preview."""
    job = job_store.get(job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    if job["status"] != "complete":
        raise HTTPException(400, f"Video not ready. Status: {job['status']}")

    output_path = storage.get_output_path(job_id)
    if not output_path.exists():
        raise HTTPException(404, "Rendered video file not found")

    return FileResponse(
        path=str(output_path),
        media_type="video/mp4",
        headers={
            "Accept-Ranges": "bytes",
            "Cache-Control": "no-cache"
        }
    )


@router.get("/{job_id}/download")
async def download_video(job_id: str):
    """Download rendered video as file attachment."""
    job = job_store.get(job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    if job["status"] != "complete":
        raise HTTPException(400, f"Video not ready. Status: {job['status']}")

    fmt = job.get("output_format", "mp4")
    output_path = storage.get_output_path(job_id, f"output.{fmt}")
    
    if not output_path.exists():
        raise HTTPException(404, "Rendered file not found")

    media_types = {
        "mp4": "video/mp4",
        "mov": "video/quicktime",
        "fcpxml": "application/xml",
        "prproj": "application/octet-stream",
    }
    mtype = media_types.get(fmt, "application/octet-stream")

    return FileResponse(
        path=str(output_path),
        media_type=mtype,
        filename=f"frameai_export_{job_id}.{fmt}",
        headers={"Content-Disposition": f"attachment; filename=frameai_export_{job_id}.{fmt}"}
    )
