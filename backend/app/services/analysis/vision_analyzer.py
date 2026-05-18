"""FrameAI — OpenCV visual analysis wrapper."""
import logging
import numpy as np
from pathlib import Path
from app.models.schemas import VisualProfile

logger = logging.getLogger(__name__)


class VisionAnalyzer:
    """Analyze video frames using OpenCV: motion, faces, brightness."""

    def analyze_visual(self, video_path: str | Path) -> VisualProfile:
        """
        Analyze visual properties of a video file.
        Returns VisualProfile with motion score, face count, peak timestamps, etc.
        """
        video_path = str(video_path)
        logger.info(f"Analyzing visual properties: {video_path}")

        try:
            import cv2

            cap = cv2.VideoCapture(video_path)
            if not cap.isOpened():
                logger.error(f"Cannot open video: {video_path}")
                return VisualProfile()

            fps = cap.get(cv2.CAP_PROP_FPS) or 30.0

            # Sample frames (every 0.5 seconds to balance speed vs accuracy)
            sample_interval = max(1, int(fps * 0.5))
            
            motion_scores = []
            brightness_values = []
            face_timestamps = []
            prev_gray = None
            frame_diffs = []

            # Load face detection cascade
            face_cascade = None
            try:
                face_cascade = cv2.CascadeClassifier(
                    cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
                )
            except Exception:
                logger.warning("Face cascade not available")

            frame_idx = 0
            while True:
                ret, frame = cap.read()
                if not ret:
                    break

                if frame_idx % sample_interval == 0:
                    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                    timestamp = round(frame_idx / fps, 3)

                    # Brightness
                    brightness = float(np.mean(gray))
                    brightness_values.append((timestamp, brightness))

                    # Motion detection via optical flow
                    if prev_gray is not None:
                        flow = cv2.calcOpticalFlowFarneback(
                            prev_gray, gray, None,
                            pyr_scale=0.5, levels=3, winsize=15,
                            iterations=3, poly_n=5, poly_sigma=1.2, flags=0
                        )
                        magnitude = np.sqrt(flow[..., 0]**2 + flow[..., 1]**2)
                        motion_score = float(np.mean(magnitude))
                        motion_scores.append((timestamp, motion_score))

                        # Frame diff for stability detection
                        diff = cv2.absdiff(prev_gray, gray)
                        frame_diffs.append(float(np.std(diff)))

                    # Face detection
                    if face_cascade is not None:
                        faces = face_cascade.detectMultiScale(
                            gray, scaleFactor=1.3, minNeighbors=5, minSize=(30, 30)
                        )
                        if len(faces) > 0:
                            face_timestamps.append(timestamp)

                    prev_gray = gray

                frame_idx += 1

            cap.release()

            # Calculate aggregate metrics
            avg_motion = float(np.mean([m[1] for m in motion_scores])) if motion_scores else 0.0
            avg_brightness = float(np.mean([b[1] for b in brightness_values])) if brightness_values else 0.0

            # Peak motion timestamps (top 20%)
            if motion_scores:
                sorted_motion = sorted(motion_scores, key=lambda x: x[1], reverse=True)
                top_count = max(1, len(sorted_motion) // 5)
                peak_motion_ts = [round(m[0], 3) for m in sorted_motion[:top_count]]
            else:
                peak_motion_ts = []

            # Peak brightness timestamps (top 20%)
            if brightness_values:
                sorted_brightness = sorted(brightness_values, key=lambda x: x[1], reverse=True)
                top_count = max(1, len(sorted_brightness) // 5)
                peak_brightness_ts = [round(b[0], 3) for b in sorted_brightness[:top_count]]
            else:
                peak_brightness_ts = []

            # Stability detection (high std in frame diffs = shaky)
            is_shaky = False
            if frame_diffs:
                diff_std = float(np.std(frame_diffs))
                is_shaky = diff_std > 15.0  # Empirical threshold

            return VisualProfile(
                motion_score=round(avg_motion, 4),
                face_count=len(set(face_timestamps)),  # Unique timestamps with faces
                peak_motion_timestamps=peak_motion_ts[:10],
                peak_brightness_timestamps=peak_brightness_ts[:10],
                is_shaky=is_shaky,
                avg_brightness=round(avg_brightness, 2)
            )

        except ImportError:
            logger.warning("OpenCV not installed, returning empty visual profile")
            return VisualProfile()
        except Exception as e:
            logger.error(f"Visual analysis failed: {e}")
            return VisualProfile()


vision_analyzer = VisionAnalyzer()
