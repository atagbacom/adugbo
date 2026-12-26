# atagba-adugbo

Le découpage administratif jusqu'au village et au quartier, pour Python :
navigation dans la hiérarchie, recherche tolérante aux fautes, passage d'un
point GPS au lieu, rattachement de noms saisis à la main, validation et
écriture d'adresses.

Le moteur est écrit en Rust et compilé dans le paquet : aucune dépendance, aucun
accès réseau à l'usage.

**Pays disponibles :** Bénin (`bj`). Il couvre :
- 12 départements, 77 communes et 546 arrondissements ;
- les 5 290 villages et quartiers de ville de la loi n° 2013-05 ;
- 10 536 lieux-dits.

## Installation

```sh
pip install "atagba-adugbo[bj]"            # moteur et données du Bénin
pip install "atagba-adugbo[bj,pandas]"     # avec pandas et la lecture d'Excel
pip install "atagba-adugbo[bj,geo]"        # avec GeoPandas
```

Il faut Python 3.10 ou plus récent. Des roues précompilées sont publiées pour
Linux (x86_64, aarch64), macOS (Intel et Apple Silicon) et Windows (x64).

## Démarrage rapide

```python
from adugbo import Adugbo

a = Adugbo("bj")

a.get("BJ0301")["name"]                     # 'Abomey-Calavi'
a.breadcrumb("BJ030104040")                 # 'Atlantique > Abomey-Calavi > Godomey > Godomey-Togoudo'

a.search("godome", level=3)[0]["name"]      # 'Godomey'    (faute de frappe)
a.match("Widah", level=2)["best"]["name"]   # 'Ouidah'     (autre orthographe)

l = a.locate(6.407135, 2.33452)             # latitude, longitude
[u["name"] for u in l["units"]]             # ['Atlantique', 'Abomey-Calavi', 'Godomey']
l["nearest"]["unit"]["name"]                # 'Godomey-Togoudo'
```

## Notions

**Codes.** Chaque lieu a un code stable, construit le long de la hiérarchie :
`BJ` (pays), `BJ03` (département), `BJ0301` (commune), `BJ030104`
(arrondissement), `BJ030104040` (village ou quartier). Un code n'est jamais
réattribué. Un lieu supprimé ou déplacé garde son code, avec `active = False` ;
`replaced_by` indique alors le code qui le remplace, s'il y en a un.

**Niveaux.** 0 = pays, 1 = département, 2 = commune, 3 = arrondissement, 4 =
village ou quartier. `a.schema("bj")` décrit les niveaux d'un pays.

**Positions.** `center` vaut `[longitude, latitude]`. Il vaut `None` pour un
village connu par la loi mais pas encore localisé. Un tel village se trouve par
son nom et son arrondissement, mais pas par une recherche GPS.

**Lieux-dits.** Les hameaux, lieux-dits et agglomérations ne font pas partie du
découpage officiel. Ils sont rattachés à leur arrondissement (`places_in`).

## Référence

Les fonctions renvoient des dictionnaires et des listes ordinaires. Un lieu
inconnu donne `None`, ou une liste vide.

### Chargement

| Fonction | Résultat |
|---|---|
| `Adugbo("bj", …)` | moteur chargé avec les pays demandés (paquet `atagba-adugbo-<pays>` installé) |
| `Adugbo.depuis_dossier(chemin, …)` | moteur chargé depuis des dossiers de données |
| `a.load("bj")`, `a.load_dir(chemin)` | ajoute un pays |
| `a.countries()` | `['bj']` |
| `a.schema(pays)` | niveaux et règles d'adresse du pays |
| `a.data_version(pays)` | version des données, licence et attribution |

### Navigation

| Fonction | Résultat |
|---|---|
| `get(code)` | le lieu |
| `children(code)` | les lieux du niveau suivant |
| `parent(code)` | le lieu du niveau supérieur |
| `ancestors(code)` | du parent jusqu'au pays |
| `descendants(code, level=None)` | tous les lieux en dessous, ou ceux d'un niveau |
| `siblings(code)` | les lieux de même parent |
| `level(pays, niveau)` | tous les lieux d'un niveau |
| `breadcrumb(code)` | `'Atlantique > Abomey-Calavi > Godomey > Godomey-Togoudo'` |
| `resolve(code)` | le lieu actuel pour un code remplacé (suit `replaced_by`) |
| `places_in(code)` | les lieux-dits d'un arrondissement |

