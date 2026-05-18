"""FrameAI — FFmpeg render engine."""
import subprocess
import logging
from pathlib import Path
from typing import Callable
from app.models.edit_plan import EditPlan
from app.services.render.filter_graph import filter_graph_builder
from app.services.render.effects import get_aspect_ratio_config
from app.services.storage import storage
from app.config import settings

logger = logging.getLogger(__name__)


class FFmpegEngine:
    """Execute FFmpeg pipelines from EditPlan."""

    def render(self, edit_plan: EditPlan, project_id: str, job_id: str,
               progress_callback: Callable | None = None) -> Path | None:
        """
        Render the full video from an edit plan.
        Returns path to rendered output file, or None on failure.
        """
        logger.info(f"Starting render: job={job_id}, cuts={len(edit_plan.cuts)}")

        if not edit_plan.cuts:
            logger.error("No cuts in edit plan")
            return None

        output_path = storage.get_output_path(job_id, "output.mp4")

        try:
            # Build input file list and stream index mapping
            clip_paths = {}
            input_args = []
            seen_files = {}
            stream_idx = 0

            for cut in edit_plan.cuts:
                clip_path = storage.get_clip_path(project_id, cut.clip)
                if not clip_path.exists():
                    logger.error(f"Clip not found: {cut.clip}")
                    continue

                file_key = str(clip_path)
                if file_key not in seen_files:
                    seen_files[file_key] = stream_idx
                    input_args.extend(["-i", str(clip_path)])
                    stream_idx += 1
                
                clip_paths[cut.clip] = seen_files[file_key]

            if not input_args:
                logger.error("No valid input clips found")
                return None

            if progress_callback:
                progress_callback(0.1, "Building filter graph...")

            # For simple cases (<=2 clips, no transitions), use simple concat
            if len(edit_plan.cuts) <= 2 and all(
                c.transition == "cut" for c in edit_plan.cuts):
                return self._render_simple(
                    edit_plan, project_id, job_id, output_path,
                    progress_callback)

            # Build complex filter graph
            filter_complex, final_v, final_a = \
                filter_graph_builder.build_concat_filter(edit_plan, clip_paths)

            if not filter_complex:
                logger.error("Failed to build filter graph")
                return None

            if progress_callback:
                progress_callback(0.3, "Rendering video...")

            # Build FFmpeg command
            cmd = [settings.FFMPEG_PATH, "-y"]
            cmd.extend(input_args)
            cmd.extend([
                "-filter_complex", filter_complex,
                "-map", final_v,
            ])
            
            if final_a:
                cmd.extend(["-map", final_a])
            
            cmd.extend([
                "-c:v", "libx264",
                "-preset", "medium",
                "-crf", "18",
                "-c:a", "aac",
                "-b:a", "192k",
                "-movflags", "+faststart",
                str(output_path)
            ])

            logger.info(f"FFmpeg cmd: {' '.join(cmd[:20])}...")
            
            result = subprocess.run(
                cmd, capture_output=True, text=True, timeout=600)

            if result.returncode != 0:
                logger.error(f"FFmpeg failed: {result.stderr[-500:]}")
                # Try simple fallback
                return self._render_simple(
                    edit_plan, project_id, job_id, output_path,
                    progress_callback)

            if progress_callback:
                progress_callback(1.0, "Render complete!")

            logger.info(f"Render complete: {output_path}")
            return output_path

        except subprocess.TimeoutExpired:
            logger.error("FFmpeg render timed out")
            return None
        except Exception as e:
            logger.error(f"Render failed: {e}")
            return None

    def _render_simple(self, edit_plan: EditPlan, project_id: str,
                       job_id: str, output_path: Path,
                       progress_callback: Callable | None = None) -> Path | None:
        """Simple render: trim + concat clips without complex filters."""
        logger.info("Using simple render pipeline")

        if progress_callback:
            progress_callback(0.2, "Trimming clips...")

        # Step 1: Trim each clip to its in/out points
        trimmed_files = []
        temp_dir = output_path.parent / "temp"
        temp_dir.mkdir(exist_ok=True)

        for i, cut in enumerate(edit_plan.cuts):
            clip_path = storage.get_clip_path(project_id, cut.clip)
            if not clip_path.exists():
                logger.warning(f"Clip not found, skipping: {cut.clip}")
                continue

            trimmed_path = temp_dir / f"trim_{i}.mp4"
            ar_config = get_aspect_ratio_config(edit_plan.aspect_ratio)

            # Try with audio first, fall back to adding silent audio
            cmd = [
                settings.FFMPEG_PATH, "-y",
                "-ss", str(cut.in_point),
                "-i", str(clip_path),
                "-t", str(cut.out_point - cut.in_point),
                "-vf", (f"scale={ar_config['width']}:{ar_config['height']}:"
                        f"force_original_aspect_ratio=decrease,"
                        f"pad={ar_config['width']}:{ar_config['height']}:"
                        f"(ow-iw)/2:(oh-ih)/2"),
                "-c:v", "libx264", "-preset", "fast", "-crf", "20",
                "-c:a", "aac", "-b:a", "128k",
                "-r", "30",
                str(trimmed_path)
            ]

            result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)

            # If failed (possibly no audio track), retry without audio then add silent
            if result.returncode != 0:
                logger.warning(f"Trim with audio failed for clip {i}, trying without audio: {result.stderr[-200:]}")
                cmd_no_audio = [
                    settings.FFMPEG_PATH, "-y",
                    "-ss", str(cut.in_point),
                    "-i", str(clip_path),
                    "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
                    "-t", str(cut.out_point - cut.in_point),
                    "-vf", (f"scale={ar_config['width']}:{ar_config['height']}:"
                            f"force_original_aspect_ratio=decrease,"
                            f"pad={ar_config['width']}:{ar_config['height']}:"
                            f"(ow-iw)/2:(oh-ih)/2"),
                    "-c:v", "libx264", "-preset", "fast", "-crf", "20",
                    "-c:a", "aac", "-b:a", "128k",
                    "-shortest",
                    "-r", "30",
                    str(trimmed_path)
                ]
                result = subprocess.run(cmd_no_audio, capture_output=True, text=True, timeout=120)

            if result.returncode == 0 and trimmed_path.exists():
                trimmed_files.append(trimmed_path)
                logger.info(f"Trimmed clip {i}: {cut.clip}")
            else:
                logger.error(f"Failed to trim clip {i}: {result.stderr[-300:]}")

            if progress_callback:
                progress_callback(
                    0.2 + 0.5 * (i + 1) / len(edit_plan.cuts),
                    f"Trimmed clip {i + 1}/{len(edit_plan.cuts)}")

        if not trimmed_files:
            logger.error("No clips were successfully trimmed")
            return None

        # If only one clip, just copy it as the output (skip concat)
        if len(trimmed_files) == 1:
            import shutil
            shutil.copy2(str(trimmed_files[0]), str(output_path))
            shutil.rmtree(temp_dir, ignore_errors=True)
            if progress_callback:
                progress_callback(1.0, "Render complete!")
            logger.info(f"Single clip output: {output_path}")
            return output_path

        # Step 2: Create concat file list with ABSOLUTE paths
        concat_list = temp_dir / "concat.txt"
        with open(concat_list, "w") as f:
            for tf in trimmed_files:
                abs_path = tf.resolve()
                f.write(f"file '{abs_path}'\n")

        if progress_callback:
            progress_callback(0.8, "Concatenating clips...")

        # Step 3: Concat
        cmd = [
            settings.FFMPEG_PATH, "-y",
            "-f", "concat", "-safe", "0",
            "-i", str(concat_list),
            "-c", "copy",
            "-movflags", "+faststart",
            str(output_path)
        ]

        result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)

        # Cleanup temp files
        import shutil
        shutil.rmtree(temp_dir, ignore_errors=True)

        if result.returncode != 0:
            logger.error(f"Concat failed: {result.stderr[-300:]}")
            return None

        if progress_callback:
            progress_callback(1.0, "Render complete!")

        return output_path


ffmpeg_engine = FFmpegEngine()
