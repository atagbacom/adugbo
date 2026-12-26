"""Registre des codes stables.

Un code inscrit au registre n'est jamais modifié ni réattribué. Un lieu
reconnu à une nouvelle fabrication (même parent, même clé de nom)
retrouve son code ; un lieu nouveau reçoit le numéro libre suivant sous
son parent, jamais un numéro déjà utilisé, même par un lieu disparu.
"""
from __future__ import annotations

import csv
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

COLONNES = ["code", "parent", "level", "key", "name", "lon", "lat", "created"]


def _nombre(texte: str) -> float | None:
    return float(texte) if texte else None


@dataclass
class Entree:
    code: str
    parent: str
    level: int
    key: str
    name: str
    lon: float | None  # vide pour un village connu par la loi mais pas localisé
    lat: float | None
    created: str


@dataclass
class Registre:
    chemin: Path
    entrees: dict[str, Entree] = field(default_factory=dict)
    _par_cle: dict[tuple[str, str], str] = field(default_factory=dict)
    _dernier: dict[str, int] = field(default_factory=dict)
    vus: set[str] = field(default_factory=set)
    nouveaux: list[str] = field(default_factory=list)

    @classmethod
    def ouvrir(cls, chemin: Path) -> "Registre":
        registre = cls(chemin)
        if chemin.exists():
            with chemin.open(encoding="utf-8", newline="") as f:
                for ligne in csv.DictReader(f):
                    e = Entree(
                        code=ligne["code"], parent=ligne["parent"], level=int(ligne["level"]),
                        key=ligne["key"], name=ligne["name"],
                        lon=_nombre(ligne["lon"]), lat=_nombre(ligne["lat"]), created=ligne["created"],
                    )
                    registre._ajouter(e)
        return registre

    def _ajouter(self, e: Entree) -> None:
        if e.code in self.entrees:
            raise ValueError(f"code en double dans le registre : {e.code}")
        if (e.parent, e.key) in self._par_cle:
            raise ValueError(f"clé en double sous {e.parent} : {e.key}")
        self.entrees[e.code] = e
        self._par_cle[(e.parent, e.key)] = e.code
        numero = int(e.code[len(e.parent):])
        self._dernier[e.parent] = max(self._dernier.get(e.parent, 0), numero)

    def code_pour(self, parent: str, level: int, key: str, name: str,
                  lon: float | None, lat: float | None, chiffres: int) -> str:
        """Code du lieu (parent, key) : celui du registre, ou un nouveau."""
        existant = self._par_cle.get((parent, key))
        if existant:
            self.vus.add(existant)
            return existant
        numero = self._dernier.get(parent, 0) + 1
        if numero >= 10 ** chiffres:
            raise ValueError(f"plus de numéro libre sous {parent}")
        code = f"{parent}{numero:0{chiffres}d}"
        self._ajouter(Entree(code, parent, level, key, name,
                             None if lon is None else round(lon, 6), None if lat is None else round(lat, 6),
                             date.today().isoformat()))
        self.vus.add(code)
        self.nouveaux.append(code)
        return code

    def code_de(self, parent: str, key: str) -> str | None:
        """Code déjà attribué à (parent, key), s'il existe."""
        return self._par_cle.get((parent, key))

    def disparus(self) -> list[Entree]:
        """Lieux du registre absents de cette fabrication."""
        return [e for c, e in sorted(self.entrees.items()) if c not in self.vus]

    def enregistrer(self) -> None:
        self.chemin.parent.mkdir(parents=True, exist_ok=True)
        with self.chemin.open("w", encoding="utf-8", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(COLONNES)
            for code in sorted(self.entrees):
                e = self.entrees[code]
                w.writerow([e.code, e.parent, e.level, e.key, e.name,
                            "" if e.lon is None else e.lon, "" if e.lat is None else e.lat, e.created])
