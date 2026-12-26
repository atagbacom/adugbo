# @atagba/adugbo-core

Le découpage administratif jusqu'au village et au quartier, en JavaScript. Le
paquet permet :
- de naviguer dans la hiérarchie ;
- de chercher un lieu en tolérant les fautes ;
- de passer d'un point GPS au lieu ;
- de rattacher des noms saisis à la main ;
- de valider et d'écrire des adresses.

Le moteur est compilé en WebAssembly. Il fonctionne dans Node (20 et plus) et
dans le navigateur, **hors ligne** une fois chargé. Le module pèse 0,6 Mo
(environ 0,2 Mo compressé) et n'a aucune dépendance. Les types TypeScript sont
fournis.

**Pays disponibles :** Bénin (`@atagba/adugbo-bj`). Il couvre :
- 12 départements, 77 communes et 546 arrondissements ;
- les 5 290 villages et quartiers de ville de la loi n° 2013-05 ;
- 10 536 lieux-dits.

## Installation

Les données sont dans des paquets séparés, un par pays :

```sh
npm install @atagba/adugbo-core @atagba/adugbo-bj    # moteur et Bénin
npm install @atagba/adugbo                           # ou moteur et tous les pays
```

## Démarrage rapide

```js
import { Adugbo } from "@atagba/adugbo-core";
import * as bj from "@atagba/adugbo-bj";

const a = await Adugbo.create(bj);

a.get("BJ0301").name;                          // "Abomey-Calavi"
a.breadcrumb("BJ030104040");                   // "Atlantique > Abomey-Calavi > Godomey > Godomey-Togoudo"

a.search("godome", { level: 3 })[0].name;      // "Godomey"   (faute de frappe)
a.match("Widah", { level: 2 }).best.name;      // "Ouidah"    (autre orthographe)

const l = a.locate(6.407135, 2.33452);         // latitude, longitude
l.units.map((u) => u.name);                    // ["Atlantique", "Abomey-Calavi", "Godomey"]
l.nearest.unit.name;                           // "Godomey-Togoudo"
```

## Notions

**Codes.** Chaque lieu a un code stable, construit le long de la hiérarchie :
`BJ` (pays), `BJ03` (département), `BJ0301` (commune), `BJ030104`
(arrondissement), `BJ030104040` (village ou quartier). Un code n'est jamais
réattribué. Un lieu supprimé ou déplacé garde son code, avec `active: false` ;
`replaced_by` indique alors le code qui le remplace, s'il y en a un.

**Niveaux.** 0 = pays, 1 = département, 2 = commune, 3 = arrondissement, 4 =
village ou quartier. `a.schema("bj")` décrit les niveaux d'un pays.

**Positions.** `center` vaut `[longitude, latitude]`, comme en GeoJSON. Il vaut
`null` pour un village connu par la loi mais pas encore localisé. Un tel village
se trouve par son nom et son arrondissement, mais pas par une recherche GPS.
Les fonctions GPS, elles, prennent toujours la latitude en premier.

**Lieux-dits.** Les hameaux, lieux-dits et agglomérations ne font pas partie du
découpage officiel. Ils sont rattachés à leur arrondissement (`placesIn`).

## Référence

Les méthodes ont des noms en camelCase. Les objets renvoyés gardent les clés du
format de données, en snake_case (`has_boundary`, `replaced_by`…). Un lieu
inconnu donne `null`, ou une liste vide. Une erreur d'appel lève une
`AdugboError`.

### Chargement

| Méthode | Résultat |
|---|---|
| `await Adugbo.create(bj, …)` | moteur chargé avec les paquets de données donnés |
| `await a.load(paquet)` | ajoute un pays |
| `a.loadFiles({ country, metadata, units, places, boundaries })` | ajoute un pays depuis le texte de ses fichiers JSON |
| `await init(source)` | charge le module WebAssembly depuis un autre emplacement (voir plus bas) |
| `a.countries()` | `["bj"]` |
| `a.schema(pays)` | niveaux et règles d'adresse du pays |
| `a.dataVersion(pays)` | version des données, licence et attribution |
| `a.free()` | libère la mémoire d'un moteur dont on n'a plus besoin |

