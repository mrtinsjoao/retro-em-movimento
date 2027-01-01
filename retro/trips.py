"""Turns a Timeline into the story of a period: what moved, how, how far, and which places to name.

Privacy rule: home, work and every place with a long stay are drawn at the centre of their city, never
at the address. Distances still come from the real path.
"""
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import date, timedelta

import numpy as np

from .geo import distance_km, great_circle, mercator, mercator_array
from .timeline import TimelineError

GROUND = {"car", "bus", "train", "motorcycle", "bike", "walk"}
HOME_RADIUS_KM, STAY_RADIUS_KM = 12, 6
LONG_STAY_HOURS = 10


@dataclass
class Leg:
    start: object
    end: object
    origin: tuple
    target: tuple
    mode: str
    line_km: float
    km: float = 0.0

    @property
    def hours(self):
        return max((self.end - self.start).total_seconds() / 3600, 1 / 60)


@dataclass
class Block:
    """One continuous stretch of the animation: one mode of transport on one day."""
    mode: str
    day: date
    km: float = 0.0
    points: list = field(default_factory=list)
    path: object = None      # mercator coordinates, unwrapped across the date line
    along: object = None     # 0..1 progress at each path vertex
    weight: float = 0.0
    start: float = 0.0       # seconds into the video
    seconds: float = 0.0
    km_before: float = 0.0


@dataclass
class Label:
    name: str
    at: tuple
    hours: float
    flights: int = 0
    block: int = -1
    vertex: int = 0
    country: int | None = None
    seen: list = field(default_factory=list)  # the real stops behind this name

    @property
    def rank(self):
        return self.hours + 24 * self.flights


@dataclass
class Story:
    first: date
    last: date
    blocks: list
    labels: list
    km: float
    by_mode: dict
    flights: int
    countries: list     # world country indexes, in order of arrival
    connections: list


def local_day(moment, point):
    return (moment + timedelta(hours=round(point[1] / 15))).date()


# ---------- cleaning ----------
def _stream(timeline, first, last):
    events = list(timeline.points)
    for a in timeline.activities:
        events += [(a.start, a.origin), (a.end, a.target)]
    events = sorted(e for e in events if first <= local_day(*e) <= last)
    if len(events) < 2:
        days = [local_day(*e) for e in (timeline.points[:1] + timeline.points[-1:])]
        found = f" ({days[0]} … {days[-1]})" if days else ""
        raise TimelineError(f"No movement between {first} and {last}; the file covers{found or ' nothing'}. / "
                            f"Nenhum deslocamento entre {first} e {last}; o arquivo cobre{found or ' nada'}.")
    clean = [[events[0][0], events[0][0], events[0][1]]]  # arrival, departure, place
    for i, event in enumerate(events[1:], 1):
        jump = distance_km(clean[-1][2], event[1])
        if jump < 0.15:
            clean[-1][1] = event[0]  # still here: the next leg only starts now
            continue
        # GPS spike: far away, and back again within the next few readings
        ahead = [e for e in events[i + 1:i + 4] if (e[0] - event[0]).total_seconds() < 1800]
        if jump > 3 and any(distance_km(clean[-1][2], e[1]) < jump * .3 for e in ahead):
            continue
        clean.append([event[0], event[0], event[1]])
    return clean


def _mode(leg, activity, world):
    speed, km = leg.line_km / leg.hours, leg.line_km
    known = activity.mode if activity else None
    if known == "train" and speed < 400:
        return "train"
    if km > 150 and speed > 170 or km > 250 and speed > 130 or km > 600 and speed > 80:
        return "plane"
    if known == "plane" and (km > 60 or speed > 170):
        return "plane"
    if km > 20 and speed > 450:  # positions logged during a flight that Google did not recognise
        return "plane"
    if known == "ship" and max(km, activity.km) > 8 or km > 40 and speed < 75 and world.at_sea(leg.origin, leg.target):
        return "ship"
    if known in GROUND:
        return known
    return "car" if km > 1 else "walk"


def _legs(timeline, stream, world):
    legs, owners, raw, j = [], [], Counter(), 0
    acts = timeline.activities
    for (_, t0, a), (t1, _, b) in zip(stream, stream[1:]):
        middle = t0 + (t1 - t0) / 2
        while j < len(acts) and acts[j].end < middle:
            j += 1
        owner = j if j < len(acts) and acts[j].start <= middle else None
        leg = Leg(t0, t1, a, b, "", distance_km(a, b))
        leg.mode = _mode(leg, acts[owner] if owner is not None else None, world)
        legs.append(leg)
        owners.append(owner)
        raw[owner] += leg.line_km
    for leg, owner in zip(legs, owners):
        if leg.mode in ("walk", "bike") and owner is not None:
            # GPS jitter inflates walks, so trust Google's distance. For drives it is the opposite:
            # Google often reports only a fraction of a long drive, so the GPS path is kept.
            leg.km = leg.line_km * min(1.6, acts[owner].km / raw[owner]) if raw[owner] else 0
        elif owner is not None or leg.mode in ("plane", "ship") or leg.line_km > 1 or leg.line_km / leg.hours > 15:
            leg.km = leg.line_km
    return _merge_flights(legs, timeline)


