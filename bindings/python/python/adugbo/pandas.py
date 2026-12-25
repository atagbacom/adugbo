"""Accesseur pandas ``df.adugbo``.

    import adugbo.pandas                      # enregistre l'accesseur
    df = pd.read_excel("ventes.xlsx")
    df = df.adugbo.match(colonne="Commune", niveau=2)
    df = df.adugbo.match(colonnes=["Département", "Commune", "Arrondissement"])
    df = df.adugbo.locate(lat="latitude", lon="longitude")

Le moteur utilisé est celui passé en ``moteur=``, sinon le Bénin chargé une
seule fois depuis le paquet de données.
"""
from __future__ import annotations

from functools import lru_cache
from typing import Optional, Sequence

import pandas as pd

from . import Adugbo
from .tableaux import COLONNES, rattacher


@lru_cache(maxsize=None)
def _defaut(pays: str) -> Adugbo:
    return Adugbo(*pays.split(","))


@pd.api.extensions.register_dataframe_accessor("adugbo")
class AccesseurAdugbo:
    def __init__(self, df: pd.DataFrame) -> None:
        self._df = df

    def match(self, colonne: Optional[str] = None, colonnes: Optional[Sequence[str]] = None,
              niveau: Optional[int] = None, premier_niveau: int = 1, pays: str = "bj",
              moteur: Optional[Adugbo] = None) -> pd.DataFrame:
        """Copie du tableau avec les colonnes ``adugbo_*`` ajoutées."""
        a = moteur or _defaut(pays)
        lignes = self._df.to_dict("records")
        r = list(rattacher(a, lignes, colonne=colonne, colonnes=colonnes, niveau=niveau,
                           premier_niveau=premier_niveau))
        ajout = pd.DataFrame(r, columns=COLONNES, index=self._df.index)
        return pd.concat([self._df.drop(columns=[c for c in COLONNES if c in self._df]), ajout], axis=1)

    def locate(self, lat: str = "lat", lon: str = "lon", pays: str = "bj",
               moteur: Optional[Adugbo] = None) -> pd.DataFrame:
        """Copie avec, pour chaque point, le code de chaque niveau (``adugbo_niveau_1``…)
        et le lieu le plus proche (``adugbo_proche``, ``adugbo_distance_m``)."""
        a = moteur or _defaut(pays)
        rangs = []
        for y, x in zip(self._df[lat], self._df[lon]):
            l = None if pd.isna(y) or pd.isna(x) else a.locate(float(y), float(x))
            r = {}
            if l is not None:
                for u in l["units"]:
                    if u["level"] > 0:
                        r[f"adugbo_niveau_{u['level']}"] = u["code"]
                if l["nearest"]:
                    r["adugbo_proche"] = l["nearest"]["unit"]["code"]
                    r["adugbo_distance_m"] = round(l["nearest"]["distance_m"], 1)
            rangs.append(r)
        ajout = pd.DataFrame(rangs, index=self._df.index)
        return pd.concat([self._df.drop(columns=[c for c in ajout.columns if c in self._df]), ajout], axis=1)
