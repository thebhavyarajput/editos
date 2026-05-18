"""FrameAI — Librosa audio analysis wrapper."""
import subprocess
import logging
import numpy as np
from pathlib import Path
from app.models.schemas import AudioProfile
from app.config import settings

logger = logging.getLogger(__name__)


class AudioAnalyzer:
    """Extract audio features using Librosa: BPM, beats, energy curve."""

    def extract_audio(self, video_path: str | Path, output_path: str | Path | None = None) -> str:
        """Extract audio track from video file using FFmpeg."""
        video_path = str(video_path)
        if output_path is None:
            output_path = str(Path(video_path).with_suffix('.wav'))
        else:
            output_path = str(output_path)

        cmd = [
            settings.FFMPEG_PATH,
            "-y", "-i", video_path,
            "-vn", "-acodec", "pcm_s16le",
            "-ar", "22050", "-ac", "1",
            output_path
        ]

        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
            if result.returncode != 0:
                logger.warning(f"Audio extraction failed: {result.stderr[:200]}")
                return ""
            return output_path
        except Exception as e:
            logger.error(f"Audio extraction error: {e}")
            return ""

    def analyze_audio(self, audio_path: str | Path) -> AudioProfile:
        """
        Analyze audio file and extract features.
        Returns AudioProfile with BPM, beat timestamps, energy curve.
        """
        audio_path = str(audio_path)
        logger.info(f"Analyzing audio: {audio_path}")

        try:
            import librosa

            # Load audio
            y, sr = librosa.load(audio_path, sr=22050, mono=True)
            duration = librosa.get_duration(y=y, sr=sr)

            if len(y) == 0 or duration < 0.5:
                return AudioProfile(has_audio=False, duration=duration)

            # Tempo and beat detection
            tempo, beat_frames = librosa.beat.beat_track(y=y, sr=sr)
            beat_times = librosa.frames_to_time(beat_frames, sr=sr).tolist()
            
            # Handle tempo being an array
            bpm = float(tempo) if np.isscalar(tempo) else float(tempo[0]) if len(tempo) > 0 else None

            # Energy curve (RMS energy, normalized)
            rms = librosa.feature.rms(y=y)[0]
            if len(rms) > 0:
                rms_normalized = (rms / rms.max()).tolist() if rms.max() > 0 else rms.tolist()
                # Downsample to ~50 points for reasonable size
                step = max(1, len(rms_normalized) // 50)
                energy_curve = [round(float(v), 4) for v in rms_normalized[::step]]
            else:
                energy_curve = []

            # Detect dialogue presence (spectral centroid > threshold suggests speech)
            spectral_centroid = librosa.feature.spectral_centroid(y=y, sr=sr)[0]
            avg_centroid = float(np.mean(spectral_centroid)) if len(spectral_centroid) > 0 else 0
            has_dialogue = 300 < avg_centroid < 3500  # Speech frequency range

            return AudioProfile(
                bpm=round(bpm, 1) if bpm else None,
                beat_timestamps=[round(t, 3) for t in beat_times],
                energy_curve=energy_curve,
                has_audio=True,
                has_dialogue=has_dialogue,
                duration=round(duration, 3)
            )

        except ImportError:
            logger.warning("Librosa not installed, returning empty audio profile")
            return AudioProfile(has_audio=False)
        except Exception as e:
            logger.error(f"Audio analysis failed: {e}")
            return AudioProfile(has_audio=False)

    def analyze_video_audio(self, video_path: str | Path) -> AudioProfile:
        """Extract and analyze audio from a video file in one step."""
        audio_path = self.extract_audio(video_path)
        if not audio_path:
            return AudioProfile(has_audio=False)
        
        profile = self.analyze_audio(audio_path)
        
        # Clean up temporary wav file
        try:
            Path(audio_path).unlink(missing_ok=True)
        except Exception:
            pass
        
        return profile


audio_analyzer = AudioAnalyzer()
