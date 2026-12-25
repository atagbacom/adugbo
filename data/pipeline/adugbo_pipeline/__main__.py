"""python -m adugbo_pipeline construire --pays bj
python -m adugbo_pipeline comparer-loi-bj"""
from __future__ import annotations

import argparse
import importlib
import json
import sys
from pathlib import Path

from .export import ecrire
from .registre import Registre

RACINE = Path(__file__).resolve().parents[3]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="adugbo_pipeline")
    sous = parser.add_subparsers(dest="commande", required=True)
    c = sous.add_parser("construire", help="fabriquer les données d'un pays")
    c.add_argument("--pays", required=True, help="code ISO à deux lettres (bj)")
    c.add_argument("--version", required=True, help="version des données (ex. 2026.12.0)")
    c.add_argument("--sources", type=Path, default=RACINE / "data" / "sources")
    c.add_argument("--sortie", type=Path, default=RACINE / "data" / "build")
    c.add_argument("--sans-registre", action="store_true",
                   help="ne pas enregistrer les nouveaux codes (essai)")
    k = sous.add_parser("comparer-loi-bj",
                        help="comparer les villages fabriqués à la liste officielle des 5 290 (PDF de la loi)")
    k.add_argument("--pdf", type=Path, default=RACINE / "data" / "sources" / "bj" / "loi" / "liste-5290-villages-quartiers.pdf")
    k.add_argument("--donnees", type=Path, default=RACINE / "data" / "build" / "bj")
    k.add_argument("--sortie", type=Path, default=RACINE / "data" / "build" / "rapports" / "loi-bj.csv")
    args = parser.parse_args(argv)
    if args.commande == "comparer-loi-bj":
        return comparer_loi_bj(args)

    pays = args.pays.lower()
    try:
        module = importlib.import_module(f".pays.{pays}", __package__)
    except ModuleNotFoundError:
        print(f"Pays non pris en charge : {pays}", file=sys.stderr)
        return 2
    config = json.loads((RACINE / "spec" / "pays" / f"{pays}.json").read_text(encoding="utf-8"))
    registre = Registre.ouvrir(RACINE / "data" / "registre" / f"{pays}.csv")
    fabrication = module.construire(args.sources / pays, registre,
                                    RACINE / "data" / "corrections" / pays / "noms.csv", config)
    dossier = ecrire(fabrication, args.sortie, args.version, config)
    if not args.sans_registre:
        registre.enregistrer()
    for k, v in fabrication.rapport.chiffres.items():
        print(f"{k:42} {v}")
    print(f"→ {dossier}")
    return 0


def comparer_loi_bj(args) -> int:
    import csv
    from collections import Counter

    from .pays import bj_loi

    loi = bj_loi.lire(bj_loi.texte_du_pdf(args.pdf))
    lus = sum(len(a.villages) for a in loi)
    for e in bj_loi.ecarts(loi):
        print(f"écart : {e}")
    unites = json.loads((args.donnees / "units.json").read_text(encoding="utf-8"))
    lignes, remarques = bj_loi.comparer(loi, unites)
    args.sortie.parent.mkdir(parents=True, exist_ok=True)
    with args.sortie.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=bj_loi.COLONNES)
        w.writeheader()
        w.writerows(lignes)
    print(f"loi : {len(loi)} arrondissements, {lus} villages et quartiers (annoncés : {bj_loi.TOTAL_ANNONCE})")
    for r in remarques:
        print(f"arrondissement, {r}")
    compte = Counter(ligne["etat"] for ligne in lignes)
    for e in bj_loi.ETATS:
        print(f"{e:22} {compte[e]}")
    print(f"→ {args.sortie}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
