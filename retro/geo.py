"""Offline geography: projection, distances, and country and city lookup. Nothing here uses the network."""
import json
import math
from functools import lru_cache
from pathlib import Path

import numpy as np

ASSETS = Path(__file__).parent / "assets"
EARTH_KM = 40075.0


def distance_km(a, b):
    rad = math.pi / 180
    h = (math.sin((b[0] - a[0]) * rad / 2) ** 2
         + math.cos(a[0] * rad) * math.cos(b[0] * rad) * math.sin((b[1] - a[1]) * rad / 2) ** 2)
    return 12742 * math.asin(min(1, math.sqrt(h)))


def mercator(lat, lon):
    lat = max(-84.0, min(84.0, lat))
    return (lon + 180) / 360, (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2


def mercator_array(points):
    points = np.asarray(points, float)
    lat = np.clip(points[:, 0], -84, 84)
    return np.c_[(points[:, 1] + 180) / 360, (1 - np.arcsinh(np.tan(np.radians(lat))) / math.pi) / 2]


def km_per_unit(y):
    """Kilometres covered by one Web Mercator unit (the whole world is 1 unit wide) at height y."""
    return EARTH_KM / math.cosh(math.pi * (1 - 2 * y))


def great_circle(a, b, steps=72, bulge=0.07):
    """Flight arc in mercator units. The bulge keeps the outbound and return flights apart."""
    def vector(p):
        lat, lon = math.radians(p[0]), math.radians(p[1])
        return np.array([math.cos(lat) * math.cos(lon), math.cos(lat) * math.sin(lon), math.sin(lat)])
    u, v = vector(a), vector(b)
    angle = math.acos(float(np.clip(u @ v, -1, 1)))
    t = np.linspace(0, 1, steps)
    if angle < 1e-6:
        return np.repeat(mercator_array([a]), steps, 0)
    q = (np.sin((1 - t) * angle)[:, None] * u + np.sin(t * angle)[:, None] * v) / math.sin(angle)
    lon = np.degrees(np.unwrap(np.arctan2(q[:, 1], q[:, 0])))
    path = mercator_array(np.c_[np.degrees(np.arcsin(np.clip(q[:, 2], -1, 1))), lon])
    delta = path[-1] - path[0]
    return path + np.outer(np.sin(math.pi * t) * bulge, [-delta[1], delta[0]])


class World:
    def __init__(self):
        data = np.load(ASSETS / "world.npz")
        self.countries = json.loads(str(data["countries"]))
        self.cities = json.loads(str(data["cities"]))
        self.owner = data["owner"]
        for key in ("land", "states", "lakes"):
            points, at = data[key].astype(np.float64), data[f"{key}_at"]
            parts = [points[i:j] for i, j in zip(at, at[1:])]
            setattr(self, key, [(p, p.min(0), p.max(0)) for p in parts])
        self._low = np.array([low for _, low, _ in self.land])
        self._high = np.array([high for _, _, high in self.land])
        self._city_at = np.array([c["at"] for c in self.cities])
        self._city_pop = np.array([c["pop"] for c in self.cities], float)
        self._country_cache = {}

    def country(self, point, coast_km=25):
        """Country index at a point; on piers and small islands, the nearest coast within coast_km."""
        key = round(point[0], 2), round(point[1], 2)
        if key not in self._country_cache:
            self._country_cache[key] = self._find_country(key, coast_km)
        return self._country_cache[key]

    def _find_country(self, point, coast_km):
        x, y = mercator(*point)
        inside = np.where((self._low <= [x, y]).all(1) & (self._high >= [x, y]).all(1))[0]
        for i in inside:
            ring = self.land[i][0]
            x0, y0, x1, y1 = ring[:-1, 0], ring[:-1, 1], ring[1:, 0], ring[1:, 1]
            cross = (y0 > y) != (y1 > y)
            if np.count_nonzero(x < (x1[cross] - x0[cross]) * (y - y0[cross]) / (y1[cross] - y0[cross]) + x0[cross]) % 2:
                return int(self.owner[i])
        if not coast_km:
            return None
        reach = coast_km / km_per_unit(y)
        near = np.where((self._low <= [x + reach, y + reach]).all(1) & (self._high >= [x - reach, y - reach]).all(1))[0]
        best = min(((np.hypot(*(self.land[i][0] - [x, y]).T).min(), i) for i in near), default=(1, None))
        return int(self.owner[best[1]]) if best[0] <= reach else None

    def at_sea(self, a, b):
        """True when most of the straight line between two points is over water."""
        samples = [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for t in np.linspace(0.08, 0.92, 9)]
        return sum(self._find_country(p, 0) is None for p in samples) >= 6

    def extent_km(self, index):
        mine = self.owner == index
        low, high = self._low[mine].min(0), self._high[mine].max(0)
        return float((high - low).max() * km_per_unit((low[1] + high[1]) / 2))

    def nation(self, index):
        """Folds dependencies into their sovereign country, so Puerto Rico counts as the United States."""
        country = self.countries[index]
        if country["type"] != "Dependency":
            return index
        for i, other in enumerate(self.countries):
            if other["admin"] == country["sovereign"]:
                return i
        return index

    @lru_cache(None)
    def city(self, point, within_km=30):
        """Best-known city near a point: nearby, and preferably large (an airport belongs to its metropolis)."""
        rough = np.where((np.abs(self._city_at[:, 0] - point[0]) < .6)
                         & (np.abs((self._city_at[:, 1] - point[1] + 180) % 360 - 180) < 1.2))[0]
        best, score = None, 1e9
        for i in rough:
            km = distance_km(point, self._city_at[i])
            value = km - 7 * math.log10(self._city_pop[i] + 10)
            if km <= within_km and value < score:
                best, score = int(i), value
        return best
