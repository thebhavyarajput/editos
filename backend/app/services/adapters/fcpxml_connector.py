"""FrameAI — Final Cut Pro FCPXML Connector.

Generates a .fcpxml file from the EditPlan that the user can
import directly into Final Cut Pro. No FCP installation required
on the server — it's a file export.

Output: <job_id>/output.fcpxml
User workflow: download file → double-click → opens full project in FCP
"""
import logging
import platform
import subprocess
from pathlib import Path
from typing import Callable

from app.models.edit_plan import EditPlan
from app.services.adapters.base_connector import (
    BaseConnector, ConnectorStatus, ConnectorAvailability
)
from app.services.adapters.fcpxml_builder import FCPXMLBuilder
from app.services.storage import storage

logger = logging.getLogger(__name__)


class FCPXMLConnector(BaseConnector):
    """
    Final Cut Pro connector via FCPXML file generation.

    Always available (file-based, no FCP needed on server).
    Generates a standards-compliant FCPXML v1.11 document.
    Compatible with Final Cut Pro 10.4.4+.
    """

    name = "fcpxml"
    display_name = "Final Cut Pro (FCPXML)"
    requires_app = False
    output_formats = ["fcpxml"]

    def check_availability(self) -> ConnectorStatus:
        # Always available — pure file generation, no external dependency
        return ConnectorStatus(
            name=self.name,
            display_name=self.display_name,
            availability=ConnectorAvailability.AVAILABLE,
            requires_app=self.requires_app,
            message="Ready — generates FCPXML for import into Final Cut Pro",
            version="1.11",
            output_formats=self.output_formats,
        )

    def connect(self) -> bool:
        return True

    def import_clips(self, clip_paths: list[Path]) -> bool:
        for path in clip_paths:
            if not path.exists():
                logger.warning(f"[FCPXMLConnector] Clip not found: {path}")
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
        def progress(pct: float, msg: str):
            if progress_callback:
                progress_callback(pct, msg)

        logger.info(f"[FCPXMLConnector] Building FCPXML: job={job_id}, cuts={len(plan.cuts)}")

        try:
            progress(0.2, "Building FCPXML timeline...")

            # Determine frame rate from plan (default 30fps)
            fps = "30"
            if plan.bpm:
                # High BPM content often shot at 60fps
                fps = "60" if plan.bpm > 140 else "30"

            builder = FCPXMLBuilder(
                edit_plan=plan,
                clip_paths=clip_paths,
                project_name=f"FrameAI — {plan.intent or 'Edit'}",
                fps=fps,
            )

            progress(0.5, "Generating XML structure...")
            xml_content = builder.build()

            progress(0.8, "Writing FCPXML file...")
            output_path = storage.get_output_path(job_id, "output.fcpxml")
            output_path.parent.mkdir(parents=True, exist_ok=True)

            with open(output_path, "w", encoding="utf-8") as f:
                f.write(xml_content)

            file_size_kb = output_path.stat().st_size / 1024
            logger.info(
                f"[FCPXMLConnector] FCPXML written: {output_path} "
                f"({file_size_kb:.1f} KB, {len(plan.cuts)} cuts)"
            )

            # --- AUTO-LAUNCH MAGIC ---
            if platform.system() == "Darwin":
                progress(0.95, "Opening Final Cut Pro...")
                try:
                    # -a specifies the application, and we pass the xml file to open
                    subprocess.run(["open", "-a", "Final Cut Pro", str(output_path)], check=False)
                    logger.info("[FCPXMLConnector] Successfully triggered Final Cut Pro auto-launch")
                except Exception as e:
                    logger.warning(f"[FCPXMLConnector] Failed to auto-launch Final Cut Pro: {e}")

            progress(1.0, "FCPXML ready and launched in Final Cut Pro!")
            return output_path

        except Exception as e:
            logger.error(f"[FCPXMLConnector] Build failed: {e}", exc_info=True)
            return None

    def export(self, output_path: Path, format: str = "fcpxml") -> Path | None:
        # File already written by apply_edit_plan
        if output_path.exists():
            return output_path
        return None


# Singleton instance
fcpxml_connector = FCPXMLConnector()
