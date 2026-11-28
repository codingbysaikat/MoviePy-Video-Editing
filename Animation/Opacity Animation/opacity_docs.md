# MoviePy Opacity Animation: Pulse and Flicker

Reusable **MoviePy 2.x** helpers that animate a clip's opacity over time. `pulse_opacity` fades smoothly in and out, and `flicker_opacity` gives a repeatable neon-sign or candle effect, each in one line.

![Python](https://img.shields.io/badge/python-3.9%2B-blue)
![MoviePy](https://img.shields.io/badge/moviepy-2.x-orange)

## Table of Contents

- [Requirements](#requirements)
- [Adding the Module to Your Project](#adding-the-module-to-your-project)
- [Quick Start](#quick-start)
- [How It Works](#how-it-works)
- [pulse_opacity](#pulse_opacity)
- [flicker_opacity](#flicker_opacity)
- [apply_opacity_function](#apply_opacity_function)
- [Examples](#examples)
- [Rules, Errors and Customization](#rules-errors-and-customization)

---

## Requirements

- Python 3.9 or newer
- MoviePy 2.x

```bash
pip install "moviepy>=2.0"
```

---

## Adding the Module to Your Project

Copy `opacity_animation.py` into the same folder as your main editing file. No installation is needed.

```
my-video-project/
├── main.py                 ← your editing file
└── opacity_animation.py    ← this module
```

Then in `main.py`:

```python
from opacity_animation import pulse_opacity, flicker_opacity
```

Run your script from the `my-video-project` folder. If you get `ModuleNotFoundError: opacity_animation`, the file is not in the same folder as the script you are running.

---

## Quick Start

```python
from opacity_animation import pulse_opacity, flicker_opacity

logo = pulse_opacity(logo, min_opacity=0.4, speed=1.5)
sign = flicker_opacity(sign, min_opacity=0.1, rate=18, seed=3)
```

| Name | What it does |
| --- | --- |
| `pulse_opacity` | Smoothly fades between a high and a low opacity, repeatedly. |
| `flicker_opacity` | Randomly dips opacity, like a faulty neon sign or a candle. The pattern is repeatable. |
| `apply_opacity_function` | Applies any function of time as opacity. Use it to build your own effects. |

Every function returns a new clip, so you can chain it with `with_start`, `with_duration`, position animations, and `CompositeVideoClip`.

---

## How It Works

MoviePy's `with_opacity()` sets one fixed value. To change opacity over time, these helpers multiply the clip's **mask** (its transparency layer) by a function of `t`, the seconds since the clip started.

```mermaid
flowchart LR
    A["time t"] --> B["opacity_func(t)<br/>0.0 to 1.0"]
    C["clip mask<br/>(or all-opaque mask)"] --> D["multiply"]
    B --> D
    D --> E["new mask"]
    E --> F["clip with<br/>animated opacity"]
```

1. **Find the mask.** If the clip has none, such as a `ColorClip`, a fully opaque mask is created.
2. **Evaluate the animation.** `pulse_opacity` and `flicker_opacity` each turn `t` into a number from 0 to 1.
3. **Multiply.** The mask becomes `mask * opacity(t)` on every frame.

Because the existing mask is kept, partly transparent clips such as PNG logos stay correct: a pixel that is 50% transparent at opacity 1.0 becomes 25% visible at opacity 0.5.

---

## pulse_opacity

Smoothly fades the clip between `max_opacity` and `min_opacity`, repeatedly. One cycle goes max, then min, then back to max. The clip always starts at `max_opacity`.

```python
pulse_opacity(clip, min_opacity=0.3, max_opacity=1.0, speed=1.0, delay=0.0, cycles=None)
```

| Parameter | Type | Default | Meaning |
| --- | --- | --- | --- |
| `clip` | MoviePy clip | required | Text, image, color or video clip. |
| `min_opacity` | `0` to `1` | `0.3` | Lowest opacity in the pulse. |
| `max_opacity` | `0` to `1` | `1.0` | Highest opacity in the pulse. |
| `speed` | cycles per second | `1.0` | `1.0` is one full pulse every second, `0.5` is one every two seconds. |
| `delay` | seconds | `0.0` | Hold `max_opacity` this long before pulsing starts. |
| `cycles` | number or `None` | `None` | Play this many cycles, then hold `max_opacity`. `None` pulses until the clip ends. |

**Timeline for `min_opacity=0.2`, `speed=1`, `delay=0.5`, `cycles=2`:**

| Clip time (s) | Opacity | What happens |
| --- | --- | --- |
| 0.0 – 0.5 | 1.0 | Waiting during the delay. |
| 0.75 | 0.6 | Fading down. |
| 1.0 | 0.2 | Lowest point of the first cycle. |
| 1.25 | 0.6 | Fading back up. |
| 1.5 | 1.0 | First cycle finished. |
| 2.5 onward | 1.0 | Second cycle finished, holds at `max_opacity`. |

The fade uses a cosine curve, so it slows down at the top and bottom instead of changing speed abruptly. Use whole numbers for `cycles` to finish without a jump.

---

## flicker_opacity

Randomly dips the clip's opacity, like a faulty neon sign or a candle. The pattern is **repeatable**: the same `seed` always gives the same flicker, so re-rendering produces identical results.

```python
flicker_opacity(clip, min_opacity=0.2, max_opacity=1.0, rate=15.0,
                dip_chance=0.5, smooth=False, seed=0, delay=0.0, duration=None)
```

| Parameter | Type | Default | Meaning |
| --- | --- | --- | --- |
| `clip` | MoviePy clip | required | Any clip. |
| `min_opacity` | `0` to `1` | `0.2` | Opacity of the deepest dip. |
| `max_opacity` | `0` to `1` | `1.0` | Normal opacity between dips. |
| `rate` | changes per second | `15.0` | How often the random value changes. Higher is faster and more nervous. |
| `dip_chance` | `0` to `1` | `0.5` | Chance that a step dips at all. Low values give occasional flickers, `1.0` flickers constantly. |
| `smooth` | `True` / `False` | `False` | `False` jumps between values (faulty bulb), `True` blends between them (candle). |
| `seed` | number | `0` | Change it for a different pattern. |
| `delay` | seconds | `0.0` | Hold `max_opacity` this long before flickering starts. |
| `duration` | seconds or `None` | `None` | Flicker for this long, then hold `max_opacity`. `None` flickers until the clip ends. |

### How it works

1. Time is split into steps of length `1 / rate` seconds.
2. For each step, a seeded pseudo-random number decides whether it dips (`dip_chance`) and how deep (0 to 1).
3. Opacity is `max_opacity - (max_opacity - min_opacity) * depth`.
4. With `smooth=True`, depth is blended linearly between neighbouring steps instead of jumping.

With `smooth=True`, the first and last steps always have no dip, so the effect starts and ends on `max_opacity` without a jump. With `smooth=False`, ending is a hard cut back to `max_opacity`, which fits the hard-flicker look.

### Presets

| Look | `min_opacity` | `rate` | `dip_chance` | `smooth` |
| --- | --- | --- | --- | --- |
| Faulty neon sign | `0.05` | `18` | `0.45` | `False` |
| Candle | `0.5` | `8` | `1.0` | `True` |
| Occasional glitch | `0.0` | `25` | `0.15` | `False` |
| Dying lamp | `0.1` | `12` | `0.8` | `False` |

---

## apply_opacity_function

The shared helper behind both effects. Give it any function `opacity_func(t)` that returns a number from 0 to 1 and it applies it to the clip.

```python
apply_opacity_function(clip, opacity_func)
```

Example: a clip that fades in over 2 seconds.

```python
from opacity_animation import apply_opacity_function

clip = apply_opacity_function(clip, lambda t: min(t / 2, 1.0))
```

Example: a blink on and off every half second.

```python
clip = apply_opacity_function(clip, lambda t: 1.0 if int(t / 0.5) % 2 == 0 else 0.0)
```

---

## Examples

A full scene using the module from your main editing file:

```python
from moviepy import ColorClip, CompositeVideoClip
from opacity_animation import pulse_opacity, flicker_opacity

W, H = 1280, 720
DURATION = 6

bg = ColorClip(size=(W, H), color=(15, 15, 25), duration=DURATION)


def box(color, x, y):
    return ColorClip(size=(240, 240), color=color, duration=DURATION).with_position((x, y))


# 1. Smooth pulse: one full fade every second
pulse_box = pulse_opacity(box((255, 120, 0), 80, 240), min_opacity=0.2, speed=1.0)

# 2. Pulse three times (after a short delay), then hold at full opacity
pulse_three = pulse_opacity(
    box((0, 200, 140), 360, 240),
    min_opacity=0.1, speed=1.5, delay=0.5, cycles=3,
)

# 3. Hard flicker: like a faulty neon sign
neon = flicker_opacity(
    box((255, 60, 200), 640, 240),
    min_opacity=0.05, rate=18, dip_chance=0.45, smooth=False, seed=3,
)

# 4. Smooth flicker: like a candle
candle = flicker_opacity(
    box((255, 200, 60), 920, 240),
    min_opacity=0.5, rate=8, dip_chance=1.0, smooth=True, seed=7,
)

final = CompositeVideoClip([bg, pulse_box, pulse_three, neon, candle])
final.write_videofile("opacity_demo.mp4", fps=30)
```

### Combine with position animation

Opacity and position animations are independent, so apply both in any order:

```python
from position_animation import slide_in
from opacity_animation import pulse_opacity

title = slide_in(title, end_pos=(100, 300), frame_size=(W, H), from_side="left")
title = pulse_opacity(title, min_opacity=0.5, speed=1.2, delay=1.0)
```

The title slides in, then starts pulsing one second after the clip starts.

### Text and image clips

`TextClip` and PNG-based `ImageClip` already have masks. The helpers multiply those masks, so the shape of the text or logo is preserved.

```python
from moviepy import TextClip

text = TextClip(text="OPEN", font_size=120, color="white", font="Arial.ttf", duration=6)
text = flicker_opacity(text, min_opacity=0.1, rate=20, dip_chance=0.4, seed=5)
```

---

## Rules, Errors and Customization

### Rules to remember

- **`t` starts at the clip's own beginning.** After `.with_start(2)`, `t = 0` happens at second 2 of the final video, so `delay` is relative to the clip.
- **Give every clip a duration** before rendering, as in the examples.
- **Opacity is 0 to 1.** `0.0` is invisible and `1.0` is fully visible.
- **Rendering cost.** The mask is recalculated on every frame, so very large clips render a little slower than with a static opacity.
- **Version.** The module uses MoviePy 2.x names (`with_mask`, `transform`). On 1.x it will not work.

### Errors the module raises

| Mistake | Error |
| --- | --- |
| `min_opacity` or `max_opacity` outside 0 to 1 | `ValueError`. |
| `min_opacity` greater than `max_opacity` | `ValueError`. |
| `speed` or `rate` is 0 or less | `ValueError`. |
| `cycles` or `duration` is 0 or less | `ValueError`. |
| `dip_chance` outside 0 to 1 | `ValueError`. |
| `delay` is negative | `ValueError`. |

### Quick customization

| Goal | What to change |
| --- | --- |
| Gentle breathing glow | `pulse_opacity(..., min_opacity=0.6, speed=0.4)` |
| Fast attention blink | `pulse_opacity(..., min_opacity=0.0, speed=3)` |
| Pulse a few times, then stay | `cycles=3` |
| Different random pattern | Change `seed` |
| Calmer flicker | Lower `rate` or `dip_chance` |
| Flicker only for a moment | `flicker_opacity(..., duration=2)` |
| Your own effect | `apply_opacity_function(clip, your_function)` |
