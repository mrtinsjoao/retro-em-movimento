"""Draws one frame of a planned scene with Skia. Painter holds what both layouts share; each layout adds its texts."""
import math

import numpy as np
import skia

from .geo import ASSETS, EARTH_KM, World, km_per_unit, mercator
from .scene import FPS, H, LAYOUTS, W, label_box, position, to_screen
from .svgpath import parse
from .texts import SEAS, TEXTS, number, plural
from .themes import THEMES, rgb, route_colors

# Material Icons by Google (Apache 2.0), 24 x 24
ICONS = {
    "plane": "M21 16v-2l-8-5V3.5c0-.83-.67-1.5-1.5-1.5S10 2.67 10 3.5V9l-8 5v2l8-2.5V19l-2 1.5V22l3.5-1 3.5 1v-1.5L13 19v-5.5l8 2.5z",
    "car": "M18.92 6.01C18.72 5.42 18.16 5 17.5 5h-11c-.66 0-1.21.42-1.42 1.01L3 12v8c0 .55.45 1 1 1h1c.55 0 1-.45 1-1v-1h12v1c0 .55.45 1 1 1h1c.55 0 1-.45 1-1v-8l-2.08-5.99zM6.5 16c-.83 0-1.5-.67-1.5-1.5S5.67 13 6.5 13s1.5.67 1.5 1.5S7.33 16 6.5 16zm11 0c-.83 0-1.5-.67-1.5-1.5s.67-1.5 1.5-1.5 1.5.67 1.5 1.5-.67 1.5-1.5 1.5zM5 11l1.5-4.5h11L19 11H5z",
    "ship": "M20 21c-1.39 0-2.78-.47-4-1.32-2.44 1.71-5.56 1.71-8 0C6.78 20.53 5.39 21 4 21H2v2h2c1.38 0 2.74-.35 4-.99 2.52 1.29 5.48 1.29 8 0 1.26.65 2.62.99 4 .99h2v-2h-2zM3.95 19H4c1.6 0 3.02-.88 4-2 .98 1.12 2.4 2 4 2s3.02-.88 4-2c.98 1.12 2.4 2 4 2h.05l1.89-6.68c.08-.26.06-.54-.06-.78s-.34-.42-.6-.5L20 10.62V6c0-1.1-.9-2-2-2h-3V1H9v3H6c-1.1 0-2 .9-2 2v4.62l-1.29.42c-.26.08-.48.26-.6.5s-.15.52-.06.78L3.95 19zM6 6h12v3.97L12 8 6 9.97V6z",
    "bus": "M4 16c0 .88.39 1.67 1 2.22V20c0 .55.45 1 1 1h1c.55 0 1-.45 1-1v-1h8v1c0 .55.45 1 1 1h1c.55 0 1-.45 1-1v-1.78c.61-.55 1-1.34 1-2.22V6c0-3.5-3.58-4-8-4s-8 .5-8 4v10zm3.5 1c-.83 0-1.5-.67-1.5-1.5S6.67 14 7.5 14s1.5.67 1.5 1.5S8.33 17 7.5 17zm9 0c-.83 0-1.5-.67-1.5-1.5s.67-1.5 1.5-1.5 1.5.67 1.5 1.5-.67 1.5-1.5 1.5zm1.5-6H6V6h12v5z",
    "train": "M12 2c-4 0-8 .5-8 4v9.5C4 17.43 5.57 19 7.5 19L6 20.5v.5h2.23l2-2H14l2 2h2v-.5L16.5 19c1.93 0 3.5-1.57 3.5-3.5V6c0-3.5-3.58-4-8-4zM7.5 17c-.83 0-1.5-.67-1.5-1.5S6.67 14 7.5 14s1.5.67 1.5 1.5S8.33 17 7.5 17zm3.5-7H6V6h5v4zm2 0V6h5v4h-5zm3.5 7c-.83 0-1.5-.67-1.5-1.5s.67-1.5 1.5-1.5 1.5.67 1.5 1.5-.67 1.5-1.5 1.5z",
    "bike": "M15.5 5.5c1.1 0 2-.9 2-2s-.9-2-2-2-2 .9-2 2 .9 2 2 2zM5 12c-2.8 0-5 2.2-5 5s2.2 5 5 5 5-2.2 5-5-2.2-5-5-5zm0 8.5c-1.9 0-3.5-1.6-3.5-3.5s1.6-3.5 3.5-3.5 3.5 1.6 3.5 3.5-1.6 3.5-3.5 3.5zm5.8-10l2.4-2.4.8.8c1.3 1.3 3 2.1 5.1 2.1V9c-1.5 0-2.7-.6-3.6-1.5l-1.9-1.9c-.5-.4-1-.6-1.6-.6s-1.1.2-1.4.6L7.8 8.4c-.4.4-.6.9-.6 1.4 0 .6.2 1.1.6 1.4L11 14v5h2v-6.2l-2.2-2.3zM19 12c-2.8 0-5 2.2-5 5s2.2 5 5 5 5-2.2 5-5-2.2-5-5-5zm0 8.5c-1.9 0-3.5-1.6-3.5-3.5s1.6-3.5 3.5-3.5 3.5 1.6 3.5 3.5-1.6 3.5-3.5 3.5z",
    "walk": "M13.5 5.5c1.1 0 2-.9 2-2s-.9-2-2-2-2 .9-2 2 .9 2 2 2zM9.8 8.9L7 23h2.1l1.8-8 2.1 2v6h2v-7.5l-2.1-2 .6-3C14.8 12 16.8 13 19 13v-2c-1.9 0-3.5-1-4.3-2.4l-1-1.6c-.4-.6-1-1-1.7-1-.3 0-.5.1-.8.1L6 8.3V13h2V9.6l1.8-.7",
}
ICONS["motorcycle"] = ICONS["bike"]
_faces = {}


