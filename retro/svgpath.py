"""A small SVG path reader: enough for the icons (M L H V C S Z, absolute and relative)."""
import re

import skia


def parse(data):
    tokens = re.findall(r"[A-Za-z]|-?(?:\d*\.\d+|\d+)", data)
    path, i, command, previous = skia.Path(), 0, "", ""
    x = y = start_x = start_y = control_x = control_y = 0.0
    while i < len(tokens):
        if tokens[i].isalpha():
            command, i = tokens[i], i + 1
        kind = command.lower()
        if kind == "z":
            path.close()
            x, y, previous = start_x, start_y, kind
            continue
        count = {"m": 2, "l": 2, "h": 1, "v": 1, "c": 6, "s": 4}[kind]
        a = [float(v) for v in tokens[i:i + count]]
        i += count
        ox, oy = (x, y) if command.islower() else (0.0, 0.0)
        if kind == "m":
            x, y = start_x, start_y = ox + a[0], oy + a[1]
            path.moveTo(x, y)
            command = "l" if command.islower() else "L"
        elif kind == "l":
            x, y = ox + a[0], oy + a[1]
            path.lineTo(x, y)
        elif kind == "h":
            x = ox + a[0]
            path.lineTo(x, y)
        elif kind == "v":
            y = oy + a[0]
            path.lineTo(x, y)
        else:
            points = [v + (ox if k % 2 == 0 else oy) for k, v in enumerate(a)]
            if kind == "s":
                mirrored = (2 * x - control_x, 2 * y - control_y) if previous in "cs" and previous else (x, y)
                points = [*mirrored, *points]
            path.cubicTo(*points)
            control_x, control_y, x, y = points[2:]
        previous = kind
    return path
