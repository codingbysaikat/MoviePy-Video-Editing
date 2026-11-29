# MoviePy Opacity Animation

Reusable **MoviePy 2.x** helpers that animate a clip's opacity over time: **Fade In**, **Fade Out**, **Crossfade**, **Staggered Fade**, **Fade Through Black**, **Pulse** and **Flicker**, each in one line.

![Python](https://img.shields.io/badge/python-3.9%2B-blue)
![MoviePy](https://img.shields.io/badge/moviepy-2.x-orange)

## Table of Contents

- [Requirements](#requirements)
- [Adding the Module to Your Project](#adding-the-module-to-your-project)
- [Quick Start](#quick-start)
- [How It Works](#how-it-works)
- [Easing](#easing)
- [fade_in](#fade_in)
- [fade_out](#fade_out)
- [crossfade](#crossfade)
- [fade_through_black](#fade_through_black)
- [staggered_fade](#staggered_fade)
- [pulse_opacity](#pulse_opacity)
- [flicker_opacity](#flicker_opacity)
- [apply_opacity_function](#apply_opacity_function)
- [on_background](#on_background)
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
from opacity_animation import (
    fade_in, fade_out, crossfade, staggered_fade, fade_through_black,
    pulse_opacity, flicker_opacity, apply_opacity_function, on_background,
)
```

Run your script from the `my-video-project` folder. If you get `ModuleNotFoundError: opacity_animation`, the file is not in the same folder as the script you are running.

---

## Quick Start

```python
title = fade_in(title, duration=1.0)                       # appear
title = fade_out(title, duration=1.0)                      # disappear at the end
scene = crossfade([clip_a, clip_b], duration=1.0)          # dissolve A into B
scene = fade_through_black(clip_a, clip_b, duration=1.5)   # A, black, B
lines = staggered_fade([line1, line2, line3], stagger=0.3) # one after another
logo  = pulse_opacity(logo, min_opacity=0.4, speed=1.5)    # breathing glow
sign  = flicker_opacity(sign, min_opacity=0.1, rate=18)    # neon flicker
video = on_background(title)                               # make the opacity visible in the export
```

| Name | What it does | Returns |
| --- | --- | --- |
| `fade_in` | Invisible to visible. | One clip |
| `fade_out` | Visible to invisible. | One clip |
| `crossfade` | Dissolves from each clip into the next, with overlap. | One clip (longer or shorter than the inputs, see below) |
| `fade_through_black` | Clip A fades to black, then clip B fades up from black. | One clip |
| `staggered_fade` | Fades a list of clips in or out one after another. | A list of clips |
| `pulse_opacity` | Smoothly fades between a high and a low opacity, repeatedly. | One clip |
| `flicker_opacity` | Randomly dips opacity, like a faulty neon sign or a candle. | One clip |
| `apply_opacity_function` | Applies any function of time as opacity. | One clip |
| `on_background` | Puts a clip on a solid color so its animated opacity shows when exported. | One clip |

Every function returns new clips and leaves the originals unchanged, so you can chain them with `with_start`, `with_duration`, position animations and `CompositeVideoClip`.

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

1. **Find the mask.** If the clip has none, such as a `ColorClip` or a video file, a fully opaque mask is created.
2. **Evaluate the animation.** Each effect turns `t` into a number from 0 to 1.
3. **Multiply.** The mask becomes `mask * opacity(t)` on every frame.

Because the existing mask is kept, partly transparent clips such as PNG logos stay correct: a pixel that is 50% transparent at opacity 1.0 becomes 25% visible at opacity 0.5.

**Important: put the clip on a background before exporting.** MoviePy ignores a clip's mask when it writes a file. A faded clip exported on its own looks fully visible, with no fade. The fade shows only when the clip is composited over something:

```python
final = CompositeVideoClip([background, faded_clip])   # fade is visible
final = on_background(faded_clip)                      # same, for a single clip
```

The examples below already do this. `crossfade` and `fade_through_black` handle it themselves, because their first clip or black background sits underneath.

**Transitions combine clips.** `crossfade` and `fade_through_black` need two or more clips, so they place them on a timeline and return one combined clip. `staggered_fade` returns a list, because the items usually sit at different positions on screen and you place them in your own `CompositeVideoClip`.

---

## Easing

The fade effects (`fade_in`, `fade_out`, `crossfade`, `fade_through_black`, `staggered_fade`) accept an `easing` option. It shapes how the opacity changes during the fade, without changing when the fade starts or ends.

| Name | Feel |
| --- | --- |
| `linear` | Constant speed. The default for most fades. |
| `ease_in` | Starts slowly, then speeds up. |
| `ease_out` | Starts quickly, then settles gently. |
| `ease_in_out` | Slow, fast, slow. The most natural for dissolves. |

You can add your own by putting a function in the `EASINGS` dictionary. It must accept progress `p` (0 to 1) and return a number from 0 to 1.

```python
from opacity_animation import EASINGS

EASINGS["ease_in_quad"] = lambda p: p ** 2
```

---

## fade_in

Fades the clip in from invisible to `max_opacity`. The clip stays invisible until `delay`, then fades in over `duration`.

```python
fade_in(clip, duration=1.0, delay=0.0, easing="linear", max_opacity=1.0)
```

| Parameter | Type | Default | Meaning |
| --- | --- | --- | --- |
| `clip` | MoviePy clip | required | Any clip. |
| `duration` | seconds | `1.0` | How long the fade takes. Must be above 0. |
| `delay` | seconds | `0.0` | Stay invisible this long before the fade starts. |
| `easing` | string | `"linear"` | One of the easing names above. |
| `max_opacity` | `0` to `1` | `1.0` | Opacity reached at the end. Use `0.8` for a fade to a slightly see-through result. |

**Timeline for `duration=1.0`, `delay=0.5`:**

| Clip time (s) | Opacity | What happens |
| --- | --- | --- |
| 0.0 – 0.5 | 0.0 | Invisible, waiting. |
| 1.0 | 0.5 | Halfway through the fade. |
| 1.5 onward | 1.0 | Fully visible. |

---

## fade_out

Fades the clip out from `max_opacity` to invisible.

```python
fade_out(clip, duration=1.0, start=None, easing="linear", max_opacity=1.0)
```

| Parameter | Type | Default | Meaning |
| --- | --- | --- | --- |
| `clip` | MoviePy clip | required | Any clip. |
| `duration` | seconds | `1.0` | How long the fade takes. |
| `start` | seconds or `None` | `None` | When the fade begins, counted from the clip's start. `None` makes the fade finish exactly at the end of the clip, so the clip needs a duration. |
| `easing` | string | `"linear"` | One of the easing names above. |
| `max_opacity` | `0` to `1` | `1.0` | Opacity before the fade starts. |

**Timeline for a 4-second clip with `duration=1.0` and no `start`:**

| Clip time (s) | Opacity | What happens |
| --- | --- | --- |
| 0.0 – 3.0 | 1.0 | Fully visible. |
| 3.5 | 0.5 | Halfway through the fade. |
| 4.0 | 0.0 | Invisible at the very end. |

Use `fade_in` and `fade_out` together on the same clip for a clip that appears and disappears:

```python
title = fade_out(fade_in(title, 1.0), 1.0)
```

---

## crossfade

Dissolves from each clip into the next. The next clip fades in **on top of** the previous one while the previous one is still playing, so there is no dip in brightness.

```python
crossfade(clips, duration=1.0, easing="linear")
```

| Parameter | Type | Default | Meaning |
| --- | --- | --- | --- |
| `clips` | list of clips | required | Two or more clips, each with a duration. |
| `duration` | seconds | `1.0` | How long neighbouring clips overlap. Must not be longer than any clip. |
| `easing` | string | `"linear"` | One of the easing names above. `ease_in_out` is a good choice. |

**Length of the result:** the sum of all clip lengths, minus `duration` for every join. Two 3-second clips with `duration=1.0` give a 5-second clip.

```
time →      0s        2s   3s        5s
clip A      [=============]
clip B                [~~~|=========]
                      ^ overlap = duration
```

Best with opaque clips (normal videos and images) of the same size. For clips with transparency, use `fade_out` on the first and `fade_in` on the second instead.

**Mix at three moments** for red A, blue B, `duration=1.0`:

| Clip time (s) | What you see |
| --- | --- |
| 2.0 | Only A. The overlap has just begun. |
| 2.5 | Half A, half B. |
| 3.0 | Only B. A has ended. |

---

## fade_through_black

Fades clip A out to black, then fades clip B in from black. The two clips do **not** overlap: B starts when A ends.

```python
fade_through_black(clip_a, clip_b, duration=1.0, hold=0.0, color=(0, 0, 0), easing="linear")
```

| Parameter | Type | Default | Meaning |
| --- | --- | --- | --- |
| `clip_a`, `clip_b` | MoviePy clips | required | Clips with a duration, ideally the same size. |
| `duration` | seconds | `1.0` | Total length of the transition. The first half fades A out, the second half fades B in. |
| `hold` | seconds | `0.0` | Extra time of pure black between the two clips. |
| `color` | `(r, g, b)` | `(0, 0, 0)` | The color to fade through. Use `(255, 255, 255)` for a fade through white. |
| `easing` | string | `"linear"` | One of the easing names above. |

**Length of the result:** clip A + `hold` + clip B. The transition happens inside the clips (their last and first half-durations), so it does not add time.

```
time →      0s       2.5s  3s  3.5s  4s        6.5s
clip A      [=========~~~~]
black                      [hold]
clip B                          [~~~~=========]
                 duration = 1.0, hold = 0.5
```

---

## staggered_fade

Fades a list of clips in (or out) one after another. Good for list items, letters, icons and cards.

```python
staggered_fade(clips, stagger=0.2, fade_duration=0.8, delay=0.0,
               mode="in", easing="ease_out", reverse=False, max_opacity=1.0)
```

| Parameter | Type | Default | Meaning |
| --- | --- | --- | --- |
| `clips` | list of clips | required | Give each its own position and duration. |
| `stagger` | seconds | `0.2` | Time between the start of one fade and the next. |
| `fade_duration` | seconds | `0.8` | How long each individual fade takes. |
| `delay` | seconds | `0.0` | Time before the first fade starts. |
| `mode` | `"in"` or `"out"` | `"in"` | Appear or disappear. |
| `easing` | string | `"ease_out"` | One of the easing names above. |
| `reverse` | `True` / `False` | `False` | `True` starts with the last clip instead of the first. |
| `max_opacity` | `0` to `1` | `1.0` | Opacity of a fully visible clip. |

It returns a list in the **same order** you gave, so you can place it directly in a composite:

```python
items = staggered_fade([line1, line2, line3], stagger=0.3)
final = CompositeVideoClip([bg, *items])
```

**Timeline for 3 clips, `stagger=0.5`, `fade_duration=1.0`, `easing="linear"`:**

| Clip | Starts fading | Fully visible |
| --- | --- | --- |
| 1st | 0.0 s | 1.0 s |
| 2nd | 0.5 s | 1.5 s |
| 3rd | 1.0 s | 2.0 s |

With `mode="out"`, each clip stays visible until its turn and then fades away. Each clip keeps its own start time, so the delay and stagger are counted from the start of each clip.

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

The shared helper behind every effect. Give it any function `opacity_func(t)` that returns a number from 0 to 1 and it applies it to the clip.

```python
apply_opacity_function(clip, opacity_func)
```

Example: a blink on and off every half second.

```python
from opacity_animation import apply_opacity_function

clip = apply_opacity_function(clip, lambda t: 1.0 if int(t / 0.5) % 2 == 0 else 0.0)
```

---

## on_background

Places a clip on a solid color so its animated opacity is visible when you export or preview it as a single clip.

```python
on_background(clip, color=(0, 0, 0))
```

| Parameter | Type | Default | Meaning |
| --- | --- | --- | --- |
| `clip` | MoviePy clip | required | A clip with a duration, usually one returned by `fade_in`, `fade_out`, `pulse_opacity` and similar. |
| `color` | `(r, g, b)` | `(0, 0, 0)` | Background color. |

```python
from opacity_animation import fade_in, fade_out, on_background

title = fade_out(fade_in(title, 1.0), 1.0)
final = on_background(title, color=(15, 15, 25))
final.write_videofile("title.mp4", fps=30)
```

Without `on_background`, `title.write_videofile(...)` would export a title that never fades.

---

## Examples

### Three scenes with different transitions

```python
from moviepy import ColorClip
from opacity_animation import crossfade, fade_through_black, fade_in, fade_out, on_background

W, H = 1280, 720

# Placeholder scenes. With real footage use VideoFileClip("scene1.mp4") etc.
scene1 = ColorClip(size=(W, H), color=(200, 60, 40), duration=4)
scene2 = ColorClip(size=(W, H), color=(40, 90, 200), duration=4)
scene3 = ColorClip(size=(W, H), color=(40, 160, 90), duration=4)

# Scene 1 dissolves into scene 2 (overlap of 1 second)
part_one = crossfade([scene1, scene2], duration=1.0, easing="ease_in_out")

# Then fade through black into scene 3 (1.5 second transition, 0.3 s of pure black)
movie = fade_through_black(part_one, scene3, duration=1.5, hold=0.3)

# Fade the whole movie in at the start and out at the end.
# on_background makes the fades visible in the exported file.
movie = on_background(fade_out(fade_in(movie, 1.0), 1.0))

movie.write_videofile("movie.mp4", fps=30)
```

Length: part one is 4 + 4 - 1 = 7 seconds, and the final movie is 7 + 0.3 + 4 = 11.3 seconds.

### Staggered title lines

```python
from moviepy import ColorClip, TextClip, CompositeVideoClip
from opacity_animation import staggered_fade

W, H = 1280, 720
DURATION = 6

bg = ColorClip(size=(W, H), color=(15, 15, 25), duration=DURATION)

texts = ["First line", "Second line", "Third line"]
lines = [
    TextClip(text=t, font_size=70, color="white", font="Arial.ttf", duration=DURATION)
    .with_position((100, 200 + i * 120))
    for i, t in enumerate(texts)
]

lines = staggered_fade(lines, stagger=0.4, fade_duration=0.9, delay=0.5)

final = CompositeVideoClip([bg, *lines])
final.write_videofile("lines.mp4", fps=30)
```

The lines appear one after another, 0.4 seconds apart, starting after half a second.

### Pulse and flicker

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
from opacity_animation import fade_in, pulse_opacity

title = slide_in(title, end_pos=(100, 300), frame_size=(W, H), from_side="left")
title = fade_in(title, duration=0.8)
title = pulse_opacity(title, min_opacity=0.5, speed=1.2, delay=2.0)
```

The title slides in while fading in, then starts pulsing two seconds after the clip starts.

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

- **`t` starts at the clip's own beginning.** After `.with_start(2)`, `t = 0` happens at second 2 of the final video, so `delay` and `start` are relative to the clip.
- **Give every clip a duration** before rendering. `fade_out` with no `start`, `crossfade` and `fade_through_black` require it.
- **Opacity is 0 to 1.** `0.0` is invisible and `1.0` is fully visible.
- **Export on a background.** MoviePy drops a clip's mask when writing a file, so use a `CompositeVideoClip` with a background or `on_background(clip)`, otherwise the fade will not show.
- **Same size for transitions.** `crossfade` and `fade_through_black` use the size of the first clip. Resize the others with `resized(...)` if they differ.
- **Audio.** The fades change only the picture. Audio is mixed as it is, so fade it separately if you want it to follow (for example with `afx.AudioFadeIn` and `afx.AudioFadeOut`).
- **Rendering cost.** The mask is recalculated on every frame, so very large clips render a little slower than with a static opacity.
- **Version.** The module uses MoviePy 2.x names (`with_mask`, `transform`). On 1.x it will not work.

### Errors the module raises

| Mistake | Error |
| --- | --- |
| `duration`, `fade_duration`, `speed`, `rate` or `cycles` is 0 or less | `ValueError`. |
| `min_opacity` or `max_opacity` outside 0 to 1 | `ValueError`. |
| `min_opacity` greater than `max_opacity` | `ValueError`. |
| `dip_chance` outside 0 to 1 | `ValueError`. |
| `delay`, `start`, `hold` or `stagger` is negative | `ValueError`. |
| Easing name not in `EASINGS` | `ValueError` listing the valid names. |
| `fade_out` fade longer than the clip, or a clip with no duration | `ValueError`. |
| `crossfade` with fewer than 2 clips, or overlap longer than a clip | `ValueError`. |
| `fade_through_black` with half the duration longer than a clip | `ValueError`. |
| `on_background` given a clip with no duration | `ValueError`. |
| `staggered_fade` with an empty list or a `mode` other than `"in"` and `"out"` | `ValueError`. |

### Quick customization

| Goal | What to change |
| --- | --- |
| Softer dissolve | `crossfade(..., easing="ease_in_out")` |
| Fade through white instead of black | `fade_through_black(..., color=(255, 255, 255))` |
| Longer dark pause between scenes | Increase `hold` |
| Items appear from last to first | `staggered_fade(..., reverse=True)` |
| Items disappear one by one | `staggered_fade(..., mode="out")` |
| Slightly see-through result | `fade_in(..., max_opacity=0.8)` |
| Gentle breathing glow | `pulse_opacity(..., min_opacity=0.6, speed=0.4)` |
| Different random flicker | Change `seed` |
| Your own effect | `apply_opacity_function(clip, your_function)` |