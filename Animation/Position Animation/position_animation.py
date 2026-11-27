"""
position_animation.py
---------------------
Reusable position-animation helpers for MoviePy 2.x.

Usage in your main editing file:

    from position_animation import animate_position, animate_path, slide_in, slide_out

    title = animate_position(title, (100, 700), (100, 300), duration=1, easing="ease_out")

Notes:
    * `t` inside a position function is relative to the clip's OWN start,
      so `delay` is relative to the clip, not the whole video.
    * Position functions must return pixel numbers (no "center" strings).
      Use `center_x(clip, W)` / `center_y(clip, H)` to compute centers.
"""

from __future__ import annotations

from typing import Callable, Sequence, Tuple

__all__ = [
    "EASINGS",
    "animate_position",
    "animate_path",
    "slide_in",
    "slide_out",
    "center_x",
    "center_y",
]

Point = Tuple[float, float]

# ---------------------------------------------------------------------------
# Easing functions: take progress p in [0, 1] and return adjusted progress.
# ---------------------------------------------------------------------------
EASINGS: dict[str, Callable[[float], float]] = {
    "linear":        lambda p: p,
    "ease_in":       lambda p: p ** 3,
    "ease_out":      lambda p: 1 - (1 - p) ** 3,
    "ease_in_out":   lambda p: 4 * p ** 3 if p < 0.5 else 1 - ((-2 * p + 2) ** 3) / 2,
    "ease_out_quad": lambda p: 1 - (1 - p) ** 2,
    "ease_out_back": lambda p: 1 + 2.70158 * (p - 1) ** 3 + 1.70158 * (p - 1) ** 2,  # slight overshoot
}


def _get_easing(name: str) -> Callable[[float], float]:
    try:
        return EASINGS[name]
    except KeyError:
        raise ValueError(
            f"Unknown easing '{name}'. Available: {', '.join(EASINGS)}"
        ) from None


def _clamp01(p: float) -> float:
    return max(0.0, min(1.0, p))


# ---------------------------------------------------------------------------
# Main animation: A -> B
# ---------------------------------------------------------------------------
def animate_position(
    clip,
    start_pos: Point,
    end_pos: Point,
    duration: float = 1.0,
    delay: float = 0.0,
    easing: str = "ease_out",
):
    """
    Move a clip from start_pos to end_pos.

    clip       : any MoviePy clip
    start_pos  : (x, y) in pixels
    end_pos    : (x, y) in pixels
    duration   : movement time in seconds
    delay      : seconds to wait at start_pos before moving
    easing     : one of EASINGS keys

    Returns a new clip with the animated position applied.
    """
    if duration <= 0:
        raise ValueError("duration must be greater than 0")

    ease = _get_easing(easing)
    sx, sy = start_pos
    ex, ey = end_pos

    def position(t: float) -> Point:
        p = ease(_clamp01((t - delay) / duration))
        return (sx + (ex - sx) * p, sy + (ey - sy) * p)

    return clip.with_position(position)


# ---------------------------------------------------------------------------
# Multi-point path: A -> B -> C -> ...
# ---------------------------------------------------------------------------
def animate_path(
    clip,
    points: Sequence[Point],
    duration_per_segment: float = 1.0,
    delay: float = 0.0,
    easing: str = "linear",
):
    """
    Move a clip through several points in order.

    points               : list of (x, y), at least 2
    duration_per_segment : seconds spent on each segment
    delay                : seconds to wait at the first point before moving
    easing               : easing applied to each segment
    """
    if len(points) < 2:
        raise ValueError("points must contain at least 2 positions")
    if duration_per_segment <= 0:
        raise ValueError("duration_per_segment must be greater than 0")

    ease = _get_easing(easing)
    last_index = len(points) - 1

    def position(t: float) -> Point:
        local_t = t - delay
        if local_t <= 0:
            return tuple(points[0])

        seg = int(local_t // duration_per_segment)
        if seg >= last_index:
            return tuple(points[-1])

        p = ease((local_t % duration_per_segment) / duration_per_segment)
        (x1, y1), (x2, y2) = points[seg], points[seg + 1]
        return (x1 + (x2 - x1) * p, y1 + (y2 - y1) * p)

    return clip.with_position(position)


# ---------------------------------------------------------------------------
# Convenience helpers
# ---------------------------------------------------------------------------
def center_x(clip, frame_width: int) -> float:
    """X coordinate that horizontally centers `clip` in a frame."""
    return (frame_width - clip.w) / 2


def center_y(clip, frame_height: int) -> float:
    """Y coordinate that vertically centers `clip` in a frame."""
    return (frame_height - clip.h) / 2


def slide_in(
    clip,
    end_pos: Point,
    frame_size: Tuple[int, int],
    from_side: str = "left",
    duration: float = 1.0,
    delay: float = 0.0,
    easing: str = "ease_out",
):
    """
    Slide a clip in from off-screen to end_pos.

    from_side : "left", "right", "top", "bottom"
    """
    W, H = frame_size
    ex, ey = end_pos
    starts = {
        "left":   (-clip.w, ey),
        "right":  (W, ey),
        "top":    (ex, -clip.h),
        "bottom": (ex, H),
    }
    if from_side not in starts:
        raise ValueError(f"from_side must be one of {list(starts)}")

    return animate_position(clip, starts[from_side], end_pos, duration, delay, easing)


def slide_out(
    clip,
    start_pos: Point,
    frame_size: Tuple[int, int],
    to_side: str = "right",
    duration: float = 1.0,
    delay: float = 0.0,
    easing: str = "ease_in",
):
    """
    Slide a clip from start_pos off-screen.

    to_side : "left", "right", "top", "bottom"
    """
    W, H = frame_size
    sx, sy = start_pos
    ends = {
        "left":   (-clip.w, sy),
        "right":  (W, sy),
        "top":    (sx, -clip.h),
        "bottom": (sx, H),
    }
    if to_side not in ends:
        raise ValueError(f"to_side must be one of {list(ends)}")

    return animate_position(clip, start_pos, ends[to_side], duration, delay, easing)


# ---------------------------------------------------------------------------
# Quick demo: python position_animation.py
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    from moviepy import ColorClip, CompositeVideoClip

    W, H = 1280, 720
    bg = ColorClip(size=(W, H), color=(20, 20, 30), duration=5)

    box = ColorClip(size=(300, 120), color=(255, 120, 0), duration=5)
    box = slide_in(
        box,
        end_pos=(center_x(box, W), center_y(box, H)),
        frame_size=(W, H),
        from_side="left",
        duration=1.2,
        delay=0.5,
    )

    CompositeVideoClip([bg, box]).write_videofile("demo.mp4", fps=30)
