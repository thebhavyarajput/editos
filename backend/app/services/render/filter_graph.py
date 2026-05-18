"""FrameAI — FFmpeg filter graph builder."""
import logging
from app.models.edit_plan import EditPlan
from app.services.render.effects import (
    TRANSITIONS, get_effect_filter, get_color_grade_filter,
    get_aspect_ratio_config, get_caption_style
)

logger = logging.getLogger(__name__)


class FilterGraphBuilder:
    """Build FFmpeg filter_complex strings from an EditPlan."""

    def build_trim_filter(self, stream_idx: int, in_point: float,
                          out_point: float, effect: str | None = None) -> str:
        """Build trim + setpts filter for a single clip segment."""
        duration = out_point - in_point
        filters = [
            f"[{stream_idx}:v]trim=start={in_point}:end={out_point},"
            f"setpts=PTS-STARTPTS"
        ]

        # Apply per-clip effect
        eff = get_effect_filter(effect, duration)
        if eff:
            filters[0] += f",{eff}"

        return filters[0]

    def build_audio_trim(self, stream_idx: int, in_point: float,
                         out_point: float) -> str:
        """Build audio trim filter."""
        return (
            f"[{stream_idx}:a]atrim=start={in_point}:end={out_point},"
            f"asetpts=PTS-STARTPTS"
        )

    def build_concat_filter(self, edit_plan: EditPlan, clip_paths: dict[str, int]) -> tuple[str, str]:
        """
        Build complete filter_complex string for concatenating clips.
        Returns (filter_complex_string, output_label).
        """
        if not edit_plan.cuts:
            return "", ""

        filter_parts = []
        video_labels = []
        audio_labels = []

        for i, cut in enumerate(edit_plan.cuts):
            stream_idx = clip_paths.get(cut.clip, 0)
            v_label = f"v{i}"
            a_label = f"a{i}"

            # Video trim + effect
            v_filter = self.build_trim_filter(
                stream_idx, cut.in_point, cut.out_point, cut.effect)
            filter_parts.append(f"{v_filter}[{v_label}]")
            video_labels.append(f"[{v_label}]")

            # Audio trim
            a_filter = self.build_audio_trim(
                stream_idx, cut.in_point, cut.out_point)
            filter_parts.append(f"{a_filter}[{a_label}]")
            audio_labels.append(f"[{a_label}]")

        # Apply transitions via xfade between consecutive clips
        if len(video_labels) > 1:
            current_label = video_labels[0]
            for i in range(1, len(video_labels)):
                transition = edit_plan.cuts[i].transition
                trans_config = TRANSITIONS.get(transition, TRANSITIONS["cut"])

                if trans_config["xfade_type"] and trans_config["duration"] > 0:
                    # Calculate offset for xfade
                    prev_cut = edit_plan.cuts[i - 1]
                    offset = max(0, (prev_cut.out_point - prev_cut.in_point) - trans_config["duration"])
                    out_label = f"xf{i}"
                    filter_parts.append(
                        f"{current_label}{video_labels[i]}xfade="
                        f"transition={trans_config['xfade_type']}:"
                        f"duration={trans_config['duration']}:"
                        f"offset={round(offset, 3)}[{out_label}]"
                    )
                    current_label = f"[{out_label}]"
                else:
                    # Hard cut: use concat
                    pass

            # If we used xfade, the final label is current_label
            if current_label != video_labels[0]:
                final_v = current_label
            else:
                # Fallback to concat
                concat_inputs = "".join(video_labels)
                final_v_label = "cv"
                filter_parts.append(
                    f"{concat_inputs}concat=n={len(video_labels)}:v=1:a=0[{final_v_label}]"
                )
                final_v = f"[{final_v_label}]"
        else:
            final_v = video_labels[0] if video_labels else ""

        # Audio concat
        if len(audio_labels) > 1:
            concat_a = "".join(audio_labels)
            filter_parts.append(
                f"{concat_a}concat=n={len(audio_labels)}:v=0:a=1[ca]"
            )
            final_a = "[ca]"
        elif audio_labels:
            final_a = audio_labels[0]
        else:
            final_a = ""

        # Apply color grade
        grade_filter = get_color_grade_filter(edit_plan.color_grade)
        if grade_filter:
            graded_label = "graded"
            filter_parts.append(f"{final_v}{grade_filter}[{graded_label}]")
            final_v = f"[{graded_label}]"

        # Apply aspect ratio crop/scale
        ar_config = get_aspect_ratio_config(edit_plan.aspect_ratio)
        if ar_config.get("crop"):
            ar_label = "ar"
            filter_parts.append(
                f"{final_v}{ar_config['crop']},"
                f"scale={ar_config['width']}:{ar_config['height']}[{ar_label}]"
            )
            final_v = f"[{ar_label}]"
        else:
            scale_label = "scaled"
            filter_parts.append(
                f"{final_v}scale={ar_config['width']}:{ar_config['height']}:"
                f"force_original_aspect_ratio=decrease,"
                f"pad={ar_config['width']}:{ar_config['height']}:(ow-iw)/2:(oh-ih)/2"
                f"[{scale_label}]"
            )
            final_v = f"[{scale_label}]"

        # Add captions via drawtext
        for j, caption in enumerate(edit_plan.captions):
            style = get_caption_style(caption.style)
            cap_label = f"cap{j}"
            dt_filter = (
                f"{final_v}drawtext=text='{caption.text}':"
                f"fontsize={style['fontsize']}:"
                f"fontcolor={style['fontcolor']}:"
                f"x={style['x']}:y={style['y']}:"
                f"borderw={style.get('borderw', 0)}:"
                f"bordercolor={style.get('bordercolor', 'black')}:"
                f"enable='between(t,{caption.start},{caption.end})'"
            )
            if style.get('box'):
                dt_filter += (f":box={style['box']}:"
                              f"boxcolor={style['boxcolor']}:"
                              f"boxborderw={style['boxborderw']}")
            filter_parts.append(f"{dt_filter}[{cap_label}]")
            final_v = f"[{cap_label}]"

        filter_complex = ";\n".join(filter_parts)
        return filter_complex, final_v, final_a

    def build_simple_concat(self, clip_count: int) -> str:
        """Build a simple concat filter for clips without transitions."""
        inputs_v = "".join(f"[{i}:v]" for i in range(clip_count))
        inputs_a = "".join(f"[{i}:a]" for i in range(clip_count))
        return (
            f"{inputs_v}concat=n={clip_count}:v=1:a=0[outv];"
            f"{inputs_a}concat=n={clip_count}:v=0:a=1[outa]"
        )


filter_graph_builder = FilterGraphBuilder()
