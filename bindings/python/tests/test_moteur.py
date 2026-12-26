"""Le binding sur le pays fictif « Zédie » (core/tests/fixtures/zz)."""
import json

import pytest

import adugbo
from adugbo import Adugbo, DonneesIntrouvables


def test_version():
    assert adugbo.__version__.count(".") == 2


def test_navigation(zz):
    assert zz.countries() == ["zz"]
    assert zz.get("ZZ0101")["name"] == "Abomey-Calavi"
    assert zz.get("ZZ999") is None
    assert [u["code"] for u in zz.children("ZZ01")] == ["ZZ0101", "ZZ0102"]
    assert zz.parent("ZZ010101")["code"] == "ZZ0101"
    assert [u["code"] for u in zz.ancestors("ZZ010101001")] == ["ZZ010101", "ZZ0101", "ZZ01", "ZZ"]
    assert zz.breadcrumb("ZZ010101001") == "Ouémé-Test > Abomey-Calavi > Godomey > Togoudo"
    assert len(zz.level("zz", 4)) == 3  # le village inactif n'est pas compté


def test_code_remplace(zz):
    assert zz.get("ZZ010101003")["active"] is False
    assert zz.resolve("ZZ010101003")["code"] == "ZZ010101001"


def test_recherche(zz):
    r = zz.search("godome", level=3)
    assert r[0]["code"] == "ZZ010101" and 0 < r[0]["score"] < 1
    assert zz.search("Godomey")[0]["exact"] is True
    assert [h["code"] for h in zz.search("togoudo", within="ZZ0102")] == ["ZZ010201001"]
    assert "ZZ010101003" not in [h["code"] for h in zz.search("ancien togoudo")]
    assert "ZZ010101003" in [h["code"] for h in zz.search("ancien togoudo", include_inactive=True)]
    assert zz.autocomplete("cad")[0]["name"] == "Cadjèhoun"


def test_gps(zz):
    l = zz.locate(0.38, 0.38)
    assert l["country"] == "zz" and l["inside"] is True
    assert [u["code"] for u in l["units"]] == ["ZZ01", "ZZ0101", "ZZ010101"]
    assert l["nearest"]["unit"]["code"] == "ZZ010101001"
    assert zz.locate(5.0, 5.0) is None
    assert zz.contains("ZZ010101", 0.5, 0.5) is False  # trou
    assert zz.contains("ZZ010101001", 0.4, 0.4) is None  # pas de contour
    assert zz.boundary("ZZ0101")["type"] in ("Polygon", "MultiPolygon")
    assert zz.nearest(0.4, 0.4, 4, 1)[0]["unit"]["code"] == "ZZ010101001"
    assert zz.distance("ZZ0101", "ZZ0102") > 0


def test_rattachement(zz):
    m = zz.match("Godomey")
    assert m["confidence"] == "exact" and m["ambiguous"] is False
    assert zz.match("godomei")["confidence"] == "high"  # même prononciation que Godomey
    assert zz.match("gidomey")["confidence"] == "low"   # vraie faute de frappe
    assert zz.phonetic_key("Koara-Tédji") == zz.phonetic_key("Kouara Tédji") == "kuarateji"
    assert zz.match("Togoudo")["ambiguous"] is True
    assert zz.normalize("cadjehoun") == "Cadjèhoun"
    assert [m["best"] is None for m in zz.match_batch(["godomey", "???"])] == [False, True]


def test_ligne_entiere_dict_ou_liste(zz):
    par_liste = zz.match_hierarchy(["Oueme test", "Abomey Calavy", "godome", "togoudo"])
    par_dict = zz.match_hierarchy({"1": "Oueme test", 2: "Abomey Calavy", 3: "godome", 4: "togoudo"})
    assert par_liste["code"] == par_dict["code"] == "ZZ010101001"
    assert par_liste["consistent"] is True
    assert [n["level"] for n in par_liste["levels"]] == [1, 2, 3, 4]
    # cases vides ignorées
    assert zz.match_hierarchy([None, "Cotonou", "", "Togoudo"])["code"] == "ZZ010201001"
    faux = zz.match_hierarchy({2: "Cotonou", 3: "Godomey"})
    assert faux["consistent"] is False and "Godomey" in faux["issues"][0]


def test_adresse(zz):
    x = zz.address("ZZ010101001")
    assert len(x["hierarchy"]) == 4
    assert zz.required_fields("zz") == ["unit", "landmark"]
    assert [i["code"] for i in zz.validate(x)] == ["landmark_missing"]
    x["landmark"] = "Après la pharmacie, portail bleu"
    x["phone"] = "+999 01 02 03 04"
    assert zz.validate(x) == []
    assert zz.validate(json.dumps(x)) == []
    assert "Togoudo" in zz.format(x, "one_line")
    with pytest.raises(ValueError):
        zz.format(x, "inconnu")


def test_donnees_introuvables(monkeypatch):
    monkeypatch.delenv("ADUGBO_DONNEES_QQ", raising=False)
    with pytest.raises(DonneesIntrouvables, match="atagba-adugbo\\[qq\\]"):
        Adugbo("qq")


def test_dossier_par_variable(monkeypatch):
    from conftest import ZZ
    monkeypatch.setenv("ADUGBO_DONNEES_ZZ", str(ZZ))
    assert Adugbo("zz").countries() == ["zz"]


def test_geojson(zz):
    gj = zz.to_geojson(3)
    assert {f["properties"]["code"] for f in gj["features"]} == {"ZZ010101", "ZZ010201"}
    assert [f["properties"]["code"] for f in zz.to_geojson(3, within="ZZ0102")["features"]] == ["ZZ010201"]
    assert zz.to_geojson(4)["features"] == []  # les villages n'ont pas de contour


def test_geopandas(zz):
    gpd = pytest.importorskip("geopandas")
    g = zz.to_geodataframe(2)
    assert isinstance(g, gpd.GeoDataFrame) and g.crs.to_epsg() == 4326
    assert sorted(g["code"]) == ["ZZ0101", "ZZ0102"]
    assert g.loc[g.code == "ZZ0101"].geometry.iloc[0].contains(
        __import__("shapely.geometry", fromlist=["Point"]).Point(0.2, 0.2))
    assert len(zz.to_geodataframe(4)) == 0