### Recherche

| Fonction | Résultat |
|---|---|
| `search(texte, level=None, within=None, country=None, limit=10, include_inactive=False)` | lieux classés par pertinence |
| `autocomplete(texte, limit=10)` | suggestions pendant la frappe |

La recherche ignore la casse, les accents et la ponctuation. Elle tolère une
faute de frappe dès 4 lettres, et deux dès 8. Elle reconnaît aussi les
orthographes qui se prononcent de la même façon, comme « Widah » pour Ouidah ou
« Kouara Tédji » pour Koara-Tédji. Chaque résultat est un lieu, complété de :
- `score` : de 0 à 1 ;
- `matched` : le nom ou l'alias qui a correspondu ;
- `exact` : vrai si le nom saisi est identique au nom trouvé.

`within` limite la recherche à une zone, par exemple `within="BJ0301"` pour la
commune d'Abomey-Calavi.

### GPS

| Fonction | Résultat |
|---|---|
| `locate(lat, lon)` | `{"units": [...], "nearest": {"unit": ..., "distance_m": ...}, "inside": bool}`, ou `None` hors des pays chargés |
| `contains(code, lat, lon)` | le point est-il dans le lieu ? `None` si le lieu n'a pas de contour |
| `boundary(code)` | contour GeoJSON (jusqu'à l'arrondissement) |
| `bbox(code)` | `{"min_lat", "min_lon", "max_lat", "max_lon"}` |
| `centroid(code)` | `{"lat", "lon"}`, point toujours situé dans le lieu |
| `nearest(lat, lon, level, n=5)` | les `n` lieux d'un niveau les plus proches |
| `within_radius(lat, lon, km, level=None)` | les lieux dans un rayon |
| `distance(code_a, code_b)` | distance à vol d'oiseau en mètres |

`locate` donne la hiérarchie jusqu'à l'arrondissement, et le village ou
quartier le plus proche dans cet arrondissement. `inside` est faux quand le
point tombe juste à côté d'un contour (moins de 2 km) et qu'il a été rattaché
au plus proche.

### Rattachement de noms

| Fonction | Résultat |
|---|---|
| `match(texte, level=None, within=None, country=None)` | `{"best", "alternatives", "ambiguous", "confidence"}` |
| `match_hierarchy(niveaux, country=None)` | `{"code", "consistent", "levels", "issues"}` |
| `match_batch(textes, level=None, …)` | `match` sur une liste |
| `normalize(texte, level=None)` | le nom officiel bien écrit : `'ABOMEY - CALAVI'` → `'Abomey-Calavi'` |
| `phonetic_key(texte)` | clé phonétique : `'Koara-Tédji'` et `'Kouara Tédji'` donnent `'kuarateji'` |

`confidence` peut prendre quatre valeurs :
- `exact` : même nom ;
- `high` : début de nom, ou même prononciation ;
- `low` : simple ressemblance, à vérifier ;
- `none` : rien ne correspond.

`ambiguous` est vrai quand deux lieux sont aussi probables l'un que l'autre.

`match_hierarchy` prend une ligne complète, sous forme de liste à partir du
niveau 1 ou de dictionnaire `{niveau: nom}`. Chaque niveau est cherché à
l'intérieur du précédent, et les incohérences sont signalées :

```python
a.match_hierarchy(["Atlantique", "Abomey Calavy", "Godome"])["code"]   # 'BJ030104'

r = a.match_hierarchy({2: "Cotonou", 3: "Godomey"})
r["consistent"]   # False
r["issues"]       # ['« Godomey » (niveau 3) trouvé : Godomey (Atlantique > Abomey-Calavi > Godomey), mais pas dans Cotonou']
```

### Adresses

