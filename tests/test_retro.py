import os
import json
import subprocess
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pytest

from retro import demo, scene, trips
from retro.geo import World, distance_km
from retro.texts import TEXTS, number, plural
from retro.timeline import TimelineError, load

ROOT = Path(__file__).resolve().parent.parent
YEAR = date(2026, 1, 1), date(2026, 12, 31)


@pytest.fixture(scope="module")
def world():
    return World()


def story_from(tmp_path, world, data, period=YEAR, **options):
    path = tmp_path / "timeline.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return trips.build(load(path), *period, world, **options)


def names(world, indexes):
    return [world.countries[c]["en"] for c in indexes]


@pytest.fixture(scope="module", params=["iphone", "android"])
def story(request, world, tmp_path_factory):
    return story_from(tmp_path_factory.mktemp(request.param), world, demo.timeline(style=request.param))


def test_both_phones_tell_the_same_story(story, world):
    assert story.flights == 12
    assert names(world, story.countries) == ["Brazil", "Portugal", "Spain", "Argentina", "Uruguay", "United States of America", "Panama"]
    assert {"Recife", "Lisboa", "Buenos Aires", "Los Angeles"} <= {x.name for x in story.labels}
    assert 50_000 < story.km < 54_000
    assert {"car", "bus", "train", "plane", "ship"} <= set(story.by_mode)


def test_blocks_are_continuous_and_add_up(story):
    for a, b in zip(story.blocks, story.blocks[1:]):
        assert np.allclose(a.path[-1], b.path[0])
        assert a.day <= b.day
        assert b.km_before == pytest.approx(a.km_before + a.km)
    assert sum(story.by_mode.values()) == pytest.approx(story.km)


def test_home_is_never_drawn(story, world):
    centre = tuple(world.cities[world.city(demo.HOME)]["at"])
    drawn = [p for b in story.blocks for p in b.points]
    near = [p for p in drawn if distance_km(p, demo.HOME) < trips.HOME_RADIUS_KM]
    assert near and all(p == centre for p in near)


def test_home_is_protected_even_when_google_does_not_mark_it(tmp_path, world):
    data = demo.timeline()
    for item in data:
        if "visit" in item:
            item["visit"]["topCandidate"]["semanticType"] = "Unknown"
    story = story_from(tmp_path, world, data)
    exact = [p for b in story.blocks for p in b.points if distance_km(p, demo.HOME) < .5]
    assert not exact


def test_remote_home_is_rounded_to_a_coarse_grid(world):
    assert trips._town((-5.1234, -60.5678), world) == (-5.1, -60.6)


def segment(start, hours, origin, target, kind="flying"):
    begin = datetime.fromisoformat(start).replace(tzinfo=timezone.utc)
    return {"startTime": begin.isoformat(), "endTime": (begin + timedelta(hours=hours)).isoformat(), "activity": {
        "start": f"geo:{origin[0]},{origin[1]}", "end": f"geo:{target[0]},{target[1]}", "distanceMeters": "0",
        "topCandidate": {"type": kind}}}


def visit(start, hours, at):
    begin = datetime.fromisoformat(start).replace(tzinfo=timezone.utc)
    return {"startTime": begin.isoformat(), "endTime": (begin + timedelta(hours=hours)).isoformat(),
            "visit": {"hierarchyLevel": "0", "topCandidate": {"semanticType": "Unknown", "placeLocation": f"geo:{at[0]},{at[1]}"}}}


TOKYO, LOS_ANGELES, FRANKFURT, PRAGUE = (35.55, 139.78), (33.94, -118.40), (50.04, 8.56), (50.10, 14.26)


def test_pacific_flight_takes_the_short_way(tmp_path, world):
    story = story_from(tmp_path, world, [segment("2026-03-01T10:00", 10, TOKYO, LOS_ANGELES)])
    path = story.blocks[0].path
    assert abs(path[-1, 0] - path[0, 0]) < .5
    assert np.abs(np.diff(path[:, 0])).max() < .05


def test_airport_connection_is_not_a_visited_country(tmp_path, world):
    story = story_from(tmp_path, world, [
        visit("2026-03-01T00:00", 30, (38.72, -9.14)), segment("2026-03-02T10:00", 3, (38.77, -9.13), FRANKFURT),
        visit("2026-03-02T13:00", 3, FRANKFURT), segment("2026-03-02T16:00", 1, FRANKFURT, PRAGUE),
        visit("2026-03-02T19:00", 40, (50.08, 14.43))])
    assert names(world, story.countries) == ["Portugal", "Czech Republic"]
    assert names(world, story.connections) == ["Germany"]
    assert story.flights == 2


def test_flight_without_activity_is_found_from_the_gap(tmp_path, world):
    story = story_from(tmp_path, world, [visit("2026-03-01T00:00", 8, (-29.99, -51.17)), {
        "startTime": "2026-03-01T08:00:00+00:00", "endTime": "2026-03-01T12:00:00+00:00", "timelinePath": [
            {"point": "geo:-29.99,-51.17", "durationMinutesOffsetFromStartTime": "10"},
            {"point": "geo:-15.00,-47.90", "durationMinutesOffsetFromStartTime": "110"}]}])
    assert story.flights == 1


def test_positions_logged_in_the_air_are_one_flight(tmp_path, world):
    path = [{"point": f"geo:{-30.0 + i},{-51.2 + i * .2}", "durationMinutesOffsetFromStartTime": str(i * 9)} for i in range(9)]
    story = story_from(tmp_path, world, [{"startTime": "2026-03-01T08:00:00+00:00", "endTime": "2026-03-01T10:00:00+00:00", "timelinePath": path}])
    assert story.flights == 1
    assert sum(b.mode == "plane" for b in story.blocks) == 1


