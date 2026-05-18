"""FrameAI — OpenAI Whisper transcription wrapper."""
import logging
from pathlib import Path
from app.models.schemas import Transcription, TranscriptionWord
from app.config import settings

logger = logging.getLogger(__name__)


class Transcriber:
    """Transcribe audio/video files using OpenAI Whisper API."""

    def __init__(self):
        self._client = None

    @property
    def client(self):
        """Lazy-initialize OpenAI client."""
        if self._client is None:
            try:
                from openai import OpenAI
                self._client = OpenAI(api_key=settings.OPENAI_API_KEY)
            except Exception as e:
                logger.error(f"Failed to initialize OpenAI client: {e}")
        return self._client

    def transcribe(self, audio_path: str | Path) -> Transcription:
        """
        Transcribe audio file using OpenAI Whisper.
        Returns Transcription with text and word-level timestamps.
        """
        audio_path = Path(audio_path)
        logger.info(f"Transcribing: {audio_path}")

        if not audio_path.exists():
            logger.error(f"Audio file not found: {audio_path}")
            return Transcription()

        if not settings.OPENAI_API_KEY:
            logger.warning("OpenAI API key not set, skipping transcription")
            return Transcription()

        try:
            with open(audio_path, "rb") as f:
                response = self.client.audio.transcriptions.create(
                    model=settings.WHISPER_MODEL,
                    file=f,
                    response_format="verbose_json",
                    timestamp_granularities=["word"]
                )

            # Extract word-level timestamps
            words = []
            if hasattr(response, 'words') and response.words:
                for w in response.words:
                    words.append(TranscriptionWord(
                        word=w.word if hasattr(w, 'word') else str(w.get('word', '')),
                        start=float(w.start if hasattr(w, 'start') else w.get('start', 0)),
                        end=float(w.end if hasattr(w, 'end') else w.get('end', 0))
                    ))

            text = response.text if hasattr(response, 'text') else ""
            language = response.language if hasattr(response, 'language') else "en"

            return Transcription(
                text=text,
                words=words,
                language=language
            )

        except Exception as e:
            logger.error(f"Transcription failed: {e}")
            return Transcription()

    def transcribe_video(self, video_path: str | Path) -> Transcription:
        """Extract audio from video and transcribe it."""
        from app.services.analysis.audio_analyzer import audio_analyzer

        audio_path = audio_analyzer.extract_audio(video_path)
        if not audio_path:
            return Transcription()

        result = self.transcribe(audio_path)

        # Clean up temporary wav file
        try:
            Path(audio_path).unlink(missing_ok=True)
        except Exception:
            pass

        return result


transcriber = Transcriber()
