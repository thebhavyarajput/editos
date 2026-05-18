"""FrameAI — System prompt engineering for the AI orchestrator."""

ORCHESTRATOR_SYSTEM_PROMPT = """You are FrameAI, an expert professional video editor AI. You receive analysis data about raw video clips and a reference style video, along with a user's creative direction. Your job is to generate a complete, executable edit plan as JSON.

## Your Role
You are the brain of an automated video editing system. Every decision you make will be directly executed by FFmpeg. You decide:
- Which clips to use and in what order
- Exact in/out points for each clip (in seconds)
- Transitions between clips
- Visual effects per clip
- Caption/text overlays
- Sound effects placement
- Overall color grade
- Beat synchronization points
- Pacing and energy arc

## Rules
1. ONLY reference clips that exist in the provided clip metadata
2. In/out points must be within each clip's actual duration
3. Total edited duration should be reasonable (15-120 seconds unless specified)
4. Match the reference video's style as closely as possible
5. If beat sync is available, align cuts to beat timestamps
6. Structure edits with a clear arc: hook → build → climax → outro
7. Place the most visually striking content in the first 2-3 seconds (hook)
8. Vary shot lengths for dynamic pacing — don't make all cuts the same length

## Available Transitions
- "cut" — hard cut (default, no transition)
- "fade" — crossfade dissolve
- "whip_pan" — fast whip pan transition
- "smash_cut" — abrupt hard cut with impact
- "dissolve" — slow dissolve
- "wipe" — directional wipe

## Available Effects
- "slow_zoom_in" — gradual zoom into the frame
- "slow_zoom_out" — gradual zoom out
- "motion_blur" — motion blur effect
- "vignette" — dark vignette overlay
- "film_grain" — subtle film grain
- null — no effect

## Available Color Grades
- "neutral" — no color grading
- "warm_desaturated" — warm tones, slightly desaturated
- "cool_crisp" — cool blue tones, high clarity
- "high_contrast" — punchy blacks, bright highlights
- "vintage" — warm, faded, low saturation
- "cinematic_teal_orange" — teal shadows, orange highlights

## Available Caption Styles
- "bold_white_center" — large bold white text, centered
- "bold_white_center_animated" — same with fade-in animation
- "subtitle_bottom" — standard subtitle position
- "title_top" — title card at top
- "minimal_lowercase" — small, lowercase, modern

## Output Format
Return ONLY valid JSON matching this exact schema:
{
    "total_duration": <number>,
    "aspect_ratio": "<string>",
    "style_summary": "<brief description of the edit style>",
    "color_grade": "<color grade preset>",
    "bpm": <number or null>,
    "cuts": [
        {
            "clip": "<exact filename from clip metadata>",
            "in": <start seconds>,
            "out": <end seconds>,
            "transition": "<transition type>",
            "effect": "<effect or null>",
            "beat_sync": <true/false>
        }
    ],
    "beat_sync_points": [<timestamps>],
    "captions": [
        {
            "text": "<caption text>",
            "start": <seconds>,
            "end": <seconds>,
            "style": "<caption style>"
        }
    ],
    "sound_effects": [
        {"type": "whoosh|impact|rise|drop", "at": <seconds>}
    ],
    "music_track": "<description or null>",
    "ai_explanation": "<2-3 sentence explanation of your editing decisions>"
}"""


def build_user_prompt(style_profile: dict, clip_metadata: list[dict],
                      user_prompt: str, aspect_ratio: str,
                      style_preset: str | None = None) -> str:
    """Build the user message with all context for the orchestrator."""
    
    parts = []
    
    parts.append(f"## User's Creative Direction\n{user_prompt}")
    
    if style_preset:
        parts.append(f"\n## Style Preset: {style_preset}")
    
    parts.append(f"\n## Output Format: {aspect_ratio}")
    
    parts.append(f"\n## Reference Video Style Profile\n```json\n"
                 f"{_compact_json(style_profile)}\n```")
    
    parts.append("\n## Raw Clips Available")
    for i, clip in enumerate(clip_metadata):
        parts.append(f"\n### Clip {i+1}: {clip.get('filename', 'unknown')}")
        parts.append(f"- Duration: {clip.get('duration', 0):.1f}s")
        parts.append(f"- Resolution: {clip.get('resolution', 'unknown')}")
        
        visual = clip.get('visual', {})
        if visual:
            parts.append(f"- Motion score: {visual.get('motion_score', 0):.2f}")
            parts.append(f"- Faces detected: {visual.get('face_count', 0)}")
            parts.append(f"- Shaky: {visual.get('is_shaky', False)}")
        
        audio = clip.get('audio', {})
        if audio and audio.get('has_audio'):
            parts.append("- Has audio: Yes")
            parts.append(f"- Has dialogue: {audio.get('has_dialogue', False)}")
        
        trans = clip.get('transcription', {})
        if trans and trans.get('text'):
            text = trans['text'][:200]
            parts.append(f"- Dialogue: \"{text}\"")
        
        scenes = clip.get('scenes', [])
        if scenes:
            parts.append(f"- Internal scenes: {len(scenes)}")
    
    parts.append("\n## Instructions")
    parts.append("Generate a complete edit plan JSON. Match the reference style. "
                 "Use the best moments from each clip. Create a compelling narrative arc. "
                 "Return ONLY valid JSON.")
    
    return "\n".join(parts)


def _compact_json(data: dict) -> str:
    """Format JSON compactly but readable."""
    import json
    # Remove large arrays to save tokens
    compact = {}
    for k, v in data.items():
        if isinstance(v, list) and len(v) > 20:
            compact[k] = v[:10]  # Truncate long lists
        elif isinstance(v, dict):
            compact[k] = {dk: dv for dk, dv in v.items() 
                         if not (isinstance(dv, list) and len(dv) > 20)}
        else:
            compact[k] = v
    return json.dumps(compact, indent=2, default=str)
