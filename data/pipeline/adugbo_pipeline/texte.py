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


_ROMAINS = ("i", "ii", "iii", "iv", "v", "vi", "vii", "viii", "ix", "x")
_VOYELLES = "aeiou"


def cle_phonetique(texte: str) -> str:
    """Deux orthographes d'un même nom béninois donnent la même clé.

    Même algorithme que `adugbo::text::phonetic_key` (Rust), décrit dans
    spec/FONCTIONS.md et vérifié par spec/tests/phonetique.json.

    >>> cle_phonetique("Koara-Tédji") == cle_phonetique("Kouara Tédji")
    True
    >>> cle_phonetique("Péhunco I") == cle_phonetique("Péhunco II")
    False
    """
    k = cle(texte)
    sortie = []
    for mot in k.split(" "):
        if not mot or mot in ("centre", "center"):
            continue
        if mot in _ROMAINS:
            sortie.append(str(_ROMAINS.index(mot) + 1))
        elif mot.isdigit():
            sortie.append(mot)
        else:
            sortie.append(_mot_phonetique(mot))
    return "".join(sortie) or k.replace(" ", "")


def _mot_phonetique(mot: str) -> str:
    s = mot
    for de, vers in (("tch", "x"), ("ch", "x"), ("dj", "j"), ("dy", "j"),
                     ("ph", "f"), ("qu", "k"), ("ck", "k"), ("q", "k")):
        s = s.replace(de, vers)
    v, i = [], 0
    while i < len(s):
        c = s[i]
        suivant = s[i + 1] if i + 1 < len(s) else ""
        if c == "c":
            v.append("s" if suivant in ("e", "i", "y") else "k")
        elif c == "g" and suivant == "u" and i + 2 < len(s) and s[i + 2] in "eiy":
            v.append("g")
            i += 1
        else:
            v.append(c)
        i += 1
    s = "".join(v).replace("gh", "g").replace("h", "")
    s = s.replace("ou", "u").replace("w", "u")
    s = "".join("u" if c == "o" and i + 1 < len(s) and s[i + 1] in _VOYELLES and s[i + 1] != "o" else c
                for i, c in enumerate(s))
    if s.endswith(("ey", "ei")):
        s = s[:-2] + "e"
    s = s.replace("ai", "e").replace("ei", "e").replace("y", "i")
    v = []
    for i, c in enumerate(s):
        nasal = (c in "nm" and i > 0 and s[i - 1] in _VOYELLES and i + 1 < len(s)
                 and s[i + 1].isalpha() and s[i + 1] not in _VOYELLES)
        if nasal or (v and v[-1] == c):
            continue
        v.append(c)
    return "".join(v)
