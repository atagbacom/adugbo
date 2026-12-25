"""La spécification elle-même : schémas valides, configurations de pays conformes."""
import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

SPEC = Path(__file__).resolve().parents[3] / "spec"
SCHEMAS = sorted((SPEC / "schemas").glob("*.schema.json"))
PAYS = sorted((SPEC / "pays").glob("*.json"))


def charger(chemin):
    return json.loads(chemin.read_text(encoding="utf-8"))


@pytest.mark.parametrize("chemin", SCHEMAS, ids=lambda p: p.name)
def test_schema_valide(chemin):
    Draft202012Validator.check_schema(charger(chemin))


@pytest.mark.parametrize("chemin", PAYS, ids=lambda p: p.name)
def test_configuration_pays_conforme(chemin):
    config = charger(chemin)
    Draft202012Validator(charger(SPEC / "schemas" / "country.schema.json")).validate(config)
    assert config["country"] == chemin.stem
    niveaux = [n["level"] for n in config["levels"]]
    assert niveaux == list(range(1, len(niveaux) + 1)), "niveaux continus à partir de 1"


def test_exemple_de_lieu_conforme():
    lieu = {
        "code": "BJ030105012", "country": "bj", "level": 4, "kind": "quartier",
        "name": "Togoudo", "parent": "BJ030105", "aliases": [], "names": {},
        "center": [2.3456, 6.3789], "has_boundary": False, "active": True,
        "replaced_by": None, "population": None, "population_year": None,
        "verified": False, "sources": {"osm": "node/1"},
    }
    Draft202012Validator(charger(SPEC / "schemas" / "unit.schema.json")).validate(lieu)


def test_exemple_d_adresse_conforme():
    adresse = {
        "country": "bj", "unit": "BJ030105012",
        "hierarchy": [
            {"level": 1, "code": "BJ03", "name": "Atlantique"},
            {"level": 2, "code": "BJ0301", "name": "Abomey-Calavi"},
        ],
        "landmark": "2e von à droite après la pharmacie, portail bleu",
        "location": {"lat": 6.3789, "lon": 2.3456, "accuracy_m": 8},
        "place_type": "home", "phone": "+229 01 97 00 00 00",
    }
    Draft202012Validator(charger(SPEC / "schemas" / "address.schema.json")).validate(adresse)
