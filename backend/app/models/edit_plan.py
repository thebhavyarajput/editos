"""FrameAI — EditPlan data models."""
from pydantic import BaseModel, Field


class Cut(BaseModel):
    """A single cut/clip segment in the edit plan."""
    clip: str = Field(..., description="Source clip filename")
    in_point: float = Field(..., alias="in", description="Start time in seconds")
    out_point: float = Field(..., alias="out", description="End time in seconds")
    transition: str = Field(default="cut", description="Transition type")
    transition_out: str = Field(default="cut", description="Outgoing transition type")
    effect: str | None = Field(default=None, description="Visual effect to apply")
    beat_sync: bool = Field(default=False, description="Whether this cut is beat-synced")
    beat_index: int | None = Field(default=None, description="Beat index this cut syncs to")

    model_config = {"populate_by_name": True}


class Caption(BaseModel):
    """A caption/text overlay."""
    text: str
    start: float = Field(..., description="Start time in seconds")
    end: float = Field(..., description="End time in seconds")
    style: str = Field(default="bold_white_center", description="Caption style preset")
    animation: str | None = Field(default=None, description="Animation type (e.g. fade_word_by_word)")


class SoundEffect(BaseModel):
    """A sound effect at a specific timestamp."""
    type: str = Field(..., description="Sound effect type (whoosh, impact, etc.)")
    at: float = Field(..., description="Timestamp in seconds")


class MusicConfig(BaseModel):
    """Music configuration for the edit."""
    source: str = Field(default="auto", description="Music source (auto, upload, none)")
    bpm_target: int | None = Field(default=None, description="Target BPM")
    mood: str = Field(default="cinematic", description="Music mood descriptor")


class EditPlan(BaseModel):
    """Complete AI-generated edit plan — the universal language between brain and claw."""
    intent: str = Field(default="general", description="Classified edit type (commercial, montage, reel, etc.)")
    total_duration: float = Field(..., description="Target total duration in seconds")
    aspect_ratio: str = Field(default="16:9", description="Output aspect ratio")
    style_summary: str = Field(default="", description="AI description of the edit style")
    color_grade: str = Field(default="neutral", description="Color grade preset name")
    bpm: int | None = Field(default=None, description="Beats per minute for music sync")
    energy_arc: list[str] = Field(
        default_factory=lambda: ["hook", "build", "climax", "outro"],
        description="Energy arc phases"
    )
    cuts: list[Cut] = Field(default_factory=list, description="Ordered list of cuts")
    beat_sync_points: list[float] = Field(default_factory=list, description="Beat timestamps")
    captions: list[Caption] = Field(default_factory=list, description="Caption overlays")
    sound_effects: list[SoundEffect] = Field(default_factory=list, description="Sound effects")
    music: MusicConfig | None = Field(default=None, description="Music configuration")
    music_track: str | None = Field(default=None, description="Music track identifier")
    ai_explanation: str = Field(default="", description="AI explanation of edit decisions")

    def get_total_cut_duration(self) -> float:
        """Calculate actual total duration from cuts."""
        return sum(c.out_point - c.in_point for c in self.cuts)

    def validate_clips(self, available_clips: list[str]) -> list[str]:
        """Validate all referenced clips exist. Returns list of missing clips."""
        return [c.clip for c in self.cuts if c.clip not in available_clips]
