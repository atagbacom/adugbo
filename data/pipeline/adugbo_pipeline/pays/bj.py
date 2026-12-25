"""Bénin : pays > département > commune > arrondissement > village ou quartier.

Sources (voir data/SOURCES.md) :
- OCHA COD-AB : contours et P-codes jusqu'à la commune, noms sans accents ;
- OCHA COD-PS : population 2024 jusqu'à la commune ;
- geoBoundaries ADM3 : contours des arrondissements, noms dont les accents sont perdus ;
- Wikidata : noms accentués des communes et arrondissements ;
- OpenStreetMap : villages et quartiers (points), hameaux et lieux-dits.
"""
from __future__ import annotations

import csv
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from rapidfuzz import fuzz, process
from shapely.geometry import Point
from shapely.prepared import prep

from ..geo import Index, centre, distance_m, lire_geojson
from ..modele import Fabrication, Rapport, unite
from ..osm import LieuOSM, date_osm, lire_lieux
from ..registre import Registre
from ..texte import a_des_accents, cle, est_abime, motif_abime

PAYS = "bj"
ANNEE_POPULATION = 2024

# Types OSM retenus comme village ou quartier (niveau 4), par ordre de préférence
# quand plusieurs points désignent le même lieu.
NIVEAU_4 = {"village": "village", "quarter": "quartier", "suburb": "quartier", "neighbourhood": "quartier"}
PRIORITE_4 = ["village", "quarter", "suburb", "neighbourhood"]
# Lieux nommés hors découpage officiel.
LIEUX_DITS = {"hamlet": "hameau", "isolated_dwelling": "habitation_isolee",
              "locality": "lieu_dit", "town": "agglomeration", "city": "agglomeration"}

FUSION_M = 1500        # deux points de même nom, même arrondissement, plus proches : un seul lieu
RATTACHEMENT_M = 2000  # point hors de tout arrondissement (contours simplifiés) : le plus proche
SEUIL_INTACT = 90      # score de ressemblance pour un nom geoBoundaries intact
SEUIL_ABIME = 85       # pour un nom abîmé (comparé sans ses « ? »)
SEUIL_POSITION = 70    # nom abîmé, candidat Wikidata situé dans le contour

NUMERO_GB = re.compile(r"^(\d+)\s*(?:er|re|e|ème|eme|ère|\?+[a-z]*)?\.?\s*"
                       r"(?:arrondis+ement|c\.?\s*u\b|com\.?\s*de\b)", re.IGNORECASE)
