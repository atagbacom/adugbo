"""Écriture des fichiers d'un pays : JSON, GeoJSON, SQLite, métadonnées, rapport."""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from .geo import vers_geojson
from .modele import Fabrication

# Format X.Y.Z : lisible par un moteur de version X.Y ou plus (spec/FORMAT.md).
# 0.2 : center peut valoir null (village de la loi pas encore localisé).
VERSION_FORMAT = "0.2.0"


def _json(chemin: Path, donnees) -> None:
    chemin.write_text(json.dumps(donnees, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def ecrire(f: Fabrication, sortie: Path, version: str, config: dict) -> Path:
    dossier = sortie / f.country
    dossier.mkdir(parents=True, exist_ok=True)

    _json(dossier / "country.json", config)

    _json(dossier / "units.json", f.units)
    _json(dossier / "places.json", f.places)

    contours = [{"type": "Feature", "properties": {"code": c, "level": n, "name": nom},
                 "geometry": vers_geojson(g)} for c, n, nom, g in f.boundaries]
    (dossier / "boundaries.geojson").write_text(
        json.dumps({"type": "FeatureCollection", "features": contours}, ensure_ascii=False,
                   separators=(",", ":")) + "\n", encoding="utf-8")

    effectifs = {k: v for k, v in f.rapport.chiffres.items() if k.startswith("niveau_")}
    meta = {
        "country": f.country,
        "data_version": version,
        "format_version": VERSION_FORMAT,
        "generated_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "license": "ODbL-1.0",
        "attribution": "© les contributeurs d'OpenStreetMap (ODbL), OCHA (CC BY-IGO), "
                       "geoBoundaries (CC BY 4.0), Wikidata (CC0). Compilation : Adugbo, Àtagbà.",
        "counts": {**effectifs, "places": len(f.places), "boundaries": len(f.boundaries)},
        "sources": f.sources,
    }
    _json(dossier / "metadata.json", meta)

    _sqlite(dossier / f"{f.country}.sqlite", f, contours, meta)
    _rapport(dossier / "RAPPORT.md", f, meta)
    return dossier


def _sqlite(chemin: Path, f: Fabrication, contours: list[dict], meta: dict) -> None:
    chemin.unlink(missing_ok=True)
    db = sqlite3.connect(chemin)
    db.executescript("""
        CREATE TABLE units (
            code TEXT PRIMARY KEY, country TEXT NOT NULL, level INTEGER NOT NULL,
            kind TEXT NOT NULL, name TEXT NOT NULL, parent TEXT REFERENCES units(code),
            aliases TEXT NOT NULL, names TEXT NOT NULL, lon REAL, lat REAL,
            has_boundary INTEGER NOT NULL, active INTEGER NOT NULL, replaced_by TEXT,
            population INTEGER, population_year INTEGER, verified INTEGER NOT NULL,
            sources TEXT NOT NULL
        );
        CREATE INDEX units_parent ON units(parent);
        CREATE INDEX units_level ON units(country, level);
        CREATE INDEX units_name ON units(name);
        CREATE TABLE places (
            id TEXT PRIMARY KEY, country TEXT NOT NULL, kind TEXT NOT NULL, name TEXT NOT NULL,
            unit TEXT NOT NULL REFERENCES units(code), aliases TEXT NOT NULL, names TEXT NOT NULL,
            lon REAL NOT NULL, lat REAL NOT NULL, sources TEXT NOT NULL
        );
        CREATE INDEX places_unit ON places(unit);
        CREATE TABLE boundaries (code TEXT PRIMARY KEY REFERENCES units(code), geojson TEXT NOT NULL);
        CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
    """)
    d = lambda v: json.dumps(v, ensure_ascii=False)
    db.executemany("INSERT INTO units VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", [
        (u["code"], u["country"], u["level"], u["kind"], u["name"], u["parent"], d(u["aliases"]),
         d(u["names"]), *(u["center"] or (None, None)), int(u["has_boundary"]), int(u["active"]),
         u["replaced_by"], u["population"], u["population_year"], int(u["verified"]), d(u["sources"]))
        for u in f.units])
    db.executemany("INSERT INTO places VALUES (?,?,?,?,?,?,?,?,?,?)", [
        (p["id"], p["country"], p["kind"], p["name"], p["unit"], d(p["aliases"]), d(p["names"]),
         p["center"][0], p["center"][1], d(p["sources"])) for p in f.places])
    db.executemany("INSERT INTO boundaries VALUES (?,?)",
                   [(c["properties"]["code"], d(c["geometry"])) for c in contours])
    db.executemany("INSERT INTO meta VALUES (?,?)",
                   [(k, v if isinstance(v, str) else d(v)) for k, v in meta.items()])
    db.commit()
    db.close()


def _rapport(chemin: Path, f: Fabrication, meta: dict) -> None:
    lignes = [f"# Rapport de fabrication — {f.country.upper()}", "",
              f"Données {meta['data_version']}, fabriquées le {meta['generated_at']}.", "",
              "## Chiffres", "", "| Indicateur | Valeur |", "|---|---|"]
    lignes += [f"| {k} | {v} |" for k, v in f.rapport.chiffres.items()]
    for titre, contenu in f.rapport.sections.items():
        lignes += ["", f"## {titre} ({len(contenu)})", ""]
        lignes += [f"- {c}" for c in contenu]
    chemin.write_text("\n".join(lignes) + "\n", encoding="utf-8")
