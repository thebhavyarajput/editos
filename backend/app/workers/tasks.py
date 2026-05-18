"""FrameAI — Background task definitions (open-claw architecture)."""
import json
import logging
from app.services.analysis.reference_analyzer import reference_analyzer
from app.services.analysis.clip_analyzer import clip_analyzer
from app.services.orchestrator.brain import brain
from app.services.adapters.execution_engine import execution_engine
from app.services.storage import storage

logger = logging.getLogger(__name__)

# In-memory job store (Phase 1). Swap to Redis/DB in Phase 4.
job_store: dict = {}
project_store: dict = {}


def init_project(project_id: str):
    """Initialize project tracking."""
    if project_id not in project_store:
        project_store[project_id] = {
            "clips": [],
            "reference": None,
            "style_profile": None,
            "clip_metadata": [],
            "reference_analyzed": False,
            "clips_analyzed": False,
        }


def analyze_reference_task(project_id: str, file_path: str):
    """Background task: Analyze reference video."""
    logger.info(f"[Task] Analyzing reference: {file_path}")
    try:
        style_profile = reference_analyzer.analyze(file_path)

        init_project(project_id)
        project_store[project_id]["style_profile"] = style_profile.model_dump()
        project_store[project_id]["reference_analyzed"] = True

        analysis_dir = storage.get_analysis_dir(project_id)
        with open(analysis_dir / "style_profile.json", "w") as f:
            json.dump(style_profile.model_dump(), f, indent=2, default=str)

        logger.info(f"[Task] Reference analysis complete for {project_id}")
    except Exception as e:
        logger.error(f"[Task] Reference analysis failed: {e}")


def analyze_clip_task(project_id: str, clip_id: str, file_path: str):
    """Background task: Analyze a single raw clip."""
    logger.info(f"[Task] Analyzing clip: {file_path}")
    try:
        metadata = clip_analyzer.analyze(clip_id, file_path)

        init_project(project_id)
        project_store[project_id]["clip_metadata"].append(metadata.model_dump())

        expected = len(project_store[project_id].get("clips", []))
        analyzed = len(project_store[project_id]["clip_metadata"])
        if analyzed >= expected:
            project_store[project_id]["clips_analyzed"] = True

        analysis_dir = storage.get_analysis_dir(project_id)
        with open(analysis_dir / f"clip_{clip_id}.json", "w") as f:
            json.dump(metadata.model_dump(), f, indent=2, default=str)

        logger.info(f"[Task] Clip analysis complete: {clip_id}")
    except Exception as e:
        logger.error(f"[Task] Clip analysis failed: {e}")


def generate_edit_plan_task(
    job_id: str,
    project_id: str,
    prompt: str,
    aspect_ratio: str,
    style_preset: str | None = None,
    target_software: str = "ffmpeg",
):
    """Background task: Generate edit plan via AI brain + execute via selected connector."""
    logger.info(f"[Task] Generating edit plan: job={job_id}, target={target_software}")

    job_store[job_id] = {
        "status": "planning",
        "progress": 0.0,
        "message": "Generating edit plan...",
        "edit_plan": None,
        "output_url": None,
        "error": None,
        "ai_explanation": "",
        "target_software": target_software,
        "used_connector": None,
    }

    def update_progress(progress: float, message: str):
        job_store[job_id]["progress"] = progress
        job_store[job_id]["message"] = message

    try:
        project = project_store.get(project_id, {})
        style_profile = project.get("style_profile", {})
        clip_metadata = project.get("clip_metadata", [])

        if not clip_metadata:
            raise ValueError("No clip metadata available — upload clips first")

        update_progress(0.05, "AI is analyzing your content...")

        # ── 1. Generate edit plan via AI brain ────────────────────────────────
        edit_plan = brain.generate_edit_plan(
            style_profile=style_profile,
            clip_metadata=clip_metadata,
            user_prompt=prompt,
            aspect_ratio=aspect_ratio,
            style_preset=style_preset,
        )

        job_store[job_id]["edit_plan"] = edit_plan.model_dump(by_alias=True)
        job_store[job_id]["ai_explanation"] = edit_plan.ai_explanation
        job_store[job_id]["status"] = "rendering"

        update_progress(0.25, f"Edit plan ready — executing on {target_software}...")

        # Save edit plan to disk
        analysis_dir = storage.get_analysis_dir(project_id)
        with open(analysis_dir / "edit_plan.json", "w") as f:
            json.dump(edit_plan.model_dump(by_alias=True), f, indent=2, default=str)

        # ── 2. Execute via the universal adapter layer ────────────────────────
        output_path, used_connector = execution_engine.execute(
            plan=edit_plan,
            project_id=project_id,
            job_id=job_id,
            target_software=target_software,
            progress_callback=update_progress,
        )

        job_store[job_id]["used_connector"] = used_connector

        # ── 3. Handle result ──────────────────────────────────────────────────
        if output_path and output_path.exists():
            job_store[job_id]["status"] = "complete"
            job_store[job_id]["progress"] = 1.0
            job_store[job_id]["message"] = "Video ready!"

            # Route download URL based on output type
            suffix = output_path.suffix.lstrip(".")  # mp4, fcpxml, etc.
            job_store[job_id]["output_url"] = f"/api/export/{job_id}"
            job_store[job_id]["output_format"] = suffix

            logger.info(
                f"[Task] Complete: job={job_id}, connector={used_connector}, "
                f"output={output_path}"
            )
        else:
            job_store[job_id]["status"] = "error"
            job_store[job_id]["error"] = (
                f"Render failed via {used_connector}. "
                "Check that your clips are valid video files."
            )
            logger.error(f"[Task] Render failed for job {job_id}")

    except Exception as e:
        logger.error(f"[Task] Generate failed: {e}", exc_info=True)
        job_store[job_id]["status"] = "error"
        job_store[job_id]["error"] = str(e)
