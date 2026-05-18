"""FrameAI — LLM Orchestrator (the AI Brain)."""
import json
import logging
from app.models.edit_plan import EditPlan, Cut, Caption, SoundEffect
from app.services.orchestrator.prompts import ORCHESTRATOR_SYSTEM_PROMPT, build_user_prompt
from app.config import settings

logger = logging.getLogger(__name__)


class Brain:
    """The AI Brain — generates complete edit plans from context."""

    def __init__(self):
        self._client = None

    @property
    def client(self):
        if self._client is None:
            from openai import OpenAI
            self._client = OpenAI(api_key=settings.OPENAI_API_KEY)
        return self._client

    def generate_edit_plan(self, style_profile: dict, clip_metadata: list[dict],
                           user_prompt: str, aspect_ratio: str = "16:9",
                           style_preset: str | None = None) -> EditPlan:
        """Generate a complete edit plan using the LLM orchestrator."""
        logger.info(f"Generating edit plan: prompt='{user_prompt[:50]}...', "
                     f"clips={len(clip_metadata)}, ratio={aspect_ratio}")

        user_message = build_user_prompt(
            style_profile, clip_metadata, user_prompt, aspect_ratio, style_preset)

        try:
            response = self.client.chat.completions.create(
                model=settings.ORCHESTRATOR_MODEL,
                messages=[
                    {"role": "system", "content": ORCHESTRATOR_SYSTEM_PROMPT},
                    {"role": "user", "content": user_message}
                ],
                max_tokens=4000,
                temperature=0.7,
                response_format={"type": "json_object"}
            )

            result_text = response.choices[0].message.content.strip()
            raw_plan = json.loads(result_text)
            edit_plan = self._parse_plan(raw_plan, aspect_ratio)

            # Validate
            available_clips = [c.get("filename", "") for c in clip_metadata]
            missing = edit_plan.validate_clips(available_clips)
            if missing:
                logger.warning(f"Edit plan references missing clips: {missing}")

            logger.info(f"Edit plan generated: {len(edit_plan.cuts)} cuts, "
                         f"{edit_plan.total_duration}s, {edit_plan.color_grade}")
            return edit_plan

        except Exception as e:
            logger.error(f"Edit plan generation failed: {e}")
            return self._fallback_plan(clip_metadata, aspect_ratio)

    def _parse_plan(self, raw: dict, aspect_ratio: str) -> EditPlan:
        """Parse raw JSON response into EditPlan model."""
        cuts = []
        for c in raw.get("cuts", []):
            cuts.append(Cut(
                clip=c.get("clip", ""),
                **{"in": c.get("in", 0.0)},
                **{"out": c.get("out", 5.0)},
                transition=c.get("transition", "cut"),
                effect=c.get("effect"),
                beat_sync=c.get("beat_sync", False)
            ))

        captions = [Caption(**cap) for cap in raw.get("captions", [])]
        sfx = [SoundEffect(**s) for s in raw.get("sound_effects", [])]

        return EditPlan(
            total_duration=raw.get("total_duration", 30),
            aspect_ratio=raw.get("aspect_ratio", aspect_ratio),
            style_summary=raw.get("style_summary", ""),
            color_grade=raw.get("color_grade", "neutral"),
            bpm=raw.get("bpm"),
            cuts=cuts,
            beat_sync_points=raw.get("beat_sync_points", []),
            captions=captions,
            sound_effects=sfx,
            music_track=raw.get("music_track"),
            ai_explanation=raw.get("ai_explanation", "")
        )

    def _fallback_plan(self, clip_metadata: list[dict], aspect_ratio: str) -> EditPlan:
        """Generate a basic fallback plan when LLM fails."""
        cuts = []
        for clip in clip_metadata:
            duration = clip.get("duration", 10.0)
            cuts.append(Cut(
                clip=clip.get("filename", ""),
                **{"in": 0.0},
                **{"out": min(5.0, duration)},
                transition="cut",
                effect=None,
                beat_sync=False
            ))

        return EditPlan(
            total_duration=sum(min(5.0, c.get("duration", 5)) for c in clip_metadata),
            aspect_ratio=aspect_ratio,
            style_summary="Basic sequential edit (fallback)",
            color_grade="neutral",
            cuts=cuts,
            ai_explanation="Fallback plan: clips arranged sequentially with basic cuts."
        )


brain = Brain()
