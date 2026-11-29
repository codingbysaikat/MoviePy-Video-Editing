"""
opacity_animation.py
--------------------
Time-varying opacity animations for MoviePy 2.x.

Put this file next to your main editing file, then:

    from opacity_animation import (
        pulse_opacity, flicker_opacity,
        fade_in, fade_out, crossfade, staggered_fade, fade_through_black,
    )

    logo = pulse_opacity(logo, min_opacity=0.4, speed=1.5)
    sign = flicker_opacity(sign, min_opacity=0.1, rate=18, seed=3)
    title = fade_in(title, duration=1.0)
    scene = crossfade([clip_a, clip_b], duration=1.0)

How it works:
    MoviePy's `with_opacity()` sets one fixed value. To change opacity over
    time, these helpers multiply the clip's mask by a function of time `t`
    (seconds since the clip started). Clips without a mask get a fully opaque
    one automatically.

Notes:
    * `delay` is relative to the clip's own start, not the whole video.
    * Opacity values are between 0.0 (invisible) and 1.0 (fully visible).
    * MoviePy ignores a clip's mask when it writes a file. To see the animated
      opacity, put the clip on a background inside a CompositeVideoClip, or use
      `on_background(clip)` for a single clip.
"""

from __future__ import annotations

import math
from typing import Callable, List, Optional, Sequence, Tuple

from moviepy import ColorClip, CompositeVideoClip

