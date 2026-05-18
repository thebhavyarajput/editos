"""FrameAI — Upload API endpoints."""
import logging
from fastapi import APIRouter, UploadFile, File, BackgroundTasks, HTTPException, Query
from app.models.schemas import UploadResponse, ClipInfo
from app.services.storage import storage
from app.workers.tasks import (
    analyze_reference_task, analyze_clip_task,
    init_project, project_store
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/upload", tags=["upload"])

ALLOWED_EXTENSIONS = {".mp4", ".mov", ".avi", ".webm", ".mkv"}


def validate_video_file(filename: str) -> bool:
    ext = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    return ext in ALLOWED_EXTENSIONS


@router.post("/clips", response_model=UploadResponse)
async def upload_clips(
    background_tasks: BackgroundTasks,
    files: list[UploadFile] = File(...),
    project_id: str | None = Query(None)
):
    """Upload raw video clips for editing."""
    if not project_id:
        project_id = storage.generate_id()

    init_project(project_id)
    clips = []

    for file in files:
        if not validate_video_file(file.filename):
            raise HTTPException(400, f"Unsupported file type: {file.filename}")

        clip_id = storage.generate_id()
        content = await file.read()
        file_path = await storage.save_upload(project_id, file.filename, content)

        clip_info = ClipInfo(id=clip_id, filename=file.filename, status="analyzing")
        clips.append(clip_info)
        project_store[project_id]["clips"].append(clip_info.model_dump())

        # Trigger background analysis
        background_tasks.add_task(
            analyze_clip_task, project_id, clip_id, str(file_path))

    logger.info(f"Uploaded {len(clips)} clips to project {project_id}")
    return UploadResponse(project_id=project_id, clips=clips,
                          message=f"Uploaded {len(clips)} clips. Analysis started.")


@router.post("/reference", response_model=UploadResponse)
async def upload_reference(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    project_id: str | None = Query(None)
):
    """Upload a reference video for style extraction."""
    if not project_id:
        project_id = storage.generate_id()

    init_project(project_id)

    if not validate_video_file(file.filename):
        raise HTTPException(400, f"Unsupported file type: {file.filename}")

    content = await file.read()
    file_path = await storage.save_upload(
        project_id, file.filename, content, is_reference=True)

    ref_info = ClipInfo(
        id=storage.generate_id(), filename=file.filename, status="analyzing")
    project_store[project_id]["reference"] = ref_info.model_dump()

    # Trigger background analysis
    background_tasks.add_task(
        analyze_reference_task, project_id, str(file_path))

    logger.info(f"Reference uploaded to project {project_id}: {file.filename}")
    return UploadResponse(
        project_id=project_id, reference=ref_info,
        message="Reference video uploaded. Style analysis started.")
