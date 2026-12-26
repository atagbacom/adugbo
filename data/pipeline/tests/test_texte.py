from adugbo_pipeline.texte import a_des_accents, cle, est_abime, motif_abime


def test_cle_ignore_accents_casse_et_ponctuation():
    assert cle("Akpro-Missérété") == "akpro misserete"
    assert cle("  SÈMÈ - KPODJI ") == "seme kpodji"
    assert cle("N'Dali") == cle("N’Dali") == "n dali"


def test_nom_abime_reconnu():
    assert est_abime("Tangbo-Dj?vi?")
    assert est_abime("Dam\ufffd")
    assert not est_abime("Tangbo-Djèvié")


def test_motif_retrouve_le_nom_d_origine():
    assert motif_abime("Tangbo-Dj?vi?").fullmatch(cle("Tangbo-Djèvié"))
    assert motif_abime("S?").fullmatch(cle("Sè"))
    # une suite de « ? » remplace une ou deux lettres
    assert motif_abime("Sav? Plateau").fullmatch(cle("Savè Plateau"))


def test_motif_ne_reconnait_pas_un_autre_nom():
    assert not motif_abime("Tangbo-Dj?vi?").fullmatch(cle("Tangbo"))
    assert not motif_abime("S?").fullmatch(cle("Savalou"))


def test_accents():
    assert a_des_accents("Ouémé")
    assert not a_des_accents("Oueme")


def test_cle_phonetique_exemples_de_reference():
    """Les mêmes exemples que le moteur Rust (core/tests/phonetique.rs)."""
    import json
    from pathlib import Path

    from adugbo_pipeline.texte import cle_phonetique
    d = json.loads((Path(__file__).resolve().parents[3] / "spec/tests/phonetique.json").read_text(encoding="utf-8"))
    for c in d["cles"]:
        assert cle_phonetique(c["nom"]) == c["cle"], c["nom"]
    for a, b in d["egales"]:
        assert cle_phonetique(a) == cle_phonetique(b), (a, b)
    for a, b in d["differentes"]:
        assert cle_phonetique(a) != cle_phonetique(b), (a, b)
