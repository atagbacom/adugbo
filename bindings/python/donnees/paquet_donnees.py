"""Fabrique le paquet de données Python d'un pays (``atagba-adugbo-bj``…).

    python bindings/python/donnees/paquet_donnees.py data/build/bj --sortie data/build/paquets

Le paquet ne contient que des fichiers JSON et un module ``adugbo_<pays>`` qui
donne leur chemin. Il est écrit directement au format wheel (un zip et trois
fichiers de description), sans outil de construction : rien à installer, rien
à télécharger. Sa version est celle des données (``2026.12.0``), indépendante
de celle du moteur.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import sys
import zipfile
from pathlib import Path

RACINE = Path(__file__).resolve().parents[3]
FICHIERS = ["country.json", "metadata.json", "units.json", "places.json", "boundaries.geojson"]

MODULE = '''"""Données {nom_pays} pour Adugbo, version {version}.

Licence ODbL 1.0. Attribution obligatoire :
{attribution}
"""
from pathlib import Path

__version__ = "{version}"
PAYS = "{pays}"
ATTRIBUTION = {attribution!r}


def chemin() -> Path:
    """Dossier contenant country.json, units.json, places.json et boundaries.geojson."""
    return Path(__file__).resolve().parent / "donnees"
'''

METADATA = """Metadata-Version: 2.1
Name: atagba-adugbo-{pays}
Version: {version}
Summary: Données Adugbo {nom_pays} : découpage administratif jusqu'au village, positions, contours.
Home-page: https://github.com/atagbacom/adugbo
Author: Àtagbà
Author-email: atagba.com@gmail.com
License: ODbL-1.0
Classifier: Topic :: Scientific/Engineering :: GIS
Requires-Python: >=3.10
Description-Content-Type: text/markdown

# atagba-adugbo-{pays}

Données {nom_pays} pour [atagba-adugbo](https://pypi.org/project/atagba-adugbo/) :
{comptes}.

S'installe avec `pip install "atagba-adugbo[{pays}]"`.

Licence ODbL 1.0. {attribution}
"""

WHEEL = """Wheel-Version: 1.0
Generator: adugbo paquet_donnees
Root-Is-Purelib: true
Tag: py3-none-any
"""


def _empreinte(contenu: bytes) -> str:
    h = base64.urlsafe_b64encode(hashlib.sha256(contenu).digest()).rstrip(b"=").decode()
    return f"sha256={h}"


def fabriquer(dossier: Path, sortie: Path) -> Path:
    meta = json.loads((dossier / "metadata.json").read_text(encoding="utf-8"))
    pays_json = json.loads((dossier / "country.json").read_text(encoding="utf-8"))
    pays, version = meta["country"], meta["data_version"]
    nom_pays = pays_json.get("name", pays.upper())
    c = meta.get("counts", {})
    comptes = ", ".join(f"{v} au niveau {k.split('_')[1]}" for k, v in c.items() if k.startswith("niveau_"))
    if "places" in c:
        comptes += f", {c['places']} lieux-dits"

    module = f"adugbo_{pays}"
    info = f"atagba_adugbo_{pays}-{version}.dist-info"
    contenus = {
        f"{module}/__init__.py": MODULE.format(nom_pays=nom_pays, version=version, pays=pays,
                                               attribution=meta["attribution"]).encode(),
        f"{module}/py.typed": b"",
        **{f"{module}/donnees/{f}": (dossier / f).read_bytes() for f in FICHIERS},
        f"{info}/LICENSE-ODbL.txt": (RACINE / "data" / "LICENSE-ODbL.txt").read_bytes(),
        f"{info}/METADATA": METADATA.format(pays=pays, version=version, nom_pays=nom_pays,
                                            comptes=comptes, attribution=meta["attribution"]).encode(),
        f"{info}/WHEEL": WHEEL.encode(),
        f"{info}/top_level.txt": f"{module}\n".encode(),
    }
    record = "".join(f"{n},{_empreinte(b)},{len(b)}\n" for n, b in contenus.items()) + f"{info}/RECORD,,\n"
    contenus[f"{info}/RECORD"] = record.encode()

    sortie.mkdir(parents=True, exist_ok=True)
    roue = sortie / f"atagba_adugbo_{pays}-{version}-py3-none-any.whl"
    with zipfile.ZipFile(roue, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for nom, octets in contenus.items():
            # Date fixe : deux fabrications des mêmes données donnent le même fichier.
            zi = zipfile.ZipInfo(nom, date_time=(2020, 1, 1, 0, 0, 0))
            zi.compress_type = zipfile.ZIP_DEFLATED
            zi.external_attr = 0o644 << 16
            z.writestr(zi, octets)
    return roue


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("dossier", type=Path, help="données fabriquées (data/build/bj)")
    p.add_argument("--sortie", type=Path, default=RACINE / "data" / "build" / "paquets")
    args = p.parse_args()
    manquants = [f for f in FICHIERS if not (args.dossier / f).exists()]
    if manquants:
        print(f"fichiers absents dans {args.dossier} : {', '.join(manquants)}", file=sys.stderr)
        return 1
    roue = fabriquer(args.dossier, args.sortie)
    print(f"{roue} ({roue.stat().st_size / 1e6:.1f} Mo)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