### Navigation

| Méthode | Résultat |
|---|---|
| `get(code)` | le lieu |
| `children(code)` | les lieux du niveau suivant |
| `parent(code)` | le lieu du niveau supérieur |
| `ancestors(code)` | du parent jusqu'au pays |
| `descendants(code, { level })` | tous les lieux en dessous, ou ceux d'un niveau |
| `siblings(code)` | les lieux de même parent |
| `level(pays, niveau)` | tous les lieux d'un niveau |
| `breadcrumb(code)` | `"Atlantique > Abomey-Calavi > Godomey > Godomey-Togoudo"` |
| `resolve(code)` | le lieu actuel pour un code remplacé (suit `replaced_by`) |
| `placesIn(code)` | les lieux-dits d'un arrondissement |

### Recherche

| Méthode | Résultat |
|---|---|
| `search(texte, { level, within, country, limit = 10, includeInactive = false })` | lieux classés par pertinence |
| `autocomplete(texte, { limit = 10 })` | suggestions pendant la frappe |

La recherche ignore la casse, les accents et la ponctuation. Elle tolère une
faute de frappe dès 4 lettres, et deux dès 8. Elle reconnaît aussi les
orthographes qui se prononcent de la même façon, comme « Widah » pour Ouidah ou
« Kouara Tédji » pour Koara-Tédji. Chaque résultat est un lieu, complété de :
- `score` : de 0 à 1 ;
- `matched` : le nom ou l'alias qui a correspondu ;
- `exact` : vrai si le nom saisi est identique au nom trouvé.

`within` limite la recherche à une zone, par exemple `{ within: "BJ0301" }` pour
la commune d'Abomey-Calavi.

### GPS

| Méthode | Résultat |
|---|---|
| `locate(lat, lon)` | `{ country, units, nearest: { unit, distance_m }, inside }`, ou `null` hors des pays chargés |
| `contains(code, lat, lon)` | le point est-il dans le lieu ? `null` si le lieu n'a pas de contour |
| `boundary(code)` | contour GeoJSON (jusqu'à l'arrondissement) |
| `bbox(code)` | `{ min_lat, min_lon, max_lat, max_lon }` |
| `centroid(code)` | `{ lat, lon }`, point toujours situé dans le lieu |
| `nearest(lat, lon, niveau, { n = 5 })` | les `n` lieux d'un niveau les plus proches |
| `withinRadius(lat, lon, km, { level })` | les lieux dans un rayon |
| `distance(codeA, codeB)` | distance à vol d'oiseau en mètres |

`locate` donne la hiérarchie jusqu'à l'arrondissement, et le village ou
quartier le plus proche dans cet arrondissement. `inside` est faux quand le
point tombe juste à côté d'un contour (moins de 2 km) et qu'il a été rattaché
au plus proche.

### Rattachement de noms

| Méthode | Résultat |
|---|---|
| `match(texte, { level, within, country })` | `{ best, alternatives, ambiguous, confidence }` |
| `matchHierarchy(niveaux, { country })` | `{ code, consistent, levels, issues }` |
| `matchBatch(textes, { level, … })` | `match` sur une liste |
| `normalize(texte, { level })` | le nom officiel bien écrit : `"ABOMEY - CALAVI"` → `"Abomey-Calavi"` |
| `phoneticKey(texte)` | clé phonétique : `"Koara-Tédji"` et `"Kouara Tédji"` donnent `"kuarateji"` |

`confidence` peut prendre quatre valeurs :
- `exact` : même nom ;
- `high` : début de nom, ou même prononciation ;
- `low` : simple ressemblance, à vérifier ;
- `none` : rien ne correspond.

`ambiguous` est vrai quand deux lieux sont aussi probables l'un que l'autre.

`matchHierarchy` prend une ligne complète, sous forme de tableau à partir du
niveau 1 ou d'objet `{ niveau: nom }`. Chaque niveau est cherché à l'intérieur
du précédent, et les incohérences sont signalées :

