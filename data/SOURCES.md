# Sources des données

Les fichiers bruts vont dans `data/sources/<pays>/`, qui n'est pas versionné. Chaque source est citée dans `metadata.json` à chaque fabrication.

## Bénin (`data/sources/bj/`)

| Chemin | Source | Contenu utilisé | Licence | Version utilisée |
|---|---|---|---|---|
| `ocha/geojson/ben_admin{0,1,2}.geojson` | OCHA, Common Operational Dataset (COD-AB) sur HDX | contours et P-codes : pays, 12 départements, 77 communes | CC BY-IGO 3.0 | v01, valable depuis le 2019-08-16, fichiers du 2026-01-26 |
| `ocha/ben_admpop_adm{0,1,2}_2024.csv` | OCHA, COD-PS (population) | population totale 2024 par commune | CC BY-IGO 3.0 | 2024 (voir `BEN-COD-PS-2024-Explanatory-Note.pdf`) |
| `geoboundaries/geoBoundaries-BEN-ADM3_simplified.geojson` | geoBoundaries (William & Mary geoLab) | contours des 546 arrondissements | CC BY 4.0 | version simplifiée |
| `wikidata/arrondissements.json` | Wikidata, résultat SPARQL (variables `arr`, `arrLabel`, `commune`, `communeLabel`, `coord`) | noms accentués des communes et des arrondissements, identifiants Wikidata | CC0 | requête d'origine non conservée : à réécrire et versionner |
| `osm/benin-latest.osm.pbf` | OpenStreetMap, extrait Geofabrik | villages, quartiers, hameaux, lieux-dits (nœuds `place=*`) | **ODbL 1.0** | 2026-09-24T20:21:20Z |
| `loi/liste-5290-villages-quartiers.pdf` | « Liste des unités administratives locales en République du Bénin » (5 290 villages et quartiers de ville), annexe de la loi n° 2013-05 du 15 février 2013, telle que reprise par la presse (PDF de 180 pages, auteur AML-TOPO, créé le 30/05/2018 ; SHA-256 `5034d7e9…a4e3fbf`) | **la liste des villages et quartiers** (niveau 4) et leur arrondissement, depuis les données 2027.01.0 : OSM ne donne plus que leur position ; lecture par `pdftotext -layout` (poppler-utils, nécessaire à la fabrication) | texte officiel | copie de 2018 : à rapprocher du Journal officiel si possible |
| `worldpop/ben_ppp_2020_UNadj_constrained.tif` | WorldPop | population estimée par pixel (issue #11) | CC BY 4.0 | 2020, ajustée ONU, contrainte |

**Non utilisés :**
- **GADM** : sa licence interdit l'usage commercial.
- **L'ancien `osm/arrondissements_osm.json`** : la requête Overpass avait ramené des communes (`admin_level=6`), pas des arrondissements.

## Attribution à reproduire

> Données © les contributeurs d'OpenStreetMap (ODbL), OCHA (CC BY-IGO), geoBoundaries (CC BY 4.0), Wikidata (CC0). Compilation : Adugbo, Àtagbà, sous ODbL 1.0.

## Téléchargements

- OSM : `https://download.geofabrik.de/africa/benin-latest.osm.pbf`
- OCHA : jeu « Benin - Subnational Administrative Boundaries » et « Benin - Subnational Population Statistics » sur `data.humdata.org`
- geoBoundaries : `https://www.geoboundaries.org` (BEN, ADM3)