| Fonction | Résultat |
|---|---|
| `address(code)` | adresse pré-remplie : pays, lieu, hiérarchie |
| `required_fields(pays)` | champs obligatoires : `['unit', 'landmark']` au Bénin |
| `validate(adresse)` | liste des problèmes ; vide si l'adresse est bonne |
| `format(adresse, style="short")` | adresse écrite : `short`, `long`, `one_line` ou `label` |

```python
ad = a.address("BJ030104040")
ad["landmark"] = "Derrière la pharmacie Sainte Rita"
a.validate(ad)                     # []
a.format(ad, style="one_line")
# 'Godomey-Togoudo, Godomey, Abomey-Calavi, Atlantique, Bénin — Derrière la pharmacie Sainte Rita'
```

Une adresse est un dictionnaire avec les clés suivantes :
- `country`, `unit` et `hierarchy` : le pays, le lieu le plus fin et sa lignée ;
- `landmark` : le point de repère, obligatoire au Bénin ;
- facultatives : `street_line`, `postal_code`, `location` (`{"lat", "lon"}`),
  `place_type`, `phone` et `access_notes`.

### Export

| Fonction | Résultat |
|---|---|
| `to_geojson(level, country=None, within=None)` | contours d'un niveau en `FeatureCollection` |
| `to_geodataframe(level, country=None, within=None)` | la même chose en `geopandas.GeoDataFrame` (EPSG:4326) |

### Un lieu

Chaque lieu est un dictionnaire avec les clés suivantes :

| Clé | Contenu |
|---|---|
| `code`, `country`, `level`, `kind` | identité : `kind` vaut `departement`, `commune`, `arrondissement`, `village` ou `quartier` |
| `name`, `aliases`, `names` | nom officiel, autres orthographes, noms par langue |
| `parent` | code du lieu supérieur |
| `center`, `has_boundary` | `[lon, lat]` ou `None` ; contour disponible |
| `active`, `replaced_by` | lieu en vigueur ; sinon, code de son remplaçant |
| `population`, `population_year` | jusqu'à la commune (OCHA 2024) |
| `verified`, `sources` | confirmé par une source officielle ; identifiants dans les sources |

## Fichiers Excel et CSV

La commande `adugbo` rattache une colonne, ou une ligne de colonnes, au
découpage officiel :

```sh
adugbo match ventes.xlsx --colonne Commune --niveau 2 --sortie ventes-codes.xlsx
adugbo match enquete.csv --colonnes Departement,Commune,Arrondissement --sortie enquete-codes.csv
adugbo search "godome" --niveau 3
adugbo locate 6.4969 2.6289
```

La commande ajoute à chaque ligne les colonnes suivantes :
- `adugbo_code`, `adugbo_nom` et `adugbo_chemin` : le lieu trouvé ;
- `adugbo_score` et `adugbo_confiance` (`exact`, `high`, `low`, `none`) ;
- `adugbo_ambigu` et `adugbo_remarque`.

Les lignes en confiance `low` ou `none`, ou marquées ambiguës, sont à relire.

Avec pandas :

```python
import pandas as pd
import adugbo.pandas   # active l'accesseur df.adugbo

df = pd.read_excel("ventes.xlsx").adugbo.match(colonne="Commune", niveau=2)
df = df.adugbo.locate(lat="latitude", lon="longitude")
```

## Données

Les données sont publiées dans un paquet séparé, `atagba-adugbo-bj`. Son numéro
de version est celui des données, par exemple `2027.01.0` (année, mois,
correction). Le moteur et les données se mettent à jour indépendamment.

Pour charger un autre dossier de données : `Adugbo.depuis_dossier(chemin)`, ou
la variable d'environnement `ADUGBO_DONNEES_BJ`.

**Licence des données : ODbL 1.0.** Toute utilisation publique doit citer :

> © les contributeurs d'OpenStreetMap (ODbL), OCHA (CC BY-IGO), geoBoundaries
> (CC BY 4.0), Wikidata (CC0). Compilation : Adugbo, Àtagbà.

La liste des villages et quartiers vient de l'annexe de la loi n° 2013-05 du
15 février 2013 portant création, organisation, attributions et fonctionnement
des unités administratives locales.

## Licence

Code : au choix MIT ou Apache-2.0. Développé par Àtagbà, Porto-Novo, Bénin.
