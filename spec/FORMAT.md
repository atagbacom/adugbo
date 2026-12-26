# Format des données Adugbo

Toutes les versions du moteur lisent exactement ces fichiers. Les schémas JSON sont dans [`schemas/`](schemas/), et la configuration de chaque pays dans [`pays/`](pays/).

## Fichiers d'un pays (`data/build/<pays>/`)

| Fichier | Contenu | Schéma |
|---|---|---|
| `country.json` | la configuration du pays, copie de `spec/pays/<pays>.json` | [`country.schema.json`](schemas/country.schema.json) |
| `units.json` | tous les niveaux administratifs, du pays au village ou quartier, sans contours | [`unit.schema.json`](schemas/unit.schema.json) |
| `places.json` | hameaux, lieux-dits, agglomérations : pas des niveaux officiels, mais utiles pour la recherche et le GPS | [`place.schema.json`](schemas/place.schema.json) |
| `boundaries.geojson` | contours jusqu'à l'arrondissement ; propriétés `code`, `level`, `name` | GeoJSON (RFC 7946) |
| `<pays>.sqlite` | les trois mêmes contenus en SQLite (tables `units`, `places`, `boundaries`, `meta`) | — |
| `metadata.json` | version des données, date, sources et licences, effectifs par niveau | — |
| `RAPPORT.md` | contrôle qualité : réparations, rattachements incertains, manques | — |

Le format d'adresse produit par le moteur (`to_json`) et par le formulaire est décrit dans [`address.schema.json`](schemas/address.schema.json).

## Codes

```
BJ                 pays          code ISO alpha-2
BJ03               département   P-code OCHA
BJ0301             commune       P-code OCHA
BJ030105           arrondissement 2 chiffres de plus, attribués par Adugbo
BJ030105012        village / quartier  3 chiffres de plus, attribués par Adugbo
```

- On reprend les P-codes OCHA quand ils existent, ce qui garde la compatibilité avec les données humanitaires (HDX).
- Les codes attribués par Adugbo sont inscrits dans `data/registre/<pays>.csv`. **Ils ne changent jamais, et ne sont jamais réattribués à un autre lieu.** Un lieu fusionné ou renommé reste dans les données avec `active: false` et `replaced_by`.
- Le code d'un lieu commence par celui de son parent. Mais en cas de redécoupage, le moteur s'appuie sur le champ `parent`, jamais sur le préfixe du code.

## Coordonnées

- WGS 84 (EPSG:4326). Ordre **[longitude, latitude]**, comme en GeoJSON.
- 6 décimales au maximum (environ 10 cm), et 5 dans les contours (environ 1 m).
- `center` est un point toujours situé **à l'intérieur** du lieu (point de surface), pas le centre géométrique, qui peut tomber en dehors d'une forme irrégulière.
  Il vaut `null` pour un village ou quartier connu par un texte officiel mais pas encore localisé (aucun point fiable dans les sources). Un tel lieu reste trouvable par son nom et par son parent ; il est ignoré par `locate` (village le plus proche), `nearest`, `within_radius` et `distance`. Un lieu qui a un contour a toujours un point.

## Noms

- `name` : le nom officiel, avec ses accents.
- `aliases` : les autres formes rencontrées dans les sources (sans accents, anciennes orthographes, variantes). Le moteur cherche dans `name` et dans `aliases`.
- `names` : les noms par langue (`fr`, `en`, `yo`, `fon`…), quand ils sont connus.

## Fiabilité

`verified: true` signifie que le lieu est confirmé par une source officielle (OCHA, ou une liste administrative). Les villages et quartiers tirés uniquement d'OpenStreetMap sont `verified: false` tant qu'ils n'ont pas été recoupés (issue #13).
