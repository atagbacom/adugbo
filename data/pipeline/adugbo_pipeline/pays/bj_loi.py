"""Liste officielle des 5 290 villages et quartiers de ville du Bénin.

Source : « Liste des unités administratives locales en République du Bénin »,
annexe de la loi n° 2013-05 du 15 février 2013 portant création, organisation,
attributions et fonctionnement des unités administratives locales, telle que
publiée en PDF (data/sources/bj/loi/liste-5290-villages-quartiers.pdf).

Le texte est extrait par `pdftotext -layout` (poppler-utils), puis lu ligne à
ligne : département, commune, arrondissement, puis les villages numérotés.
Chaque arrondissement annonce son nombre de villages ; `lire` vérifie que le
compte lu est le même, et signale l'écart sinon.
"""
from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

PDF = Path("data/sources/bj/loi/liste-5290-villages-quartiers.pdf")
TOTAL_ANNONCE = 5290

_APOS = "[’'`]"
_DEPARTEMENT = re.compile(rf"^DEPARTEMENT\s+(?:DE\s+L{_APOS}\s*|DE\s+LA\s+|DES\s+|DU\s+|DE\s+)(.+?)\s*:", re.I)
_COMMUNE = re.compile(rf"^(?:COMMUNE\s+(?:D{_APOS}\s*|DES\s+|DE\s+|DU\s+)(.+?)|(COTONOU))\s*(?::.*)?$", re.I)
_ARR_ORDINAL = re.compile(r"^(\d+)\s*(?:er|ère|ème|e)\s+arrondissement\b\s*:?\s*(\d+)", re.I)
_ARRONDISSEMENT = re.compile(rf"^arrondissement\s+(?:d{_APOS}\s*|des\s+|du\s+|de\s+)?(.+)$", re.I)
_NOMBRE = re.compile(r"^(.*?)\s*:\s*(\d+)\b|^(.*?)\s+(\d+)\s*vi", re.I)
# « 1. 12. Zougoumè » : la mise en page ajoute parfois un numéro devant le vrai.
_VILLAGE = re.compile(r"^(\d+)\s*\.\s*(?:\d+\s*\.\s*)?(.*)$")


@dataclass
class Arrondissement:
    departement: str
    commune: str
    nom: str | None          # None pour les arrondissements numérotés (Cotonou, Porto-Novo, Parakou)
    rang: int | None         # 1 pour « 1er Arrondissement »
    annonce: int
    villages: list[str] = field(default_factory=list)
    ligne: int = 0
    quartiers: bool = False  # « quartiers de ville » plutôt que « villages »

    @property
    def libelle(self) -> str:
        return self.nom or f"{self.rang}e arrondissement"


def texte_du_pdf(pdf: Path = PDF) -> str:
    sortie = subprocess.run(["pdftotext", "-layout", str(pdf), "-"], check=True,
                            capture_output=True, text=True)
    return sortie.stdout


def lire(texte: str) -> list[Arrondissement]:
    """Arrondissements et villages, dans l'ordre du document."""
    arrondissements: list[Arrondissement] = []
    departement = commune = None
    courant: Arrondissement | None = None
    for n, brute in enumerate(texte.splitlines(), 1):
        ligne = re.sub(r"\s+", " ", brute).strip()
        if not ligne:
            continue
        if m := _DEPARTEMENT.match(ligne):
            departement, commune, courant = m.group(1), None, None
            continue
        if ligne.upper().startswith(("COMMUNE ", "COTONOU")) and (m := _COMMUNE.match(ligne)):
            commune, courant = (m.group(1) or m.group(2)).strip(), None
            continue
        if m := _ARR_ORDINAL.match(ligne):
            courant = Arrondissement(departement, commune, None, int(m.group(1)), int(m.group(2)), ligne=n,
                                     quartiers="quart" in ligne.lower())
            arrondissements.append(courant)
            continue
        if m := _ARRONDISSEMENT.match(ligne):
            reste = m.group(1)
            c = _NOMBRE.match(reste)
            if not c:
                raise ValueError(f"ligne {n} : nombre de villages introuvable : {ligne!r}")
            nom, annonce = (c.group(1), c.group(2)) if c.group(1) is not None else (c.group(3), c.group(4))
            courant = Arrondissement(departement, commune, nom.strip(), None, int(annonce), ligne=n,
                                     quartiers="quart" in ligne.lower())
            arrondissements.append(courant)
            continue
        if (m := _VILLAGE.match(ligne)) and courant is not None:
            nom = m.group(2).strip()
            if nom:                  # « 10. » seul : numéro sans nom dans le document
                courant.villages.append(nom)
    return arrondissements


