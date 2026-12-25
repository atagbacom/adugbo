"""Adugbo : découpage administratif jusqu'au village, en Python.

Le travail est fait par le moteur Rust (module compilé ``adugbo._adugbo``) ;
ce module ajoute le chargement des paquets de données, des entrées en
dictionnaires et l'export GeoJSON / GeoPandas.

    >>> from adugbo import Adugbo
    >>> a = Adugbo("bj")                       # pip install "atagba-adugbo[bj]"
    >>> a.search("godome", level=3)[0]["name"]
    'Godomey'
    >>> a.breadcrumb(a.locate(6.407135, 2.33452)["units"][-1]["code"])
    'Atlantique > Abomey-Calavi > Godomey'

Les coordonnées s'écrivent toujours (lat, lon) dans les appels.
"""
from __future__ import annotations

import importlib
import json
import os
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Union

from ._adugbo import Moteur as _Moteur
from ._adugbo import __version__

__all__ = ["Adugbo", "DonneesIntrouvables", "__version__", "dossier_donnees"]

Niveaux = Union[Mapping[Union[int, str], str], Sequence[Optional[str]]]


class DonneesIntrouvables(LookupError):
    """Aucune donnée pour ce pays : ni paquet installé, ni dossier indiqué."""


def dossier_donnees(pays: str) -> Path:
    """Dossier des données d'un pays.

    Cherche, dans l'ordre : la variable ``ADUGBO_DONNEES_<PAYS>`` (ex.
    ``ADUGBO_DONNEES_BJ``), puis le paquet de données ``adugbo_<pays>``.
    """
    pays = pays.lower()
    env = os.environ.get(f"ADUGBO_DONNEES_{pays.upper()}")
    if env:
        return Path(env)
    try:
        paquet = importlib.import_module(f"adugbo_{pays}")
    except ImportError:
        raise DonneesIntrouvables(
            f"pas de données pour « {pays} » : installez-les avec "
            f'pip install "atagba-adugbo[{pays}]", ou indiquez un dossier '
            f"avec Adugbo.depuis_dossier(...) ou ADUGBO_DONNEES_{pays.upper()}"
        ) from None
    return Path(paquet.chemin())


class Adugbo:
    """Le moteur, chargé avec un ou plusieurs pays.

    ``Adugbo("bj")`` charge le Bénin depuis le paquet de données installé.
    ``Adugbo()`` démarre vide : ajoutez des pays avec :meth:`load` ou
    :meth:`load_dir`.

    Toutes les fonctions du moteur sont disponibles (voir spec/FONCTIONS.md) ;
    elles renvoient des dictionnaires et des listes ordinaires.
    """

    def __init__(self, *pays: str) -> None:
        self._m = _Moteur()
        for p in pays:
            self.load(p)

    @classmethod
    def depuis_dossier(cls, *dossiers: Union[str, os.PathLike]) -> "Adugbo":
        """Moteur chargé depuis des dossiers de données (``country.json``, ``units.json``…)."""
        a = cls()
        for d in dossiers:
            a.load_dir(d)
        return a

    def load(self, pays: str) -> None:
        """Charge un pays depuis son paquet de données (ou ``ADUGBO_DONNEES_<PAYS>``)."""
        self.load_dir(dossier_donnees(pays))

    def load_dir(self, dossier: Union[str, os.PathLike]) -> None:
        self._m.load_dir(os.fspath(dossier))

    def __getattr__(self, nom: str) -> Any:
        # Tout ce qui n'est pas redéfini ici passe directement au moteur.
        if nom.startswith("_"):
            raise AttributeError(nom)
        return getattr(self._m, nom)

    def __dir__(self) -> List[str]:
        return sorted(set(super().__dir__()) | {n for n in dir(self._m) if not n.startswith("_")})

    def __repr__(self) -> str:
        return f"Adugbo({', '.join(repr(p) for p in self._m.countries())})"

    # ------------------------------------------------------------ rattachement

    def match(self, text: str, level: Optional[int] = None, within: Optional[str] = None,
              country: Optional[str] = None) -> Dict[str, Any]:
        """Rattache un nom saisi librement à une unité (alias de ``match_name``)."""
        return self._m.match_name(text, level, within, country)

    def match_hierarchy(self, levels: Niveaux, country: Optional[str] = None) -> Dict[str, Any]:
        """Rattache une ligne entière (département, commune, arrondissement…).

        ``levels`` est un dictionnaire ``{niveau: nom}`` ou une liste de noms
        rangés à partir du niveau 1 (``["Atlantique", "Abomey-Calavi", "Godomey"]``).
        Les noms vides sont ignorés.
        """
        return self._m.match_hierarchy(_niveaux(levels), country)

    # ------------------------------------------------------------ adresses

    def validate(self, address: Union[Mapping[str, Any], str]) -> List[Dict[str, Any]]:
        """Problèmes d'une adresse (dictionnaire ou JSON) ; liste vide si elle est bonne."""
        return self._m.validate(_json(address))

    def format(self, address: Union[Mapping[str, Any], str], style: str = "short") -> str:
        """Écrit une adresse : ``short``, ``long``, ``one_line`` ou ``label``."""
        return self._m.format(_json(address), style)

    # ------------------------------------------------------------ export

    def to_geojson(self, level: int, country: Optional[str] = None,
                   within: Optional[str] = None) -> Dict[str, Any]:
        """Contours d'un niveau en FeatureCollection GeoJSON (coordonnées [lon, lat]).

        ``within`` limite aux unités d'une zone (ex. les arrondissements d'une commune).
        """
        features = []
        for u in self._unites(level, country, within):
            geometrie = self._m.boundary(u["code"]) if u.get("has_boundary") else None
            if geometrie is None:
                continue
            proprietes = {k: u.get(k) for k in ("code", "name", "level", "kind", "parent", "population")}
            features.append({"type": "Feature", "properties": proprietes, "geometry": geometrie})
        return {"type": "FeatureCollection", "features": features}

    def to_geodataframe(self, level: int, country: Optional[str] = None,
                        within: Optional[str] = None):
        """Contours d'un niveau en ``geopandas.GeoDataFrame`` (EPSG:4326)."""
        import geopandas

        gj = self.to_geojson(level, country, within)
        colonnes = ["code", "name", "level", "kind", "parent", "population", "geometry"]
        if not gj["features"]:
            return geopandas.GeoDataFrame(columns=colonnes, geometry="geometry", crs="EPSG:4326")
        return geopandas.GeoDataFrame.from_features(gj["features"], crs="EPSG:4326")[colonnes]

    def _unites(self, level: int, country: Optional[str], within: Optional[str]) -> Iterable[Dict[str, Any]]:
        if within is not None:
            return self._m.descendants(within, level)
        pays = [country] if country else self._m.countries()
        return [u for p in pays for u in self._m.level(p, level)]


def _niveaux(levels: Niveaux) -> Dict[int, str]:
    if isinstance(levels, Mapping):
        paires = ((int(k), v) for k, v in levels.items())
    else:
        paires = enumerate(levels, start=1)
    return {n: str(v).strip() for n, v in paires if v is not None and str(v).strip()}


def _json(adresse: Union[Mapping[str, Any], str]) -> str:
    return adresse if isinstance(adresse, str) else json.dumps(adresse, ensure_ascii=False)
