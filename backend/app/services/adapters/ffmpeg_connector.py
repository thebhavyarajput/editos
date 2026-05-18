"""FrameAI — FFmpeg Connector.

Wraps the existing FFmpeg render engine as a BaseConnector.
This is the universal fallback — always available, no external software needed.
Every other connector falls back to this on failure.
"""
import logging
import shutil
import subprocess
from pathlib import Path
from typing import Callable

from app.models.edit_plan import EditPlan
from app.services.adapters.base_connector import (
    BaseConnector, ConnectorStatus, ConnectorAvailability
)
from app.services.render.ffmpeg_engine import ffmpeg_engine
from app.config import settings

logger = logging.getLogger(__name__)


class FFmpegConnector(BaseConnector):
    """
    FFmpeg standalone connector — the default claw finger.

    No NLE required. Runs entirely on the server.
    Handles: trim, concat, transitions (xfade), effects (zoompan, tblend),
    color grades (eq, colorbalance), caption overlay (drawtext), multi-format.
    """

    name = "ffmpeg"
    display_name = "FFmpeg (Standalone)"
    requires_app = False
    output_formats = ["mp4", "mov", "webm"]

    def check_availability(self) -> ConnectorStatus:
        ffmpeg_path = shutil.which(settings.FFMPEG_PATH) or shutil.which("ffmpeg")
        if not ffmpeg_path:
            return ConnectorStatus(
                name=self.name,
                display_name=self.display_name,
                availability=ConnectorAvailability.UNAVAILABLE,
                requires_app=self.requires_app,
                message="FFmpeg not found in PATH. Install via: brew install ffmpeg",
                output_formats=self.output_formats,
            )
        # Get version
        try:
            result = subprocess.run(
                [ffmpeg_path, "-version"],
                capture_output=True, text=True, timeout=5
            )
            version_line = result.stdout.split("\n")[0] if result.stdout else "unknown"
            version = version_line.split("version ")[-1].split(" ")[0] if "version" in version_line else None
        except Exception:
            version = None

        return ConnectorStatus(
            name=self.name,
            display_name=self.display_name,
            availability=ConnectorAvailability.AVAILABLE,
            requires_app=self.requires_app,
            message=f"Ready — FFmpeg {version or 'installed'}",
            version=version,
            output_formats=self.output_formats,
        )

    def connect(self) -> bool:
        # File-based — no connection needed
        return True

    def import_clips(self, clip_paths: list[Path]) -> bool:
        # Verify all files exist and are readable
        for path in clip_paths:
            if not path.exists():
                logger.warning(f"[FFmpegConnector] Clip not found: {path}")
                return False
        return True

    def apply_edit_plan(
        self,
        plan: EditPlan,
        project_id: str,
        job_id: str,
        clip_paths: dict[str, Path],
        progress_callback: Callable[[float, str], None] | None = None,
    ) -> Path | None:
        return ffmpeg_engine.render(
            edit_plan=plan,
            project_id=project_id,
            job_id=job_id,
            progress_callback=progress_callback,
        )

    def export(self, output_path: Path, format: str = "mp4") -> Path | None:
        # FFmpeg already outputs to the correct path during apply_edit_plan
        if output_path.exists():
            return output_path
        return None


# Singleton instance
ffmpeg_connector = FFmpegConnector()
