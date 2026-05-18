"""FrameAI — FCPXML Builder.

Constructs valid FCPXML v1.11 documents from an EditPlan.
Uses Python's built-in xml.etree.ElementTree — zero extra dependencies.

FCPXML time format: rational numbers as "numerator/denominators"
e.g. 1 second at 30fps = "30/30s", 2.5s = "75/30s"
"""
import xml.etree.ElementTree as ET
from fractions import Fraction
from pathlib import Path
from app.models.edit_plan import EditPlan, Caption


# ── Time utilities ─────────────────────────────────────────────────────────────

TIMEBASE = 30000  # Common timebase for FCPXML (works for 29.97, 30, 24, 23.976)
FRAME_DURATION_MAP = {
    "23.976": Fraction(1001, 24000),
    "24":     Fraction(1, 24),
    "25":     Fraction(1, 25),
    "29.97":  Fraction(1001, 30000),
    "30":     Fraction(1, 30),
    "60":     Fraction(1, 60),
}


def seconds_to_rational(seconds: float, fps: str = "30") -> str:
    """Convert float seconds to FCPXML rational time string."""
    frame_dur = FRAME_DURATION_MAP.get(fps, Fraction(1, 30))
    # Find nearest frame boundary
    frames = round(seconds / float(frame_dur))
    num = frames * frame_dur.numerator
    den = frame_dur.denominator
    # Simplify
    frac = Fraction(num, den)
    if frac.denominator == 1:
        return f"{frac.numerator}s"
    return f"{frac.numerator}/{frac.denominator}s"


def rational_to_duration(start: float, end: float, fps: str = "30") -> str:
    """Get duration rational from start/end seconds."""
    return seconds_to_rational(end - start, fps)


# ── Color grade → FCPXML effect name mapping ──────────────────────────────────

COLOR_GRADE_EFFECTS = {
    "neutral":              None,
    "warm_desaturated":     "FFColorCorrector",
    "cool_crisp":           "FFColorCorrector",
    "high_contrast":        "FFColorCorrector",
    "vintage":              "FFColorCorrector",
    "cinematic_teal_orange":"FFColorCorrector",
}

# ── Transition name mapping ───────────────────────────────────────────────────

TRANSITION_MAP = {
    "cut":       None,
    "fade":      "Fade to Color",
    "dissolve":  "Cross Dissolve",
    "whip_pan":  "Spin",
    "smash_cut": "Cut",
    "wipe":      "Slide",
}


# ── FCPXML Builder ─────────────────────────────────────────────────────────────

