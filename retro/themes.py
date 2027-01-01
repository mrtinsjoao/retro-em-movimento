"""Colour themes. `route` runs from the first to the last month; `back` is the page behind the map panel."""
THEMES = {
    # `months` gives each calendar month its own colour instead of a gradient
    "classico": dict(sea="0B1020", land="16243E", border="384D70", state="26344F", text="FFFFFF", muted="8FA1CC",
                     place="5F76A8", halo="080D1A", back=("090D1B", "12142E"),
                     months="38A9F5 F2647A 2FC98F F0B93A 7C86FF F277B8 22C3CF F58A4B A3CF3F E95FC0 4D93FF A97BFF".split()),
    "noite": dict(sea="0B1D26", land="163540", border="2F5B66", state="234852", text="F6F2E7", muted="93B4B8",
                  place="6E9AA1", halo="0B1D26", back=("081720", "0E2530"), route=["37D5C2", "F5D56B", "FF8C5A", "F04E7A"]),
    "papel": dict(sea="CFE0DF", land="F7F1E3", border="C3B28F", state="E0D5BC", text="21303C", muted="5F7076",
                  place="9A8B6C", halo="F7F1E3", back=("EDF2EE", "DDE8E5"), route=["14748C", "2C9A63", "DB8A1C", "C43B3B"]),
    "aurora": dict(sea="120E2A", land="241C4C", border="483B86", state="33296A", text="F7F4FF", muted="A79FD6",
                   place="8478C4", halo="120E2A", back=("0E0A22", "1A1440"), route=["55DDE8", "8F7DFF", "FF74C4", "FFD063"]),
}


def rgb(hexa):
    return tuple(int(hexa[i:i + 2], 16) for i in (0, 2, 4))


def route_colors(theme, months):
    """One colour per (year, month) of the period."""
    if "months" in THEMES[theme]:
        return [rgb(THEMES[theme]["months"][month - 1]) for _, month in months]
    steps = len(months)
    stops = [rgb(c) for c in THEMES[theme]["route"]]
    out = []
    for i in range(steps):
        at = i / max(1, steps - 1) * (len(stops) - 1)
        k = min(int(at), len(stops) - 2)
        out.append(tuple(round(a + (b - a) * (at - k)) for a, b in zip(stops[k], stops[k + 1])))
    return out
