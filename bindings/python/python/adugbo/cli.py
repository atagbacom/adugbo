"""Commande ``adugbo`` : chercher un nom, localiser un point GPS, rattacher un fichier.

    adugbo search godome --niveau 3
    adugbo locate 6.407135 2.33452
    adugbo match ventes.xlsx --colonne Commune --niveau 2 --sortie ventes-codes.xlsx
    adugbo match enquete.csv --colonnes Departement,Commune,Arrondissement

Les fichiers CSV (séparateur deviné : virgule, point-virgule ou tabulation) et
Excel ``.xlsx`` (avec openpyxl) sont lus ; la sortie garde toutes les colonnes
d'origine et ajoute les colonnes ``adugbo_*``.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from . import Adugbo, DonneesIntrouvables, __version__
from .tableaux import COLONNES, rattacher


def _moteur(args: argparse.Namespace) -> Adugbo:
    if args.donnees:
        return Adugbo.depuis_dossier(*args.donnees)
    return Adugbo(*args.pays.split(","))


# ------------------------------------------------------------------ fichiers

def lire(chemin: Path, feuille: Optional[str] = None) -> Tuple[List[str], List[Dict[str, Any]]]:
    """En-têtes et lignes d'un fichier CSV ou XLSX."""
    if chemin.suffix.lower() in (".xlsx", ".xlsm"):
        return _lire_xlsx(chemin, feuille)
    texte = chemin.read_text(encoding="utf-8-sig")
    try:
        dialecte = csv.Sniffer().sniff(texte[:4096], delimiters=",;\t")
    except csv.Error:
        dialecte = csv.excel
    lecteur = csv.DictReader(io.StringIO(texte), dialect=dialecte)
    lignes = list(lecteur)
    return list(lecteur.fieldnames or []), lignes


def _lire_xlsx(chemin: Path, feuille: Optional[str]):
    import openpyxl

    classeur = openpyxl.load_workbook(chemin, read_only=True, data_only=True)
    ws = classeur[feuille] if feuille else classeur.worksheets[0]
    rangs = ws.iter_rows(values_only=True)
    entetes = [("" if v is None else str(v)) for v in next(rangs, ())]
    lignes = [dict(zip(entetes, r)) for r in rangs if any(v is not None for v in r)]
    classeur.close()
    return entetes, lignes


def ecrire(chemin: Optional[Path], entetes: Sequence[str], lignes: Sequence[Dict[str, Any]]) -> None:
    if chemin is not None and chemin.suffix.lower() == ".xlsx":
        import openpyxl

        classeur = openpyxl.Workbook()
        ws = classeur.active
        ws.append(list(entetes))
        for l in lignes:
            ws.append([l.get(e) for e in entetes])
        classeur.save(chemin)
        return
    sortie = open(chemin, "w", encoding="utf-8", newline="") if chemin else sys.stdout
    try:
        w = csv.DictWriter(sortie, fieldnames=list(entetes), extrasaction="ignore")
        w.writeheader()
        w.writerows(lignes)
    finally:
        if chemin:
            sortie.close()


# ------------------------------------------------------------------ commandes

def _search(args) -> int:
    a = _moteur(args)
    for h in a.search(args.texte, args.niveau, args.dans, None, args.limite):
        print(f"{h['code']}\t{h['score']:.2f}\t{a.breadcrumb(h['code']) or h['name']}")
    return 0


def _locate(args) -> int:
    a = _moteur(args)
    l = a.locate(args.lat, args.lon)
    if l is None:
        print("hors des pays chargés", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(l, ensure_ascii=False, indent=2))
        return 0
    for u in l["units"]:
        print(f"{u['level']}\t{u['code']}\t{u['name']}")
    if l["nearest"]:
        n = l["nearest"]
        print(f"proche\t{n['unit']['code']}\t{n['unit']['name']}\t{n['distance_m']:.0f} m")
    return 0


def _match(args) -> int:
    if (args.colonne is None) == (args.colonnes is None):
        print("indiquez --colonne NOM ou --colonnes A,B,C", file=sys.stderr)
        return 2
    entetes, lignes = lire(args.fichier, args.feuille)
    voulues = [args.colonne] if args.colonne else args.colonnes.split(",")
    absentes = [c for c in voulues if c not in entetes]
    if absentes:
        print(f"colonnes absentes : {', '.join(absentes)} (présentes : {', '.join(entetes)})",
              file=sys.stderr)
        return 2
    a = _moteur(args)
    resultats = rattacher(a, lignes, colonne=args.colonne,
                          colonnes=args.colonnes.split(",") if args.colonnes else None,
                          niveau=args.niveau, premier_niveau=args.premier_niveau)
    sorties = [{**l, **r} for l, r in zip(lignes, resultats)]
    ecrire(args.sortie, [*entetes, *[c for c in COLONNES if c not in entetes]], sorties)

    compte: Dict[str, int] = {}
    for s in sorties:
        compte[s["adugbo_confiance"]] = compte.get(s["adugbo_confiance"], 0) + 1
    bilan = ", ".join(f"{compte.get(k, 0)} {k}" for k in ("exact", "high", "low", "none"))
    print(f"{len(sorties)} lignes : {bilan}", file=sys.stderr)
    return 0


def analyseur() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="adugbo", description=__doc__.split("\n")[0])
    p.add_argument("--version", action="version", version=f"adugbo {__version__}")
    commun = argparse.ArgumentParser(add_help=False)
    commun.add_argument("--pays", default="bj", help="pays à charger, séparés par des virgules (bj)")
    commun.add_argument("--donnees", action="append", type=Path, metavar="DOSSIER",
                        help="dossier de données à la place du paquet installé (répétable)")
    sous = p.add_subparsers(dest="commande", required=True)

    s = sous.add_parser("search", parents=[commun], help="chercher un nom")
    s.add_argument("texte")
    s.add_argument("--niveau", type=int)
    s.add_argument("--dans", metavar="CODE", help="limiter à une zone")
    s.add_argument("--limite", type=int, default=10)
    s.set_defaults(f=_search)

    l = sous.add_parser("locate", parents=[commun], help="lieu d'un point GPS")
    l.add_argument("lat", type=float)
    l.add_argument("lon", type=float)
    l.add_argument("--json", action="store_true")
    l.set_defaults(f=_locate)

    m = sous.add_parser("match", parents=[commun], help="rattacher les lignes d'un fichier CSV ou XLSX")
    m.add_argument("fichier", type=Path)
    m.add_argument("--colonne", help="une colonne de noms")
    m.add_argument("--colonnes", help="colonnes du plus grand au plus petit niveau, séparées par des virgules")
    m.add_argument("--niveau", type=int, help="niveau cherché avec --colonne")
    m.add_argument("--premier-niveau", type=int, default=1, help="niveau de la première des --colonnes (1)")
    m.add_argument("--feuille", help="feuille Excel (la première par défaut)")
    m.add_argument("--sortie", type=Path, help="fichier .csv ou .xlsx (sinon CSV à l'écran)")
    m.set_defaults(f=_match)
    return p


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = analyseur().parse_args(argv)
    try:
        return args.f(args)
    except DonneesIntrouvables as e:
        print(e, file=sys.stderr)
        return 3


if __name__ == "__main__":
    sys.exit(main())
