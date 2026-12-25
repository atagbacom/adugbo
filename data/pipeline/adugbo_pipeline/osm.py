"""Lecture des lieux nommés (nœuds place=*) d'un extrait OpenStreetMap."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import osmium

# Étiquettes OSM qui donnent d'autres formes du nom.
ETIQUETTES_ALIAS = ("alt_name", "old_name", "loc_name", "official_name", "short_name", "name:fr")
_LANGUE = re.compile(r"^name:([a-z]{2,3})$")


@dataclass
class LieuOSM:
    id: str
    place: str
    name: str
    lon: float
    lat: float
    aliases: list[str] = field(default_factory=list)
    names: dict[str, str] = field(default_factory=dict)
    wikidata: str | None = None


def _alias(tags) -> list[str]:
    sortie: list[str] = []
    for cle in ETIQUETTES_ALIAS:
        valeur = tags.get(cle)
        if valeur:
            sortie.extend(v.strip() for v in valeur.split(";") if v.strip())
    return sortie


class _Lecteur(osmium.SimpleHandler):
    def __init__(self, types: set[str]):
        super().__init__()
        self.types = types
        self.lieux: list[LieuOSM] = []
        self.sans_nom = 0

    def node(self, n):
        place = n.tags.get("place")
        if place not in self.types:
            return
        nom = n.tags.get("name")
        if not nom:
            self.sans_nom += 1
            return
        noms = {}
        for t in n.tags:
            m = _LANGUE.match(t.k)
            if m:
                noms[m.group(1)] = t.v
        self.lieux.append(LieuOSM(
            id=f"node/{n.id}", place=place, name=nom.strip(),
            lon=n.location.lon, lat=n.location.lat,
            aliases=_alias(n.tags), names=noms, wikidata=n.tags.get("wikidata"),
        ))


def lire_lieux(chemin: Path, types: set[str]) -> tuple[list[LieuOSM], int]:
    """Lieux nommés des types demandés, et nombre de lieux ignorés faute de nom."""
    lecteur = _Lecteur(types)
    lecteur.apply_file(str(chemin), locations=False)
    return lecteur.lieux, lecteur.sans_nom


def date_osm(chemin: Path) -> str:
    """Date de l'extrait, lue dans son en-tête."""
    lecteur = osmium.io.Reader(str(chemin), osmium.osm.osm_entity_bits.NOTHING)
    try:
        return lecteur.header().get("osmosis_replication_timestamp") or "inconnue"
    finally:
        lecteur.close()
