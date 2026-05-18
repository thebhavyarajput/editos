"""FrameAI — API request/response schemas."""
from pydantic import BaseModel
from enum import Enum


# ─── Enums ───────────────────────────────────────────────

class AspectRatio(str, Enum):
    YOUTUBE = "16:9"
    TIKTOK = "9:16"
    INSTAGRAM = "1:1"
    FEED = "4:5"


class JobStatus(str, Enum):
    PENDING = "pending"
    UPLOADING = "uploading"
    ANALYZING = "analyzing"
    PLANNING = "planning"
    RENDERING = "rendering"
    COMPLETE = "complete"
    ERROR = "error"


class StylePreset(str, Enum):
    CINEMATIC = "cinematic"
    FAST_MONTAGE = "fast_montage"
    LUXURY_AD = "luxury_ad"
    VIRAL_REEL = "viral_reel"
    EMOTIONAL = "emotional"
    PRODUCT_AD = "product_ad"


# ─── Upload Schemas ──────────────────────────────────────

class ClipInfo(BaseModel):
    id: str
    filename: str
    status: str = "uploaded"
    duration: float | None = None
    resolution: str | None = None


class UploadResponse(BaseModel):
    project_id: str
    clips: list[ClipInfo] = []
    reference: ClipInfo | None = None
    message: str = "Upload successful"


# ─── Analysis Schemas ────────────────────────────────────

class SceneCut(BaseModel):
    start: float
    end: float
    duration: float


class AudioProfile(BaseModel):
    bpm: float | None = None
    beat_timestamps: list[float] = []
    energy_curve: list[float] = []
    has_audio: bool = False
    has_dialogue: bool = False
    duration: float = 0.0


class VisualProfile(BaseModel):
    motion_score: float = 0.0
    face_count: int = 0
    peak_motion_timestamps: list[float] = []
    peak_brightness_timestamps: list[float] = []
    is_shaky: bool = False
    avg_brightness: float = 0.0


class TranscriptionWord(BaseModel):
    word: str
    start: float
    end: float


class Transcription(BaseModel):
    text: str = ""
    words: list[TranscriptionWord] = []
    language: str = "en"


class StyleProfile(BaseModel):
    """Reference video style analysis result."""
    avg_cut_duration: float = 0.0
    scene_count: int = 0
    scenes: list[SceneCut] = []
    color_temperature: str = "neutral"
    saturation: str = "normal"
    motion_energy: str = "medium"
    dominant_transitions: list[str] = []
    caption_style: str = "none"
    mood: str = "neutral"
    energy_arc: str = "flat"
    editing_structure: str = "linear"
    audio: AudioProfile = AudioProfile()
    vision_analysis: dict = {}


class ClipMetadata(BaseModel):
    """Per-clip analysis result."""
    clip_id: str
    filename: str
    duration: float = 0.0
    resolution: str = ""
    scenes: list[SceneCut] = []
    audio: AudioProfile = AudioProfile()
    visual: VisualProfile = VisualProfile()
    transcription: Transcription = Transcription()


# ─── Project Schemas ─────────────────────────────────────

class TargetSoftware(str, Enum):
    FFMPEG = "ffmpeg"
    FCPXML = "fcpxml"
    PREMIERE = "premiere"
    DAVINCI = "davinci"


class GenerateRequest(BaseModel):
    project_id: str
    prompt: str
    aspect_ratio: AspectRatio = AspectRatio.YOUTUBE
    style_preset: StylePreset | None = None
    target_software: TargetSoftware = TargetSoftware.FFMPEG



class JobStatusResponse(BaseModel):
    job_id: str
    status: JobStatus
    progress: float = 0.0
    message: str = ""
    edit_plan: dict | None = None
    ai_explanation: str = ""
    output_url: str | None = None
    error: str | None = None


class ProjectStatusResponse(BaseModel):
    project_id: str
    clips: list[ClipInfo] = []
    reference: ClipInfo | None = None
    reference_analyzed: bool = False
    clips_analyzed: bool = False
    style_profile: StyleProfile | None = None
    clip_metadata: list[ClipMetadata] = []


# ─── WebSocket Messages ──────────────────────────────────

class RenderProgressMessage(BaseModel):
    job_id: str
    status: JobStatus
    progress: float
    step: str = ""
    message: str = ""
