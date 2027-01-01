"""Reads the Google Maps Timeline export from iPhone or Android into one common shape."""
import json
import re
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

MODES = {
    "in passenger vehicle": "car", "in taxi": "car", "in vehicle": "car", "motorcycling": "motorcycle",
    "flying": "plane", "in bus": "bus", "in train": "train", "in subway": "train", "in tram": "train",
    "in ferry": "ship", "sailing": "ship", "boating": "ship", "cycling": "bike", "walking": "walk", "running": "walk",
}


class TimelineError(Exception):
    """A problem the person can fix, with a message meant for them."""


@dataclass
class Activity:
    start: datetime
    end: datetime
    origin: tuple
    target: tuple
    mode: str
    km: float


@dataclass
class Visit:
    start: datetime
    end: datetime
    at: tuple
    kind: str  # home, work or other


@dataclass
class Timeline:
    points: list  # (datetime, (lat, lon))
    activities: list
    visits: list


def _point(value):
    """'geo:1.5,-2.5' (iPhone), '1.5°, -2.5°' (Android) or {'latLng': ...} -> (lat, lon)."""
    if isinstance(value, dict):
        value = value.get("latLng") or value.get("placeLocation")
        if isinstance(value, dict):
            value = value.get("latLng")
    numbers = re.findall(r"-?\d+(?:\.\d+)?", value or "")
    return (float(numbers[0]), float(numbers[1])) if len(numbers) >= 2 else None


def _time(value):
    moment = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return (moment if moment.tzinfo else moment.replace(tzinfo=timezone.utc)).astimezone(timezone.utc)


def _segments(data):
    if isinstance(data, dict) and "semanticSegments" in data:
        return data["semanticSegments"]
    if isinstance(data, list) and any(isinstance(x, dict) and "startTime" in x for x in data[:50]):
        return data
    if isinstance(data, dict) and ("timelineObjects" in data or "locations" in data):
        raise TimelineError("This is an old Google Takeout file. Export again from the phone (see the README). / "
                            "Este é um arquivo antigo do Google Takeout. Exporte de novo pelo celular (veja o README).")
    raise TimelineError("This JSON is not a Google Maps Timeline export. / "
                        "Este JSON não é uma exportação da Linha do Tempo do Google Maps.")


def load(path):
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        raise TimelineError(f"Could not read {Path(path).name} as JSON; the export may be incomplete. / "
                            f"Não consegui ler {Path(path).name}; a exportação pode estar incompleta.") from error
    points, activities, visits = [], [], []
    for segment in _segments(data):
        if "startTime" not in segment or "endTime" not in segment:
            continue
        start, end = _time(segment["startTime"]), _time(segment["endTime"])
        if "timelinePath" in segment:
            for item in segment["timelinePath"]:
                at = _point(item.get("point"))
                if at and item.get("time"):
                    points.append((_time(item["time"]), at))
                elif at:
                    minutes = float(item.get("durationMinutesOffsetFromStartTime") or 0)
                    points.append((start + timedelta(minutes=minutes), at))
        elif "activity" in segment:
            item = segment["activity"]
            origin, target = _point(item.get("start")), _point(item.get("end"))
            if origin and target:
                kind = str(item.get("topCandidate", {}).get("type", "")).lower().replace("_", " ")
                activities.append(Activity(start, end, origin, target, MODES.get(kind, "car"),
                                           float(item.get("distanceMeters") or 0) / 1000))
        elif "visit" in segment and int(segment["visit"].get("hierarchyLevel") or 0) == 0:
            best = segment["visit"].get("topCandidate", {})
            at = _point(best.get("placeLocation"))
            if at:
                kind = str(best.get("semanticType", "")).lower().replace("_", " ")
                visits.append(Visit(start, end, at, "home" if "home" in kind else "work" if "work" in kind else "other"))
    return Timeline(sorted(points), sorted(activities, key=lambda a: a.start), sorted(visits, key=lambda v: v.start))
