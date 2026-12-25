import pytest

from adugbo_pipeline.pays.bj import numero_geoboundaries, numero_wikidata, ordinal_repare


@pytest.mark.parametrize("nom, numero", [
    ("2?me Arrondissement", 2), ("1?re C.U.Natitingou", 1), ("3?me com.de Djougou", 3),
    ("2? Arrondissement", 2), ("1er Arrondisement", 1), ("10?me Arrondissement", 10),
    ("Savè Plateau", None), ("Cana I", None), ("Godomey", None),
])
def test_numero_geoboundaries(nom, numero):
    assert numero_geoboundaries(nom) == numero


@pytest.mark.parametrize("label, numero", [
    ("2e arrondissement de Cotonou", 2), ("1er arrondissement de Parakou", 1),
    ("Natitingou III", 3), ("Ouidah IV", 4), ("Savi", None),
])
def test_numero_wikidata(label, numero):
    assert numero_wikidata(label) == numero


def test_ordinal_repare():
    assert ordinal_repare("1?re com.de Djougou") == "1ère com.de Djougou"
    assert ordinal_repare("12?me Arrondissement") == "12ème Arrondissement"
    assert ordinal_repare("2? Arrondissement") == "2e Arrondissement"