__all__ = [
    "EASINGS",
    "apply_opacity_function",
    "pulse_opacity",
    "flicker_opacity",
    "fade_in",
    "fade_out",
    "crossfade",
    "staggered_fade",
    "fade_through_black",
    "on_background",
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


# ---------------------------------------------------------------------------
# Easing curves for the fade effects (progress 0..1 in, progress 0..1 out)
# ---------------------------------------------------------------------------
EASINGS: dict[str, Callable[[float], float]] = {
    "linear":      lambda p: p,
    "ease_in":     lambda p: p ** 3,
    "ease_out":    lambda p: 1 - (1 - p) ** 3,
    "ease_in_out": lambda p: 4 * p ** 3 if p < 0.5 else 1 - ((-2 * p + 2) ** 3) / 2,
}


def _get_easing(name: str) -> Callable[[float], float]:
    try:
        return EASINGS[name]
    except KeyError:
        raise ValueError(
            f"Unknown easing '{name}'. Available: {', '.join(EASINGS)}"
        ) from None


def _progress(t: float, start: float, duration: float, ease) -> float:
    """Eased progress (0..1) of a fade that starts at `start` and lasts `duration`."""
    return ease(max(0.0, min(1.0, (t - start) / duration)))


def _check_fade(duration: float, max_opacity: float = 1.0) -> None:
    if duration <= 0:
        raise ValueError("duration must be greater than 0")
    if not 0.0 <= max_opacity <= 1.0:
        raise ValueError("max_opacity must be between 0 and 1")


def _need_duration(clip, name: str = "clip") -> float:
    if clip.duration is None:
        raise ValueError(f"{name} has no duration; set one with with_duration()")
    return clip.duration


# ---------------------------------------------------------------------------
# Fade In: invisible -> visible
# ---------------------------------------------------------------------------
def fade_in(
    clip,
    duration: float = 1.0,
    delay: float = 0.0,
    easing: str = "linear",
    max_opacity: float = 1.0,
):
    """
    Fade the clip in from invisible to max_opacity.

    The clip is fully invisible until `delay`, then fades in over `duration`.

    clip        : any MoviePy clip
    duration    : seconds the fade takes
    delay       : seconds to stay invisible before the fade starts
    easing      : "linear", "ease_in", "ease_out" or "ease_in_out"
    max_opacity : opacity reached at the end of the fade (0..1)
    """
    _check_fade(duration, max_opacity)
    if delay < 0:
        raise ValueError("delay must not be negative")
    ease = _get_easing(easing)

    return apply_opacity_function(
        clip, lambda t: max_opacity * _progress(t, delay, duration, ease)
    )


# ---------------------------------------------------------------------------
# Fade Out: visible -> invisible
# ---------------------------------------------------------------------------
def fade_out(
    clip,
    duration: float = 1.0,
    start: Optional[float] = None,
    easing: str = "linear",
    max_opacity: float = 1.0,
):
    """
    Fade the clip out from max_opacity to invisible.

    clip        : any MoviePy clip
    duration    : seconds the fade takes
    start       : seconds (from the clip's start) when the fade begins.
                  None = fade so that it finishes exactly at the end of the clip
                  (the clip must have a duration).
    easing      : "linear", "ease_in", "ease_out" or "ease_in_out"
    max_opacity : opacity before the fade starts (0..1)
    """
    _check_fade(duration, max_opacity)
    ease = _get_easing(easing)

    if start is None:
        start = _need_duration(clip) - duration
        if start < 0:
            raise ValueError("duration is longer than the clip")
    elif start < 0:
        raise ValueError("start must not be negative")

    return apply_opacity_function(
        clip, lambda t: max_opacity * (1 - _progress(t, start, duration, ease))
    )


# ---------------------------------------------------------------------------
# Crossfade: one clip dissolves into the next
# ---------------------------------------------------------------------------
def crossfade(
    clips: Sequence,
    duration: float = 1.0,
    easing: str = "linear",
):
    """
    Dissolve from each clip into the next, overlapping them by `duration`.

    Each next clip fades in on top of the previous one while the previous clip
    is still playing, so there is no dip in brightness. Works best with opaque
    clips (normal videos and images) of the same size.

    clips    : list of 2 or more clips, each with a duration
    duration : seconds of overlap between neighbouring clips
    easing   : "linear", "ease_in", "ease_out" or "ease_in_out"

    Returns one clip. Its length is the sum of all clip lengths minus
    `duration` for every join.
    """
    if len(clips) < 2:
        raise ValueError("crossfade needs at least 2 clips")
    _check_fade(duration)

    for i, c in enumerate(clips):
        if _need_duration(c, f"clips[{i}]") < duration:
            raise ValueError(f"duration is longer than clips[{i}]")

    layers = []
    start = 0.0
    for i, c in enumerate(clips):
        layer = c if i == 0 else fade_in(c, duration, easing=easing)
        layers.append(layer.with_start(start))
        start += c.duration - duration

    total = start + duration  # start of last clip + its length
    return CompositeVideoClip(layers, size=clips[0].size).with_duration(total)


# ---------------------------------------------------------------------------
# Staggered Fade: items appear (or disappear) one after another
# ---------------------------------------------------------------------------
def staggered_fade(
    clips: Sequence,
    stagger: float = 0.2,
    fade_duration: float = 0.8,
    delay: float = 0.0,
    mode: str = "in",
    easing: str = "ease_out",
    reverse: bool = False,
    max_opacity: float = 1.0,
):
    """
    Fade a list of clips in (or out) one after another.

    Good for list items, letters, icons or cards. Returns a list of clips in the
    same order you gave them. Put them all in a CompositeVideoClip.

    clips         : list of clips (give each its own position and duration)
    stagger       : seconds between the start of one fade and the next
    fade_duration : seconds each individual fade takes
    delay         : seconds before the first fade starts
    mode          : "in" (invisible -> visible) or "out" (visible -> invisible)
    easing        : "linear", "ease_in", "ease_out" or "ease_in_out"
    reverse       : True starts with the LAST clip instead of the first
    max_opacity   : opacity of a fully visible clip (0..1)
    """
    if len(clips) == 0:
        raise ValueError("clips must not be empty")
    if mode not in ("in", "out"):
        raise ValueError("mode must be 'in' or 'out'")
    if stagger < 0:
        raise ValueError("stagger must not be negative")
    if delay < 0:
        raise ValueError("delay must not be negative")
    _check_fade(fade_duration, max_opacity)

    order = list(range(len(clips)))
    if reverse:
        order.reverse()

    result = [None] * len(clips)
    for position, index in enumerate(order):
        begin = delay + position * stagger
        clip = clips[index]
        if mode == "in":
            result[index] = fade_in(clip, fade_duration, delay=begin,
                                    easing=easing, max_opacity=max_opacity)
        else:
            result[index] = fade_out(clip, fade_duration, start=begin,
                                     easing=easing, max_opacity=max_opacity)
    return result


# ---------------------------------------------------------------------------
# Fade Through Black: clip A -> black -> clip B
# ---------------------------------------------------------------------------
def fade_through_black(
    clip_a,
    clip_b,
    duration: float = 1.0,
    hold: float = 0.0,
    color: Tuple[int, int, int] = (0, 0, 0),
    easing: str = "linear",
):
    """
    Fade clip_a out to black, then fade clip_b in from black.

    The two clips do not overlap: clip_b starts when clip_a ends (plus `hold`).

    clip_a, clip_b : clips with a duration, ideally of the same size
    duration       : total length of the transition. The first half fades
                     clip_a out, the second half fades clip_b in.
    hold           : extra seconds of pure black between the two clips
    color          : (r, g, b). Use (255, 255, 255) for "fade through white"
    easing         : "linear", "ease_in", "ease_out" or "ease_in_out"

    Returns one clip of length clip_a + hold + clip_b.
    """
    _check_fade(duration)
    if hold < 0:
        raise ValueError("hold must not be negative")

    half = duration / 2
    dur_a = _need_duration(clip_a, "clip_a")
    dur_b = _need_duration(clip_b, "clip_b")
    if half > dur_a or half > dur_b:
        raise ValueError("half of duration is longer than one of the clips")

    total = dur_a + hold + dur_b
    background = ColorClip(size=clip_a.size, color=color, duration=total)

    a = fade_out(clip_a, half, easing=easing).with_start(0)
    b = fade_in(clip_b, half, easing=easing).with_start(dur_a + hold)

    return CompositeVideoClip([background, a, b], size=clip_a.size).with_duration(total)


# ---------------------------------------------------------------------------
# On Background: make animated opacity visible when exporting a single clip
# ---------------------------------------------------------------------------
def on_background(clip, color: Tuple[int, int, int] = (0, 0, 0)):
    """
    Place a clip on a solid color so its animated opacity shows in the export.

    MoviePy drops a clip's mask when it writes a file, so a faded clip exported
    on its own looks fully visible. Wrap it with this helper first (or put it
    in your own CompositeVideoClip over a background).

    clip  : a clip with a duration
    color : (r, g, b) of the background. Default is black.
    """
    duration = _need_duration(clip)
    background = ColorClip(size=clip.size, color=color, duration=duration)
    return CompositeVideoClip([background, clip], size=clip.size).with_duration(duration)