NUMERO_WD = re.compile(r"^(\d+)(?:er|re|e)\s+arrondissement\b", re.IGNORECASE)
ROMAINS = {"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5, "VI": 6, "VII": 7, "VIII": 8, "IX": 9, "X": 10}
ROMAIN_FIN = re.compile(r"\s(" + "|".join(sorted(ROMAINS, key=len, reverse=True)) + r")$")
LIBELLE_PRECISION = re.compile(r"\s*\((?:arrondissement|commune)\)$", re.IGNORECASE)


# ---------------------------------------------------------------- lectures

def _population(chemin: Path, colonne: str) -> dict[str, int]:
    with chemin.open(encoding="utf-8-sig", newline="") as f:
        return {l[colonne]: int(float(l["T_TL"])) for l in csv.DictReader(f)}


def _corrections(chemin: Path) -> dict[str, dict]:
    """data/corrections/bj/noms.csv : cible (code ou geoboundaries:<id>), nom, alias (séparés par |),
    wikidata (facultatif), justification (obligatoire)."""
    if not chemin.exists():
        return {}
    with chemin.open(encoding="utf-8", newline="") as f:
        lignes = {l["cible"]: l for l in csv.DictReader(f) if l.get("cible") and not l["cible"].startswith("#")}
    sans = [c for c, l in lignes.items() if not (l.get("justification") or "").strip()]
    if sans:
        raise ValueError(f"corrections sans justification : {', '.join(sans)}")
    return lignes


def _wikidata(chemin: Path) -> list[dict]:
    lignes = json.loads(chemin.read_text(encoding="utf-8"))["results"]["bindings"]
    vus: dict[str, dict] = {}
    for l in lignes:
        qid = l["arr"]["value"].rsplit("/", 1)[-1]
        e = vus.setdefault(qid, {"qid": qid, "label": l.get("arrLabel", {}).get("value"),
                                 "commune_qid": None, "commune_label": None, "point": None})
        if "commune" in l:
            e["commune_qid"] = l["commune"]["value"].rsplit("/", 1)[-1]
            e["commune_label"] = l.get("communeLabel", {}).get("value")
        if "coord" in l and e["point"] is None:
            lon, lat = l["coord"]["value"].removeprefix("Point(").rstrip(")").split()
            e["point"] = Point(float(lon), float(lat))
    sortie = []
    for e in vus.values():
        if e["label"] and not re.fullmatch(r"Q\d+", e["label"]):
            e["label"] = LIBELLE_PRECISION.sub("", e["label"])
            sortie.append(e)
    return sortie


def _appliquer(correction: dict | None, nom: str, alias: list[str]) -> tuple[str, list[str]]:
    if not correction:
        return nom, alias
    nouveaux = [a for a in correction.get("alias", "").split("|") if a]
    if correction.get("nom"):
        return correction["nom"], [nom, *alias, *nouveaux]
    return nom, [*alias, *nouveaux]


# ---------------------------------------------------------------- fabrication

def construire(sources: Path, registre: Registre, corrections: Path, config: dict) -> Fabrication:
    r = Rapport()
    corr = _corrections(corrections)
    units: list[dict] = []
    boundaries = []

    # Pays
    (props0, geom0), = lire_geojson(sources / "ocha/geojson/ben_admin0.geojson")
    pop0 = _population(sources / "ocha/ben_admpop_adm0_2024.csv", "ADM0_PCODE")
    units.append(unite(code="BJ", country=PAYS, level=0, kind="pays", name=config["name"],
                       parent=None, center=centre(geom0), has_boundary=True,
                       aliases=["Benin", "République du Bénin"], names=config["names"],
                       population=pop0.get("BJ"), population_year=ANNEE_POPULATION,
                       sources={"ocha": props0["adm0_pcode"], "wikidata": "Q962"}))
    boundaries.append(("BJ", 0, config["name"], geom0))
    pays_prep = prep(geom0)

    # Lieux OSM : servent aux départements, aux arrondissements et aux villages.
    lieux, sans_nom = lire_lieux(sources / "osm/benin-latest.osm.pbf",
                                 set(NIVEAU_4) | set(LIEUX_DITS) | {"state"})
    regions_osm = [l for l in lieux if l.place == "state"]
    lieux = [l for l in lieux if l.place != "state"]
    r.compte("osm_extrait", date_osm(sources / "osm/benin-latest.osm.pbf"))
    r.compte("osm_lieux_lus", len(lieux))
    r.compte("osm_lieux_sans_nom", sans_nom)

    # Départements : P-codes OCHA ; accents repris d'OSM quand le nom est le même.
    pop1 = _population(sources / "ocha/ben_admpop_adm1_2024.csv", "ADM1_PCODE")
    for props, geom in sorted(lire_geojson(sources / "ocha/geojson/ben_admin1.geojson"),
                              key=lambda x: x[0]["adm1_pcode"]):
        code = props["adm1_pcode"]
        nom, alias = props["adm1_name"], []
        dedans = prep(geom)
        for l in regions_osm:
            if dedans.contains(Point(l.lon, l.lat)):
                for candidat in (l.names.get("fr"), l.name):
                    if candidat and cle(candidat) == cle(nom) and a_des_accents(candidat):
                        nom, alias = candidat, [props["adm1_name"]]
        nom, alias = _appliquer(corr.get(code), nom, alias)
        units.append(unite(code=code, country=PAYS, level=1, kind="departement", name=nom,
                           parent="BJ", center=centre(geom), has_boundary=True, aliases=alias,
                           population=pop1.get(code), population_year=ANNEE_POPULATION,
                           sources={"ocha": code}))
        boundaries.append((code, 1, nom, geom))

    # Communes : le nom accentué vient de Wikidata. La commune Wikidata est
    # reconnue par l'emplacement de ses arrondissements (vote spatial), pas par son nom.
    wd = _wikidata(sources / "wikidata/arrondissements.json")
    communes = sorted(lire_geojson(sources / "ocha/geojson/ben_admin2.geojson"),
                      key=lambda x: x[0]["adm2_pcode"])
    idx_communes = Index([(p["adm2_pcode"], g) for p, g in communes])
    votes: dict[str, Counter] = defaultdict(Counter)
    for e in wd:
        if e["point"] is not None and e["commune_qid"]:
            code = idx_communes.contenant(e["point"])
            if code:
                votes[code][(e["commune_qid"], e["commune_label"])] += 1
    pop2 = _population(sources / "ocha/ben_admpop_adm2_2024.csv", "ADM2_PCODE")
    commune_qid: dict[str, str] = {}
    noms_communes: dict[str, str] = {}
    for props, geom in communes:
        code, nom_ocha = props["adm2_pcode"], props["adm2_name"]
        nom, alias, src = nom_ocha, [], {"ocha": code}
        if votes[code]:
            (qid, label), n = votes[code].most_common(1)[0]
            score = fuzz.ratio(cle(label), cle(nom_ocha))
            net = n >= 2 and n >= 0.75 * sum(votes[code].values())
            if score < 70 and net:
                r.note("Communes : nom Wikidata retenu malgré une orthographe éloignée (à vérifier)",
                       f"{code} « {nom_ocha} » (OCHA) → « {label} » (Wikidata {qid}, "
                       f"{n} arrondissements situés dans la commune)")
            if score >= 70 or net:
                nom, alias = label, [nom_ocha]
                commune_qid[code] = qid
                src["wikidata"] = qid
                if cle(label) != cle(nom_ocha) and score >= 70:
                    r.note("Communes : orthographe Wikidata retenue",
                           f"{code} « {nom_ocha} » (OCHA) → « {label} » (Wikidata {qid})")
            else:
                r.note("Communes : désaccord de nom non résolu",
                       f"{code} « {nom_ocha} » (OCHA) contre « {label} » (Wikidata {qid}, score {score:.0f})")
        nom, alias = _appliquer(corr.get(code), nom, alias)
        if not votes[code]:
            r.note("Communes : sans correspondance Wikidata (nom OCHA gardé)", f"{code} « {nom} »")
        noms_communes[code] = nom
        units.append(unite(code=code, country=PAYS, level=2, kind="commune", name=nom,
                           parent=props["adm1_pcode"], center=centre(geom), has_boundary=True,
                           aliases=alias, population=pop2.get(code),
                           population_year=ANNEE_POPULATION, sources=src))
        boundaries.append((code, 2, nom, geom))

    # Arrondissements
    arrs = _arrondissements(sources, idx_communes, noms_communes, commune_qid, wd, lieux,
                            corr, registre, r)
    for a in arrs:
        units.append(a["unit"])
        boundaries.append((a["unit"]["code"], 3, a["unit"]["name"], a["geom"]))
    idx_arr = Index([(a["unit"]["code"], a["geom"]) for a in arrs])

    # Villages, quartiers et lieux-dits
    villages, places = _villages(lieux, pays_prep, idx_arr, registre, r)
    units.extend(villages)

    # Lieux du registre absents de cette fabrication : conservés, inactifs.
    kinds = {n["level"]: n["kind"] for n in config["levels"]}
    for e in registre.disparus():
        units.append(unite(code=e.code, country=PAYS, level=e.level, kind=kinds[e.level],
                           name=e.name, parent=e.parent, center=[e.lon, e.lat],
                           has_boundary=False, active=False, verified=False))
        r.note("Lieux disparus depuis la fabrication précédente", f"{e.code} {e.name}")

    units.sort(key=lambda u: u["code"])
    for niveau, n in sorted(Counter(u["level"] for u in units if u["active"]).items()):
        r.compte(f"niveau_{niveau}", n)
    r.compte("lieux_dits", len(places))
    r.compte("codes_nouveaux", len(registre.nouveaux))

    sources_meta = [dict(s) for s in SOURCES]
    sources_meta[-1]["version"] = r.chiffres["osm_extrait"]
    return Fabrication(country=PAYS, units=units, places=places, boundaries=boundaries,
                       sources=sources_meta, rapport=r)


def numero_geoboundaries(nom: str) -> int | None:
    """« 2?me Arrondissement », « 1?re C.U.Natitingou », « 3?me com.de Djougou » → 2, 1, 3."""
    m = NUMERO_GB.match(nom)
    return int(m.group(1)) if m else None


def numero_wikidata(label: str) -> int | None:
    """« 2e arrondissement de Cotonou », « Natitingou III » → 2, 3."""
    m = NUMERO_WD.match(label)
    if m:
        return int(m.group(1))
    m = ROMAIN_FIN.search(label)
    return ROMAINS[m.group(1)] if m else None


def ordinal_repare(nom: str) -> str:
    """Rend lisible un nom numéroté abîmé : « 1?re » → « 1ère », « 2?me » → « 2ème », « 2? » → « 2e »."""
    nom = re.sub(r"^1\?+re\b", "1ère", nom)
    nom = re.sub(r"^(\d+)\?+me\b", r"\1ème", nom)
    nom = re.sub(r"^(\d+)\?+(?=\s)", r"\1e", nom)
    return nom


def _arrondissements(sources, idx_communes, noms_communes, commune_qid, wd, lieux, corr, registre, r):
    gb = lire_geojson(sources / "geoboundaries/geoBoundaries-BEN-ADM3_simplified.geojson")

    # Candidats Wikidata par commune : rattachés par Wikidata, ou situés dedans.
    qid_vers_code = {q: c for c, q in commune_qid.items()}
    candidats: dict[str, dict[str, dict]] = defaultdict(dict)
    for e in wd:
        codes = set()
        if e["commune_qid"] in qid_vers_code:
            codes.add(qid_vers_code[e["commune_qid"]])
        if e["point"] is not None:
            c = idx_communes.contenant(e["point"])
            if c:
                codes.add(c)
        for c in codes:
            candidats[c][e["qid"]] = e

    # Rattachement à la commune : celle qui recouvre le plus le contour. Les contours
    # OCHA et geoBoundaries ne coïncident pas partout (est de Cotonou) : un
    # arrondissement numéroté va à la commune, recouverte à 10 % au moins, qui a
    # ce numéro dans Wikidata.
    par_commune: dict[str, list] = defaultdict(list)
    for props, geom in gb:
        recouvre = idx_communes.recouvrements(geom)
        commune = recouvre[0][0]
        n = numero_geoboundaries(props["shapeName"])
        if n is not None:
            numerotees = [c for c, part in recouvre if part >= 0.10 and any(
                numero_wikidata(e["label"]) == n for e in candidats[c].values())]
            if numerotees and numerotees[0] != commune:
                r.note("Arrondissements : rattachés à une autre commune que celle qui les recouvre le plus",
                       f"« {props['shapeName']} » → {numerotees[0]} ({noms_communes[numerotees[0]]}) "
                       f"plutôt que {commune} ({noms_communes[commune]})")
                commune = numerotees[0]
        par_commune[commune].append({"props": props, "geom": geom, "point": geom.point_on_surface(),
                                     "numero": n})

    tous_libelles = Counter(e["label"] for e in wd)
    resultats = []
    abimes = repares = approches = corriges = 0
    for commune in sorted(par_commune):
        liste = par_commune[commune]
        cands = candidats.get(commune, {})
        pris: set[str] = set()

        def choisir(possibles, arr):
            libres = [e for e in possibles if e["qid"] not in pris]
            if not libres:
                return None
            if len(libres) == 1:
                return libres[0]
            dedans = [e for e in libres if e["point"] is not None and arr["geom"].contains(e["point"])]
            if len(dedans) == 1:
                return dedans[0]
            avec = [e for e in (dedans or libres) if e["point"] is not None]
            if avec:
                return min(avec, key=lambda e: e["point"].distance(arr["point"]))
            return None

        # 1er passage : numéro, clé identique, ou motif pour les noms abîmés.
        for arr in liste:
            nom = arr["props"]["shapeName"]
            arr["abime"] = est_abime(nom)
            arr["nom_source"] = None
            if arr["numero"] is not None:
                possibles = [e for e in cands.values() if numero_wikidata(e["label"]) == arr["numero"]]
                mode = "numéro"
            elif arr["abime"]:
                motif = motif_abime(nom)
                possibles = [e for e in cands.values() if motif.fullmatch(cle(e["label"]))]
                mode = "exact"
            else:
                possibles = [e for e in cands.values() if cle(e["label"]) == cle(nom)]
                mode = "exact"
            e = choisir(possibles, arr)
            arr["wd"], arr["mode"] = (e, mode) if e else (None, None)
            if e:
                pris.add(e["qid"])

        # 2e passage, noms abîmés restants : même motif dans d'autres sources.
        for arr in liste:
            if arr["wd"] or not arr["abime"] or arr["numero"] is not None:
                continue
            motif = motif_abime(arr["props"]["shapeName"])
            dedans = prep(arr["geom"])
            noms_osm = Counter(n for l in lieux
                               if dedans.contains(Point(l.lon, l.lat))
                               for n in {l.name, *l.aliases, *l.names.values()})
            for origine, noms in (
                ("nom de la commune", Counter([noms_communes[commune]])),
                ("Wikidata, autre commune", tous_libelles),
                ("OSM, lieu situé dans l'arrondissement", noms_osm),
            ):
                trouves = Counter({n: k for n, k in noms.items() if motif.fullmatch(cle(n)) and a_des_accents(n)})
                if trouves:
                    arr["nom_source"], arr["mode"] = trouves.most_common(1)[0][0], origine
                    break

        # 3e passage : ressemblance, parmi les candidats restants.
        for arr in liste:
            if arr["wd"] or arr["nom_source"] or arr["numero"] is not None:
                continue
            nom = arr["props"]["shapeName"]
            libres = {q: cle(e["label"]) for q, e in cands.items() if q not in pris}
            if not libres:
                continue
            requete = cle(nom.replace("?", "").replace("\ufffd", ""))
            trouve = process.extractOne(requete, libres, scorer=fuzz.ratio)
            seuil = SEUIL_ABIME if arr["abime"] else SEUIL_INTACT
            if trouve and trouve[1] >= seuil:
                arr["wd"], arr["mode"] = cands[trouve[2]], f"ressemblance {trouve[1]:.0f}"
                pris.add(trouve[2])

        # 4e passage, noms abîmés restants : ressemblance plus large, mais seulement avec
        # un arrondissement Wikidata dont le point est situé dans le contour.
        for arr in liste:
            if arr["wd"] or arr["nom_source"] or arr["numero"] is not None or not arr["abime"]:
                continue
            dedans = [e for e in wd if e["point"] is not None and e["qid"] not in pris
                      and arr["geom"].contains(e["point"])]
            if not dedans:
                continue
            requete = cle(arr["props"]["shapeName"].replace("?", "").replace("\ufffd", ""))
            score, e = max(((fuzz.ratio(requete, cle(e["label"])), e) for e in dedans),
                           key=lambda x: x[0])
            if score >= SEUIL_POSITION:
                arr["wd"], arr["mode"] = e, f"ressemblance {score:.0f}, point Wikidata dans le contour"
                pris.add(e["qid"])

        # Noms.
        for arr in liste:
            gb_nom, gb_id = arr["props"]["shapeName"], arr["props"]["shapeID"]
            e = arr["wd"]
            alias: list[str] = []
            src = {"geoboundaries": gb_id}
            if e:
                src["wikidata"] = e["qid"]
            if arr["numero"] is not None:
                lisible = ordinal_repare(gb_nom)
                if e:
                    nom, alias = e["label"], [lisible]
                else:
                    n = arr["numero"]
                    nom = f"{n}{'er' if n == 1 else 'e'} arrondissement de {noms_communes[commune]}"
                    alias = [lisible]
                    r.note("Arrondissements numérotés sans correspondance Wikidata (nom construit)",
                           f"{commune} « {gb_nom} » → « {nom} »")
                if arr["abime"]:
                    abimes += 1
                    repares += 1
            elif arr["abime"]:
                abimes += 1
                if e or arr["nom_source"]:
                    nom = e["label"] if e else arr["nom_source"]
                    repares += 1
                    if arr["mode"] != "exact":
                        approches += 1
                        r.note("Arrondissements : nom réparé hors correspondance exacte (à vérifier)",
                               f"{commune} « {gb_nom} » → « {nom} » ({arr['mode']})")
                else:
                    nom = gb_nom
            else:
                nom = gb_nom
                if e and cle(e["label"]) == cle(gb_nom):
                    if a_des_accents(e["label"]) and not a_des_accents(gb_nom):
                        nom, alias = e["label"], [gb_nom]
                elif e:
                    nom, alias = e["label"], [gb_nom]
                    r.note("Arrondissements : orthographe Wikidata retenue, geoBoundaries en alias (à vérifier)",
                           f"{commune} « {gb_nom} » → « {e['label']} » ({arr['mode']})")
            correction = corr.get(f"geoboundaries:{gb_id}")
            nom, alias = _appliquer(correction, nom, alias)
            if correction:
                corriges += 1
                alias = [a for a in alias if not est_abime(a)]
                if correction.get("wikidata"):
                    src["wikidata"] = correction["wikidata"]
            arr["nom"], arr["alias"], arr["src"] = nom, alias, src
            if est_abime(nom):
                r.note("Arrondissements : nom encore abîmé (correction manuelle nécessaire)",
                       f"{commune} ({noms_communes[commune]}) « {nom} » geoboundaries:{gb_id}")

        # Codes.
        cles = Counter(cle(a["nom"]) for a in liste)
        vus: Counter = Counter()
        for arr in sorted(liste, key=lambda a: (cle(a["nom"]), a["props"]["shapeID"])):
            k = cle(arr["nom"])
            vus[k] += 1
            if cles[k] > 1:
                k = f"{k} {vus[k]}"
            c = centre(arr["geom"])
            code = registre.code_pour(commune, 3, k, arr["nom"], c[0], c[1], chiffres=2)
            nom, alias = _appliquer(corr.get(code), arr["nom"], arr["alias"])
            resultats.append({"geom": arr["geom"], "unit": unite(
                code=code, country=PAYS, level=3, kind="arrondissement", name=nom,
                parent=commune, center=c, has_boundary=True, aliases=alias,
                verified=True, sources=arr["src"])})

        attendus = sum(1 for e in cands.values() if e["commune_qid"] == commune_qid.get(commune))
        if commune in commune_qid and attendus and attendus != len(liste):
            r.note("Arrondissements : effectif différent de Wikidata",
                   f"{commune} ({noms_communes[commune]}) : {len(liste)} contours geoBoundaries, "
                   f"{attendus} dans Wikidata")

    r.compte("arrondissements_noms_abimes", abimes)
    r.compte("arrondissements_noms_repares", repares)
    r.compte("arrondissements_reparations_a_verifier", approches)
    r.compte("arrondissements_corriges_a_la_main", corriges)
    return resultats


def _villages(lieux: list[LieuOSM], pays_prep, idx_arr: Index, registre: Registre, r: Rapport):
    hors_pays = non_rattaches = 0
    groupes: dict[tuple[str, str], list[list[LieuOSM]]] = defaultdict(list)
    places = []
    for l in sorted(lieux, key=lambda l: int(l.id.split("/")[1])):
        p = Point(l.lon, l.lat)
        if not pays_prep.contains(p):
            hors_pays += 1
            continue
        arr = idx_arr.contenant(p) or idx_arr.plus_proche(p, RATTACHEMENT_M)
        if not arr:
            non_rattaches += 1
            r.note("Lieux OSM au Bénin sans arrondissement", f"{l.id} « {l.name} » ({l.lat:.5f}, {l.lon:.5f})")
            continue
        if l.place in LIEUX_DITS:
            places.append({"id": f"osm:{l.id}", "country": PAYS, "kind": LIEUX_DITS[l.place],
                           "name": l.name, "unit": arr,
                           "aliases": sorted({a for a in l.aliases if a != l.name}),
                           "names": dict(sorted(l.names.items())),
                           "center": [round(l.lon, 6), round(l.lat, 6)],
                           "sources": {"osm": l.id, **({"wikidata": l.wikidata} if l.wikidata else {})}})
            continue
        # Regroupe les points de même nom proches dans le même arrondissement.
        grappes = groupes[(arr, cle(l.name))]
        for g in grappes:
            if distance_m(g[0].lon, g[0].lat, l.lon, l.lat) <= FUSION_M:
                g.append(l)
                break
        else:
            grappes.append([l])

    villages = []
    fusionnes = 0
    for (arr, k), grappes in sorted(groupes.items()):
        for i, g in enumerate(grappes, start=1):
            g.sort(key=lambda l: (PRIORITE_4.index(l.place), int(l.id.split("/")[1])))
            rep = g[0]
            fusionnes += len(g) - 1
            cle_registre = k if len(grappes) == 1 or i == 1 else f"{k} {i}"
            code = registre.code_pour(arr, 4, cle_registre, rep.name, rep.lon, rep.lat, chiffres=3)
            alias, noms = [], {}
            for l in g:
                alias.extend([l.name, *l.aliases])
                for langue, n in l.names.items():
                    noms.setdefault(langue, n)
            src = {"osm": ";".join(l.id for l in g)}
            wikidata = next((l.wikidata for l in g if l.wikidata), None)
            if wikidata:
                src["wikidata"] = wikidata
            villages.append(unite(code=code, country=PAYS, level=4, kind=NIVEAU_4[rep.place],
                                  name=rep.name, parent=arr,
                                  center=[round(rep.lon, 6), round(rep.lat, 6)],
                                  has_boundary=False, aliases=alias, names=noms,
                                  verified=False, sources=src))
        if len(grappes) > 1:
            r.note("Villages : même nom plusieurs fois dans un arrondissement (lieux distincts gardés)",
                   f"{arr} « {grappes[0][0].name} » × {len(grappes)}")
    r.compte("osm_hors_benin", hors_pays)
    r.compte("osm_sans_arrondissement", non_rattaches)
    r.compte("villages_points_fusionnes", fusionnes)
    return villages, places


SOURCES = [
    {"name": "OCHA COD-AB Bénin", "use": "contours et P-codes jusqu'à la commune",
     "license": "CC BY-IGO 3.0", "version": "v01 (valid_on 2019-08-16)",
     "url": "https://data.humdata.org"},
    {"name": "OCHA COD-PS Bénin", "use": "population 2024 jusqu'à la commune",
     "license": "CC BY-IGO 3.0", "version": "2024", "url": "https://data.humdata.org"},
    {"name": "geoBoundaries BEN ADM3", "use": "contours des arrondissements",
     "license": "CC BY 4.0", "version": "simplified", "url": "https://www.geoboundaries.org"},
    {"name": "Wikidata", "use": "noms accentués des communes et arrondissements",
     "license": "CC0 1.0", "url": "https://www.wikidata.org"},
    {"name": "OpenStreetMap (extrait Geofabrik)", "use": "villages, quartiers, lieux-dits",
     "license": "ODbL 1.0",
     "url": "https://download.geofabrik.de/africa/benin.html",
     "attribution": "© les contributeurs d'OpenStreetMap"},
]
