"""FrameAI — Reference video style analysis pipeline."""
import subprocess
import base64
import json
import logging
import tempfile
from pathlib import Path
from app.models.schemas import StyleProfile
from app.services.analysis.scene_detect import scene_detector
from app.services.analysis.audio_analyzer import audio_analyzer
from app.config import settings

logger = logging.getLogger(__name__)


class ReferenceAnalyzer:
    """Full reference video analysis: GPT-4o Vision + PySceneDetect + Librosa."""

    def __init__(self):
        self._client = None

    @property
    def client(self):
        if self._client is None:
            try:
                from openai import OpenAI
                self._client = OpenAI(api_key=settings.OPENAI_API_KEY)
            except Exception as e:
                logger.error(f"Failed to init OpenAI client: {e}")
        return self._client

    def extract_frames(self, video_path: str, count: int = 10) -> list[str]:
        """Extract evenly-spaced frames as base64 JPEG strings."""
        duration = scene_detector.get_video_duration(video_path)
        if duration <= 0:
            return []

        frames = []
        with tempfile.TemporaryDirectory() as tmpdir:
            for i in range(count):
                ts = (duration / (count + 1)) * (i + 1)
                out = Path(tmpdir) / f"frame_{i:03d}.jpg"
                cmd = [settings.FFMPEG_PATH, "-y", "-ss", str(round(ts, 2)),
                       "-i", video_path, "-vframes", "1", "-q:v", "2",
                       "-vf", "scale=512:-1", str(out)]
                try:
                    subprocess.run(cmd, capture_output=True, timeout=15)
                    if out.exists():
                        with open(out, "rb") as f:
                            frames.append(base64.b64encode(f.read()).decode("utf-8"))
                except Exception as e:
                    logger.warning(f"Frame extraction failed at {ts}s: {e}")
        return frames

    def analyze_with_vision(self, frames: list[str]) -> dict:
        """Send frames to GPT-4o Vision for style analysis."""
        if not frames or not settings.OPENAI_API_KEY:
            return self._default_vision()

        try:
            content = [{"type": "text", "text": (
                "Analyze these evenly-spaced video frames. Return ONLY valid JSON:\n"
                '{"color_temperature":"warm|cool|neutral","saturation":"high|normal|low",'
                '"motion_energy":"slow|medium|fast|aggressive",'
                '"dominant_transitions":["cut","fade",...],'
                '"caption_style":"description or none","mood":"brief mood",'
                '"energy_arc":"slow_build|constant_high|hook_then_settle",'
                '"editing_structure":"hook_build_climax_outro|linear|montage|narrative"}'
            )}]
            for fb in frames:
                content.append({"type": "image_url", "image_url": {
                    "url": f"data:image/jpeg;base64,{fb}", "detail": "low"}})

            resp = self.client.chat.completions.create(
                model=settings.VISION_MODEL,
                messages=[{"role": "user", "content": content}],
                max_tokens=600, temperature=0.3)
            
            text = resp.choices[0].message.content.strip()
            if text.startswith("```"):
                text = text.split("```")[1]
                if text.startswith("json"):
                    text = text[4:]
            return json.loads(text)
        except Exception as e:
            logger.error(f"Vision analysis failed: {e}")
            return self._default_vision()

    def _default_vision(self) -> dict:
        return {"color_temperature": "neutral", "saturation": "normal",
                "motion_energy": "medium", "dominant_transitions": ["cut"],
                "caption_style": "none", "mood": "neutral",
                "energy_arc": "flat", "editing_structure": "linear"}

    def analyze(self, video_path: str | Path) -> StyleProfile:
        """Run the complete reference analysis pipeline."""
        video_path = str(video_path)
        logger.info(f"Reference analysis: {video_path}")

        scenes = scene_detector.detect_scenes(video_path)
        avg_shot = scene_detector.get_avg_shot_length(scenes)
        audio = audio_analyzer.analyze_video_audio(video_path)
        frames = self.extract_frames(video_path, settings.REFERENCE_FRAME_COUNT)
        vision = self.analyze_with_vision(frames)

        return StyleProfile(
            avg_cut_duration=avg_shot, scene_count=len(scenes), scenes=scenes,
            color_temperature=vision.get("color_temperature", "neutral"),
            saturation=vision.get("saturation", "normal"),
            motion_energy=vision.get("motion_energy", "medium"),
            dominant_transitions=vision.get("dominant_transitions", ["cut"]),
            caption_style=vision.get("caption_style", "none"),
            mood=vision.get("mood", "neutral"),
            energy_arc=vision.get("energy_arc", "flat"),
            editing_structure=vision.get("editing_structure", "linear"),
            audio=audio, vision_analysis=vision)


reference_analyzer = ReferenceAnalyzer()
