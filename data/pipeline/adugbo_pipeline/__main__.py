"""python -m adugbo_pipeline construire --pays bj"""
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
    args = parser.parse_args(argv)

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


if __name__ == "__main__":
    raise SystemExit(main())
