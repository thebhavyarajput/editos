"""FrameAI — BaseConnector abstract interface.

Every NLE connector (FFmpeg, FCPXML, Premiere, DaVinci) implements this ABC.
The brain never knows which connector is running below it.
New software support = one new class that implements these 5 methods.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Callable
from app.models.edit_plan import EditPlan


class ConnectorAvailability(str, Enum):
    AVAILABLE = "available"        # Ready to use
    UNAVAILABLE = "unavailable"    # App not installed / not running
    NOT_CHECKED = "not_checked"    # Haven't probed yet
    ERROR = "error"                # Probe failed with exception


@dataclass
class ConnectorStatus:
    """Runtime status of a connector."""
    name: str
    display_name: str
    availability: ConnectorAvailability
    requires_app: bool
    message: str = ""
    version: str | None = None
    output_formats: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "display_name": self.display_name,
            "available": self.availability == ConnectorAvailability.AVAILABLE,
            "availability": self.availability.value,
            "requires_app": self.requires_app,
            "message": self.message,
            "version": self.version,
            "output_formats": self.output_formats,
        }


class BaseConnector(ABC):
    """
    Abstract base class for all NLE connectors.

    The open-claw architecture: the brain speaks one language (EditPlan JSON).
    Each connector finger translates that into the native language of its software.

    Implementing a new connector:
        1. Subclass BaseConnector
        2. Set class attributes: name, display_name, requires_app, output_formats
        3. Implement all abstract methods
        4. Register: adapter_registry.register(YourConnector())
    """

    # ── Override these in subclasses ─────────────────────────────────────────
    name: str = "base"                     # Machine-readable ID
    display_name: str = "Base Connector"  # Human-readable name
    requires_app: bool = False             # Does it need a running NLE?
    output_formats: list[str] = []         # e.g. ["mp4", "mov"]

    # ── Abstract interface ────────────────────────────────────────────────────

    @abstractmethod
    def check_availability(self) -> ConnectorStatus:
        """
        Probe the environment to determine if this connector can run.
        Should NOT raise — return ConnectorStatus with ERROR availability instead.
        Fast: called at startup and on-demand. Should complete in <2 seconds.
        """
        ...

    @abstractmethod
    def connect(self) -> bool:
        """
        Establish connection to the target software (if requires_app=True).
        For file-based connectors (FCPXML, FFmpeg), this is a no-op returning True.
        Returns True on success, False on failure.
        """
        ...

    @abstractmethod
    def import_clips(self, clip_paths: list[Path]) -> bool:
        """
        Import source clips into the target software.
        For file-based connectors, verify the files exist and are readable.
        Returns True on success.
        """
        ...

    @abstractmethod
    def apply_edit_plan(
        self,
        plan: EditPlan,
        project_id: str,
        job_id: str,
        clip_paths: dict[str, Path],
        progress_callback: Callable[[float, str], None] | None = None,
    ) -> Path | None:
        """
        Execute the edit plan on the target software.
        
        Args:
            plan: The AI-generated edit plan
            project_id: Source project containing raw clips
            job_id: Unique ID for this render job
            clip_paths: Mapping of clip filename → absolute path
            progress_callback: (progress 0.0–1.0, message) called during execution
        
        Returns:
            Path to the output file (mp4, fcpxml, etc.) or None on failure.
        """
        ...

    @abstractmethod
    def export(self, output_path: Path, format: str = "mp4") -> Path | None:
        """
        Trigger export from the target software.
        For file-based connectors (FCPXML), the file is already at output_path.
        For NLE connectors, initiates export and waits for completion.
        Returns path to exported file, or None on failure.
        """
        ...

    # ── Shared utilities ──────────────────────────────────────────────────────

    def get_status(self) -> ConnectorStatus:
        """Convenience method — calls check_availability() safely."""
        try:
            return self.check_availability()
        except Exception as e:
            return ConnectorStatus(
                name=self.name,
                display_name=self.display_name,
                availability=ConnectorAvailability.ERROR,
                requires_app=self.requires_app,
                message=f"Status check error: {e}",
                output_formats=self.output_formats,
            )

    def __repr__(self) -> str:
        return f"<{self.__class__.__name__} name={self.name!r}>"
