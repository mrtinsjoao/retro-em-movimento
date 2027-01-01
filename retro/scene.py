"""Plans the video before anything is drawn: timing, camera and which labels are visible in each frame."""
import math
from collections import Counter, defaultdict
from dataclasses import dataclass

import numpy as np

from .geo import distance_km, km_per_unit, mercator

W, H, FPS = 1080, 1920, 30
MIN_VIEW_KM = 300            # never closer than this: streets and homes stay unreadable
INTRO, OUTRO = 0.8, 5.6


@dataclass(frozen=True)
class Layout:
    """Where things go on the 1080 x 1920 screen."""
    center: tuple        # where the camera points
    half: tuple          # half of the area the traveller can use
    names: tuple         # left, top, right, bottom limits for place names
    names_end: int       # bottom limit once the closing numbers are on screen
    end_half: tuple      # half of the area for the whole route in the closing map
    end_lift: int        # how far above the centre the closing map goes
    face: str            # typeface family of the map
    label: int           # size of place names
    small: int           # size of country and sea names
    theme: str           # default colours
    title: str           # which default title to use


END_NAMES = 14  # the closing map names the most important places that fit

LAYOUTS = {
    "painel": Layout((540, 880), (430, 543), (58, 270, 1022, 1490), 1190, (420, 400), 160, "Inter", 25, 23, "classico", "panel"),
    "tela": Layout((540, 950), (400, 470), (24, 360, 1056, 1530), 1240, (450, 340), 170, "Barlow", 31, 26, "noite", "title"),
}


@dataclass
class Scene:
    story: object
    lang: str
    layout: str
    theme: str
    title: str
    frames: int
    travel_end: float
    camera: object      # per frame: x, y, log(view width in mercator units)
    traveller: object   # per frame: x, y
    labels: list        # per frame: (name, lat, lon, side, alpha)
    months: list        # [(year, month)] in the period


def months_between(first, last):
    out, year, month = [], first.year, first.month
    while (year, month) <= (last.year, last.month):
        out.append((year, month))
        year, month = (year, month + 1) if month < 12 else (year + 1, 1)
    return out


def _timing(blocks, seconds):
    """Every month that has movement stays long enough to be read."""
    scale = seconds / sum(b.weight for b in blocks)
    for b in blocks:
        b.seconds = b.weight * scale
    count = len({(b.day.year, b.day.month) for b in blocks})
    floor = min(1.35, seconds / count * .5)
    for _ in range(30):
        month = Counter()
        for b in blocks:
            month[b.day.year, b.day.month] += b.seconds
        for b in blocks:
            b.seconds *= max(1, floor / month[b.day.year, b.day.month])
        fix = seconds / sum(b.seconds for b in blocks)
        for b in blocks:
            b.seconds *= fix
    clock = INTRO
    for b in blocks:
        b.start, clock = clock, clock + b.seconds


def position(blocks, starts, t):
    """(block index, progress 0..1, mercator position) at second t."""
    i = int(np.clip(np.searchsorted(starts, t, side="right") - 1, 0, len(blocks) - 1))
    b = blocks[i]
    f = float(np.clip((t - b.start) / max(b.seconds, 1e-6), 0, 1))
    if b.mode == "plane":
        f = .55 * f + .45 * f * f * (3 - 2 * f)
    if len(b.path) < 2:
        return i, f, b.path[0]
    return i, f, np.array([np.interp(f, b.along, b.path[:, 0]), np.interp(f, b.along, b.path[:, 1])])


def _fit(low, high, half):
    return max((high[0] - low[0]) * W / (2 * half[0]), (high[1] - low[1]) * W / (2 * half[1]))


def _smooth(values, kernel):
    r = len(kernel) // 2
    return np.convolve(np.pad(values, r, mode="edge"), kernel, "valid")


def _camera(story, traveller, frames, moving, layout):
    target = np.zeros((frames, 3))
    for f in range(frames):
        window = traveller[max(0, min(f, moving) - int(1.3 * FPS)):min(moving, f + int(1.1 * FPS)) + 1]
        low, high = window.min(0), window.max(0)
        middle = (low + high) / 2
        target[f] = *middle, math.log(max(_fit(low, high, layout.half), MIN_VIEW_KM / km_per_unit(middle[1])))
    sigma = .36 * FPS
    reach = np.arange(-int(3 * sigma), int(3 * sigma) + 1)
    bell = np.exp(-.5 * (reach / sigma) ** 2)
    camera = np.stack([_smooth(target[:, i], bell / bell.sum()) for i in range(3)], 1)
    # keep the traveller inside the free area when the smoothing lags behind
    off = np.abs(traveller - camera[:, :2])
    lag = np.maximum(np.log(np.maximum(off[:, 0] * W / layout.half[0], off[:, 1] * W / layout.half[1]) + 1e-12) - camera[:, 2], 0)
    r = FPS // 2
    lag = np.array([lag[max(0, i - r):i + r + 1].max() for i in range(frames)])
    hann = np.hanning(2 * r + 1)
    camera[:, 2] += _smooth(lag, hann / hann.sum())
    # ease out to the whole route, placed above the closing numbers
    every = np.vstack([b.path for b in story.blocks])
    low, high = every.min(0), every.max(0)
    middle = (low + high) / 2
    width = max(_fit(low, high, layout.end_half), MIN_VIEW_KM / km_per_unit(middle[1]))
    last = np.array([middle[0], middle[1] + width * layout.end_lift / W, math.log(width)])
    u = np.clip((np.arange(frames) - moving) / (2. * FPS), 0, 1)
    u = (u ** 3 * (u * (6 * u - 15) + 10))[:, None]
    start_width = np.exp(camera[:, 2:])
    now = np.exp(camera[:, 2:] * (1 - u) + last[2] * u)
    change = width - start_width
    pan = np.where(np.abs(change) > 1e-9, (now - start_width) / np.where(change == 0, 1, change), u)
    return np.hstack([camera[:, :2] * (1 - pan) + last[:2] * pan, np.log(now)])


