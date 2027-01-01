"""Command line: python -m retro [file] [options]"""
import argparse
import sys
import tempfile
import time
from datetime import date
from pathlib import Path

from .geo import World
from .scene import INTRO, LAYOUTS, OUTRO, plan
from .texts import TEXTS, number
from .themes import THEMES
from .timeline import TimelineError, load

ROOT = Path(__file__).resolve().parent.parent
MODES = {"plane": "plane / avião", "car": "car / carro", "ship": "ship / navio", "train": "train / trem", "bus": "bus / ônibus",
         "bike": "bike / bicicleta", "motorcycle": "motorcycle / moto", "walk": "on foot / a pé"}


def options():
    p = argparse.ArgumentParser(prog="python -m retro", description="Turns your Google Maps Timeline into a vertical video. Everything runs on this computer.")
    p.add_argument("file", nargs="?", type=Path, help="Timeline export (default: the only .json inside data/)")
    p.add_argument("--year", type=int, help="year of the video (default: the latest year in the file)")
    p.add_argument("--from", dest="first", type=date.fromisoformat, metavar="YYYY-MM-DD", help="first day, instead of --year")
    p.add_argument("--to", dest="last", type=date.fromisoformat, metavar="YYYY-MM-DD", help="last day, instead of --year")
    p.add_argument("--lang", choices=sorted(TEXTS), default="en", help="language of the video (default: en)")
    p.add_argument("--layout", choices=sorted(LAYOUTS), default="panel", help="panel: map in a panel (default); full: full-screen map")
    p.add_argument("--theme", choices=sorted(THEMES), help="colours (default: classic for panel, night for full)")
    p.add_argument("--title", help="text at the top")
    p.add_argument("--duration", type=float, default=59.5, help="maximum length in seconds (default 59.5, one story)")
    p.add_argument("--hide", action="append", default=[], metavar="CITY", help="do not write this place name (repeatable)")
    p.add_argument("--rename", action="append", default=[], metavar="OLD=NEW", help="change a place name (repeatable)")
    p.add_argument("--place", action="append", default=[], metavar="NAME=LAT,LON", help="add a place name (repeatable)")
    p.add_argument("--drop-country", action="append", default=[], metavar="COUNTRY", help="leave a country out of the count (repeatable)")
    p.add_argument("--summary", action="store_true", help="only print the numbers, without drawing")
    p.add_argument("--preview", type=float, metavar="SECOND", help="save a single frame as PNG instead of the video")
    p.add_argument("--output", type=Path, default=ROOT / "output", help="folder for the results")
    p.add_argument("--workers", type=int, help="parallel processes (fewer uses less memory)")
    p.add_argument("--demo", action="store_true", help="use a fictional traveller instead of a file")
    return p


def find_file():
    found = sorted((ROOT / "data").glob("*.json"))
    if len(found) == 1:
        return found[0]
    if not found:
        raise TimelineError("Put your Timeline export (.json) inside the data/ folder. / Coloque o arquivo .json da sua Linha do Tempo na pasta data/.")
    raise TimelineError("There is more than one .json in data/; say which one: python -m retro data/FILE.json / "
                        f"Há mais de um .json em data/; diga qual: {', '.join(f.name for f in found)}")


def pairs(items, flag):
    out = {}
    for item in items:
        left, equals, right = item.partition("=")
        if not equals or not left or not right:
            raise TimelineError(f"{flag} needs the form A=B, got: {item}")
        out[left] = right
    return out


def coordinates(places):
    out = {}
    for name, value in places.items():
        try:
            lat, lon = (float(v) for v in value.split(","))
        except ValueError:
            raise TimelineError(f"--place needs NAME=LAT,LON, got: {name}={value}") from None
        out[name] = (lat, lon)
    return out


