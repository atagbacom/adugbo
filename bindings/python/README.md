# atagba-adugbo

Découpage administratif jusqu'au village et au quartier, en Python : navigation,
recherche tolérante aux fautes, GPS → lieu, rattachement de noms saisis à la
main, validation et écriture d'adresses. Le moteur est en Rust et compilé dans
le paquet, donc aucune dépendance à installer et rien à télécharger à l'usage.

Commence par le Bénin : 12 départements, 77 communes, 546 arrondissements,
les 5 290 villages et quartiers de ville de la loi n° 2013-05, et 10 555
lieux-dits (données 2027.01.0).

```sh
pip install "atagba-adugbo[bj]"          # moteur + données du Bénin
pip install "atagba-adugbo[bj,pandas]"   # avec pandas et Excel
```

## En Python

```python
from adugbo import Adugbo

a = Adugbo("bj")

a.get("BJ0301")["name"]                   # 'Abomey-Calavi'
a.children("BJ03")                        # communes de l'Atlantique
a.breadcrumb("BJ030104040")               # 'Atlantique > Abomey-Calavi > Godomey > Togoudo'

a.search("godome", level=3)[0]["code"]    # 'BJ030104' : faute tolérée
a.search("togoudo", within="BJ0301")      # limité à une commune

l = a.locate(6.407135, 2.33452)           # (lat, lon)
[u["name"] for u in l["units"]]           # ['Atlantique', 'Abomey-Calavi', 'Godomey']
l["nearest"]["unit"]["name"]              # 'Togoudo'

a.match("Kobli", level=2)                 # {'best': {... 'Cobly' ...}, 'confidence': 'exact', ...}
a.match_hierarchy(["Atlantique", "Abomey Calavy", "Godome"])["code"]   # 'BJ030104'

a.to_geodataframe(2)                      # communes en GeoDataFrame (avec geopandas)
```

Toutes les fonctions sont décrites dans
[spec/FONCTIONS.md](https://github.com/atagbacom/adugbo/blob/main/spec/FONCTIONS.md).
Les résultats sont des dictionnaires et des listes ordinaires.

## Un fichier Excel ou CSV

```sh
adugbo match ventes.xlsx --colonne Commune --niveau 2 --sortie ventes-codes.xlsx
adugbo match enquete.csv --colonnes Departement,Commune,Arrondissement --sortie enquete-codes.csv
```

Chaque ligne reçoit `adugbo_code`, `adugbo_nom`, `adugbo_chemin`, `adugbo_score`,
`adugbo_confiance` (`exact`, `high`, `low`, `none`), `adugbo_ambigu` et
`adugbo_remarque`. Les lignes `low`, `none` ou ambiguës sont à relire.

Avec pandas :

```python
import pandas as pd
import adugbo.pandas

df = pd.read_excel("ventes.xlsx").adugbo.match(colonne="Commune", niveau=2)
df = df.adugbo.locate(lat="latitude", lon="longitude")
```

## Données

Les données viennent du paquet `atagba-adugbo-bj` (licence ODbL 1.0 : citez
« © les contributeurs d'OpenStreetMap, OCHA, geoBoundaries, Wikidata — Adugbo,
Àtagbà »). Pour utiliser un autre dossier : `Adugbo.depuis_dossier("chemin")`
ou la variable `ADUGBO_DONNEES_BJ`.

Code : MIT ou Apache-2.0, au choix. Par [Àtagbà](https://github.com/atagbacom).
