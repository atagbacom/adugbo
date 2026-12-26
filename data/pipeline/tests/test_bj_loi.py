"""Lecture de la liste officielle des villages (loi n° 2013-05) et comparaison."""
import shutil
from pathlib import Path

import pytest

from adugbo_pipeline.pays import bj_loi

RACINE = Path(__file__).resolve().parents[3]
PDF = RACINE / bj_loi.PDF

# Les irrégularités réelles du document : titre de département coupé, « d’ » collé,
# deux-points absent, fautes (« vilages »), arrondissements numérotés, Cotonou sans
# « COMMUNE DE », numéro « 10. » sans nom.
EXTRAIT = """\
DEPARTEMENT DE L’ATLANTIQUE :
718 villages et quartiers de ville
COMMUNE D’ALLADA : 4 villages
Arrondissement d’ADJAN: 02
   1.   Adjan
   1. 2. Dodji-Aga
Arrondissement de PANE 01 villages
   1. Kpané
   2.
Arrondissement de BORI : 1 vilages
10. Bori-Centre
DEPARTEMENT DU LITTORAL : 165 quartiers de ville
COTONOU : 165 quartiers de ville
1er Arrondissement : 02 quartiers de ville
   1. Avotrou
   2. Dandji
11ème Arrondissement: 01 quartiers de ville
   1. Gbèdjromèdé Sud
"""


def test_lire_un_extrait():
    arrs = bj_loi.lire(EXTRAIT)
    assert [(a.departement, a.commune, a.nom, a.rang, a.annonce) for a in arrs] == [
        ("ATLANTIQUE", "ALLADA", "ADJAN", None, 2),
        ("ATLANTIQUE", "ALLADA", "PANE", None, 1),
        ("ATLANTIQUE", "ALLADA", "BORI", None, 1),
        ("LITTORAL", "COTONOU", None, 1, 2),
        ("LITTORAL", "COTONOU", None, 11, 1),
    ]
    assert arrs[0].villages == ["Adjan", "Dodji-Aga"]
    assert arrs[1].villages == ["Kpané"]
    assert bj_loi.ecarts(arrs) == []


def test_ecart_signale():
    arrs = bj_loi.lire("COMMUNE DE KANDI : 1 villages\nArrondissement de SAM : 02 villages\n 1. Sam\n")
    assert bj_loi.ecarts(arrs) == ["KANDI / SAM : 1 lus, 2 annoncés (ligne 2)"]


def _unite(code, niveau, nom, parent, aliases=()):
    return {"code": code, "level": niveau, "name": nom, "parent": parent, "aliases": list(aliases)}


def test_comparer():
    unites = [
        _unite("BJ", 0, "Bénin", None),
        _unite("BJ03", 1, "Atlantique", "BJ"),
        _unite("BJ0301", 2, "Allada", "BJ03"),
        _unite("BJ030101", 3, "Adjan", "BJ0301"),
        _unite("BJ030102", 3, "Kpanè", "BJ0301"),
        _unite("BJ030101001", 4, "Adjan", "BJ030101"),
        _unite("BJ030101002", 4, "Hameau", "BJ030101"),
        _unite("BJ030102001", 4, "Dodji-Aga", "BJ030102"),
        _unite("BJ030102002", 4, "Kpanné", "BJ030102"),
    ]
    loi = bj_loi.lire("DEPARTEMENT DE L’ATLANTIQUE : 3\nCOMMUNE D’ALLADA : 3\n"
                      "Arrondissement d’ADJAN : 02 villages\n 1. Adjan\n 2. Dodji-Aga\n"
                      "Arrondissement de PANE : 02 villages\n 1. Kpané\n 2. Inconnu\n")
    lignes, remarques = bj_loi.comparer(loi, unites)
    etats = {(ligne["nom_loi"] or ligne["nom_adugbo"]): (ligne["etat"], ligne["code"]) for ligne in lignes}
    assert etats == {
        "Adjan": ("identique", "BJ030101001"),
        "Dodji-Aga": ("autre_arrondissement", "BJ030102001"),
        "Kpané": ("proche", "BJ030102002"),
        "Inconnu": ("manquant", ""),
        "Hameau": ("hors_loi", "BJ030101002"),
    }
    assert remarques == []


@pytest.mark.skipif(not PDF.exists() or not shutil.which("pdftotext"),
                    reason="PDF de la loi ou pdftotext absent")
def test_document_complet():
    arrs = bj_loi.lire(bj_loi.texte_du_pdf(PDF))
    assert len({a.departement for a in arrs}) == 12
    assert len({(a.departement, a.commune) for a in arrs}) == 77
    assert len(arrs) == 546
    assert sum(len(a.villages) for a in arrs) == bj_loi.TOTAL_ANNONCE
    assert bj_loi.ecarts(arrs) == []
