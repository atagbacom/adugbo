"""Rattachement des lignes d'un tableau, commun à la ligne de commande et à pandas.

Deux façons de rattacher une ligne :

* une colonne (``colonne="Commune"``) : le nom est cherché seul, éventuellement
  limité à un niveau ;
* plusieurs colonnes rangées du plus grand au plus petit niveau
  (``colonnes=["Département", "Commune", "Arrondissement"]``) : la ligne est
  rattachée en entier et l'incohérence entre niveaux est signalée.
"""
from __future__ import annotations

from typing import Any, Dict, Iterable, Iterator, List, Mapping, Optional, Sequence

COLONNES = ["adugbo_code", "adugbo_nom", "adugbo_chemin", "adugbo_score",
            "adugbo_confiance", "adugbo_ambigu", "adugbo_remarque"]

# Du moins sûr au plus sûr : la confiance d'une ligne est celle de son niveau le plus faible.
_RANG = {"none": 0, "low": 1, "high": 2, "exact": 3}


def rattacher(moteur, lignes: Iterable[Mapping[str, Any]], *, colonne: Optional[str] = None,
              colonnes: Optional[Sequence[str]] = None, niveau: Optional[int] = None,
              premier_niveau: int = 1, pays: Optional[str] = None) -> Iterator[Dict[str, Any]]:
    """Pour chaque ligne, un dictionnaire aux clés :data:`COLONNES`."""
    if (colonne is None) == (colonnes is None):
        raise ValueError("indiquez soit colonne, soit colonnes")
    for ligne in lignes:
        if colonne is not None:
            yield _une_colonne(moteur, ligne.get(colonne), niveau, pays)
        else:
            noms = {premier_niveau + i: ligne.get(c) for i, c in enumerate(colonnes)}
            yield _plusieurs_colonnes(moteur, noms, pays)


def _vide(texte: Any) -> bool:
    return texte is None or (isinstance(texte, float) and texte != texte) or not str(texte).strip()


def _resultat(moteur, code: Optional[str], score: Optional[float], confiance: str,
              ambigu: bool, remarque: str = "") -> Dict[str, Any]:
    u = moteur.get(code) if code else None
    return {
        "adugbo_code": code or "",
        "adugbo_nom": u["name"] if u else "",
        "adugbo_chemin": (moteur.breadcrumb(code) or "") if code else "",
        "adugbo_score": round(score, 3) if score is not None else None,
        "adugbo_confiance": confiance,
        "adugbo_ambigu": ambigu,
        "adugbo_remarque": remarque,
    }


def _une_colonne(moteur, texte: Any, niveau: Optional[int], pays: Optional[str]) -> Dict[str, Any]:
    if _vide(texte):
        return _resultat(moteur, None, None, "none", False, "vide")
    m = moteur.match_name(str(texte), niveau, None, pays)
    best = m["best"]
    if best is None:
        return _resultat(moteur, None, None, "none", False, "introuvable")
    remarque = ""
    if m["ambiguous"]:
        autres = ", ".join(a["code"] for a in m["alternatives"][:3])
        remarque = f"autres possibilités : {autres}"
    return _resultat(moteur, best["code"], best["score"], m["confidence"], m["ambiguous"], remarque)


def _plusieurs_colonnes(moteur, noms: Dict[int, Any], pays: Optional[str]) -> Dict[str, Any]:
    noms = {n: str(t).strip() for n, t in noms.items() if not _vide(t)}
    if not noms:
        return _resultat(moteur, None, None, "none", False, "vide")
    m = moteur.match_hierarchy(noms, pays)
    niveaux: List[Dict[str, Any]] = m["levels"]
    trouves = [x for x in niveaux if x["best"] is not None]
    confiance = min((x["confidence"] for x in niveaux), key=_RANG.__getitem__, default="none")
    ambigu = any(x["ambiguous"] for x in niveaux)
    score = min((x["best"]["score"] for x in trouves), default=None)
    remarques = list(m["issues"])
    if not m["consistent"]:
        remarques.insert(0, "niveaux incohérents")
    if m["code"] is None:
        confiance = "none"
    return _resultat(moteur, m["code"], score, confiance, ambigu, " ; ".join(remarques))
