"""Writes a Timeline file for a person who does not exist, in the iPhone or the Android format.

Every place is a public city centre. It is used by --demo and by the tests.
"""
import json
import math
import random
from datetime import datetime, timedelta, timezone

from .geo import distance_km

CITY = {
    "recife": (-8.05, -34.90), "olinda": (-8.01, -34.855), "joao pessoa": (-7.12, -34.86), "natal": (-5.79, -35.21),
    "fortaleza": (-3.73, -38.53), "salvador": (-12.97, -38.50), "lisboa": (38.72, -9.14), "porto": (41.15, -8.61),
    "madri": (40.42, -3.70), "buenos aires": (-34.60, -58.38), "montevideu": (-34.90, -56.19), "manaus": (-3.10, -60.02),
    "maceio": (-9.65, -35.73), "los angeles": (34.05, -118.24),
    "panama": (8.98, -79.52), "caruaru": (-8.28, -35.97),
}
HOME = (-8.0476, -34.9113)
# month, day, destination, mode, nights
TRIPS = [
    (1, 9, "olinda", "car", 0), (1, 23, "natal", "car", 2), (2, 12, "salvador", "plane", 5), (3, 6, "caruaru", "bus", 1),
    (4, 2, "lisboa", "plane", 3), (4, 5, "porto", "train", 2), (4, 7, "madri", "plane", 3), (5, 15, "joao pessoa", "car", 1),
    (6, 20, "caruaru", "car", 2), (7, 4, "manaus", "plane", 6), (8, 14, "maceio", "car", 2), (9, 3, "buenos aires", "plane", 4),
    (9, 7, "montevideu", "ship", 2), (10, 10, "fortaleza", "car", 3), (11, 2, "los angeles", "plane", 4),
    (11, 7, "panama", "plane", 3), (12, 19, "natal", "car", 3),
]
STAYS_AWAY = {(4, 2), (4, 5), (9, 3), (11, 2)}  # the next trip starts from there
SPEED = {"car": 75, "bus": 60, "train": 190, "plane": 780, "ship": 45, "walk": 4.5}
TYPE = {"car": "in passenger vehicle", "bus": "in bus", "train": "in train", "plane": "flying", "ship": "in ferry", "walk": "walking"}


def _segments(year, seed):
    dice = random.Random(seed)
    clock, here, out = datetime(year, 1, 1, 9, tzinfo=timezone.utc), HOME, []

    def stay(until, kind="Unknown"):
        nonlocal clock
        while until - clock > timedelta(hours=1):
            stop = min(until, clock + timedelta(hours=20))
            out.append(("visit", clock, stop, here, kind))
            clock = stop

    def go(target, mode):
        nonlocal clock, here
        km = distance_km(here, target)
        end = clock + timedelta(hours=km / SPEED[mode] + .2)
        out.append(("activity", clock, end, here, target, mode, km * 1000))
        if mode != "plane":
            steps, bend = max(2, int(km / 4)), dice.uniform(-.06, .06)
            path = []
            for i in range(steps + 1):
                f = i / steps
                sway = math.sin(math.pi * f) * bend + (dice.uniform(-.0015, .0015) + .012 * math.sin(f * 21)) * (0 < i < steps)
                path.append((clock + (end - clock) * f, (here[0] + (target[0] - here[0]) * f - (target[1] - here[1]) * sway,
                                                         here[1] + (target[1] - here[1]) * f + (target[0] - here[0]) * sway)))
            out.append(("path", clock, end, path))
        clock, here = end, target

    for month, day, place, mode, nights in TRIPS:
        leave = datetime(year, month, day, 11, tzinfo=timezone.utc)
        if here == HOME:
            while leave - clock > timedelta(days=4):  # an ordinary errand in town
                stay(clock + timedelta(days=3), "Home")
                errand = (HOME[0] + dice.uniform(-.03, .03), HOME[1] + dice.uniform(-.03, .01))
                go(errand, "car")
                stay(clock + timedelta(hours=3), "Work")
                go(HOME, "car")
        stay(leave, "Home" if here == HOME else "Unknown")
        go(CITY[place], mode)
        stay(clock + timedelta(days=nights, hours=5))
        if (month, day) not in STAYS_AWAY:
            far = distance_km(here, HOME)
            go(HOME, "plane" if far > 700 else mode)
    stay(datetime(year, 12, 31, 20, tzinfo=timezone.utc), "Home")
    return out


def timeline(year=2026, style="iphone", seed=7):
    """The same fictional year in the 'iphone' or the 'android' export format."""
    iphone = style == "iphone"
    place = (lambda p: f"geo:{p[0]:.6f},{p[1]:.6f}") if iphone else (lambda p: {"latLng": f"{p[0]:.7f}°, {p[1]:.7f}°"})
    name = (lambda s: s) if iphone else (lambda s: s.upper().replace(" ", "_"))
    num = str if iphone else (lambda v: v)
    out = []
    for kind, start, end, *rest in _segments(year, seed):
        item = {"startTime": start.isoformat(), "endTime": end.isoformat()}
        if kind == "visit":
            item["visit"] = {"hierarchyLevel": num(0), "probability": num(.9), "topCandidate": {
                "semanticType": name(rest[1]), "probability": num(.9), "placeLocation": place(rest[0])}}
        elif kind == "activity":
            item["activity"] = {"start": place(rest[0]), "end": place(rest[1]), "distanceMeters": num(round(rest[3], 1)),
                                "probability": num(.9), "topCandidate": {"type": name(TYPE[rest[2]]), "probability": num(.9)}}
        else:
            point = place if iphone else (lambda p: place(p)["latLng"])
            item["timelinePath"] = [
                {"point": point(p), "durationMinutesOffsetFromStartTime": str(round((t - start).total_seconds() / 60))} if iphone
                else {"point": point(p), "time": t.isoformat()} for t, p in rest[0]]
        out.append(item)
    return out if iphone else {"semanticSegments": out, "rawSignals": [], "userLocationProfile": {}}


def write(path, year=2026, style="iphone"):
    path.write_text(json.dumps(timeline(year, style), ensure_ascii=False), encoding="utf-8")
    return path