def ecarts(arrondissements: list[Arrondissement]) -> list[str]:
    """Arrondissements dont le nombre de villages lus diffère du nombre annoncé."""
    return [f"{a.commune} / {a.nom or f'{a.rang}e arrondissement'} : {len(a.villages)} lus, {a.annonce} annoncés (ligne {a.ligne})"
            for a in arrondissements if len(a.villages) != a.annonce]


# ------------------------------------------------------------------ comparaison

_ROMAINS = {"1": "i", "2": "ii", "3": "iii", "4": "iv"}
ETATS = ("identique", "proche", "autre_arrondissement", "manquant", "hors_loi")
COLONNES = ("departement", "commune", "arrondissement", "arrondissement_code", "nom_loi",
            "etat", "code", "nom_adugbo", "arrondissement_adugbo", "score")


def cle_loi(nom: str) -> str:
    """Clé de rapprochement : « Kandi 1 » = « Kandi I », « Allada Centre » = « Allada »."""
    from ..texte import cle
    t = re.sub(r"\b(\d)\b", lambda m: _ROMAINS.get(m.group(1), m.group(1)), cle(nom))
    return re.sub(r"\s+", " ", re.sub(r"\bcentre\b", "", t)).strip()


# Deux orthographes d'une même prononciation (clé phonétique identique) :
# « Hinzoumè » / « Hinzounmè ». Sous le nom identique, au-dessus des seuils.
MEME_PRONONCIATION = 0.96


def score(nom: str | tuple[str, ...], unite: dict) -> float:
    """Ressemblance de 0 à 1 (+ 0,01 si le nom est le même, « Centre » compris ;
    0,96 au moins pour une même prononciation).

    `nom` peut être une suite de variantes ; la meilleure compte.
    """
    from difflib import SequenceMatcher

    from ..texte import cle, cle_phonetique
    variantes = (nom,) if isinstance(nom, str) else nom

    def un(v: str, n: str) -> float:
        r = SequenceMatcher(None, cle_loi(v), cle_loi(n)).ratio() + (0.01 if cle(v) == cle(n) else 0)
        if r < MEME_PRONONCIATION and len(cle_phonetique(v)) >= 4 and cle_phonetique(v) == cle_phonetique(n):
            r = MEME_PRONONCIATION
        return r
    return max(un(v, n) for v in variantes for n in [unite["name"], *unite["aliases"]])


def apparier(gauche: list, droite: list[dict], nom, seuil: float = 0.0, bonus=None) -> dict[int, tuple[dict, float]]:
    """Appariement un pour un, les paires les plus proches d'abord."""
    paires = sorted(((score(nom(g), d) + (bonus(g, d) if bonus else 0), i, j)
                     for i, g in enumerate(gauche) for j, d in enumerate(droite)), reverse=True)
    pris_g, pris_d, res = set(), set(), {}
    for s, i, j in paires:
        if s < seuil or i in pris_g or j in pris_d:
            continue
        pris_g.add(i)
        pris_d.add(j)
        res[i] = (droite[j], s)
    return res


