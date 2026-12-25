from adugbo_pipeline.registre import Registre


def nouveau(tmp_path):
    return Registre.ouvrir(tmp_path / "bj.csv")


def test_codes_suivent_le_parent(tmp_path):
    r = nouveau(tmp_path)
    assert r.code_pour("BJ0301", 3, "calavi", "Calavi", 2.35, 6.46, chiffres=2) == "BJ030101"
    assert r.code_pour("BJ0301", 3, "godomey", "Godomey", 2.29, 6.38, chiffres=2) == "BJ030102"
    assert r.code_pour("BJ030102", 4, "togoudo", "Togoudo", 2.33, 6.40, chiffres=3) == "BJ030102001"


def test_un_lieu_retrouve_son_code(tmp_path):
    r = nouveau(tmp_path)
    code = r.code_pour("BJ0301", 3, "godomey", "Godomey", 2.29, 6.38, chiffres=2)
    r.enregistrer()
    r2 = Registre.ouvrir(tmp_path / "bj.csv")
    assert r2.code_pour("BJ0301", 3, "godomey", "Godomey", 2.29, 6.38, chiffres=2) == code
    assert r2.nouveaux == []


def test_un_code_n_est_jamais_reattribue(tmp_path):
    r = nouveau(tmp_path)
    r.code_pour("BJ0301", 3, "a", "A", 0, 0, chiffres=2)
    r.code_pour("BJ0301", 3, "b", "B", 0, 0, chiffres=2)
    r.enregistrer()
    # à la fabrication suivante, « b » a disparu et « c » apparaît
    r2 = Registre.ouvrir(tmp_path / "bj.csv")
    r2.code_pour("BJ0301", 3, "a", "A", 0, 0, chiffres=2)
    assert r2.code_pour("BJ0301", 3, "c", "C", 0, 0, chiffres=2) == "BJ030103"
    assert [e.code for e in r2.disparus()] == ["BJ030102"]


def test_ordre_d_ecriture_stable(tmp_path):
    r = nouveau(tmp_path)
    r.code_pour("BJ0302", 3, "z", "Z", 0, 0, chiffres=2)
    r.code_pour("BJ0301", 3, "a", "A", 0, 0, chiffres=2)
    r.enregistrer()
    lignes = (tmp_path / "bj.csv").read_text(encoding="utf-8").splitlines()
    assert [l.split(",")[0] for l in lignes[1:]] == ["BJ030101", "BJ030201"]
