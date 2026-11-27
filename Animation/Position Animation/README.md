# MoviePy Position Animation

Reusable **MoviePy 2.x** helpers that move any clip between points with easing and delay, so each animation in your editing file is one line.

![Python](https://img.shields.io/badge/python-3.9%2B-blue)
![MoviePy](https://img.shields.io/badge/moviepy-2.x-orange)

## Table of Contents

- [Requirements](#requirements)
- [Adding the Module to Your Project](#adding-the-module-to-your-project)
- [Quick Start](#quick-start)
- [How It Works](#how-it-works)
- [animate_position](#animate_position)
- [Easing Curves](#easing-curves)
- [animate_path](#animate_path)
- [Helpers](#helpers)
- [Examples](#examples)
- [Rules, Errors and Customization](#rules-errors-and-customization)

---

## Requirements

- Python 3.9 or newer
- MoviePy 2.x

```bash
pip install "moviepy>=2.0"
```

Check your version with `python -c "import moviepy; print(moviepy.__version__)"`. This module uses MoviePy 2.x names such as `with_position`. On 1.x it will not work.

---

## Adding the Module to Your Project

Choose the option that matches how your project is organized.

### Option A: Single file next to your script (simplest)

Copy `position_animation.py` into the same folder as your main editing file.

```
my-video-project/
├── main.py                  ← your editing file
└── position_animation.py    ← copied module
```

Then in `main.py`:

```python
from position_animation import animate_position
```

### Option B: Inside a package folder (recommended for many modules)

Keep all your tools in one package, grouped by module and feature. Each feature folder holds its code, docs and example together.

```
my-video-project/
├── main.py
└── moviekit/
    ├── __init__.py
    └── animation/
        ├── __init__.py
        └── position/
            ├── __init__.py      ← exposes the functions
            ├── code.py          ← this module (position_animation.py renamed)
            ├── docs.md          ← this README
            └── example.py
```

The `__init__.py` files can be empty, except the one in `position/`, which re-exports the functions so the import path stays short:

```python
# moviekit/animation/position/__init__.py
from .code import (
    animate_position, animate_path,
    slide_in, slide_out,
    center_x, center_y,
    EASINGS,
)
```

Then in `main.py`:

```python
from moviekit.animation.position import animate_position, slide_in
```

Run `main.py` from the `my-video-project` folder so Python can find `moviekit`.

### Option C: Clone once, reuse in every project

Keep your tools in one Git repository and use them from any video project on your computer.

```bash
git clone https://github.com/<your-username>/moviekit.git
cd moviekit
pip install -e .
```

`pip install -e .` needs a minimal `pyproject.toml` in the repository root:

```toml
[project]
name = "moviekit"
version = "0.1.0"
dependencies = ["moviepy>=2.0"]

[build-system]
requires = ["setuptools"]
build-backend = "setuptools.build_meta"
```

After this, `from moviekit.animation.position import animate_position` works from any folder, and edits you make in the repository apply immediately (editable install).

### Check that it works

```python
from moviekit.animation.position import EASINGS   # or: from position_animation import EASINGS
print(list(EASINGS))
```

You should see the six easing names, from `linear` to `ease_out_back`. If you get `ModuleNotFoundError`, run the script from the project root, or confirm the folder names match the import path.

---

## Quick Start

Once the module is added, import what you need. The examples below use the Option A path (`position_animation`); for Options B and C use `moviekit.animation.position` instead.

```python
from position_animation import (
    animate_position, animate_path,
    slide_in, slide_out,
    center_x, center_y,
    EASINGS,
)
```

| Name | What it does |
| --- | --- |
| `animate_position` | Moves a clip from point A to point B. |
| `animate_path` | Moves a clip through three or more points in order. |
| `slide_in` | Brings a clip in from off-screen to a target position. |
| `slide_out` | Sends a clip from its position off-screen. |
| `center_x`, `center_y` | Return the pixel position that centers a clip in the frame. |
| `EASINGS` | Dictionary of easing curves. Add your own here. |

Every function returns a new clip, so you can chain it with `with_start`, `with_duration`, effects, and `CompositeVideoClip`.

---

## How It Works

MoviePy moves a clip when you pass `with_position()` a function instead of a fixed value. MoviePy calls that function on every frame with `t`, the seconds since the clip started, and expects an `(x, y)` pixel tuple back.

```python
def position(t):
    return (x, y)

clip = clip.with_position(position)
```

Every helper in this module builds a `position(t)` for you in the same five steps:

```mermaid
flowchart LR
    A["time t"] --> B["progress<br/>p = (t - delay) / duration"]
    B --> C["clamp p<br/>to 0 - 1"]
    C --> D["apply easing<br/>p = ease(p)"]
    D --> E["interpolate<br/>x, y"]
    E --> F["clip position"]
```

1. **Pick an easing curve.** It reshapes progress without changing the start or end point.
2. **Convert time to progress.** `p = (t - delay) / duration`.
3. **Clamp progress to 0–1.** Before the delay the clip stays at the start; after the duration it stays at the end.
4. **Apply the easing.** `p = ease(p)`.
5. **Interpolate.** `x = sx + (ex - sx) * p`, and the same for `y`.

When `p = 0` the clip is at the start, when `p = 1` it is at the end, and in between it is on the straight line joining them.

---

## animate_position

Moves a clip from `start_pos` to `end_pos` and returns the animated clip.

```python
animate_position(clip, start_pos, end_pos, duration=1.0, delay=0.0, easing="ease_out")
```

| Parameter | Type | Default | Meaning |
| --- | --- | --- | --- |
| `clip` | MoviePy clip | required | Text, image, color or video clip. |
| `start_pos` | `(x, y)` pixels | required | Where the movement begins. |
| `end_pos` | `(x, y)` pixels | required | Where the movement ends. |
| `duration` | seconds | `1.0` | How long the movement takes. Must be above 0. |
| `delay` | seconds | `0.0` | Wait at `start_pos` before moving. |
| `easing` | string | `"ease_out"` | Any key of `EASINGS`. |

**Timeline for `delay=0.5` and `duration=1.2`:**

| Clip time (s) | What happens |
| --- | --- |
| 0.0 – 0.5 | The clip waits at `start_pos`. |
| 0.5 – 1.7 | The clip moves, shaped by the easing curve. |
| 1.7 onward | The clip rests at `end_pos`. |

---

## Easing Curves

An easing function takes progress `p` (0 to 1) and returns adjusted progress. It changes how the movement *feels*, not where it starts or ends.

| Name | Formula | Feel | Good for |
| --- | --- | --- | --- |
| `linear` | `p` | Constant speed, mechanical. | Scrolling credits, tickers. |
| `ease_in` | `p ** 3` | Starts slow, speeds up. | Objects leaving the screen. |
| `ease_out` | `1 - (1 - p) ** 3` | Starts fast, settles gently. | Objects entering the screen. |
| `ease_in_out` | cubic in, cubic out | Slow, fast, slow. | Moving between two visible points. |
| `ease_out_quad` | `1 - (1 - p) ** 2` | A softer `ease_out`. | Subtle UI-style motion. |
| `ease_out_back` | overshoots, then returns | Slight bounce past the target. | Playful pop-ins, logos. |

To add your own, put a new entry in the `EASINGS` dictionary. It must accept `p` and return a number.

```python
EASINGS["ease_in_quad"] = lambda p: p ** 2
```

---

## animate_path

Moves a clip through two or more points in order, using the same delay and easing options as `animate_position`.

```python
animate_path(clip, points, duration_per_segment=1.0, delay=0.0, easing="linear")
```

| Parameter | Meaning |
| --- | --- |
| `points` | List of `(x, y)` positions, at least 2. |
| `duration_per_segment` | Seconds spent on each leg between two points. |
| `delay` | Seconds to wait at the first point before moving. |
| `easing` | Applied to each leg separately, so the clip eases at every corner. |

Inside, the function finds the current leg with `int(local_t // duration_per_segment)`, computes progress within that leg, eases it, and interpolates between the two points. Past the last leg, the clip stays on the final point.

```python
clip = animate_path(
    clip,
    points=[(0, 0), (500, 0), (500, 400), (0, 400)],
    duration_per_segment=1.5,
)
```

This moves the clip right, down, then left, taking 1.5 seconds per side (4.5 seconds in total). Because easing restarts on every leg, use `linear` for a smooth continuous path and an ease for a stop-and-go feel.

---

## Helpers

The helpers cover the most common cases so you don't compute off-screen positions by hand.

| Function | Signature | Result |
| --- | --- | --- |
| `slide_in` | `slide_in(clip, end_pos, frame_size, from_side="left", duration=1.0, delay=0.0, easing="ease_out")` | Clip starts fully off-screen on the chosen side and slides to `end_pos`. |
| `slide_out` | `slide_out(clip, start_pos, frame_size, to_side="right", duration=1.0, delay=0.0, easing="ease_in")` | Clip leaves from `start_pos` to fully off-screen on the chosen side. |
| `center_x` | `center_x(clip, frame_width)` | `(frame_width - clip.w) / 2` |
| `center_y` | `center_y(clip, frame_height)` | `(frame_height - clip.h) / 2` |

`from_side` and `to_side` accept `"left"`, `"right"`, `"top"` and `"bottom"`. `frame_size` is `(W, H)` of your final video. The off-screen start uses the clip's own width or height, so the clip is never partly visible at frame 0.

---

## Examples

A full scene using the module from your main editing file:

```python
from moviepy import ColorClip, TextClip, CompositeVideoClip
from position_animation import animate_position, animate_path, slide_in, slide_out, center_x, center_y

W, H = 1280, 720
bg = ColorClip(size=(W, H), color=(20, 20, 30), duration=6)

# 1. Box slides in from the left and lands in the center
box = ColorClip(size=(300, 120), color=(255, 120, 0), duration=6)
box = slide_in(
    box,
    end_pos=(center_x(box, W), center_y(box, H)),
    frame_size=(W, H),
    from_side="left",
    duration=1.2,
    delay=0.5,
)

# 2. Title rises from the bottom with a small overshoot
title = TextClip(text="Hello World", font_size=70, color="white",
                 font="Arial.ttf", duration=6)
title = animate_position(
    title,
    start_pos=(center_x(title, W), H),
    end_pos=(center_x(title, W), 120),
    duration=0.9,
    easing="ease_out_back",
)

# 3. Small dot travels around a rectangle
dot = ColorClip(size=(30, 30), color=(80, 200, 255), duration=6)
dot = animate_path(dot, [(50, 50), (1200, 50), (1200, 650), (50, 650)],
                   duration_per_segment=1.5)

final = CompositeVideoClip([bg, box, title, dot])
final.write_videofile("output.mp4", fps=30)
```

The module also has a built-in demo: running `python position_animation.py` renders a short video, `demo.mp4`.

To stagger several clips, give each a slightly larger `delay`, for example 0.0, 0.2 and 0.4 seconds.

---

## Rules, Errors and Customization

### Rules to remember

- **`t` starts at the clip's own beginning.** After `.with_start(2)`, `t = 0` happens at second 2 of the final video, so `delay` is relative to the clip.
- **Positions are pixel numbers.** Strings like `"center"` don't work in a position function. Use `center_x` and `center_y`.
- **Give every clip a duration.** Set it on the clip, as in the examples, so the final video has a defined length.
- **Off-screen values are fine.** Negative values or values beyond the frame are how slide effects work.
- **Fonts.** `TextClip` in MoviePy 2.x needs a valid `font`; a path to a `.ttf` file is the most reliable.
- **Version.** The module uses 2.x names (`with_position`). In 1.x the equivalent is `set_position`.

### Errors the module raises

| Mistake | Error |
| --- | --- |
| Easing name not in `EASINGS` | `ValueError` listing the valid names. |
| `duration` or `duration_per_segment` is 0 or less | `ValueError`. |
| `animate_path` given fewer than 2 points | `ValueError`. |
| `from_side` or `to_side` not left, right, top or bottom | `ValueError` listing the valid sides. |

### Quick customization

| Goal | What to change |
| --- | --- |
| Slide in from the top | `slide_in(..., from_side="top")` |
| Snappy pop-in | `duration` 0.3 to 0.5 with `ease_out` |
| Slow, soft move | Larger `duration` with `ease_in_out` |
| Playful landing | `easing="ease_out_back"` |
| New motion curve | Add a function to `EASINGS` |
