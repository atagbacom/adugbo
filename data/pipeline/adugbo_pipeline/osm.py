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


# Lieux marquants qui portent souvent le nom de leur village : « EPP de Bogo-Bogo »,
# « Marché de Liboussou », « Centre de santé de … ». Les commerces sont écartés :
# leur nom est rarement celui du lieu.
REPERES = {
    "amenity": {"school", "college", "kindergarten", "place_of_worship", "marketplace", "hospital",
                "clinic", "health_post", "doctors", "townhall", "police", "post_office",
                "community_centre", "social_facility", "water_point", "drinking_water"},
    "office": {"government", "cooperative"},
    "healthcare": None,  # toutes les valeurs
    "building": {"school", "church", "mosque"},
}


@dataclass
class RepereOSM:
    id: str
    name: str
    tag: str
    lon: float
    lat: float


def _repere(tags) -> str | None:
    for cle, valeurs in REPERES.items():
        v = tags.get(cle)
        if v and (valeurs is None or v in valeurs):
            return f"{cle}={v}"
    return None


class _LecteurReperes(osmium.SimpleHandler):
    def __init__(self):
        super().__init__()
        self.reperes: list[RepereOSM] = []

    def _ajouter(self, o, kind, lon, lat):
        nom = o.tags.get("name")
        tag = _repere(o.tags)
        if nom and tag and "place" not in o.tags:
            self.reperes.append(RepereOSM(f"{kind}/{o.id}", nom.strip(), tag, lon, lat))

    def node(self, n):
        self._ajouter(n, "node", n.location.lon, n.location.lat)

    def way(self, w):
        try:
            points = [(nd.lon, nd.lat) for nd in w.nodes]
        except osmium.InvalidLocationError:
            return
        if points:
            self._ajouter(w, "way", sum(p[0] for p in points) / len(points),
                          sum(p[1] for p in points) / len(points))


def lire_reperes(chemin: Path) -> list[RepereOSM]:
    """Lieux marquants nommés (écoles, marchés, santé, culte, administrations)."""
    lecteur = _LecteurReperes()
    lecteur.apply_file(str(chemin), locations=True)
    lecteur.reperes.sort(key=lambda r: (r.id.split("/")[0], int(r.id.split("/")[1])))
    return lecteur.reperes