class FCPXMLBuilder:
    """Build a complete FCPXML v1.11 document from an EditPlan."""

    def __init__(self, edit_plan: EditPlan, clip_paths: dict[str, Path],
                 project_name: str = "FrameAI Export", fps: str = "30"):
        self.plan = edit_plan
        self.clip_paths = clip_paths
        self.project_name = project_name
        self.fps = fps
        self._asset_ids: dict[str, str] = {}  # filename → asset id

    def build(self) -> str:
        """Build and return FCPXML string."""
        root = self._build_root()
        # Pretty-print
        self._indent(root)
        tree = ET.ElementTree(root)
        ET.register_namespace("", "")

        import io
        buf = io.BytesIO()
        tree.write(buf, encoding="utf-8", xml_declaration=True)
        xml_str = buf.getvalue().decode("utf-8")
        return xml_str

    def _build_root(self) -> ET.Element:
        root = ET.Element("fcpxml", version="1.11")

        # Resources
        resources = ET.SubElement(root, "resources")
        self._build_format(resources)
        self._build_assets(resources)

        # Library → Event → Project
        library = ET.SubElement(root, "library")
        event = ET.SubElement(library, "event", name=self.project_name)
        project = ET.SubElement(event, "project", name=self.project_name)

        # Sequence
        self._build_sequence(project)

        return root

    def _build_format(self, resources: ET.Element):
        """Add format resource (resolution + frame rate)."""
        aspect = self.plan.aspect_ratio
        width, height = self._aspect_to_resolution(aspect)
        frame_dur = FRAME_DURATION_MAP.get(self.fps, Fraction(1, 30))

        ET.SubElement(resources, "format",
            id="r1",
            name=f"FFVideoFormat{height}p{self.fps}",
            frameDuration=f"{frame_dur.numerator}/{frame_dur.denominator}s",
            width=str(width),
            height=str(height),
        )

    def _build_assets(self, resources: ET.Element):
        """Declare all source clip assets."""
        seen = set()
        asset_counter = 2  # r1 is the format

        for cut in self.plan.cuts:
            if cut.clip in seen:
                continue
            seen.add(cut.clip)

            asset_id = f"r{asset_counter}"
            self._asset_ids[cut.clip] = asset_id
            asset_counter += 1

            clip_path = self.clip_paths.get(cut.clip)
            if clip_path is None:
                continue

            abs_path = clip_path.resolve()
            # Get clip duration (use out_point as safe estimate if metadata unavailable)
            clip_duration = seconds_to_rational(
                max(c.out_point for c in self.plan.cuts if c.clip == cut.clip) + 1.0,
                self.fps
            )

            asset = ET.SubElement(resources, "asset",
                id=asset_id,
                name=cut.clip,
                src=f"file://{abs_path}",
                start="0s",
                duration=clip_duration,
                hasVideo="1",
                hasAudio="1",
                format="r1",
            )
            # Media rep
            ET.SubElement(asset, "media-rep",
                kind="original-media",
                src=f"file://{abs_path}",
            )

    def _build_sequence(self, project: ET.Element) -> ET.Element:
        """Build the main sequence with all cuts."""
        total_dur = seconds_to_rational(self.plan.total_duration, self.fps)
        sequence = ET.SubElement(project, "sequence",
            format="r1",
            duration=total_dur,
            tcStart="0s",
            tcFormat="NDF",
            audioLayout="stereo",
            audioRate="48k",
        )

        spine = ET.SubElement(sequence, "spine")
        current_offset = 0.0

        for i, cut in enumerate(self.plan.cuts):
            asset_id = self._asset_ids.get(cut.clip)
            if not asset_id:
                continue

            offset = seconds_to_rational(current_offset, self.fps)
            duration = rational_to_duration(cut.in_point, cut.out_point, self.fps)
            start = seconds_to_rational(cut.in_point, self.fps)
            cut_dur = cut.out_point - cut.in_point

            # Determine name
            clip_name = cut.clip.rsplit(".", 1)[0]

            # Build clip element
            clip_el = ET.SubElement(spine, "asset-clip",
                ref=asset_id,
                name=clip_name,
                offset=offset,
                duration=duration,
                start=start,
                tcFormat="NDF",
            )

            # Add transition if not a hard cut
            transition_name = TRANSITION_MAP.get(cut.transition)
            if transition_name and i > 0 and transition_name not in (None, "Cut"):
                trans_dur = seconds_to_rational(0.5, self.fps)
                ET.SubElement(clip_el, "transition",
                    name=transition_name,
                    duration=trans_dur,
                )

            # Add captions that fall within this clip's timeline range
            clip_start_abs = current_offset
            clip_end_abs = current_offset + cut_dur
            for cap in self.plan.captions:
                if cap.start >= clip_start_abs and cap.end <= clip_end_abs + 0.1:
                    self._add_caption(clip_el, cap, current_offset)

            current_offset += cut_dur

        return sequence

    def _add_caption(self, parent: ET.Element, cap: Caption, clip_offset: float):
        """Add a title/caption element to a clip."""
        rel_start = cap.start - clip_offset
        cap_offset = seconds_to_rational(max(0, rel_start), self.fps)
        cap_dur = seconds_to_rational(cap.end - cap.start, self.fps)

        title = ET.SubElement(parent, "title",
            name=cap.text[:30],
            lane="1",
            offset=cap_offset,
            duration=cap_dur,
        )
        ET.SubElement(title, "text").text = cap.text
        ET.SubElement(title, "text-style",
            font="Helvetica Neue",
            fontSize="72",
            fontFace="Bold",
            fontColor="1 1 1 1",
            alignment="center",
        )

    def _aspect_to_resolution(self, aspect: str) -> tuple[int, int]:
        mapping = {
            "16:9": (1920, 1080),
            "9:16": (1080, 1920),
            "1:1":  (1080, 1080),
            "4:5":  (1080, 1350),
        }
        return mapping.get(aspect, (1920, 1080))

    def _indent(self, elem: ET.Element, level: int = 0):
        """Add pretty-print indentation."""
        indent = "\n" + "  " * level
        if len(elem):
            if not elem.text or not elem.text.strip():
                elem.text = indent + "  "
            if not elem.tail or not elem.tail.strip():
                elem.tail = indent
            for child in elem:
                self._indent(child, level + 1)
            if not child.tail or not child.tail.strip():
                child.tail = indent
        else:
            if level and (not elem.tail or not elem.tail.strip()):
                elem.tail = indent
