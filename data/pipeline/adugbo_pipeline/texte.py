"""Normalisation des noms, pour comparer des noms venus de sources différentes."""
from __future__ import annotations

import re
import unicodedata

_NON_ALNUM = re.compile(r"[^a-z0-9]+")
_ESPACES = re.compile(r"\s+")


def sans_accents(texte: str) -> str:
    decompose = unicodedata.normalize("NFKD", texte)
    return "".join(c for c in decompose if not unicodedata.combining(c))


def cle(texte: str) -> str:
    """Clé de comparaison : minuscules, sans accents, ponctuation réduite à des espaces.

    >>> cle("Akpro-Missérété")
    'akpro misserete'
    >>> cle("N'Dali")
    'n dali'
    """
    t = sans_accents(texte).lower()
    t = _NON_ALNUM.sub(" ", t)
    return _ESPACES.sub(" ", t).strip()


def est_abime(nom: str) -> bool:
    """Nom dont des lettres accentuées ont été remplacées par « ? » ou par le caractère de remplacement."""
    return "?" in nom or "\ufffd" in nom


def motif_abime(nom: str) -> re.Pattern[str]:
    """Motif qui reconnaît la clé du nom d'origine.

    Chaque suite de « ? » remplace une ou deux lettres perdues.

    >>> bool(motif_abime("Tangbo-Dj?vi?").fullmatch(cle("Tangbo-Djèvié")))
    True
    """
    morceaux: list[str] = []
    i = 0
    while i < len(nom):
        c = nom[i]
        if c in "?\ufffd":
            while i < len(nom) and nom[i] in "?\ufffd":
                i += 1
            morceaux.append("[a-z0-9]{1,2}")
            continue
        base = sans_accents(c).lower()
        if re.fullmatch(r"[a-z0-9]", base or ""):
            morceaux.append(re.escape(base))
        else:
            morceaux.append(" ")
        i += 1
    brut = "".join(morceaux)
    brut = re.sub(r" +", " ", brut).strip()
    return re.compile(brut.replace(" ", r" ?"))


def a_des_accents(texte: str) -> bool:
    return sans_accents(texte) != texte