def to_screen(camera, center, x, y, wrap=False):
    cx, cy, log_width = camera
    scale = W / math.exp(log_width)
    if wrap:
        x = x + round(cx - x)
    return (x - cx) * scale + center[0], (y - cy) * scale + center[1]


def label_box(side, x, y, width, push=0.0):
    """Box of a place name; `push` moves it away from the dot to make room for the vehicle."""
    return {"r": (x + 17 + push, y - 18, width, 36), "l": (x - 17 - push - width, y - 18, width, 36),
            "b": (x - width / 2, y + 14 + push, width, 36), "t": (x - width / 2, y - 50 - push, width, 36)}[side]


def _labels(story, camera, frames, travel_end, widths, layout):
    """Places names without overlaps. A label keeps its side while it fits, and fades when it must move."""
    shown_at = {}
    for label in story.labels:
        b = story.blocks[label.block]
        shown_at[label.name] = b.start + b.seconds * float(b.along[min(label.vertex, len(b.along) - 1)])
    last_stop = max(story.labels, key=lambda x: shown_at[x.name], default=None)
    here = story.blocks[-1].points[-1]
    final = min(story.labels, key=lambda x: distance_km(x.at, here), default=last_stop)
    best = {}  # the closing map names at least one place per country, if it fits
    for label in sorted(story.labels, key=lambda x: -x.rank):
        best.setdefault(label.country, label.name)
    alpha, side, out = defaultdict(float), {}, []
    for f in range(frames):
        t, ending, taken, now = f / FPS, f / FPS >= travel_end, [], set()
        left, top, right, bottom = layout.names
        if t > travel_end + 1.4:
            bottom = layout.names_end
        ready = [x for x in story.labels if shown_at[x.name] <= t]
        ready.sort(key=lambda x: (not (ending and x is final), (best[x.country] != x.name) if ending else alpha[x.name] < .5, -x.rank))
        if f == int((travel_end + 1.4) * FPS):
            side.clear()  # the closing map is laid out from scratch, most important names first
        for x in ready:
            if ending and len(now) == END_NAMES:
                break
            sx, sy = to_screen(camera[f], layout.center, *mercator(*x.at), wrap=True)
            width = widths[x.name]
            if not (left < sx < right and top < sy < bottom):
                continue
            favourite = side.get(x.name, "r")
            for s in [favourite] + [s for s in "rlbt" if s != favourite]:
                box = label_box(s, sx, sy, width)
                if box[0] < left or box[0] + width > right or box[1] < top or box[1] + 36 > bottom:
                    continue
                if any(box[0] < o[0] + o[2] + 8 and o[0] < box[0] + width + 8
                       and box[1] < o[1] + o[3] + 2 and o[1] < box[1] + 38 for o in taken):
                    continue
                if x.name in side and side[x.name] != s and alpha[x.name] > .25:
                    alpha[x.name] = 0
                side[x.name] = s
                taken += [box, (sx - 7, sy - 7, 14, 14)]
                now.add(x.name)
                break
        frame = []
        for x in story.labels:
            a = alpha[x.name] = min(1, alpha[x.name] + .14) if x.name in now else max(0, alpha[x.name] - .2)
            if a > 0 and x.name in side:
                frame.append((x.name, *x.at, side[x.name], a))
        out.append(frame)
    return out


def plan(story, lang, layout_name, theme, title, duration, measure):
    """`measure(text)` returns the width in pixels of a place name."""
    layout = LAYOUTS[layout_name]
    travel = min(duration - INTRO - OUTRO, max(10., 4.5 * sum(b.weight for b in story.blocks)))
    _timing(story.blocks, travel)
    travel_end = INTRO + travel
    frames = int((travel_end + OUTRO) * FPS)
    moving = int(travel_end * FPS)
    starts = [b.start for b in story.blocks]
    traveller = np.array([position(story.blocks, starts, f / FPS)[2] for f in range(frames)])
    camera = _camera(story, traveller, frames, moving, layout)
    labels = _labels(story, camera, frames, travel_end, {x.name: measure(x.name) for x in story.labels}, layout)
    return Scene(story, lang, layout_name, theme, title, frames, travel_end, camera, traveller, labels,
                 months_between(story.first, story.last))
