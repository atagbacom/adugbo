from pathlib import Path

import pytest

from adugbo import Adugbo

RACINE = Path(__file__).resolve().parents[3]
ZZ = RACINE / "core" / "tests" / "fixtures" / "zz"
BJ = RACINE / "data" / "build" / "bj"


@pytest.fixture(scope="session")
def zz():
    return Adugbo.depuis_dossier(ZZ)


@pytest.fixture(scope="session")
def bj():
    if not (BJ / "units.json").exists():
        pytest.skip("données du Bénin non fabriquées (make donnees)")
    return Adugbo.depuis_dossier(BJ)
