"""The 'tela' layout: a map that fills the screen and a vehicle that travels along the route."""
import math

import numpy as np
import skia

from .draw import Painter, font, paint
from .scene import W, H, position
from .texts import number

LEFT, RIGHT = 70, W - 70


class FullPainter(Painter):
    def _fade(self, y0, y1, color, a0, a1):
        shader = skia.GradientShader.MakeLinear(
            [skia.Point(0, y0), skia.Point(0, y1)], [skia.Color(*color, int(a0 * 255)), skia.Color(*color, int(a1 * 255))])
        self.c.drawRect(skia.Rect.MakeLTRB(0, min(y0, y1) if a0 <= a1 else 0, W, H if a0 <= a1 else y1), skia.Paint(Shader=shader))

    def _vehicle(self, x, y, mode, heading, color, pulse, alpha):
        self.c.drawCircle(x, y, 34 + 26 * pulse, paint(color, .32 * (1 - pulse) * alpha))
        self.c.drawCircle(x, y, 34, paint(self.theme["halo"], alpha))
        self.c.drawCircle(x, y, 30, paint(color, alpha))
        self.c.save()
        self.c.translate(x, y)
        if mode == "plane":
            self.c.rotate(heading)
        self.c.scale(1.65, 1.65)
        self.c.translate(-12, -12)
        self.c.drawPath(self.icons[mode], paint((255, 255, 255) if self.scene.theme == "papel" else self.theme["sea"], alpha))
        self.c.restore()

    def _year(self, t, month, color):
        """The year as a ruler: one segment per month, with a marker that travels along it."""
        months = self.scene.months
        step, y = (RIGHT - LEFT) / len(months), 1712
        reached = LEFT + step * (month + self.month_progress(t, month))
        self.c.drawLine(LEFT, y, RIGHT, y, paint(self.theme["muted"], .35, 4))
        f = font("BarlowCondensed-SemiBold", 32)
        for i, (_, m) in enumerate(months):
            x = LEFT + step * i
            if reached > x:
                self.c.drawLine(x, y, min(x + step, reached), y, paint(self.colors[i], 1, 8))
            if len(months) <= 14:
                self.write(self.text["months"][m - 1][:3].lower(), x + step / 2, y + 48, f,
                           self.theme["text"] if i == month else self.theme["muted"], 1 if i == month else .75, .5)
        self.c.drawCircle(reached, y, 13, paint(self.theme["halo"]))
        self.c.drawCircle(reached, y, 9, paint(color))

    def _numbers(self, end):
        for i, (value, name) in enumerate(self.tiles()):
            x = LEFT + (RIGHT - LEFT) * (i + .5) / 3
            self.write(value, x, 1392, font("BarlowCondensed-SemiBold", 138), self.theme["text"], end, .5)
            self.write(name, x, 1438, font("Barlow-Medium", 33), self.theme["muted"], end, .5)
        f = font("Barlow-Medium", 30)
        for i, line in enumerate(self.country_lines(f, RIGHT - LEFT, "  ·  ")):
            self.write(line, W / 2, 1506 + 42 * i, f, self.theme["text"], .9 * end, .5)

    def draw(self, t, camera, labels, now, progress, here, block, month, color, end):
        scene, sea = self.scene, self.theme["sea"]
        self._map(camera, labels, end)
        self._route(camera, now, progress, here, end)
        vehicle = self.screen(camera, *here)
        self._places(camera, labels, vehicle, end)
        ahead = position(scene.story.blocks, self.starts, min(t + .06, block.start + block.seconds))[2] - here
        if np.abs(ahead).max() < 1e-9 and len(block.path) > 1:
            ahead = block.path[-1] - block.path[-2]
        heading = math.degrees(math.atan2(ahead[0], -ahead[1]))
        self._vehicle(*vehicle, block.mode, heading, color, (t * 1.3) % 1, 1 - end)
        # top: title and counter
        self._fade(250, 470, sea, .94, 0)
        self.write(scene.title, LEFT, 216, font("Barlow-SemiBold", 42), self.theme["muted"])
        x = self._write_digits(number(block.km_before + progress * block.km, scene.lang), LEFT - 4, 356,
                               font("BarlowCondensed-SemiBold", 168), self.theme["text"])
        self.write("km", x + 16, 356, font("BarlowCondensed-Medium", 76), self.theme["muted"])
        # bottom: month, day and the year ruler
        self._fade(1400, 1600, sea, 0, .94)
        if end:
            self._fade(1150, 1330, sea, 0, .95 * end)
            self._numbers(end)
        name = self.text["months"][block.day.month - 1]
        whole = self.text["whole" if len(scene.months) == 12 else "whole_range"]
        big = font("BarlowCondensed-SemiBold", 96)
        if end < .5:
            self.write(name, LEFT - 2, 1656, big, color, 1 - 2 * end)
            day = self.text["first"] if block.day.day == 1 else str(block.day.day)
            self.write(self.text["day"].format(day=day, month=name), RIGHT, 1654, font("Barlow-Medium", 36), self.theme["muted"], 1 - 2 * end, 1)
        else:
            self.write(whole, W / 2, 1656, font("BarlowCondensed-SemiBold", 74), color, 2 * end - 1, .5)
        self._year(t, month, color)
        self.write(self.text["credits"], W / 2, 1826, font("Barlow-Medium", 22), self.theme["muted"], .7, .5)