def comparer(loi: list[Arrondissement], unites: list[dict]) -> tuple[list[dict], list[str]]:
    """Rapproche la liste de la loi des unités d'Adugbo.

    Renvoie une ligne par village (de la loi ou d'Adugbo) et les remarques sur
    les arrondissements. États : identique (même nom aux accents et à la ponctuation près), proche (orthographe voisine, score
    ≥ 0,8), autre_arrondissement (même nom, rattaché ailleurs dans le même
    département), manquant (dans la loi, pas chez nous), hors_loi (chez nous,
    pas dans la loi).
    """
    par_code = {u["code"]: u for u in unites}
    enfants: dict[str | None, list[dict]] = {}
    for u in unites:
        enfants.setdefault(u["parent"], []).append(u)
    racine = next(u for u in unites if u["level"] == 0)

    lignes: list[dict] = []
    remarques: list[str] = []
    departements = list(dict.fromkeys(a.departement for a in loi))
    for i, (dep, _) in apparier(departements, enfants[racine["code"]], str).items():
        nom_dep = departements[i]
        arrs = [a for a in loi if a.departement == nom_dep]
        communes = list(dict.fromkeys(a.commune for a in arrs))
        commune_de = {communes[j]: c for j, (c, _) in apparier(communes, enfants[dep["code"]], str).items()}
        nos_arrs = [a for c in enfants[dep["code"]] for a in enfants.get(c["code"], [])]
        # Un arrondissement peut avoir changé de commune : on cherche dans tout le
        # département, avec une préférence pour la même commune.
        rattache = apparier(arrs, nos_arrs, lambda a: a.nom or f"{a.rang}e arrondissement", 0.85,
                             lambda a, u: 0.3 if u["parent"] == commune_de[a.commune]["code"] else 0)
        vus = set()
        for k, a in enumerate(arrs):
            commune = commune_de[a.commune]
            unite = rattache.get(k, (None, 0))[0]
            nom_arr = a.nom or f"{a.rang}e arrondissement"
            if unite is None:
                remarques.append(f"dans la loi seulement : {commune['name']} / {nom_arr}")
            else:
                vus.add(unite["code"])
                if unite["parent"] != commune["code"]:
                    remarques.append(f"autre commune : {unite['name']} est dans {commune['name']} selon la loi, "
                                     f"dans {par_code[unite['parent']]['name']} chez nous")
            villages = enfants.get(unite["code"], []) if unite else []
            trouves = apparier(a.villages, villages, str, 0.8)
            base = dict(departement=dep["name"], commune=commune["name"],
                        arrondissement=unite["name"] if unite else nom_arr,
                        arrondissement_code=unite["code"] if unite else "", arrondissement_adugbo="")
            for m, nom in enumerate(a.villages):
                u, s = trouves.get(m, (None, 0.0))
                lignes.append(dict(base, nom_loi=nom, etat=("identique" if s >= 1 else "proche") if u else "manquant",
                                   code=u["code"] if u else "", nom_adugbo=u["name"] if u else "", score=round(s, 2)))
            apparies = {id(u) for u, _ in trouves.values()}
            for u in villages:
                if id(u) not in apparies:
                    lignes.append(dict(base, nom_loi="", etat="hors_loi", code=u["code"], nom_adugbo=u["name"], score=""))
        for u in nos_arrs:
            if u["code"] not in vus:
                remarques.append(f"chez nous seulement : {par_code[u['parent']]['name']} / {u['name']}")

    # Village rattaché à un autre arrondissement (souvent : point OSM près d'une
    # limite) : on rapproche les manquants des hors_loi, commune puis département.
    for portee in ("commune", "departement"):
        groupes: dict[str, tuple[list, list]] = {}
        for ligne in lignes:
            if ligne["etat"] in ("manquant", "hors_loi"):
                groupes.setdefault(ligne[portee], ([], []))[ligne["etat"] == "hors_loi"].append(ligne)
        for manquants, hors in groupes.values():
            if not manquants or not hors:
                continue
            cibles = [dict(par_code[h["code"]], _ligne=h) for h in hors]
            for m, (u, s) in apparier(manquants, cibles, lambda x: x["nom_loi"], 0.85).items():
                h = u["_ligne"]
                manquants[m].update(etat="autre_arrondissement", code=h["code"], nom_adugbo=h["nom_adugbo"],
                                    arrondissement_adugbo=par_code[par_code[h["code"]]["parent"]]["name"],
                                    score=round(s, 2))
                h["etat"] = "_apparie"
    return [ligne for ligne in lignes if ligne["etat"] != "_apparie"], remarques
