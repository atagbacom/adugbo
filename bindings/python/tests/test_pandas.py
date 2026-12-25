"""Accesseur df.adugbo."""
import pytest

pd = pytest.importorskip("pandas")
import adugbo.pandas  # noqa: E402,F401  (enregistre l'accesseur)


def test_match_une_colonne(zz):
    df = pd.DataFrame({"Commune": ["abomey calavy", "cotonu", None]}, index=[10, 20, 30])
    r = df.adugbo.match(colonne="Commune", niveau=2, moteur=zz)
    assert list(r.index) == [10, 20, 30]
    assert list(r["adugbo_code"]) == ["ZZ0101", "ZZ0102", ""]
    assert list(df.columns) == ["Commune"]  # l'original n'est pas modifié
    # relancer remplace les colonnes au lieu de les doubler
    assert list(r.adugbo.match(colonne="Commune", moteur=zz).columns).count("adugbo_code") == 1


def test_match_plusieurs_colonnes(zz):
    # arrondissement vide : la colonne compte quand même pour le niveau
    df = pd.DataFrame({"c": ["Cotonou"], "a": [None], "v": ["Togoudo"]})
    r = df.adugbo.match(colonnes=["c", "a", "v"], premier_niveau=2, moteur=zz)
    assert r.loc[0, "adugbo_code"] == "ZZ010201001"


def test_locate(zz):
    df = pd.DataFrame({"lat": [0.38, 5.0, None], "lon": [0.38, 5.0, 0.1]})
    r = df.adugbo.locate(moteur=zz)
    assert r.loc[0, "adugbo_niveau_3"] == "ZZ010101"
    assert r.loc[0, "adugbo_proche"] == "ZZ010101001"
    assert pd.isna(r.loc[1, "adugbo_niveau_3"]) and pd.isna(r.loc[2, "adugbo_niveau_3"])


def test_bj_geodataframe(bj):
    pytest.importorskip("geopandas")
    g = bj.to_geodataframe(2)
    assert len(g) == 77
    assert len(bj.to_geodataframe(3, within="BJ0301")) == 9
