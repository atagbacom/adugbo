"""Structures produites par le pipeline, communes à tous les pays."""
from __future__ import annotations

from dataclasses import dataclass, field

from shapely.geometry.base import BaseGeometry


def unite(*, code: str, country: str, level: int, kind: str, name: str, parent: str | None,
          center: list[float], has_boundary: bool, aliases=(), names: dict | None = None,
          population: int | None = None, population_year: int | None = None,
          verified: bool = True, active: bool = True, replaced_by: str | None = None,
          sources: dict | None = None) -> dict:
    """Un lieu au format de spec/schemas/unit.schema.json."""
    vus, alias = {name}, []
    for a in aliases:
        a = (a or "").strip()
        if a and a not in vus:
            vus.add(a)
            alias.append(a)
    return {
        "code": code, "country": country, "level": level, "kind": kind, "name": name,
        "parent": parent, "aliases": alias, "names": dict(sorted((names or {}).items())),
        "center": center, "has_boundary": has_boundary, "active": active,
        "replaced_by": replaced_by, "population": population, "population_year": population_year,
        "verified": verified, "sources": dict(sorted((sources or {}).items())),
    }


@dataclass
class Rapport:
    """Ce que le contrôle qualité doit montrer : réparations, doutes, manques."""
    sections: dict[str, list[str]] = field(default_factory=dict)
    chiffres: dict[str, int | str] = field(default_factory=dict)

    def note(self, section: str, ligne: str) -> None:
        self.sections.setdefault(section, []).append(ligne)

    def compte(self, cle: str, valeur: int | str) -> None:
        self.chiffres[cle] = valeur


@dataclass
class Fabrication:
    country: str
    units: list[dict]
    places: list[dict]
    boundaries: list[tuple[str, int, str, BaseGeometry]]
    sources: list[dict]
    rapport: Rapport
