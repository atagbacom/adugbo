"""Outils géométriques communs (WGS 84)."""
from __future__ import annotations

import json
import math
from pathlib import Path

from shapely import make_valid, set_precision
from shapely.geometry import MultiPolygon, Polygon, mapping, shape
from shapely.geometry.base import BaseGeometry
from shapely.strtree import STRtree

RAYON_TERRE_M = 6_371_008.8


def lire_geojson(chemin: Path) -> list[tuple[dict, BaseGeometry]]:
    donnees = json.loads(chemin.read_text(encoding="utf-8"))
    sortie = []
    for f in donnees["features"]:
        geom = shape(f["geometry"])
        if not geom.is_valid:
            geom = make_valid(geom)
        sortie.append((f["properties"], surfaces(geom)))
    return sortie


def surfaces(geom: BaseGeometry) -> BaseGeometry:
    """Ne garde que les surfaces (make_valid peut laisser des lignes ou des points)."""
    if isinstance(geom, (Polygon, MultiPolygon)):
        return geom
    polys = [g for g in getattr(geom, "geoms", []) if isinstance(g, (Polygon, MultiPolygon))]
    parts: list[Polygon] = []
    for p in polys:
        parts.extend(p.geoms if isinstance(p, MultiPolygon) else [p])
    return MultiPolygon(parts)


def centre(geom: BaseGeometry) -> list[float]:
    """Point toujours à l'intérieur de la surface, [lon, lat]."""
    p = geom.point_on_surface()
    return [round(p.x, 6), round(p.y, 6)]


def distance_m(lon1: float, lat1: float, lon2: float, lat2: float) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * RAYON_TERRE_M * math.asin(math.sqrt(a))


def vers_geojson(geom: BaseGeometry, decimales: int = 5) -> dict:
    return mapping(set_precision(geom, 10 ** -decimales))


class Index:
    """Recherche du polygone qui contient un point, ou du plus proche."""

    def __init__(self, elements: list[tuple[str, BaseGeometry]]):
        self.codes = [c for c, _ in elements]
        self.geoms = [g for _, g in elements]
        self.arbre = STRtree(self.geoms)

    def contenant(self, point) -> str | None:
        for i in self.arbre.query(point, predicate="intersects"):
            return self.codes[int(i)]
        return None

    def plus_proche(self, point, max_m: float) -> str | None:
        i = self.arbre.nearest(point)
        if i is None:
            return None
        geom = self.geoms[int(i)]
        proche = geom.exterior.interpolate(geom.exterior.project(point)) if isinstance(geom, Polygon) \
            else min((p.exterior.interpolate(p.exterior.project(point)) for p in geom.geoms),
                     key=lambda q: q.distance(point))
        if distance_m(point.x, point.y, proche.x, proche.y) <= max_m:
            return self.codes[int(i)]
        return None

    def recouvrements(self, geom: BaseGeometry) -> list[tuple[str, float]]:
        """Codes des polygones qui recouvrent geom, avec la part de geom couverte, du plus grand au plus petit."""
        parts = []
        for i in self.arbre.query(geom, predicate="intersects"):
            a = self.geoms[int(i)].intersection(geom).area
            if a > 0:
                parts.append((self.codes[int(i)], a / geom.area))
        return sorted(parts, key=lambda x: -x[1])

    def plus_grand_recouvrement(self, geom: BaseGeometry) -> str | None:
        meilleur, aire = None, 0.0
        for i in self.arbre.query(geom, predicate="intersects"):
            a = self.geoms[int(i)].intersection(geom).area
            if a > aire:
                meilleur, aire = self.codes[int(i)], a
        return meilleur
