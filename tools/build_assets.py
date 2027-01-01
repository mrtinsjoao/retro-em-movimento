"""Maintainers only: packs the public-domain Natural Earth data into retro/assets/world.npz.

Usage: python tools/build_assets.py <folder with the Natural Earth .geojson files>
Source: https://github.com/nvkelso/natural-earth-vector (geojson/)
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from retro.geo import mercator_array  # noqa: E402

LANGS = ("pt", "en", "es")
# Natural Earth uses European Portuguese, and one name for both halves of Saint Martin
BRAZILIAN = dict(pair.split("=") for pair in (
    "Quénia=Quênia|Bielorrússia=Belarus|Chéquia=República Tcheca|Estónia=Estônia|Letónia=Letônia|Vietname=Vietnã|"
    "Macedónia do Norte=Macedônia do Norte|Arménia=Armênia|Roménia=Romênia|Polónia=Polônia|República da Irlanda=Irlanda|"
    "Irão=Irã|Eslovénia=Eslovênia|Mónaco=Mônaco|Iémen=Iêmen|Nova Caledónia=Nova Caledônia|Madagáscar=Madagascar|"
    "Ilhas Caimão=Ilhas Cayman|Maurícia=Maurício|Myanmar=Mianmar|Nova Iorque=Nova York|Bombaim=Mumbai|Moscovo=Moscou|"
    "Teerão=Teerã|Banguecoque=Bangkok|Madrid=Madri|Bagdade=Bagdá|Estugarda=Stuttgart|Cantão=Guangzhou|Jacarta=Jacarta|"
    "Cartagena das Índias=Cartagena|Amesterdão=Amsterdã|Copenhaga=Copenhague|Helsínquia=Helsinque|Zagrebe=Zagreb|"
    "Bucareste=Bucareste|Jidá=Jedá|Monterrei=Monterrey|Quioto=Kyoto|São José=San José").split("|"))
COUNTRY_NAMES = {"SXM": {"pt": "Sint Maarten", "es": "Sint Maarten"}}


def read(folder, name):
    return json.loads((Path(folder) / f"{name}.geojson").read_text(encoding="utf-8"))["features"]


def simplify(coords, grid):
    points = mercator_array([(lat, lon) for lon, lat, *_ in coords])
    cells = np.round(points / grid).astype(np.int64)
    keep = np.r_[True, (np.diff(cells, axis=0) != 0).any(1)]
    return points[keep].astype(np.float64)


def pack(parts):
    return np.concatenate(parts).astype(np.float32), np.cumsum([0] + [len(p) for p in parts]).astype(np.int32)


def outer_rings(geometry):
    polygons = [geometry["coordinates"]] if geometry["type"] == "Polygon" else geometry["coordinates"]
    return [polygon[0] for polygon in polygons]


def main(folder):
    rings, owner, countries = [], [], []
    for index, feature in enumerate(read(folder, "ne_10m_admin_0_countries")):
        p = feature["properties"]
        for ring in outer_rings(feature["geometry"]):
            packed = simplify(ring, 4e-6)
            if len(packed) > 3:
                rings.append(packed)
                owner.append(index)
        countries.append({
            "code": p["ADM0_A3"], "sovereign": p["SOVEREIGNT"], "admin": p["ADMIN"], "type": p["TYPE"],
            "label": [p["LABEL_Y"], p["LABEL_X"]], "rank": p["LABELRANK"],
            **{lang: p[f"NAME_{lang.upper()}"] or p["NAME"] for lang in LANGS}, **COUNTRY_NAMES.get(p["ADM0_A3"], {})})
        countries[-1]["pt"] = BRAZILIAN.get(countries[-1]["pt"], countries[-1]["pt"])
    lines = []
    for feature in read(folder, "ne_10m_admin_1_states_provinces_lines"):
        geometry = feature["geometry"]
        if not geometry or (feature["properties"].get("SCALERANK") or 0) > 6:
            continue
        parts = [geometry["coordinates"]] if geometry["type"] == "LineString" else geometry["coordinates"]
        lines += [s for s in (simplify(part, 1.2e-5) for part in parts) if len(s) > 1]
    lakes = [simplify(r, 8e-6) for f in read(folder, "ne_50m_lakes") for r in outer_rings(f["geometry"])]
    cities = [{
        "at": [round(f["geometry"]["coordinates"][1], 4), round(f["geometry"]["coordinates"][0], 4)],
        "pop": max(0, int(f["properties"]["POP_MAX"] or 0)),
        **{lang: f["properties"].get(f"NAME_{lang.upper()}") or f["properties"]["NAME"] for lang in LANGS},
    } for f in read(folder, "ne_10m_populated_places")]
    for city in cities:
        city["pt"] = BRAZILIAN.get(city["pt"], city["pt"])
    out = {}
    for key, parts in (("land", rings), ("states", lines), ("lakes", [x for x in lakes if len(x) > 3])):
        out[key], out[f"{key}_at"] = pack(parts)
    target = Path(__file__).resolve().parent.parent / "retro/assets/world.npz"
    np.savez_compressed(target, owner=np.array(owner, np.int16),
                        countries=np.array(json.dumps(countries, ensure_ascii=False)),
                        cities=np.array(json.dumps(cities, ensure_ascii=False)), **out)
    print(target, f"{target.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main(sys.argv[1])
