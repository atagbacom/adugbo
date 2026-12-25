"""Commande adugbo : search, locate, match sur CSV et XLSX."""
import csv

import pytest

from adugbo.cli import lire, main
from conftest import ZZ

D = ["--donnees", str(ZZ)]


def test_search(capsys):
    assert main(["search", "godome", "--niveau", "3", *D]) == 0
    premiere = capsys.readouterr().out.splitlines()[0].split("\t")
    assert premiere[0] == "ZZ010101" and premiere[2] == "Ouémé-Test > Abomey-Calavi > Godomey"


def test_locate(capsys):
    assert main(["locate", "0.38", "0.38", *D]) == 0
    out = capsys.readouterr().out
    assert "ZZ010101\tGodomey" in out and "proche\tZZ010101001\tTogoudo" in out
    assert main(["locate", "5", "5", *D]) == 1


def test_match_une_colonne_csv_point_virgule(tmp_path, capsys):
    f = tmp_path / "ventes.csv"
    f.write_text("Client;Commune\nAdé;abomey calavy\nBio;cotonu\nCica;\nDodo;Paris\n", encoding="utf-8")
    sortie = tmp_path / "ventes-codes.csv"
    assert main(["match", str(f), "--colonne", "Commune", "--niveau", "2", "--sortie", str(sortie), *D]) == 0
    lignes = list(csv.DictReader(sortie.open(encoding="utf-8")))
    assert [l["Client"] for l in lignes] == ["Adé", "Bio", "Cica", "Dodo"]
    assert [l["adugbo_code"] for l in lignes[:3]] == ["ZZ0101", "ZZ0102", ""]
    assert lignes[0]["adugbo_chemin"] == "Ouémé-Test > Abomey-Calavi"
    assert lignes[2]["adugbo_remarque"] == "vide"
    assert lignes[3]["adugbo_confiance"] in ("none", "low")
    assert "4 lignes" in capsys.readouterr().err


def test_match_plusieurs_colonnes_xlsx(tmp_path):
    openpyxl = pytest.importorskip("openpyxl")
    f = tmp_path / "enquete.xlsx"
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["Commune", "Arrondissement", "Village", "Montant"])
    ws.append(["Abomey Calavy", "godome", "togoudo", 1500])
    ws.append(["Cotonou", None, "Togoudo", 200])
    ws.append(["Cotonou", "Godomey", None, 10])
    wb.save(f)
    sortie = tmp_path / "enquete-codes.xlsx"
    assert main(["match", str(f), "--colonnes", "Commune,Arrondissement,Village",
                 "--premier-niveau", "2", "--sortie", str(sortie), *D]) == 0
    entetes, lignes = lire(sortie)
    assert entetes[:4] == ["Commune", "Arrondissement", "Village", "Montant"]
    assert [l["adugbo_code"] for l in lignes] == ["ZZ010101001", "ZZ010201001", "ZZ010101"]
    assert lignes[0]["Montant"] == 1500
    assert lignes[2]["adugbo_remarque"].startswith("niveaux incohérents")


def test_match_erreurs(tmp_path, capsys):
    f = tmp_path / "a.csv"
    f.write_text("Nom\nx\n", encoding="utf-8")
    assert main(["match", str(f), "--colonne", "Commune", *D]) == 2
    assert "colonnes absentes : Commune" in capsys.readouterr().err
    assert main(["match", str(f), *D]) == 2


def test_pays_absent(capsys, monkeypatch):
    monkeypatch.delenv("ADUGBO_DONNEES_QQ", raising=False)
    assert main(["search", "x", "--pays", "qq"]) == 3
    assert "atagba-adugbo[qq]" in capsys.readouterr().err
