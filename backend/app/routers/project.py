"""FrameAI — Project generation and status endpoints."""
import logging
from fastapi import APIRouter, BackgroundTasks, HTTPException
from app.models.schemas import (
    GenerateRequest, JobStatusResponse, ProjectStatusResponse,
    JobStatus, StyleProfile, ClipMetadata
)
from app.services.storage import storage
from app.workers.tasks import (
    generate_edit_plan_task, job_store, project_store
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/project", tags=["project"])


@router.post("/generate", response_model=JobStatusResponse)
async def generate_edit(request: GenerateRequest, background_tasks: BackgroundTasks):
    """Generate an AI edit plan and render the video."""
    project = project_store.get(request.project_id)
    if not project:
        raise HTTPException(404, "Project not found. Upload clips first.")

    if not project.get("clip_metadata"):
        raise HTTPException(400, "Clips are still being analyzed. Please wait.")

    job_id = storage.generate_id()

    background_tasks.add_task(
        generate_edit_plan_task,
        job_id=job_id,
        project_id=request.project_id,
        prompt=request.prompt,
        aspect_ratio=request.aspect_ratio.value,
        style_preset=request.style_preset.value if request.style_preset else None,
        target_software=getattr(request, 'target_software', 'ffmpeg') or 'ffmpeg',
    )

    logger.info(f"Generate requested: job={job_id}, project={request.project_id}")
    return JobStatusResponse(
        job_id=job_id,
        status=JobStatus.PLANNING,
        progress=0.0,
        message="AI is generating your edit plan..."
    )


@router.get("/{job_id}/status", response_model=JobStatusResponse)
async def get_job_status(job_id: str):
    """Get the status of a generation/render job."""
    job = job_store.get(job_id)
    if not job:
        raise HTTPException(404, "Job not found")

    return JobStatusResponse(
        job_id=job_id,
        status=JobStatus(job["status"]),
        progress=job.get("progress", 0),
        message=job.get("message", ""),
        edit_plan=job.get("edit_plan"),
        ai_explanation=job.get("ai_explanation", ""),
        output_url=job.get("output_url"),
        error=job.get("error")
    )


@router.get("/{project_id}/info", response_model=ProjectStatusResponse)
async def get_project_info(project_id: str):
    """Get project analysis status and metadata."""
    project = project_store.get(project_id)
    if not project:
        raise HTTPException(404, "Project not found")

    style_profile = None
    if project.get("style_profile"):
        try:
            style_profile = StyleProfile(**project["style_profile"])
        except Exception:
            pass

    clip_metadata = []
    for cm in project.get("clip_metadata", []):
        try:
            clip_metadata.append(ClipMetadata(**cm))
        except Exception:
            pass

    return ProjectStatusResponse(
        project_id=project_id,
        clips=[],
        reference_analyzed=project.get("reference_analyzed", False),
        clips_analyzed=project.get("clips_analyzed", False),
        style_profile=style_profile,
        clip_metadata=clip_metadata
    )