def _merge_flights(legs, timeline):
    """A phone that logs positions in the air splits one flight into several legs: join them back."""
    landings = [a.end for a in timeline.activities if a.mode == "plane"]
    out = []
    for leg in legs:
        last = out[-1] if out else None
        if last and last.mode == leg.mode == "plane":
            stopped = (leg.start - last.end).total_seconds() > 1200 or any(abs((t - leg.start).total_seconds()) < 1800 for t in landings) or any(
                v.start <= leg.end and v.end >= leg.start and distance_km(v.at, leg.origin) < 15
                for v in timeline.visits)
            if not stopped:
                last.end, last.target, last.km = leg.end, leg.target, last.km + leg.km
                last.line_km = distance_km(last.origin, last.target)
                continue
        out.append(leg)
    for leg in out:
        if leg.mode == "plane" and leg.line_km < 100:
            leg.mode = "car"
    return out


# ---------- places ----------
def _stays(visits):
    """Groups visits closer than 5 km, longest first: [centre, hours, is_home_or_work]."""
    stays = []
    for v in sorted(visits, key=lambda v: v.start - v.end):
        hours = (v.end - v.start).total_seconds() / 3600
        stay = next((s for s in stays if distance_km(s[0], v.at) < 5), None)
        if stay:
            stay[1] += hours
            stay[2] |= v.kind != "other"
        else:
            stays.append([v.at, hours, v.kind != "other"])
    stays.sort(key=lambda s: -s[1])
    if stays:
        stays[0][2] = True  # wherever most of the time was spent is treated as home
    return stays


def _town(point, world):
    """A public position for a private place: its city centre, or a coarse ~10 km grid when remote."""
    i = world.city(point, 25)
    return tuple(world.cities[i]["at"]) if i is not None else (round(point[0], 1), round(point[1], 1))


class Privacy:
    def __init__(self, stays, world):
        private = [s for s in stays if s[2] or s[1] >= LONG_STAY_HOURS]
        self.centres = np.array([s[0] for s in private]).reshape(-1, 2)
        self.radius = np.array([HOME_RADIUS_KM if s[2] else STAY_RADIUS_KM for s in private])
        self.public = [_town(s[0], world) for s in private]

    def __call__(self, point):
        if not len(self.centres):
            return point
        north = (self.centres[:, 0] - point[0]) * 111.2
        east = ((self.centres[:, 1] - point[1] + 180) % 360 - 180) * 111.2 * np.cos(np.radians(point[0]))
        gap = np.hypot(north, east) - self.radius
        i = int(gap.argmin())
        return self.public[i] if gap[i] <= 0 else point


def _name(point, world, lang):
    i = world.city(point, 30)
    if i is not None:
        return world.cities[i][lang], tuple(world.cities[i]["at"])
    c = world.country(point)
    # Away from any known city, only a small country or island says something useful as a label.
    return (world.countries[c][lang], point) if c is not None and world.extent_km(c) < 900 else (None, point)


def _labels(stays, legs, world, privacy, lang, rename, hide, places):
    labels = {name: Label(name, at, 1000) for name, at in places.items()}
    airports = [p for leg in legs if leg.mode == "plane" for p in (leg.origin, leg.target)]
    for point, hours, flights in [(s[0], s[1], 0) for s in stays if s[1] >= 3] + [(p, 0, 1) for p in airports]:
        name, at = _name(point, world, lang)
        point = privacy(point)
        at = privacy(at)
        name = rename.get(name, name)
        if not name or name in hide:
            continue
        # a city known only by its airport is written at the airport, where the route ends
        label = labels.setdefault(name, Label(name, point if flights else at, 0))
        label.seen.append(point)
        label.hours += hours
        label.flights += flights
    for label in labels.values():
        label.country = world.country(label.at)
    return sorted(labels.values(), key=lambda x: -x.rank)[:45]


