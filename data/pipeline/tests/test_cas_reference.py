"""Vérifie, sur les données fabriquées, les cas partagés qui ne dépendent pas de la recherche.

Implémentation de référence volontairement naïve : elle sert à garantir que
spec/tests/cas.json dit vrai, pas à remplacer le moteur.
"""
import json
from pathlib import Path

import pytest
from shapely.geometry import Point, shape

RACINE = Path(__file__).resolve().parents[3]
BUILD = RACINE / "data" / "build" / "bj"
CAS = json.loads((RACINE / "spec" / "tests" / "cas.json").read_text(encoding="utf-8"))["cases"]
pytestmark = pytest.mark.skipif(not (BUILD / "units.json").exists(),
                                reason="données du Bénin non fabriquées")
TRAITES = {"get", "children", "parent", "ancestors", "breadcrumb", "level", "locate", "contains"}


@pytest.fixture(scope="module")
def ref():
    units = {u["code"]: u for u in json.loads((BUILD / "units.json").read_text(encoding="utf-8"))}
    feats = json.loads((BUILD / "boundaries.geojson").read_text(encoding="utf-8"))["features"]
    contours = {f["properties"]["code"]: shape(f["geometry"]) for f in feats}
    return units, contours


def lignee(units, code):
    sortie = []
    while units[code]["parent"]:
        code = units[code]["parent"]
        sortie.append(code)
    return sortie


def executer(ref, call, args):
    units, contours = ref
    actifs = {c: u for c, u in units.items() if u["active"]}
    if call == "get":
        u = units.get(args[0])
        return None if u is None else {k: u[k] for k in ("name", "level", "parent")}
    if call == "children":
        return {"codes": sorted(c for c, u in actifs.items() if u["parent"] == args[0])}
    if call == "parent":
        return {"code": units[args[0]]["parent"]}
    if call == "ancestors":
        return {"codes": lignee(units, args[0])}
    if call == "breadcrumb":
        codes = [args[0], *lignee(units, args[0])][::-1]
        return " > ".join(units[c]["name"] for c in codes if units[c]["level"] > 0)
    if call == "level":
        return {"count": sum(1 for u in actifs.values() if u["country"] == args[0] and u["level"] == args[1])}
    if call == "contains":
        code, lat, lon = args
        return contours[code].contains(Point(lon, lat))
    if call == "locate":
        lat, lon = args
        p = Point(lon, lat)
        if not contours["BJ"].contains(p):
            return None
        codes = {str(u["level"]): c for c, u in actifs.items()
                 if 1 <= u["level"] <= 3 and c in contours and contours[c].contains(p)}
        arr = codes.get("3")
        villages = [u for u in actifs.values() if u["level"] == 4 and u["parent"] == arr and u["center"]]
        proche = min(villages, key=lambda u: (u["center"][0] - lon) ** 2 + (u["center"][1] - lat) ** 2)
        return {"codes": codes, "nearest": proche["code"]}
    raise AssertionError(call)


@pytest.mark.parametrize("cas", [c for c in CAS if c["call"] in TRAITES], ids=lambda c: c["id"])
def test_cas(ref, cas):
    assert executer(ref, cas["call"], cas["args"]) == cas["expect"]


@pytest.mark.parametrize("cas", [c for c in CAS if c["call"] == "search"], ids=lambda c: c["id"])
def test_cibles_de_recherche_existent(ref, cas):
    units, _ = ref
    attendus = [cas["expect"].get("first"), *cas["expect"].get("contains", [])]
    for code in filter(None, attendus):
        assert code in units