def font(name, size):
    if name not in _faces:
        path = str(ASSETS / "fonts" / f"{name}.ttf")
        if hasattr(skia.FontMgr, "New_Custom_Empty"):  # Linux: skips scanning the system fonts and its warnings
            _faces[name] = skia.FontMgr.New_Custom_Empty().makeFromFile(path)
        else:
            _faces[name] = skia.Typeface.MakeFromFile(path)
    f = skia.Font(_faces[name], size)
    f.setSubpixel(True)
    f.setEdging(skia.Font.Edging.kAntiAlias)
    return f


def label_font(layout):
    return font(f"{layout.face}-SemiBold", layout.label)


def paint(color, alpha=1.0, stroke=0.0):
    p = skia.Paint(Color=skia.Color(*color, int(255 * max(0, min(1, alpha)))), AntiAlias=True)
    if stroke:
        p.setStyle(skia.Paint.kStroke_Style)
        p.setStrokeWidth(stroke)
        p.setStrokeCap(skia.Paint.kRound_Cap)
        p.setStrokeJoin(skia.Paint.kRound_Join)
    return p


class Painter:
    def __init__(self, scene):
        self.scene, self.world = scene, World()
        self.layout = LAYOUTS[scene.layout]
        self.text = TEXTS[scene.lang]
        self.theme = {k: rgb(v) for k, v in THEMES[scene.theme].items() if isinstance(v, str)}
        self.back = [rgb(v) for v in THEMES[scene.theme]["back"]]
        self.colors = route_colors(scene.theme, scene.months)
        self.starts = [b.start for b in scene.story.blocks]
        self.month_of = [scene.months.index((b.day.year, b.day.month)) for b in scene.story.blocks]
        self.icons = {k: parse(v) for k, v in ICONS.items()}
        self.surface = skia.Surface(W, H)
        self.c = self.surface.getCanvas()
        self._simple = {}
        self.names = label_font(self.layout)

    def screen(self, camera, x, y, wrap=False):
        return to_screen(camera, self.layout.center, x, y, wrap)

    # ---------- primitives ----------
    def write(self, text, x, y, f, color, alpha=1.0, align=0.0):
        self.c.drawString(text, x - align * f.measureText(text), y, f, paint(color, alpha))

    def _write_digits(self, text, x, y, f, color):
        """Fixed-width digits, so the counter does not shake."""
        wide = max(f.measureText(d) for d in "0123456789")
        for ch in text:
            own = f.measureText(ch)
            step = wide if ch.isdigit() else own
            self.c.drawString(ch, x + (step - own) / 2, y, f, paint(color))
            x += step
        return x

    # ---------- map ----------
    def _shape(self, kind, camera, closed):
        cx, cy, log_width = camera
        scale = W / math.exp(log_width)
        half = np.array([W, H]) / 2 / scale * 1.08
        level, path = int(math.log2(scale)), skia.Path()
        for world in range(math.floor(cx - half[0]), math.floor(cx + half[0]) + 1):
            centre = np.array([cx - world, cy])
            for i, (points, low, high) in enumerate(getattr(self.world, kind)):
                if (high < centre - half).any() or (low > centre + half).any() or max(high - low) * scale < 1.2:
                    continue
                key = kind, i, level
                if key not in self._simple:
                    cells = np.round(points * 2 ** level * 1.6).astype(np.int64)
                    self._simple[key] = points[np.r_[True, (np.diff(cells, axis=0) != 0).any(1)]]
                q = np.clip((self._simple[key] - centre) * scale, [-W, -H], [W, H]) + self.layout.center
                q = q[np.r_[True, (np.abs(np.diff(q, axis=0)) > .05).any(1)]]
                if len(q) > 1:
                    path.addPoly([skia.Point(float(a), float(b)) for a, b in q], closed)
        return path

    def _map(self, camera, labels, end):
        t, c = self.theme, self.c
        c.clear(skia.Color(*t["sea"]))
        land = self._shape("land", camera, True)
        c.drawPath(land, paint(t["land"]))
        c.drawPath(self._shape("lakes", camera, True), paint(t["sea"]))
        view_km = math.exp(camera[2]) * km_per_unit(camera[1])
        if view_km < 3600:
            c.drawPath(self._shape("states", camera, False), paint(t["state"], min(1, (3600 - view_km) / 1200), 1.4))
        c.drawPath(land, paint(t["border"], 1, 1.8))
        # names of countries and seas give way to the places visited
        f, taken = font(f"{self.layout.face}-Medium", self.layout.small), []
        left, top, right, bottom = self.layout.names
        if end:
            bottom = self.layout.names_end
        boxes = [(*label_box(s, *self.screen(camera, *mercator(la, lo), wrap=True), self.names.measureText(n)), a) for n, la, lo, s, a in labels]
        names = [(x[self.scene.lang].upper(), x["label"], self._extent(i), x["rank"], t["place"]) for i, x in enumerate(self.world.countries) if x["code"] != "ATA"]
        names += [(n, (la, lo), None if view_km > 7 * km else (view_km - km) / km, -1, t["border"]) for n, (la, lo, km) in zip(self.text["seas"], SEAS)]
        scale = W / math.exp(camera[2])
        for name, at, size, rank, color in sorted(names, key=lambda n: n[3]):
            x, y = self.screen(camera, *mercator(*at), wrap=True)
            if size is None or not (left < x < right and top + 30 < y < bottom):
                continue
            width = f.measureText(name) * 1.06
            alpha = min(1, max(0, size / .4 if rank < 0 else (size * scale / width - 1.05) / .4))
            inside = min(x - width / 2 - left, right - x - width / 2)
            alpha *= min(1, max(0, inside / 30))
            for bx, by, bw, bh, a in boxes:
                gap = max(bx - (x + width / 2), x - width / 2 - bx - bw, by - y - 12, y - 14 - by - bh)
                alpha *= 1 - a * (1 - min(1, max(0, gap / 24)))
            if alpha < .03 or any(abs(x - q[0]) < (width + q[2]) / 2 and abs(y - q[1]) < 34 for q in taken):
                continue
            taken.append((x, y, width))
            self.write(name, x, y + 9, f, color, .95 * alpha, .5)

    def _extent(self, index):
        if not hasattr(self, "_extents"):
            self._extents = {}
            for (_, low, high), owner in zip(self.world.land, self.world.owner):
                self._extents[int(owner)] = max(self._extents.get(int(owner), 0), float(high[0] - low[0]))
        return self._extents.get(index, 0)

    def _route(self, camera, now, progress, here, end):
        cx, cy, log_width = camera
        scale, month = W / math.exp(log_width), self.month_of[now]
        half = np.array([W, H]) / 2 / scale
        for i, b in enumerate(self.scene.story.blocks[:now + 1]):
            path = b.path
            if i == now and len(path) > 1:
                path = np.vstack([path[:np.searchsorted(b.along, progress, side="right")], here])
            if len(path) < 2 or (path.max(0) < [cx, cy] - half).any() or (path.min(0) > [cx, cy] + half).any():
                continue
            q = (path - [cx, cy]) * scale + self.layout.center
            q = q[np.r_[True, (np.abs(np.diff(q, axis=0)) > .4).any(1)]]
            line = skia.Path()
            line.addPoly([skia.Point(float(x), float(y)) for x, y in q], False)
            current, color = self.month_of[i] == month, self.colors[self.month_of[i]]
            alpha = 1 if current else .5 + .45 * end
            if current or end > .4:
                self.c.drawPath(line, paint(color, .18 * alpha, 15))
            self.c.drawPath(line, paint(color, alpha, 5 if current else 3.4))

    def _places(self, camera, labels, vehicle, end):
        f, top = self.names, self.layout.names[1]
        for name, lat, lon, side, alpha in labels:
            x, y = self.screen(camera, *mercator(lat, lon), wrap=True)
            close = max(0, 1 - math.dist((x, y), vehicle) / 60) * (1 - end)
            bx, by, _, _ = label_box(side, x, y, f.measureText(name), 26 * min(1, 1.6 * close))
            alpha *= min(1, max(0, (by - top + 10) / 30))  # never behind the texts at the top
            self.c.drawCircle(x, y, 8, paint(self.theme["halo"], alpha))
            self.c.drawCircle(x, y, 5.5, paint(self.theme["text"], alpha))
            self.c.drawString(name, bx, by + 18 + .34 * self.layout.label, f, paint(self.theme["halo"], .9 * alpha, 7))
            self.c.drawString(name, bx, by + 18 + .34 * self.layout.label, f, paint(self.theme["text"], alpha))

    def tiles(self):
        """Up to three (value, name) pairs for the closing card, the most interesting first."""
        story, lang = self.scene.story, self.scene.lang
        laps, days = story.km / EARTH_KM, (story.last - story.first).days + 1
        options = [(story.flights > 0, str(story.flights), plural("flights", story.flights, lang)),
                   (len(story.countries) > 1, str(len(story.countries)), plural("countries", len(story.countries), lang)),
                   (laps >= .5, f"{laps:.1f}".replace(".", self.text["decimal"]), plural("laps", laps, lang)),
                   (True, str(len(story.labels)), plural("cities", len(story.labels), lang)),
                   (True, str(days), plural("days", days, lang))]
        return [x[1:] for x in options if x[0]][:3]

    def country_lines(self, f, width, dot):
        """The countries in one line, or in two balanced ones, shortened when there are too many."""
        names = [self.world.countries[c][self.scene.lang] for c in self.scene.story.countries]
        if len(names) < 2:
            return []
        fits = lambda part: f.measureText(dot.join(part)) <= width  # noqa: E731
        lines = [names]
        if not fits(names):
            lines = min(([names[:k], names[k:]] for k in range(1, len(names))),
                        key=lambda two: max(f.measureText(dot.join(part)) for part in two))
            for part in lines:
                while not fits(part):
                    part[-2:] = ["…"]
        return [dot.join(part) for part in lines]

    def month_progress(self, t, month):
        mine = [b for b, m in zip(self.scene.story.blocks, self.month_of) if m == month]
        return min(1, max(0, (t - mine[0].start) / max(1e-6, mine[-1].start + mine[-1].seconds - mine[0].start)))

    def date(self, day, year=True):
        number_ = self.text["first"] if day.day == 1 else str(day.day)
        return self.text["date" if year else "day"].format(day=number_, month=self.text["months"][day.month - 1], year=day.year)

    def frame(self, index):
        """Draws the map part, then the texts of the layout."""
        scene, t = self.scene, index / FPS
        now, progress, here = position(scene.story.blocks, self.starts, t)
        block, month = scene.story.blocks[now], self.month_of[now]
        end = min(1, max(0, (t - scene.travel_end - 1.4) / .7))
        self.draw(t, scene.camera[index], scene.labels[index], now, progress, here, block, month, self.colors[month], end)
        return self.surface

    def draw(self, t, camera, labels, now, progress, here, block, month, color, end):
        raise NotImplementedError

    def pixels(self, index):
        return self.frame(index).toarray(colorType=skia.kRGBA_8888_ColorType)