def _countries(visits, legs, world):
    """Countries with at least two hours on the ground; airport-only stops are reported as connections."""
    hours, order = defaultdict(float), []
    airports = [p for leg in legs if leg.mode == "plane" for p in (leg.origin, leg.target)]
    outside = defaultdict(float)
    for v in visits:
        index = world.country(v.at)
        if index is None:
            continue
        nation = world.nation(index)
        if nation not in order:
            order.append(nation)
        spent = (v.end - v.start).total_seconds() / 3600
        hours[nation] += spent
        if all(distance_km(v.at, p) > 8 for p in airports):
            outside[nation] += spent
    stayed = [c for c in order if hours[c] >= 2 and (outside[c] >= 1 or hours[c] >= 12)]
    return stayed, [c for c in order if c not in stayed]


# ---------- story ----------
def _runs(legs, privacy):
    """Consecutive legs of one mode on one day. A short change of ground mode does not start a new run."""
    runs = []
    for leg in legs:
        day = local_day(leg.start, leg.origin)
        last = runs[-1] if runs else None
        if last and last["day"] == day and leg.mode != "plane" and last["mode"] != "plane" and (
                last["mode"] == leg.mode):
            last["legs"].append(leg)
        else:
            runs.append({"mode": leg.mode, "day": day, "legs": [leg]})
    merged = []
    for run in runs:
        last = merged[-1] if merged else None
        km = sum(x.km for x in run["legs"])
        ground = run["mode"] in GROUND
        if last and last["day"] == run["day"] and ground and (
                last["mode"] in GROUND and (km < 30 or last["km"] < 30) or last["mode"] == "ship" and km < 5):
            last["legs"] += run["legs"]
            last["modes"][run["mode"]] += km
            last["km"] += km
            if last["mode"] in GROUND:
                last["mode"] = last["modes"].most_common(1)[0][0]
        else:
            merged.append({**run, "km": km, "modes": Counter({run["mode"]: km})})
    return merged


def _unwrap(path, x):
    """Shifts a path by whole worlds so that it continues from x (flights across the Pacific)."""
    path = path.copy()
    if x is not None:
        path[:, 0] += round(x - path[0, 0])
    steps = np.diff(path[:, 0])
    path[1:, 0] -= np.cumsum(np.round(steps))
    return path


def build(timeline, first, last, world, lang="pt", rename=None, hide=(), places=None,
          drop_countries=()):
    stream = _stream(timeline, first, last)
    legs = _legs(timeline, stream, world)
    visits = [v for v in timeline.visits if first <= local_day(v.start, v.at) <= last]
    stays = _stays(visits)
    privacy = Privacy(stays, world)
    labels = _labels(stays, legs, world, privacy, lang, rename or {}, set(hide), places or {})
    blocks, here, x, total = [], privacy(legs[0].origin), None, 0.0
    for run in _runs(legs, privacy):
        block = Block(run["mode"], min(max(run["day"], first), last), run["km"], [here])
        for leg in run["legs"]:
            target = privacy(leg.target)
            if distance_km(block.points[-1], target) > 1.5 or run["mode"] == "plane":
                block.points.append(target)
        here = block.points[-1]
        if block.mode == "plane" and distance_km(block.points[0], here) > 50:
            path = great_circle(block.points[0], here)
            block.weight = .30 * np.log1p(block.km / 80)
        else:
            path = mercator_array(block.points)
            drawn = sum(distance_km(a, b) for a, b in zip(block.points, block.points[1:]))
            scale, unit = (.32, 80) if block.mode == "ship" else (.15, 15)
            block.weight = .012 if drawn < 6 else scale * np.log1p(drawn / unit)
        block.path = _unwrap(path, x)
        x = block.path[-1, 0]
        steps = np.r_[0, np.cumsum(np.hypot(*np.diff(block.path, axis=0).T))] if len(path) > 1 else np.zeros(1)
        block.along = steps / steps[-1] if steps[-1] > 0 else steps
        block.km_before, total = total, total + block.km
        for label in labels:
            if label.block < 0:
                near = [i for i, p in enumerate(block.points) if distance_km(p, label.at) < 14
                        or any(distance_km(p, s) < 3 for s in label.seen)]
                if near:
                    label.block = len(blocks)
                    label.vertex = len(path) - 1 if block.mode == "plane" and near[0] else near[0]
        blocks.append(block)
    countries, connections = _countries(visits, legs, world)
    dropped = {n.casefold() for n in drop_countries}
    countries = [c for c in countries if not {world.countries[c][k].casefold() for k in ("pt", "en", "es")} & dropped]
    by_mode = Counter()
    for leg in legs:
        by_mode[leg.mode] += leg.km
    return Story(first, last, blocks, [x for x in labels if x.block >= 0], total, dict(by_mode),
                 sum(leg.mode == "plane" for leg in legs), countries, connections)
