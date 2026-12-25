"""Contrôles sur les données fabriquées (make donnees PAYS=bj). Ignorés si elles n'existent pas."""
import json
import math
import sqlite3
from collections import Counter
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

RACINE = Path(__file__).resolve().parents[3]
BUILD = RACINE / "data" / "build" / "bj"
pytestmark = pytest.mark.skipif(not (BUILD / "units.json").exists(),
                                reason="données du Bénin non fabriquées")


@pytest.fixture(scope="module")
def units():
    return json.loads((BUILD / "units.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def par_code(units):
    return {u["code"]: u for u in units}


@pytest.fixture(scope="module")
def places():
    return json.loads((BUILD / "places.json").read_text(encoding="utf-8"))


def schema(nom):
    return Draft202012Validator(json.loads((RACINE / "spec" / "schemas" / nom).read_text(encoding="utf-8")))


def test_effectifs_officiels(units):
    actifs = Counter(u["level"] for u in units if u["active"])
    assert actifs[0] == 1
    assert actifs[1] == 12
    assert actifs[2] == 77
    assert actifs[3] == 546
    assert actifs[4] > 4000


def test_conformes_au_schema(units, places):
    v_unit, v_place = schema("unit.schema.json"), schema("place.schema.json")
    for u in units:
        v_unit.validate(u)
    for p in places:
        v_place.validate(p)


def test_codes_uniques_et_prefixes(units):
    codes = [u["code"] for u in units]
    assert len(codes) == len(set(codes))
    for u in units:
        if u["parent"]:
            assert u["code"].startswith(u["parent"])


def test_hierarchie_complete(par_code):
    for u in par_code.values():
        if u["level"] == 0:
            assert u["parent"] is None
            continue
        parent = par_code[u["parent"]]
        assert parent["level"] == u["level"] - 1, u["code"]


def test_aucun_nom_abime(units, places):
    for x in [*units, *places]:
        for n in [x["name"], *x["aliases"]]:
            assert "?" not in n and "\ufffd" not in n, x


def test_points_au_benin(units, places):
    # boîte englobante du Bénin, avec une marge
    for x in [*units, *places]:
        lon, lat = x["center"]
        assert 0.7 <= lon <= 3.9 and 6.1 <= lat <= 12.5, x


def test_villages_dans_leur_arrondissement(par_code):
    """Le centre d'un village est proche de celui de son arrondissement (moins de 60 km)."""
    for u in par_code.values():
        if u["level"] == 4:
            p = par_code[u["parent"]]
            dlat = math.radians(u["center"][1] - p["center"][1])
            dlon = math.radians(u["center"][0] - p["center"][0]) * math.cos(math.radians(p["center"][1]))
            assert 6371 * math.hypot(dlat, dlon) < 60, u["code"]


def test_lieux_dits_rattaches(par_code, places):
    for p in places:
        assert par_code[p["unit"]]["level"] == 3


def test_contours_jusqu_a_l_arrondissement(par_code):
    contours = json.loads((BUILD / "boundaries.geojson").read_text(encoding="utf-8"))["features"]
    codes = {f["properties"]["code"] for f in contours}
    attendus = {c for c, u in par_code.items() if u["has_boundary"]}
    assert codes == attendus
    assert all(par_code[c]["level"] <= 3 for c in codes)


def test_sqlite_identique_au_json(units):
    db = sqlite3.connect(BUILD / "bj.sqlite")
    assert db.execute("SELECT count(*) FROM units").fetchone()[0] == len(units)
    assert db.execute("SELECT name FROM units WHERE code='BJ03'").fetchone()[0] == "Atlantique"
    db.close()


def test_registre_couvre_les_codes_adugbo(units):
    registre = (RACINE / "data" / "registre" / "bj.csv").read_text(encoding="utf-8").splitlines()
    inscrits = {l.split(",")[0] for l in registre[1:]}
    assert {u["code"] for u in units if u["level"] >= 3} <= inscrits


def test_metadata(units):
    meta = json.loads((BUILD / "metadata.json").read_text(encoding="utf-8"))
    assert meta["license"] == "ODbL-1.0"
    assert any("OpenStreetMap" in s["name"] for s in meta["sources"])
    assert meta["counts"]["niveau_3"] == 546


def test_configuration_du_pays_jointe():
    config = json.loads((BUILD / "country.json").read_text(encoding="utf-8"))
    schema("country.schema.json").validate(config)
    assert config["country"] == "bj"