def test_gps_spike_is_ignored(tmp_path, world):
    path = [{"point": p, "durationMinutesOffsetFromStartTime": str(i * 5)} for i, p in enumerate(
        ["geo:-8.05,-34.9", "geo:-8.06,-34.9", "geo:10.0,20.0", "geo:-8.07,-34.9", "geo:-8.08,-34.9"])]
    story = story_from(tmp_path, world, [{"startTime": "2026-03-01T08:00:00+00:00", "endTime": "2026-03-01T10:00:00+00:00", "timelinePath": path}])
    assert story.km < 10


def test_overseas_territory_counts_as_its_country(world):
    puerto_rico = world.country((18.4, -66.0))
    assert names(world, [world.nation(puerto_rico)]) == ["United States of America"]


def test_options_change_names_and_countries(tmp_path, world):
    story = story_from(tmp_path, world, demo.timeline(), lang="en", rename={"Lisbon": "Lx"}, hide=["Recife"],
                       places={"Praia": (-5.79, -35.21)}, drop_countries=["spain"])
    labels = {x.name for x in story.labels}
    assert {"Lx", "Praia"} <= labels and not labels & {"Lisbon", "Recife"}
    assert "Spain" not in names(world, story.countries)


@pytest.mark.parametrize("content, words", [
    ("{}", "not a Google Maps Timeline"), ('{"timelineObjects": []}', "old Google Takeout"), ('[{"startTime": ', "incomplete")])
def test_wrong_files_get_a_clear_message(tmp_path, content, words):
    path = tmp_path / "x.json"
    path.write_text(content)
    with pytest.raises(TimelineError, match=words):
        load(path)


def test_empty_year_says_what_the_file_covers(tmp_path, world):
    with pytest.raises(TimelineError, match="2026-"):
        story_from(tmp_path, world, demo.timeline(), (date(2011, 1, 1), date(2011, 12, 31)))


@pytest.mark.parametrize("layout", ["painel", "tela"])
def test_plan_fits_one_story_and_never_zooms_in_on_streets(story, layout):
    plan = scene.plan(story, "pt", layout, "noite", "x", 59.5, lambda text: 15 * len(text))
    assert plan.frames / scene.FPS <= 59.5
    from retro.geo import km_per_unit
    views = [np.exp(w) * km_per_unit(y) for _, y, w in plan.camera]
    assert min(views) >= scene.MIN_VIEW_KM * .97
    travelling = int(plan.travel_end * scene.FPS)
    for camera, at in zip(plan.camera[:travelling], plan.traveller):
        (cx, cy), (hx, hy) = scene.LAYOUTS[layout].center, scene.LAYOUTS[layout].half
        x, y = scene.to_screen(camera, (cx, cy), *at)
        assert abs(x - cx) < hx + 30 and abs(y - cy) < hy + 30


def test_languages_are_complete():
    assert all(TEXTS[k].keys() == TEXTS["pt"].keys() for k in TEXTS)
    assert number(1234567, "pt") == "1.234.567" and number(1234, "en") == "1,234"
    assert plural("laps", 1.7, "pt") == "volta na Terra" and plural("laps", 1.7, "en") == "laps of the Earth"


@pytest.mark.parametrize("layout", ["painel", "tela"])
def test_command_line_draws_a_frame(tmp_path, layout):
    out = subprocess.run([sys.executable, "-m", "retro", "--demo", "--preview", "5", "--layout", layout, "--output", str(tmp_path)],
                         cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    assert out.returncode == 0, out.stderr
    assert (tmp_path / "retro-demo-2026-preview.png").stat().st_size > 50_000


def test_personal_files_cannot_be_committed():
    for name in ["data/Timeline.json", "data/x/anything.json", "location-history.json", "Timeline.json", "sub/Timeline (1).json", "output/retro-2026.mp4"]:
        assert subprocess.run(["git", "check-ignore", "-q", name], cwd=ROOT).returncode == 0, name


def test_a_city_known_only_by_its_airport_is_named(tmp_path, world):
    dallas = (32.90, -97.04)  # the airport is 25 km from the centre
    story = story_from(tmp_path, world, [segment("2026-03-01T10:00", 3, LOS_ANGELES, dallas)])
    assert "Dallas" in {x.name for x in story.labels}


def test_place_names_never_point_at_a_home_far_from_cities(tmp_path, world):
    home = (24.1234, -76.4321)  # an island with no known city around
    items = []
    for day in range(1, 9):
        items.append(visit(f"2026-03-{day:02d}T00:00", 14, home))
        items.append(segment(f"2026-03-{day:02d}T14:00", 2, home, (25.04, -77.47)))
        items.append(segment(f"2026-03-{day:02d}T18:00", 2, (25.04, -77.47), home))
    story = story_from(tmp_path, world, items)
    spots = [x.at for x in story.labels] + [p for b in story.blocks for p in b.points]
    assert "Bahamas" in {x.name for x in story.labels}
    assert all(distance_km(p, home) > .5 for p in spots)


def test_missing_system_library_is_explained(tmp_path):
    (tmp_path / "skia.py").write_text('raise ImportError("libEGL.so.1: cannot open shared object file")')
    out = subprocess.run([sys.executable, "-m", "retro", "--demo", "--preview", "5", "--output", str(tmp_path)], capture_output=True,
                         encoding="utf-8", env={**os.environ, "PYTHONPATH": str(tmp_path)}, cwd=ROOT)
    assert out.returncode == 1 and "apt install libegl1" in out.stderr and "Traceback" not in out.stderr