def period(args, timeline):
    if args.first or args.last:
        if not (args.first and args.last) or args.first > args.last:
            raise TimelineError("Use --from and --to together, with --from first. / Use --from e --to juntos, em ordem.")
        return args.first, args.last
    days = [p[0] for p in timeline.points] + [a.start for a in timeline.activities]
    if not days:
        raise TimelineError("The file has no movement. / O arquivo não tem deslocamentos.")
    year = args.year or max(days).year
    return date(year, 1, 1), date(year, 12, 31)


def summary(story, world, lang):
    name = lambda c: world.countries[c][lang]  # noqa: E731
    print(f"\n{story.first} → {story.last}")
    print(f"  Total: {number(story.km, lang)} km   flights / voos: {story.flights}")
    for mode, km in sorted(story.by_mode.items(), key=lambda x: -x[1]):
        if km >= 1:
            print(f"    {MODES[mode]}: {number(km, lang)} km")
    print(f"  Countries / países ({len(story.countries)}): {', '.join(map(name, story.countries)) or '-'}")
    if story.connections:
        print(f"  Brief stops, not counted / só conexão ou passagem rápida, fora da conta: {', '.join(map(name, story.connections))}")
    print(f"  Places named on the map / lugares escritos no mapa ({len(story.labels)}): {', '.join(x.name for x in story.labels) or '-'}\n")


def run(args):
    from . import demo, trips  # late imports keep --help fast
    if args.demo:
        with tempfile.TemporaryDirectory() as folder:
            timeline = load(demo.write(Path(folder) / "demo.json", args.year or 2026))
    else:
        timeline = load(args.file or find_file())
    first, last = period(args, timeline)
    world = World()
    story = trips.build(timeline, first, last, world, args.lang, pairs(args.rename, "--rename"), args.hide,
                        coordinates(pairs(args.place, "--place")), args.drop_country)
    summary(story, world, args.lang)
    if args.summary:
        return
    try:
        from .draw import label_font
    except ImportError as error:
        if ".so" not in str(error):
            raise
        raise TimelineError(f"A system library is missing ({error}). On Ubuntu, Debian or WSL run: sudo apt install libegl1 libgl1 / "
                            "Falta uma biblioteca do sistema. No Ubuntu, Debian ou WSL rode: sudo apt install libegl1 libgl1") from None
    if args.duration < INTRO + OUTRO + 8:
        raise TimelineError("--duration must be at least 15 seconds. / --duration precisa ter pelo menos 15 segundos.")
    whole = (first.month, first.day, last.month, last.day) == (1, 1, 12, 31) and first.year == last.year
    layout = LAYOUTS[args.layout]
    title = args.title or TEXTS[args.lang][layout.title + ("" if whole else "_range")].format(year=first.year)
    scene = plan(story, args.lang, args.layout, args.theme or layout.theme, title, args.duration, label_font(layout).measureText)
    from .video import save_frame, save_video
    args.output.mkdir(parents=True, exist_ok=True)
    base = args.output / f"retro-{'demo-' if args.demo else ''}{first.year if whole else f'{first}-{last}'}"
    if args.preview is not None:
        target = base.with_name(f"{base.name}-preview.png")
        save_frame(scene, min(scene.frames - 1, max(0, int(args.preview * 30))), target)
        print(target)
        return
    began = time.time()
    print(f"Drawing / desenhando {scene.frames} frames ({scene.frames / 30:.0f} s)...", flush=True)
    video, image = base.with_name(base.name + ".mp4"), base.with_name(base.name + ".png")
    save_video(scene, video, args.workers, lambda text: print(text, flush=True))
    save_frame(scene, scene.frames - 1, image)
    print(f"Done / pronto ({time.time() - began:.0f} s):\n  {video}\n  {image}")


def main():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")  # Windows consoles
    parser = options()
    args = parser.parse_args()
    try:
        run(args)
    except TimelineError as error:
        sys.exit(f"\n{error}")
    except FileNotFoundError as error:
        sys.exit(f"\nFile not found / arquivo não encontrado: {error.filename}")


if __name__ == "__main__":
    main()