```js
a.matchHierarchy(["Atlantique", "Abomey Calavy", "Godome"]).code;   // "BJ030104"

const r = a.matchHierarchy({ 2: "Cotonou", 3: "Godomey" });
r.consistent;   // false
r.issues;       // ["« Godomey » (niveau 3) trouvé : Godomey (Atlantique > Abomey-Calavi > Godomey), mais pas dans Cotonou"]
```

### Adresses

| Méthode | Résultat |
|---|---|
| `address(code)` | adresse pré-remplie : pays, lieu, hiérarchie |
| `requiredFields(pays)` | champs obligatoires : `["unit", "landmark"]` au Bénin |
| `validate(adresse)` | liste des problèmes `{ field, code, severity, message }` ; vide si l'adresse est bonne |
| `format(adresse, style = "short")` | adresse écrite : `"short"`, `"long"`, `"one_line"` ou `"label"` |

```js
const ad = a.address("BJ030104040");
ad.landmark = "Derrière la pharmacie Sainte Rita";
a.validate(ad);                    // []
a.format(ad, "one_line");
// "Godomey-Togoudo, Godomey, Abomey-Calavi, Atlantique, Bénin — Derrière la pharmacie Sainte Rita"
```

Une adresse est un objet avec les clés suivantes :
- `country`, `unit` et `hierarchy` : le pays, le lieu le plus fin et sa lignée ;
- `landmark` : le point de repère, obligatoire au Bénin ;
- facultatives : `street_line`, `postal_code`, `location` (`{ lat, lon }`),
  `place_type`, `phone` et `access_notes`.

### Export

| Méthode | Résultat |
|---|---|
| `toGeoJSON(niveau, { country, within })` | contours d'un niveau en `FeatureCollection`, pour Leaflet ou MapLibre |

### Un lieu

Chaque lieu est un objet avec les clés suivantes :

| Clé | Contenu |
|---|---|
| `code`, `country`, `level`, `kind` | identité : `kind` vaut `departement`, `commune`, `arrondissement`, `village` ou `quartier` |
| `name`, `aliases`, `names` | nom officiel, autres orthographes, noms par langue |
| `parent` | code du lieu supérieur |
| `center`, `has_boundary` | `[lon, lat]` ou `null` ; contour disponible |
| `active`, `replaced_by` | lieu en vigueur ; sinon, code de son remplaçant |
| `population`, `population_year` | jusqu'à la commune (OCHA 2024) |
| `verified`, `sources` | confirmé par une source officielle ; identifiants dans les sources |

## Dans un navigateur

Le module et les données sont trouvés avec `new URL(..., import.meta.url)`. Vite,
webpack 5, Parcel et esbuild le comprennent sans configuration. Les données du
Bénin pèsent 4,8 Mo, environ 0,6 Mo une fois compressées par le serveur.

Pour servir les fichiers depuis un autre emplacement :

```js
import { init, Adugbo } from "@atagba/adugbo-core";

await init("/static/adugbo.wasm");
const a = await Adugbo.create({
  files: {
    country: "/donnees/bj/country.json",
    metadata: "/donnees/bj/metadata.json",
    units: "/donnees/bj/units.json",
    places: "/donnees/bj/places.json",
    boundaries: "/donnees/bj/boundaries.geojson",
  },
});
```

## Données

Chaque pays est publié dans un paquet séparé, par exemple `@atagba/adugbo-bj`.
Son numéro de version est celui des données, par exemple `2027.01.0` (année,
mois, correction). Le moteur et les données se mettent à jour indépendamment.
Un paquet de données indique la version minimale du moteur qui sait le lire.

**Licence des données : ODbL 1.0.** Toute utilisation publique doit citer :

> © les contributeurs d'OpenStreetMap (ODbL), OCHA (CC BY-IGO), geoBoundaries
> (CC BY 4.0), Wikidata (CC0). Compilation : Adugbo, Àtagbà.

La liste des villages et quartiers vient de l'annexe de la loi n° 2013-05 du
15 février 2013 portant création, organisation, attributions et fonctionnement
des unités administratives locales.

## Licence

Code : au choix MIT ou Apache-2.0. Développé par Àtagbà, Porto-Novo, Bénin.
