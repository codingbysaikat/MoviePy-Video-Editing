"""
opacity_animation.py
--------------------
Time-varying opacity animations for MoviePy 2.x.

Put this file next to your main editing file, then:

    from opacity_animation import pulse_opacity, flicker_opacity

    logo = pulse_opacity(logo, min_opacity=0.4, speed=1.5)
    sign = flicker_opacity(sign, min_opacity=0.1, rate=18, seed=3)

How it works:
    MoviePy's `with_opacity()` sets one fixed value. To change opacity over
    time, these helpers multiply the clip's mask by a function of time `t`
    (seconds since the clip started). Clips without a mask get a fully opaque
    one automatically.

Notes:
    * `delay` is relative to the clip's own start, not the whole video.
    * Opacity values are between 0.0 (invisible) and 1.0 (fully visible).
"""

from __future__ import annotations

import math
from typing import Callable, Optional

from moviepy import ColorClip

__all__ = [
    "apply_opacity_function",
    "pulse_opacity",
    "flicker_opacity",
]


# ---------------------------------------------------------------------------
# Shared helper
# ---------------------------------------------------------------------------
def apply_opacity_function(clip, opacity_func: Callable[[float], float]):
    """
    Apply any function `opacity_func(t) -> float (0..1)` as the clip's opacity.

    Use this to build your own opacity animations. Existing masks are kept and
    multiplied, so partly transparent clips (for example PNG logos) stay correct.
    """
    base_mask = clip.mask
    if base_mask is None:
        base_mask = ColorClip(
            size=clip.size, color=1.0, is_mask=True, duration=clip.duration
        )

    def scale(get_frame, t):
        return get_frame(t) * opacity_func(t)

    return clip.with_mask(base_mask.transform(scale))


def _check_opacity_range(min_opacity: float, max_opacity: float) -> None:
    if not (0.0 <= min_opacity <= 1.0 and 0.0 <= max_opacity <= 1.0):
        raise ValueError("min_opacity and max_opacity must be between 0 and 1")
    if min_opacity > max_opacity:
        raise ValueError("min_opacity must not be greater than max_opacity")


# ---------------------------------------------------------------------------
# Pulse: smooth, repeating fade between max and min opacity
# ---------------------------------------------------------------------------
def pulse_opacity(
    clip,
    min_opacity: float = 0.3,
    max_opacity: float = 1.0,
    speed: float = 1.0,
    delay: float = 0.0,
    cycles: Optional[float] = None,
):
    """
    Smoothly fade the clip between max_opacity and min_opacity, repeatedly.

    One cycle goes max -> min -> max. The clip starts at max_opacity.

    clip         : any MoviePy clip
    min_opacity  : lowest opacity in the pulse (0..1)
    max_opacity  : highest opacity in the pulse (0..1)
    speed        : cycles per second (1.0 = one full pulse every second)
    delay        : seconds to hold max_opacity before pulsing starts
    cycles       : number of cycles to play, then hold max_opacity.
                   None pulses until the clip ends. Use whole numbers for a
                   seamless finish.
    """
    _check_opacity_range(min_opacity, max_opacity)
    if speed <= 0:
        raise ValueError("speed must be greater than 0")
    if delay < 0:
        raise ValueError("delay must not be negative")
    if cycles is not None and cycles <= 0:
        raise ValueError("cycles must be greater than 0")

    span = max_opacity - min_opacity
    end_local = None if cycles is None else cycles / speed

    def opacity(t: float) -> float:
        local = t - delay
        if local <= 0 or (end_local is not None and local >= end_local):
            return max_opacity
        p = 0.5 * (1 + math.cos(2 * math.pi * speed * local))  # 1 -> 0 -> 1
        return min_opacity + span * p

    return apply_opacity_function(clip, opacity)


# ---------------------------------------------------------------------------
# Flicker: random-looking, repeatable opacity drops (neon sign, candle, glitch)
# ---------------------------------------------------------------------------
def _hash01(n: float, seed: float) -> float:
    """Deterministic pseudo-random number in [0, 1) for step n."""
    x = math.sin(n * 12.9898 + seed * 78.233) * 43758.5453
    return x - math.floor(x)


def flicker_opacity(
    clip,
    min_opacity: float = 0.2,
    max_opacity: float = 1.0,
    rate: float = 15.0,
    dip_chance: float = 0.5,
    smooth: bool = False,
    seed: int = 0,
    delay: float = 0.0,
    duration: Optional[float] = None,
):
    """
    Randomly dip the clip's opacity, like a faulty neon sign or a candle.

    The pattern is repeatable: the same `seed` always gives the same flicker,
    so re-rendering a video produces identical results.

    clip        : any MoviePy clip
    min_opacity : opacity of the deepest dip (0..1)
    max_opacity : normal opacity between dips (0..1)
    rate        : random changes per second (higher = faster, more nervous)
    dip_chance  : probability (0..1) that a step dips at all.
                  Low values give occasional flickers, 1.0 flickers constantly.
    smooth      : False = hard jumps (faulty bulb), True = blended (candle)
    seed        : any number; change it for a different pattern
    delay       : seconds to hold max_opacity before flickering starts
    duration    : seconds to flicker, then hold max_opacity.
                  None flickers until the clip ends.
    """
    _check_opacity_range(min_opacity, max_opacity)
    if rate <= 0:
        raise ValueError("rate must be greater than 0")
    if not 0.0 <= dip_chance <= 1.0:
        raise ValueError("dip_chance must be between 0 and 1")
    if delay < 0:
        raise ValueError("delay must not be negative")
    if duration is not None and duration <= 0:
        raise ValueError("duration must be greater than 0")

    span = max_opacity - min_opacity

    # With a duration, flicker for a whole number of steps so smooth mode can
    # fade back to max_opacity without a jump.
    steps = None if duration is None else max(1, round(duration * rate))
    end_local = None if steps is None else steps / rate

    def level(k: int) -> float:
        """Dip depth at step k: 0 = no dip, 1 = deepest dip."""
        if smooth and (k <= 0 or (steps is not None and k >= steps)):
            return 0.0
        if _hash01(k, seed + 1.7) >= dip_chance:
            return 0.0
        return _hash01(k, seed)

    def opacity(t: float) -> float:
        local = t - delay
        if local < 0 or (end_local is not None and local >= end_local):
            return max_opacity
        x = local * rate
        k = int(math.floor(x))
        depth = level(k)
        if smooth:
            frac = x - k
            depth = depth + (level(k + 1) - depth) * frac
        return max_opacity - span * depth

    return apply_opacity_function(clip, opacity)
