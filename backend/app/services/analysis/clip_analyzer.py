"""FrameAI — Per-clip metadata extraction pipeline."""
import logging
from pathlib import Path
from app.models.schemas import ClipMetadata
from app.services.analysis.scene_detect import scene_detector
from app.services.analysis.audio_analyzer import audio_analyzer
from app.services.analysis.vision_analyzer import vision_analyzer
from app.services.analysis.transcriber import transcriber

logger = logging.getLogger(__name__)


class ClipAnalyzer:
    """Analyze individual raw clips for metadata extraction."""

    def analyze(self, clip_id: str, video_path: str | Path) -> ClipMetadata:
        """Run full analysis pipeline on a single clip."""
        video_path = str(video_path)
        filename = Path(video_path).name
        logger.info(f"Analyzing clip: {filename}")

        duration = scene_detector.get_video_duration(video_path)
        resolution = scene_detector.get_video_resolution(video_path)
        scenes = scene_detector.detect_scenes(video_path)
        audio = audio_analyzer.analyze_video_audio(video_path)
        visual = vision_analyzer.analyze_visual(video_path)
        transcription = transcriber.transcribe_video(video_path)

        metadata = ClipMetadata(
            clip_id=clip_id,
            filename=filename,
            duration=round(duration, 3),
            resolution=resolution,
            scenes=scenes,
            audio=audio,
            visual=visual,
            transcription=transcription
        )

        logger.info(f"Clip analysis complete: {filename} "
                     f"({duration:.1f}s, {len(scenes)} scenes, "
                     f"motion={visual.motion_score:.2f})")
        return metadata


clip_analyzer = ClipAnalyzer()
