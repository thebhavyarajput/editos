"""FrameAI — Effect and transition implementations for FFmpeg."""

# ─── Transition Definitions ─────────────────────────────
# Maps transition names to FFmpeg xfade transition types and durations

TRANSITIONS = {
    "cut": {"xfade_type": None, "duration": 0.0},
    "fade": {"xfade_type": "fade", "duration": 0.5},
    "dissolve": {"xfade_type": "dissolve", "duration": 0.8},
    "whip_pan": {"xfade_type": "slideleft", "duration": 0.3},
    "smash_cut": {"xfade_type": "fade", "duration": 0.1},
    "wipe": {"xfade_type": "wiperight", "duration": 0.5},
}


# ─── Effect Definitions ─────────────────────────────────
# Maps effect names to FFmpeg filter strings

def get_effect_filter(effect: str | None, duration: float) -> str | None:
    """Get FFmpeg filter string for a visual effect."""
    if not effect:
        return None

    effects_map = {
        "slow_zoom_in": (
            f"zoompan=z='min(zoom+0.001,1.2)':x='iw/2-(iw/zoom/2)':"
            f"y='ih/2-(ih/zoom/2)':d={int(duration * 25)}:s=1920x1080:fps=25"
        ),
        "slow_zoom_out": (
            f"zoompan=z='if(eq(on,1),1.2,max(zoom-0.001,1))':x='iw/2-(iw/zoom/2)':"
            f"y='ih/2-(ih/zoom/2)':d={int(duration * 25)}:s=1920x1080:fps=25"
        ),
        "motion_blur": "tblend=average",
        "vignette": "vignette=PI/4",
        "film_grain": "noise=alls=20:allf=t+u",
    }

    return effects_map.get(effect)


# ─── Color Grade Definitions ────────────────────────────
# Maps color grade names to FFmpeg filter strings

COLOR_GRADES = {
    "neutral": None,
    "warm_desaturated": "eq=saturation=0.8:brightness=0.02,colortemperature=t=5500",
    "cool_crisp": "eq=saturation=1.1:contrast=1.1,colortemperature=t=7500",
    "high_contrast": "eq=contrast=1.3:brightness=-0.02:saturation=1.1",
    "vintage": "eq=saturation=0.6:brightness=0.05,colortemperature=t=5000,curves=vintage",
    "cinematic_teal_orange": (
        "colorbalance=rs=-0.1:gs=-0.05:bs=0.15:rh=0.15:gh=0.05:bh=-0.1,"
        "eq=saturation=1.2:contrast=1.1"
    ),
}


def get_color_grade_filter(grade: str) -> str | None:
    """Get FFmpeg filter string for a color grade."""
    return COLOR_GRADES.get(grade)


# ─── Aspect Ratio Crops ─────────────────────────────────

ASPECT_RATIOS = {
    "16:9": {"width": 1920, "height": 1080, "crop": None},
    "9:16": {"width": 1080, "height": 1920, "crop": "crop=ih*9/16:ih"},
    "1:1": {"width": 1080, "height": 1080, "crop": "crop=min(iw\\,ih):min(iw\\,ih)"},
    "4:5": {"width": 1080, "height": 1350, "crop": "crop=ih*4/5:ih"},
}


def get_aspect_ratio_config(ratio: str) -> dict:
    """Get resolution and crop filter for an aspect ratio."""
    return ASPECT_RATIOS.get(ratio, ASPECT_RATIOS["16:9"])


# ─── Caption Styles ──────────────────────────────────────

CAPTION_STYLES = {
    "bold_white_center": {
        "fontsize": 48, "fontcolor": "white",
        "x": "(w-text_w)/2", "y": "(h-text_h)/2",
        "borderw": 2, "bordercolor": "black"
    },
    "bold_white_center_animated": {
        "fontsize": 48, "fontcolor": "white",
        "x": "(w-text_w)/2", "y": "(h-text_h)/2",
        "borderw": 2, "bordercolor": "black",
        "fade_in": True
    },
    "subtitle_bottom": {
        "fontsize": 32, "fontcolor": "white",
        "x": "(w-text_w)/2", "y": "h-th-40",
        "borderw": 1, "bordercolor": "black",
        "box": 1, "boxcolor": "black@0.5", "boxborderw": 8
    },
    "title_top": {
        "fontsize": 56, "fontcolor": "white",
        "x": "(w-text_w)/2", "y": "40",
        "borderw": 2, "bordercolor": "black"
    },
    "minimal_lowercase": {
        "fontsize": 28, "fontcolor": "white@0.9",
        "x": "(w-text_w)/2", "y": "(h-text_h)/2",
        "borderw": 0
    },
}


def get_caption_style(style_name: str) -> dict:
    """Get drawtext parameters for a caption style."""
    return CAPTION_STYLES.get(style_name, CAPTION_STYLES["bold_white_center"])
