"""The 'painel' layout: the map inside a rounded panel, with the counter, the transport and the months below."""
import skia

from .draw import Painter, font, paint
from .scene import H, W
from .texts import number

X, Y, WIDTH, HEIGHT = 50, 262, 980, 1236
RIGHT = X + WIDTH
INK = (10, 18, 36)


class PanelPainter(Painter):
    def _pill(self, text, color):
        f = font("Inter-Bold", 26)
        width = f.measureText(text) + 48
        self.c.drawRoundRect(skia.Rect.MakeXYWH(RIGHT - width, 170, width, 54), 27, 27, paint(color))
        self.write(text, RIGHT - width + 24, 206, f, INK)

    def _traveller(self, x, y, color, pulse, alpha):
        self.c.drawCircle(x, y, 13 + 22 * pulse, paint(color, .45 * (1 - pulse) * alpha))
        self.c.drawCircle(x, y, 14, paint(color, alpha))
        self.c.drawCircle(x, y, 6.5, paint((255, 255, 255), alpha))

    def _transport(self, mode, color, alpha):
        x = RIGHT - 54
        self.c.drawCircle(x, 1572, 46, paint(color, alpha))
        self.c.save()
        self.c.translate(x - 29, 1543)
        self.c.scale(58 / 24, 58 / 24)
        self.c.drawPath(self.icons[mode], paint(INK, alpha))
        self.c.restore()
        f = font("Inter-SemiBold", 26)
        name = self.text["modes"][mode]
        middle = min(x, RIGHT - f.measureText(name) / 2)  # long names stay inside the margin
        self.write(name, middle, 1656, f, self.theme["text"], alpha, .5)

    def _months(self, t, month):
        months, gap = self.scene.months, 9 if len(self.scene.months) <= 14 else 4
        step = (WIDTH + gap) / len(months)
        for i, (_, m) in enumerate(months):
            x, width = X + step * i, step - gap
            self.c.drawRoundRect(skia.Rect.MakeXYWH(x, 1722, width, 10), 5, 5, paint(self.colors[i], .25))
            done = 1 if i < month else self.month_progress(t, month) if i == month else 0
            if done:
                self.c.save()
                self.c.clipRect(skia.Rect.MakeXYWH(x, 1720, width * done, 14), True)
                self.c.drawRoundRect(skia.Rect.MakeXYWH(x, 1722, width, 10), 5, 5, paint(self.colors[i]))
                self.c.restore()
            if len(months) <= 14:
                here = i == month
                self.write(self.text["months"][m - 1][0].upper(), x + width / 2, 1768, font("Inter-SemiBold", 24),
                           self.theme["text" if here else "muted"], 1 if here else .6, .5)

    def _closing(self, end):
        top, color = Y + HEIGHT * .58, self.theme["sea"]
        shader = skia.GradientShader.MakeLinear([skia.Point(0, top), skia.Point(0, Y + HEIGHT * .74)],
                                                [skia.Color(*color, 0), skia.Color(*color, int(242 * end))])
        self.c.drawRect(skia.Rect.MakeXYWH(X, top, WIDTH, HEIGHT), skia.Paint(Shader=shader))
        for i, (value, name) in enumerate(self.tiles()):
            x = X + WIDTH * (i + .5) / 3
            self.write(value, x, 1298, font("Inter-Bold", 88), self.theme["text"], end, .5)
            self.write(name, x, 1346, font("Inter-SemiBold", 30), self.theme["muted"], end, .5)
        f = font("Inter-Medium", 25)
        for i, line in enumerate(self.country_lines(f, WIDTH - 60, "  •  ")):
            self.write(line, W / 2, 1412 + 38 * i, f, self.theme["text"], .8 * end, .5)

    def draw(self, t, camera, labels, now, progress, here, block, month, color, end):
        scene, story, theme, c = self.scene, self.scene.story, self.theme, self.c
        panel = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(X, Y, WIDTH, HEIGHT), 34, 34)
        c.save()
        c.clipRRect(panel, True)
        self._map(camera, labels, end)
        self._route(camera, now, progress, here, end)
        spot = self.screen(camera, *here)
        self._places(camera, labels, spot, 1)
        self._traveller(*spot, color, (t * 1.4) % 1, 1 - end)
        if end:
            self._closing(end)
        c.restore()
        # the page around the panel
        c.save()
        c.clipRRect(panel, skia.ClipOp.kDifference, True)
        page = skia.GradientShader.MakeLinear([skia.Point(0, 0), skia.Point(0, H)], [skia.Color(*x) for x in self.back])
        c.drawRect(skia.Rect.MakeWH(W, H), skia.Paint(Shader=page))
        c.restore()
        c.drawRRect(panel, paint(theme["border"], .7, 2))
        whole = self.text["whole" if len(scene.months) == 12 else "whole_range"]
        self.write(scene.title, X, 215, font("Inter-Bold", 55), theme["text"])
        self._pill((self.text["months"][block.day.month - 1] if end < .5 else whole).upper(), color)
        x = self._write_digits(number(block.km_before + progress * block.km, scene.lang), X, 1606, font("Inter-Bold", 86), theme["text"])
        self.write(" km", x, 1606, font("Inter-Bold", 86), theme["text"])
        day = self.date(block.day)
        if end >= .5:
            one_year = story.first.year == story.last.year
            first = self.date(story.first, year=not one_year)
            last = self.date(story.last, year=not one_year or str(story.last.year) not in scene.title)
            day = self.text["span"].format(first, last)
        self.write(day, X + 3, 1660, font("Inter-Medium", 32), theme["muted"])
        self._transport(block.mode, color, 1 - end)
        self._months(t, month)
        self.write(self.text["credits"].replace("·", "•"), W / 2, 1818, font("Inter-Medium", 19), theme["muted"], .6, .5)
