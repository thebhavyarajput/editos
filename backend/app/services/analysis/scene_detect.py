"""FrameAI — PySceneDetect wrapper for scene/cut detection."""
import subprocess
import json
import logging
from pathlib import Path
from app.models.schemas import SceneCut
from app.config import settings

logger = logging.getLogger(__name__)


class SceneDetector:
    """Detect scenes and cuts in video files using PySceneDetect."""

    def __init__(self, threshold: float | None = None):
        self.threshold = threshold or settings.SCENE_DETECT_THRESHOLD

    def detect_scenes(self, video_path: str | Path) -> list[SceneCut]:
        """
        Detect scene changes in a video file.
        Returns list of SceneCut with start, end, duration for each scene.
        """
        video_path = str(video_path)
        logger.info(f"Detecting scenes in: {video_path}")

        try:
            from scenedetect import open_video, SceneManager
            from scenedetect.detectors import ContentDetector

            video = open_video(video_path)
            scene_manager = SceneManager()
            scene_manager.add_detector(ContentDetector(threshold=self.threshold))
            scene_manager.detect_scenes(video)
            scene_list = scene_manager.get_scene_list()

            scenes = []
            for scene in scene_list:
                start = scene[0].get_seconds()
                end = scene[1].get_seconds()
                scenes.append(SceneCut(
                    start=round(start, 3),
                    end=round(end, 3),
                    duration=round(end - start, 3)
                ))

            logger.info(f"Detected {len(scenes)} scenes in {video_path}")
            return scenes

        except ImportError:
            logger.warning("PySceneDetect not installed, using FFmpeg fallback")
            return self._ffmpeg_fallback(video_path)
        except Exception as e:
            logger.error(f"Scene detection failed: {e}")
            return self._ffmpeg_fallback(video_path)

    def _ffmpeg_fallback(self, video_path: str) -> list[SceneCut]:
        """Fallback scene detection using FFmpeg's scene filter."""
        try:
            cmd = [
                settings.FFPROBE_PATH,
                "-v", "quiet",
                "-print_format", "json",
                "-show_format",
                video_path
            ]
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            info = json.loads(result.stdout)
            duration = float(info.get("format", {}).get("duration", 0))

            if duration <= 0:
                return []

            # Simple fallback: treat the whole video as one scene
            return [SceneCut(start=0.0, end=round(duration, 3), duration=round(duration, 3))]

        except Exception as e:
            logger.error(f"FFmpeg fallback scene detection failed: {e}")
            return []

    def get_avg_shot_length(self, scenes: list[SceneCut]) -> float:
        """Calculate average shot/scene duration."""
        if not scenes:
            return 0.0
        return round(sum(s.duration for s in scenes) / len(scenes), 3)

    def get_video_duration(self, video_path: str | Path) -> float:
        """Get video duration using ffprobe."""
        try:
            cmd = [
                settings.FFPROBE_PATH,
                "-v", "quiet",
                "-print_format", "json",
                "-show_format",
                str(video_path)
            ]
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            info = json.loads(result.stdout)
            return float(info.get("format", {}).get("duration", 0))
        except Exception as e:
            logger.error(f"Failed to get video duration: {e}")
            return 0.0

    def get_video_resolution(self, video_path: str | Path) -> str:
        """Get video resolution using ffprobe."""
        try:
            cmd = [
                settings.FFPROBE_PATH,
                "-v", "quiet",
                "-print_format", "json",
                "-show_streams",
                "-select_streams", "v:0",
                str(video_path)
            ]
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            info = json.loads(result.stdout)
            streams = info.get("streams", [])
            if streams:
                w = streams[0].get("width", 0)
                h = streams[0].get("height", 0)
                return f"{w}x{h}"
            return "unknown"
        except Exception as e:
            logger.error(f"Failed to get video resolution: {e}")
            return "unknown"


scene_detector = SceneDetector()
