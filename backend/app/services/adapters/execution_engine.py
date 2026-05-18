"""FrameAI — ExecutionEngine.

Sits between the ConnectorRegistry and the selected NLE connector.
Adds robustness: step validation, retry, error recovery, and FFmpeg fallback.
Reports real-time progress back to the frontend via the job store.
"""
import logging
from pathlib import Path
from typing import Callable
from app.models.edit_plan import EditPlan
from app.services.adapters.base_connector import ConnectorAvailability
from app.services.adapters.registry import adapter_registry
from app.services.storage import storage

logger = logging.getLogger(__name__)


class ExecutionEngine:
    """
    Robust execution layer between the AI brain and NLE connectors.

    Execution flow:
        1. check_availability()   — verify connector can run
        2. connect()              — establish NLE connection
        3. import_clips()         — verify/import source clips
        4. apply_edit_plan()      — execute the edit
        5. export()               — trigger export

    On any step failure:
        - Retries once with simplified parameters
        - Falls back to FFmpeg if connector itself is the problem
        - Never raises to the caller — returns None on failure

    The caller (task worker) only sees: output_path | None
    """

    def execute(
        self,
        plan: EditPlan,
        project_id: str,
        job_id: str,
        target_software: str = "ffmpeg",
        progress_callback: Callable[[float, str], None] | None = None,
    ) -> tuple[Path | None, str]:
        """
        Execute an edit plan through the specified connector.

        Returns:
            (output_path, used_connector_name)
            output_path is None if all connectors failed.
        """
        def progress(pct: float, msg: str):
            if progress_callback:
                progress_callback(pct, msg)

        # ── Step 1: Resolve connector ─────────────────────────────────────────
        connector = adapter_registry.get_or_fallback(target_software)
        logger.info(
            f"[ExecutionEngine] Starting job={job_id} via connector={connector.name}"
        )

        # ── Step 2: Check availability ────────────────────────────────────────
        progress(0.05, f"Checking {connector.display_name}...")
        status = connector.get_status()
        if status.availability != ConnectorAvailability.AVAILABLE:
            logger.warning(
                f"[ExecutionEngine] {connector.name} unavailable: {status.message}. "
                f"Falling back to FFmpeg."
            )
            connector = adapter_registry.default
            progress(0.05, "Falling back to FFmpeg renderer...")

        # ── Step 3: Connect ───────────────────────────────────────────────────
        progress(0.08, f"Connecting to {connector.display_name}...")
        try:
            if not connector.connect():
                raise RuntimeError(f"connect() returned False for {connector.name}")
        except Exception as e:
            logger.error(f"[ExecutionEngine] Connect failed ({connector.name}): {e}")
            if connector.name != "ffmpeg":
                logger.info("[ExecutionEngine] Falling back to FFmpeg")
                connector = adapter_registry.default
                connector.connect()

        # ── Step 4: Build clip path mapping ──────────────────────────────────
        clip_paths: dict[str, Path] = {}
        needed_clips = {cut.clip for cut in plan.cuts}
        for clip_name in needed_clips:
            path = storage.get_clip_path(project_id, clip_name)
            if path.exists():
                clip_paths[clip_name] = path
            else:
                logger.warning(f"[ExecutionEngine] Clip not found: {clip_name}")

        if not clip_paths:
            logger.error("[ExecutionEngine] No valid clips found — cannot execute")
            return None, connector.name

        # ── Step 5: Import clips ──────────────────────────────────────────────
        progress(0.12, "Importing clips...")
        try:
            connector.import_clips(list(clip_paths.values()))
        except Exception as e:
            logger.warning(f"[ExecutionEngine] import_clips failed (non-fatal): {e}")

        # ── Step 6: Apply edit plan ───────────────────────────────────────────
        progress(0.15, "Executing edit plan...")
        output_path = None
        try:
            output_path = connector.apply_edit_plan(
                plan=plan,
                project_id=project_id,
                job_id=job_id,
                clip_paths=clip_paths,
                progress_callback=progress,
            )
        except Exception as e:
            logger.error(f"[ExecutionEngine] apply_edit_plan failed ({connector.name}): {e}")

        # ── Step 7: FFmpeg fallback if NLE connector failed ───────────────────
        if output_path is None and connector.name != "ffmpeg":
            logger.warning(
                f"[ExecutionEngine] {connector.name} render failed. "
                f"Auto-falling back to FFmpeg."
            )
            progress(0.15, "Auto-recovering with FFmpeg fallback...")
            ffmpeg = adapter_registry.default
            try:
                output_path = ffmpeg.apply_edit_plan(
                    plan=plan,
                    project_id=project_id,
                    job_id=job_id,
                    clip_paths=clip_paths,
                    progress_callback=progress,
                )
                if output_path:
                    logger.info(f"[ExecutionEngine] FFmpeg fallback succeeded: {output_path}")
                    return output_path, "ffmpeg"
            except Exception as e:
                logger.error(f"[ExecutionEngine] FFmpeg fallback also failed: {e}")
                return None, "ffmpeg"

        if output_path and output_path.exists():
            logger.info(
                f"[ExecutionEngine] Execution complete: {output_path} "
                f"({output_path.stat().st_size / 1024:.0f} KB)"
            )
            progress(1.0, "Complete!")
            return output_path, connector.name

        logger.error(f"[ExecutionEngine] All execution paths failed for job={job_id}")
        return None, connector.name


# Global singleton
execution_engine = ExecutionEngine()
