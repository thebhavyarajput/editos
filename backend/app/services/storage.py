"""FrameAI — File storage abstraction."""
import uuid
import shutil
import aiofiles
from pathlib import Path
from app.config import settings


class StorageService:
    """Local filesystem storage. Interface designed for easy S3 swap in Phase 4."""

    def __init__(self):
        self.upload_dir = Path(settings.UPLOAD_DIR)
        self.output_dir = Path(settings.OUTPUT_DIR)
        self.upload_dir.mkdir(parents=True, exist_ok=True)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def get_project_dir(self, project_id: str) -> Path:
        """Get or create project directory."""
        project_dir = self.upload_dir / project_id
        project_dir.mkdir(parents=True, exist_ok=True)
        return project_dir

    def get_clips_dir(self, project_id: str) -> Path:
        """Get or create clips directory for a project."""
        clips_dir = self.get_project_dir(project_id) / "clips"
        clips_dir.mkdir(parents=True, exist_ok=True)
        return clips_dir

    def get_reference_dir(self, project_id: str) -> Path:
        """Get or create reference directory for a project."""
        ref_dir = self.get_project_dir(project_id) / "reference"
        ref_dir.mkdir(parents=True, exist_ok=True)
        return ref_dir

    def get_analysis_dir(self, project_id: str) -> Path:
        """Get or create analysis output directory."""
        analysis_dir = self.get_project_dir(project_id) / "analysis"
        analysis_dir.mkdir(parents=True, exist_ok=True)
        return analysis_dir

    def get_output_dir(self, job_id: str) -> Path:
        """Get or create output directory for a render job."""
        output_dir = self.output_dir / job_id
        output_dir.mkdir(parents=True, exist_ok=True)
        return output_dir

    async def save_upload(self, project_id: str, filename: str, content: bytes, 
                          is_reference: bool = False) -> Path:
        """Save an uploaded file."""
        if is_reference:
            target_dir = self.get_reference_dir(project_id)
        else:
            target_dir = self.get_clips_dir(project_id)
        
        file_path = target_dir / filename
        async with aiofiles.open(file_path, 'wb') as f:
            await f.write(content)
        return file_path

    def get_clip_path(self, project_id: str, filename: str) -> Path:
        """Get path to an uploaded clip."""
        return self.get_clips_dir(project_id) / filename

    def get_reference_path(self, project_id: str) -> Path | None:
        """Get path to the reference video."""
        ref_dir = self.get_reference_dir(project_id)
        if ref_dir.exists():
            files = list(ref_dir.iterdir())
            return files[0] if files else None
        return None

    def get_all_clip_paths(self, project_id: str) -> list[Path]:
        """Get paths to all clips in a project."""
        clips_dir = self.get_clips_dir(project_id)
        if clips_dir.exists():
            return [f for f in clips_dir.iterdir() if f.is_file()]
        return []

    def get_output_path(self, job_id: str, filename: str = "output.mp4") -> Path:
        """Get path for rendered output."""
        return self.get_output_dir(job_id) / filename

    def cleanup_project(self, project_id: str):
        """Remove all files for a project."""
        project_dir = self.get_project_dir(project_id)
        if project_dir.exists():
            shutil.rmtree(project_dir)

    def cleanup_output(self, job_id: str):
        """Remove rendered output files."""
        output_dir = self.get_output_dir(job_id)
        if output_dir.exists():
            shutil.rmtree(output_dir)

    @staticmethod
    def generate_id() -> str:
        """Generate a unique ID."""
        return str(uuid.uuid4())[:8]


# Singleton instance
storage = StorageService()
