# Journal

## 25 décembre 2026 — démarrage

- Projet sorti de `projets/nouveau` (notes du 11 décembre) vers `produits/adugbo`.
- Cadrage écrit dans [DECISIONS.md](DECISIONS.md), fonctions du moteur dans [../spec/FONCTIONS.md](../spec/FONCTIONS.md).
- Constats sur les sources :
  - geoBoundaries ADM3 : 546 arrondissements, mais **250 noms ont perdu leurs accents**, remplacés par « ? » (« Tangbo-Dj?vi? »).
  - OCHA : départements et communes avec P-codes, **sans accents** (« Oueme », « Akpo-Misserete »). Rien en dessous de la commune.
  - Wikidata : 554 arrondissements, dont 517 avec des coordonnées, et des noms accentués.
  - OSM (Geofabrik) : 3 384 `village`, 1 584 `quarter`/`neighbourhood`/`suburb`, 9 448 `hamlet`. Presque aucun contour d'arrondissement. L'extrait déborde sur le Togo, le Burkina Faso et le Nigeria.
  - `arrondissements_osm.json` (ancienne requête Overpass) contenait en réalité des communes (`admin_level=6`). Non utilisé.
